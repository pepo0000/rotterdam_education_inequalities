import pandas as pd
import requests
import time
import re
from pathlib import Path
import geopandas as gpd
from shapely.geometry import Point

from qgis.core import QgsVectorLayer, QgsProject

INPUT_CSV = "/raw_data/02.-alle-schoolvestigingen-basisonderwijs.csv" #ADD YOUR FILEPATH HERE
OUTPUT_GPKG = "/data_processed/schools_bo.gpkg" #ADD YOUR FILEPATH HERE
LAYER_NAME = "schools_bo"

PDOK_URL = "https://api.pdok.nl/bzk/locatieserver/search/v3_1/free"

# Change these to match your CSV
USE_FULL_ADDRESS_COLUMN = False
FULL_ADDRESS_COL = "address"

STREET_COL = "STRAATNAAM"
HOUSE_NR_COL = "HUISNUMMER-TOEVOEGING"
POSTCODE_COL = "POSTCODE"
CITY_COL = "PLAATSNAAM"

session = requests.Session()
session.headers.update({"User-Agent": "python-pdok-geocoder/1.0"})

def read_csv_safely(path):
    encodings = ["utf-8", "utf-8-sig", "cp1252", "latin1"]
    separators = [";", ",", "\t", "|"]

    for enc in encodings:
        for sep in separators:
            try:
                df = pd.read_csv(path, encoding=enc, sep=sep)
                print(f"CSV loaded with encoding={enc}, sep='{sep}'")
                print(df.columns.tolist())
                return df
            except (UnicodeDecodeError, pd.errors.ParserError):
                pass

    return pd.read_csv(
        path,
        encoding="cp1252",
        sep=None,
        engine="python",
        on_bad_lines="warn"
    )


def build_query(row):
    if USE_FULL_ADDRESS_COLUMN:
        return str(row.get(FULL_ADDRESS_COL, "")).strip()

    street = str(row.get(STREET_COL, "")).strip()
    house_nr = str(row.get(HOUSE_NR_COL, "")).strip()
    postcode = str(row.get(POSTCODE_COL, "")).strip()
    city = str(row.get(CITY_COL, "")).strip()

    parts = [street, house_nr, postcode, city]
    return " ".join([p for p in parts if p and p.lower() != "nan"]).strip()

def parse_wkt_point(wkt):
    if not isinstance(wkt, str):
        return None, None
    m = re.match(r"POINT\(([-0-9.]+)\s+([-0-9.]+)\)", wkt)
    if not m:
        return None, None
    return float(m.group(1)), float(m.group(2))

def geocode_address(query, retries=3, pause=0.15):
    if not query:
        return {
            "match_found": False,
            "match_name": None,
            "pdok_id": None,
            "score": None,
            "lon": None,
            "lat": None,
            "error": "empty query"
        }

    params = {
        "q": query,
        "rows": 1,
        "fq": "bron:BAG"
    }

    for attempt in range(retries):
        try:
            r = session.get(PDOK_URL, params=params, timeout=20)
            r.raise_for_status()
            docs = r.json().get("response", {}).get("docs", [])

            if not docs:
                return {
                    "match_found": False,
                    "match_name": None,
                    "pdok_id": None,
                    "score": None,
                    "lon": None,
                    "lat": None,
                    "error": "no match"
                }

            best = docs[0]
            lon, lat = parse_wkt_point(best.get("centroide_ll"))

            return {
                "match_found": True,
                "match_name": best.get("weergavenaam"),
                "pdok_id": best.get("id"),
                "score": best.get("score"),
                "lon": lon,
                "lat": lat,
                "error": None
            }

        except requests.RequestException as e:
            if attempt == retries - 1:
                return {
                    "match_found": False,
                    "match_name": None,
                    "pdok_id": None,
                    "score": None,
                    "lon": None,
                    "lat": None,
                    "error": str(e)
                }
            time.sleep(1)
        finally:
            time.sleep(pause)

df = read_csv_safely(INPUT_CSV)
print(f"Number of schools before filter: {df.count()}")
df = df[df['PLAATSNAAM'] == "ROTTERDAM"]
print(f"Number of schools left: {df.count()}")

results = []
for i, row in df.iterrows():
    query = build_query(row)
    result = geocode_address(query)
    result["query"] = query
    results.append(result)

    if (i + 1) % 100 == 0:
        print(f"Processed {i + 1}/{len(df)}")

result_df = pd.concat([df, pd.DataFrame(results)], axis=1)

spatial_df = result_df[result_df["lon"].notna() & result_df["lat"].notna()].copy()
geometry = [Point(xy) for xy in zip(spatial_df["lon"], spatial_df["lat"])]
gdf = gpd.GeoDataFrame(spatial_df, geometry=geometry, crs="EPSG:4326")

# Save only GeoPackage
gdf.to_file(OUTPUT_GPKG, layer=LAYER_NAME, driver="GPKG")

# Load into current QGIS project
uri = f"{OUTPUT_GPKG}|layername={LAYER_NAME}"
layer = QgsVectorLayer(uri, LAYER_NAME, "ogr")

if not layer.isValid():
    raise Exception("Layer failed to load into QGIS")

QgsProject.instance().addMapLayer(layer)
print("Done")
