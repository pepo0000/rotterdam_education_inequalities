from pathlib import Path
import math
import numpy as np
import pandas as pd
import geopandas as gpd
import networkx as nx
from shapely.geometry import Point, LineString
from scipy.spatial import cKDTree

BASE = Path(r"") #ADD YOUR FILEPATH HERE

HEX_PATH = BASE / "data_processed" / "hex_grid_rotterdam.gpkg"
HEX_LAYER = None  # set to layer name if needed

BUURT_PATH = BASE / "data_processed" / "rotterdam_buurten_trimmed.gpkg"
BUURT_LAYER = None  # set to layer name if needed

PO_PATH = BASE / "data_processed" / "schools_bo.gpkg"
VO_PATH = BASE / "data_processed" / "schools_vo.gpkg"
NET_PATH = BASE / "data_processed" / "walk_network.gpkg"

OUT_HEX = BASE / "data_processed" / "hex_access_all.gpkg"
OUT_BUURT = BASE / "data_processed" / "buurt_access_all.gpkg"
OUT_CSV = BASE / "data_processed" / "buurt_access_all.csv"

PO_WALK_THRESHOLD = 1000.0
VO_WALK_THRESHOLD = 3000.0
HEX_ID = "hex_id"
BUURT_ID = "buurtcode"

def read_gpkg(path, layer=None):
    return gpd.read_file(path, layer=layer) if layer else gpd.read_file(path)

hex_gdf = read_gpkg(HEX_PATH, HEX_LAYER).to_crs(28992)
buurt_gdf = read_gpkg(BUURT_PATH, BUURT_LAYER).to_crs(28992)
po_gdf = read_gpkg(PO_PATH).to_crs(28992)
vo_gdf = read_gpkg(VO_PATH).to_crs(28992)
net_gdf = read_gpkg(NET_PATH).to_crs(28992)

if HEX_ID not in hex_gdf.columns:
    hex_gdf[HEX_ID] = np.arange(1, len(hex_gdf) + 1)

if BUURT_ID not in buurt_gdf.columns:
    raise ValueError(f"{BUURT_ID} not found in buurt layer")

# -----------------------------
# 1. Build graph from line network
# -----------------------------
print("STARTING STEP 1")
G = nx.Graph()

def add_edge_from_linestring(ls):
    coords = list(ls.coords)
    for a, b in zip(coords[:-1], coords[1:]):
        ax, ay = a
        bx, by = b
        dist = math.hypot(bx - ax, by - ay)
        G.add_node((ax, ay), x=ax, y=ay)
        G.add_node((bx, by), x=bx, y=by)
        if G.has_edge((ax, ay), (bx, by)):
            if dist < G[(ax, ay)][(bx, by)]["weight"]:
                G[(ax, ay)][(bx, by)]["weight"] = dist
        else:
            G.add_edge((ax, ay), (bx, by), weight=dist)

for geom in net_gdf.geometry:
    if geom is None or geom.is_empty:
        continue
    if geom.geom_type == "LineString":
        add_edge_from_linestring(geom)
    elif geom.geom_type == "MultiLineString":
        for part in geom.geoms:
            add_edge_from_linestring(part)

nodes = np.array(list(G.nodes))
tree = cKDTree(nodes)

def nearest_graph_node(point):
    dist, idx = tree.query([point.x, point.y], k=1)
    return tuple(nodes[idx]), float(dist)
print("ENDING STEP 1")
# -----------------------------
# 2. Prepare origins/destinations
# -----------------------------
print("STARTING STEP 2")
hex_pts = hex_gdf.copy()
hex_pts["geometry"] = hex_pts.geometry.representative_point()

hex_pts["graph_node"] = hex_pts.geometry.apply(nearest_graph_node).apply(lambda x: x[0])
hex_pts["snap_dist_m"] = hex_pts.geometry.apply(nearest_graph_node).apply(lambda x: x[1])

po_gdf["graph_node"] = po_gdf.geometry.apply(nearest_graph_node).apply(lambda x: x[0])
vo_gdf["graph_node"] = vo_gdf.geometry.apply(nearest_graph_node).apply(lambda x: x[0])

po_nodes = po_gdf["graph_node"].tolist()
vo_nodes = vo_gdf["graph_node"].tolist()
po_node_set = set(po_nodes)
vo_node_set = set(vo_nodes)

# KD-tree for Euclidean baseline using school points
po_xy = np.array([[g.x, g.y] for g in po_gdf.geometry])
vo_xy = np.array([[g.x, g.y] for g in vo_gdf.geometry])
po_tree = cKDTree(po_xy)
vo_tree = cKDTree(vo_xy)

print("STEP 2 DONE")

def euclidean_metrics(point, school_tree, school_xy, threshold):
    d_nearest, _ = school_tree.query([point.x, point.y], k=1)
    idxs = school_tree.query_ball_point([point.x, point.y], r=threshold)
    return float(d_nearest), int(len(idxs))

# -----------------------------
# 3. Compute metrics per hex
# -----------------------------
print("STARTING STEP 3")
records = []

