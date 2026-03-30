from pathlib import Path
import pandas as pd
import geopandas as gpd
import numpy as np

# --------------------------------------------------
# PATHS
# --------------------------------------------------
BASE = Path(r"") #ADD YOUR FILEPATH HERE

# Main buurt layer you already created
BUURT_ACCESS_GPKG = BASE / "data_processed" / "buurt_access_all.gpkg"
BUURT_ACCESS_LAYER = "buurt_access_all"

# Separate building density layer
BUILDING_DENSITY_GPKG = BASE / "data_processed" / "building_density_by_buurt.gpkg"
BUILDING_DENSITY_LAYER = None   # set layer name if needed, else None

# Outputs
OUT_GPKG = BASE / "data_processed" / "buurt_access_final.gpkg"
OUT_LAYER = "buurt_access_final"
OUT_CSV = BASE / "data_processed" / "buurt_access_final.csv"

# --------------------------------------------------
# SETTINGS
# --------------------------------------------------
JOIN_KEY = "buurtcode"

# Candidate names in the building density layer
BUILDING_DENSITY_CANDIDATES = [
    "building_cov_pct",
    "building_coverage"
]

# --------------------------------------------------
# HELPERS
# --------------------------------------------------
def read_gpkg(path, layer=None):
    return gpd.read_file(path, layer=layer) if layer else gpd.read_file(path)

def find_column(columns, candidates, required=True):
    cols_lower = {c.lower(): c for c in columns}
    for cand in candidates:
        if cand.lower() in cols_lower:
            return cols_lower[cand.lower()]
    for c in columns:
        cl = c.lower()
        for cand in candidates:
            if cand.lower() in cl:
                return c
    if required:
        raise ValueError(
            f"Could not find any of these columns: {candidates}\n"
            f"Available columns: {list(columns)}"
        )
    return None

def safe_divide(num, den):
    num = pd.to_numeric(num, errors="coerce")
    den = pd.to_numeric(den, errors="coerce")
    out = np.where((den.notna()) & (den != 0), num / den, np.nan)
    return out

# --------------------------------------------------
# LOAD DATA
# --------------------------------------------------
buurt = read_gpkg(BUURT_ACCESS_GPKG, BUURT_ACCESS_LAYER)
bd = read_gpkg(BUILDING_DENSITY_GPKG, BUILDING_DENSITY_LAYER)

print("Buurt columns:")
print(list(buurt.columns))
print("\nBuilding density columns:")
print(list(bd.columns))

# --------------------------------------------------
# FIND JOIN + DENSITY COLUMNS
# --------------------------------------------------
if JOIN_KEY not in buurt.columns:
    raise ValueError(f"'{JOIN_KEY}' not found in buurt layer")

bd_join_col = find_column(bd.columns, [JOIN_KEY, "buurt_code", "BU_CODE", "buurtcode"])
bd_density_col = find_column(bd.columns, BUILDING_DENSITY_CANDIDATES)

print(f"\nUsing building-density join column: {bd_join_col}")
print(f"Using building-density field: {bd_density_col}")

# Keep only needed columns from building density layer
keep_cols = [bd_join_col, bd_density_col]
bd_small = bd[keep_cols].copy()

# Rename to standardized names
bd_small = bd_small.rename(columns={
    bd_join_col: JOIN_KEY,
    bd_density_col: "building_density"
})

# Drop duplicate buurtcodes if present
bd_small = bd_small.drop_duplicates(subset=[JOIN_KEY])

# --------------------------------------------------
# MERGE BUILDING DENSITY
# --------------------------------------------------
buurt = buurt.merge(bd_small, on=JOIN_KEY, how="left")

# --------------------------------------------------
# DERIVED VARIABLES
# --------------------------------------------------
# Ensure numeric
numeric_cols = [
    "n_inhabitants",
    "n_origin_europe_excl_nl",
    "n_origin_outside_europe",
    "n_born_outside_nl_in_europe",
    "n_born_outside_europe",
    "n_education_middle",
    "n_education_high",
    "avg_income_per_inhabitant",
    "pct_lowest_40_income_group",
    "ndvi_mean",
    "dist_po_walk_min_mean",
    "dist_vo_walk_min_mean",
    "building_density"
]

for col in numeric_cols:
    if col in buurt.columns:
        buurt[col] = pd.to_numeric(buurt[col], errors="coerce")

# 1) Percentage with heritage outside NL
buurt["pct_heritage_outside_nl"] = 100 * safe_divide(
    buurt["n_origin_europe_excl_nl"] + buurt["n_origin_outside_europe"],
    buurt["n_inhabitants"]
)

# 2) Percentage born outside NL
buurt["pct_born_outside_nl"] = 100 * safe_divide(
    buurt["n_born_outside_nl_in_europe"] + buurt["n_born_outside_europe"],
    buurt["n_inhabitants"]
)

# 3) Share with at least secondary education
buurt["pct_at_least_secondary_education"] = 100 * safe_divide(
    buurt["n_education_middle"] + buurt["n_education_high"],
    buurt["n_inhabitants"]
)

# Optional duplicates with 0-1 proportions instead of percentages
buurt["share_heritage_outside_nl"] = safe_divide(
    buurt["n_origin_europe_excl_nl"] + buurt["n_origin_outside_europe"],
    buurt["n_inhabitants"]
)

buurt["share_born_outside_nl"] = safe_divide(
    buurt["n_born_outside_nl_in_europe"] + buurt["n_born_outside_europe"],
    buurt["n_inhabitants"]
)

buurt["share_at_least_secondary_education"] = safe_divide(
    buurt["n_education_middle"] + buurt["n_education_high"],
    buurt["n_inhabitants"]
)

# --------------------------------------------------
# OPTIONAL: CHECK MISSING MERGE RESULTS
# --------------------------------------------------
n_missing_bd = buurt["building_density"].isna().sum()
print(f"\nBuurten with missing building_density after merge: {n_missing_bd}")

# --------------------------------------------------
# SAVE OUTPUTS
# --------------------------------------------------
buurt.to_file(OUT_GPKG, layer=OUT_LAYER, driver="GPKG")
buurt.drop(columns="geometry", errors="ignore").to_csv(OUT_CSV, index=False)

#Add as map layer
gpkg_uri = f"{OUT_GPKG}|layername={OUT_LAYER}"
qgis_layer = QgsVectorLayer(gpkg_uri, OUT_LAYER, "ogr")

if not qgis_layer.isValid():
    raise Exception(f"Could not load layer: {gpkg_uri}")

QgsProject.instance().addMapLayer(qgis_layer)


print(f"Saved GPKG: {OUT_GPKG}")
print(f"Saved CSV:  {OUT_CSV}")
