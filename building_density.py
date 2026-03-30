from pathlib import Path
import geopandas as gpd
import pandas as pd
import fiona

base = Path(r"") #ADD YOUR FILEPATH HERE

# --- INPUTS ---
buurt_path = base / "data_processed" / "rotterdam_buurten_trimmed.gpkg"
buurt_layer_name = "rotterdam_buurten_trimmed"   # change if needed

# Path to the downloaded gmllight file or folder
# If your download produced multiple .gml files, point to the specific one with buildings/panden
bgt_gml_path = base / "raw_data" / "bgt" / "bgt_pand.gml"

out_path = base / "data_processed" / "building_density_by_buurt.gpkg"
out_layer = "building_density"

# --- LOAD BUURTEN ---
buurten = gpd.read_file(buurt_path, layer=buurt_layer_name).to_crs(28992)

# Keep only what you need
buurten = buurten[["buurtcode", "geometry"]].copy()
buurten["buurt_area_m2"] = buurten.geometry.area

# --- INSPECT GML LAYERS ---
layers = fiona.listlayers(bgt_gml_path)
print("Available layers:")
for lyr in layers:
    print("-", lyr)

# --- PICK BUILDING LAYER ---
# Common names may contain 'pand', 'gebouw', or similar.
candidate_layers = [lyr for lyr in layers if ("pand" in lyr.lower() or "gebouw" in lyr.lower())]

if not candidate_layers:
    raise ValueError("No likely building layer found. Check printed layer names manually.")

print("\nCandidate building layers:", candidate_layers)

# If there is more than one candidate, pick the first or set it manually
building_layer_name = candidate_layers[0]
print("Using building layer:", building_layer_name)

buildings = gpd.read_file(bgt_gml_path, layer=building_layer_name)

# --- STANDARDIZE CRS ---
if buildings.crs is None:
    buildings = buildings.set_crs(epsg=28992, allow_override=True)
    
buildings = buildings.to_crs(28992)

# --- INSPECT COLUMNS ---
print("\nBuilding columns:")
print(buildings.columns.tolist())

# --- FILTER TO CURRENT OBJECTS ONLY ---
# gmllight / BGT history handling:
# current objects usually have an empty end-registration / end-time field
possible_end_fields = [
    "eindRegistratie",
    "eindregistratie",
    "object_eindtijd",
    "objectEindtijd",
    "eindTijd",
    "eindtijd"
]

end_field = None
for fld in possible_end_fields:
    if fld in buildings.columns:
        end_field = fld
        break

if end_field is None:
    print("\nWARNING: No end-time field found. Keeping all objects.")
    buildings_current = buildings.copy()
else:
    print(f"\nUsing current-object filter field: {end_field}")

    # treat null, empty string, and whitespace as "current"
    buildings_current = buildings[
        buildings[end_field].isna() |
        (buildings[end_field].astype(str).str.strip() == "") |
        (buildings[end_field].astype(str).str.lower().isin(["none", "nan", "nat"]))
    ].copy()

print(f"Buildings before current filter: {len(buildings)}")
print(f"Buildings after current filter: {len(buildings_current)}")

# --- KEEP ONLY POLYGONS ---
buildings_current = buildings_current[
    buildings_current.geometry.notna() &
    ~buildings_current.geometry.is_empty
].copy()

buildings_current = buildings_current[
    buildings_current.geometry.geom_type.isin(["Polygon", "MultiPolygon"])
].copy()

# Optional: fix invalid geometries
buildings_current["geometry"] = buildings_current.buffer(0)

# --- CLIP TO BUURTEN EXTENT FIRST FOR SPEED ---
buildings_current = gpd.clip(buildings_current, buurten)

# --- INTERSECT BUILDINGS WITH BUURTEN ---
intersections = gpd.overlay(
    buildings_current[["geometry"]],
    buurten[["buurtcode", "buurt_area_m2", "geometry"]],
    how="intersection"
)

intersections["bldg_area_m2"] = intersections.geometry.area

# --- AGGREGATE TO BUURT ---
bldg_stats = (
    intersections.groupby("buurtcode", as_index=False)["bldg_area_m2"]
    .sum()
    .rename(columns={"bldg_area_m2": "building_area_m2"})
)

result = buurten.merge(bldg_stats, on="buurtcode", how="left")
result["building_area_m2"] = result["building_area_m2"].fillna(0)

# footprint coverage ratio and percent
result["building_coverage"] = result["building_area_m2"] / result["buurt_area_m2"]
result["building_cov_pct"] = result["building_coverage"] * 100

# optional: buildings per hectare proxy not possible unless counting unique buildings,
# so stick to footprint coverage for now

# --- SAVE ---
out_path.parent.mkdir(parents=True, exist_ok=True)
result.to_file(out_path, layer=out_layer, driver="GPKG")

print(f"\nSaved: {out_path} (layer: {out_layer})")
print(result[["buurtcode", "building_area_m2", "building_coverage", "building_cov_pct"]].head())
