import processing
from qgis.core import QgsVectorLayer, QgsProject, QgsVectorFileWriter

# -----------------------------
# PATHS / LAYER NAMES
# -----------------------------
roads_path = r"\raw_data\zuid-holland-osm\gis_osm_roads_free_1.shp" #ADD YOUR FILEPATH HERE
buurten_layer_name = "rotterdam_buurten_trimmed"

clipped_roads_path = r"\data_processed\rotterdam_osm_roads_clipped.gpkg" #ADD YOUR FILEPATH HERE
clipped_roads_layer_name = "rotterdam_osm_roads"

# -----------------------------
# LOAD OSM ROADS
# -----------------------------
roads = QgsVectorLayer(roads_path, "osm_roads_raw", "ogr")
if not roads.isValid():
    raise Exception("OSM roads layer failed to load.")

# -----------------------------
# GET BUURTEN LAYER ALREADY IN QGIS
# -----------------------------
matches = QgsProject.instance().mapLayersByName(buurten_layer_name)
if not matches:
    raise Exception(f"Layer '{buurten_layer_name}' not found in QGIS.")
buurten = matches[0]

# -----------------------------
# REPROJECT ROADS IF NEEDED
# -----------------------------
if roads.crs() != buurten.crs():
    roads = processing.run(
        "native:reprojectlayer",
        {
            "INPUT": roads,
            "TARGET_CRS": buurten.crs(),
            "OUTPUT": "memory:"
        }
    )["OUTPUT"]

# -----------------------------
# CLIP ROADS TO BUURTEN
# -----------------------------
roads_clipped = processing.run(
    "native:clip",
    {
        "INPUT": roads,
        "OVERLAY": buurten,
        "OUTPUT": "memory:"
    }
)["OUTPUT"]

roads_clipped.setName(clipped_roads_layer_name)

# -----------------------------
# SAVE TO GPKG
# -----------------------------
options = QgsVectorFileWriter.SaveVectorOptions()
options.driverName = "GPKG"
options.layerName = clipped_roads_layer_name

result = QgsVectorFileWriter.writeAsVectorFormatV3(
    roads_clipped,
    clipped_roads_path,
    QgsProject.instance().transformContext(),
    options
)

print(result) 

if result[0] != QgsVectorFileWriter.NoError:
    raise Exception(f"Failed to save clipped roads: {result}")

# -----------------------------
# LOAD SAVED LAYER
# -----------------------------
saved_layer = QgsVectorLayer(
    f"{clipped_roads_path}|layername={clipped_roads_layer_name}",
    clipped_roads_layer_name,
    "ogr"
)

if not saved_layer.isValid():
    raise Exception("Saved clipped roads layer failed to load.")

QgsProject.instance().addMapLayer(saved_layer)


print("Done.")
print("Saved:", clipped_roads_path)