for i, row in hex_pts.iterrows():
    point = row.geometry
    origin = row["graph_node"]

    # Euclidean
    dist_po_m, n_po_1km = euclidean_metrics(point, po_tree, po_xy, PO_WALK_THRESHOLD)
    dist_vo_m, n_vo_3km = euclidean_metrics(point, vo_tree, vo_xy, VO_WALK_THRESHOLD)

    # Walking network
    po_lengths = nx.single_source_dijkstra_path_length(
        G, origin, cutoff=PO_WALK_THRESHOLD, weight="weight"
    )
    vo_lengths = nx.single_source_dijkstra_path_length(
        G, origin, cutoff=VO_WALK_THRESHOLD, weight="weight"
    )

    po_reachable = {n: d for n, d in po_lengths.items() if n in po_node_set}
    vo_reachable = {n: d for n, d in vo_lengths.items() if n in vo_node_set}

    # nearest school within cutoff, if available
    dist_po_walk_m = min(po_reachable.values(), default=None)
    dist_vo_walk_m = min(vo_reachable.values(), default=None)

    # counts within threshold
    n_po_1km_walk = len(po_reachable)
    n_vo_3km_walk = len(vo_reachable)

    # if nothing found within cutoff, do one full-source search
    if dist_po_walk_m is None:
        po_all = nx.single_source_dijkstra_path_length(G, origin, weight="weight")
        po_all_reachable = [d for n, d in po_all.items() if n in po_node_set]
        dist_po_walk_m = min(po_all_reachable, default=None)

    if dist_vo_walk_m is None:
        vo_all = nx.single_source_dijkstra_path_length(G, origin, weight="weight")
        vo_all_reachable = [d for n, d in vo_all.items() if n in vo_node_set]
        dist_vo_walk_m = min(vo_all_reachable, default=None)

    # convert to approximate walking minutes
    dist_po_walk_min = (dist_po_walk_m / 1000.0 / 5.0 * 60.0) if dist_po_walk_m is not None else None
    dist_vo_walk_min = (dist_vo_walk_m / 1000.0 / 5.0 * 60.0) if dist_vo_walk_m is not None else None


    records.append({
        HEX_ID: row[HEX_ID],
        "snap_dist_m": row["snap_dist_m"],
        "dist_po_m": dist_po_m,
        "dist_vo_m": dist_vo_m,
        "n_po_1km": n_po_1km,
        "n_vo_3km": n_vo_3km,
        "dist_po_walk_m": dist_po_walk_m,
        "dist_vo_walk_m": dist_vo_walk_m,
        "n_po_1km_walk": int(n_po_1km_walk),
        "n_vo_3km_walk": int(n_vo_3km_walk),
        "dist_po_walk_min": dist_po_walk_min,
        "dist_vo_walk_min": dist_vo_walk_min,
    })

    if (i + 1) % 100 == 0:
        print(f"Processed {i + 1}/{len(hex_pts)} hexes")

metrics_df = pd.DataFrame(records)

# -----------------------------
# 4. Join to hex polygons
# -----------------------------
print("STARTING STEP 4")
hex_out = hex_gdf.merge(metrics_df, on=HEX_ID, how="left")
hex_out.to_file(OUT_HEX, layer="hex_access_all", driver="GPKG")

# -----------------------------
# 5. Assign hexes to buurten
# -----------------------------
hex_join = hex_out.copy()
hex_join["geometry"] = hex_join.geometry.representative_point()

hex_join = gpd.sjoin(
    hex_join,
    buurt_gdf[[BUURT_ID, "geometry"]],
    how="inner",
    predicate="within"
)

print("Columns in hex_join:")
print(list(hex_join.columns))

agg_dict = {
    "n_hex": (BUURT_ID, "size")
}

# Euclidean metrics if present
if "dist_po_m" in hex_join.columns:
    agg_dict["dist_po_euc_mean"] = ("dist_po_m", "mean")
    agg_dict["dist_po_euc_med"] = ("dist_po_m", "median")

if "dist_vo_m" in hex_join.columns:
    agg_dict["dist_vo_euc_mean"] = ("dist_vo_m", "mean")
    agg_dict["dist_vo_euc_med"] = ("dist_vo_m", "median")

if "n_po_1km" in hex_join.columns:
    agg_dict["n_po_1km_euc_mean"] = ("n_po_1km", "mean")

if "n_vo_3km" in hex_join.columns:
    agg_dict["n_vo_3km_euc_mean"] = ("n_vo_3km", "mean")

# Walking metrics if present
if "dist_po_walk_m" in hex_join.columns:
    agg_dict["dist_po_walk_mean"] = ("dist_po_walk_m", "mean")
    agg_dict["dist_po_walk_med"] = ("dist_po_walk_m", "median")

if "dist_vo_walk_m" in hex_join.columns:
    agg_dict["dist_vo_walk_mean"] = ("dist_vo_walk_m", "mean")
    agg_dict["dist_vo_walk_med"] = ("dist_vo_walk_m", "median")

if "n_po_1km_walk" in hex_join.columns:
    agg_dict["n_po_1km_walk_mean"] = ("n_po_1km_walk", "mean")

if "n_vo_3km_walk" in hex_join.columns:
    agg_dict["n_vo_3km_walk_mean"] = ("n_vo_3km_walk", "mean")

if "dist_po_walk_min" in hex_join.columns:
    agg_dict["dist_po_walk_min_mean"] = ("dist_po_walk_min", "mean")

if "dist_vo_walk_min" in hex_join.columns:
    agg_dict["dist_vo_walk_min_mean"] = ("dist_vo_walk_min", "mean")

if "snap_dist_m" in hex_join.columns:
    agg_dict["snap_dist_mean"] = ("snap_dist_m", "mean")

agg = hex_join.groupby(BUURT_ID).agg(**agg_dict).reset_index()

buurt_out = buurt_gdf.merge(agg, on=BUURT_ID, how="left")
buurt_out.to_file(OUT_BUURT, layer="buurt_access_all", driver="GPKG")
buurt_out.drop(columns="geometry").to_csv(OUT_CSV, index=False)

print("Saved hex:", OUT_HEX)
print("Saved buurt:", OUT_BUURT)
print("Saved csv:", OUT_CSV)