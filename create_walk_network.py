import processing
from qgis.core import (
    QgsProject,
    QgsVectorLayer,
    QgsVectorFileWriter,
    QgsField,
    QgsFeatureRequest
)
from qgis.PyQt.QtCore import QVariant

# -----------------------------
# SETTINGS
# -----------------------------
ROADS_LAYER_NAME = "rotterdam_osm_roads"   # change to your exact layer name
OUT_GPKG = r"\data_processed\walk_network.gpkg" #ADD YOUR FILEPATH HERE
OUT_LAYER = "walk_network"
TARGET_CRS = "EPSG:28992"

# conservative walkable classes
walkable_fclasses = [
    "footway", "pedestrian", "path", "living_street",
    "residential", "service", "unclassified",
    "tertiary", "tertiary_link",
    "secondary", "secondary_link",
    "primary", "primary_link",
    "track", "steps"
]

# -----------------------------
# LOAD ROADS
# -----------------------------
proj = QgsProject.instance()
roads = proj.mapLayersByName(ROADS_LAYER_NAME)[0]

# -----------------------------
# FILTER WALKABLE CLASSES
# -----------------------------
vals = ",".join([f"'{v}'" for v in walkable_fclasses])
expr = f"\"fclass\" IN ({vals})"

walk_roads = processing.run(
    "native:extractbyexpression",
    {
        "INPUT": roads,
        "EXPRESSION": expr,
        "OUTPUT": "memory:"
    }
)["OUTPUT"]

# -----------------------------
# REPROJECT TO METRIC CRS
# -----------------------------
if walk_roads.crs().authid() != TARGET_CRS:
    walk_roads = processing.run(
        "native:reprojectlayer",
        {
            "INPUT": walk_roads,
            "TARGET_CRS": TARGET_CRS,
            "OUTPUT": "memory:"
        }
    )["OUTPUT"]

# -----------------------------
# OPTIONAL: remove null/empty geometries
# -----------------------------
walk_roads = processing.run(
    "native:fixgeometries",
    {
        "INPUT": walk_roads,
        "METHOD": 1,
        "OUTPUT": "memory:"
    }
)["OUTPUT"]

# -----------------------------
# ADD COST FIELDS
# walk speed = 5 km/h = 5000 m / 60 min = 83.333 m/min
# -----------------------------
prov = walk_roads.dataProvider()

new_fields = []
for name, qtype in [
    ("length_m", QVariant.Double),
    ("walk_mins", QVariant.Double),
]:
    if walk_roads.fields().indexFromName(name) == -1:
        new_fields.append(QgsField(name, qtype))

if new_fields:
    prov.addAttributes(new_fields)
    walk_roads.updateFields()

idx_len = walk_roads.fields().indexFromName("length_m")
idx_min = walk_roads.fields().indexFromName("walk_mins")

walk_roads.startEditing()

for feat in walk_roads.getFeatures():
    geom = feat.geometry()
    length_m = geom.length()
    walk_mins = length_m / 83.3333333333
    walk_roads.changeAttributeValue(feat.id(), idx_len, length_m)
    walk_roads.changeAttributeValue(feat.id(), idx_min, walk_mins)

walk_roads.commitChanges()

# -----------------------------
# SAVE TO GPKG
# -----------------------------
options = QgsVectorFileWriter.SaveVectorOptions()
options.driverName = "GPKG"
options.layerName = OUT_LAYER

result = QgsVectorFileWriter.writeAsVectorFormatV3(
    walk_roads,
    OUT_GPKG,
    proj.transformContext(),
    options
)

print(result)

if result[0] != QgsVectorFileWriter.NoError:
    raise Exception(f"Failed to save walk network: {result}")

# -----------------------------
# LOAD RESULT
# -----------------------------
walk_layer = QgsVectorLayer(f"{OUT_GPKG}|layername={OUT_LAYER}", OUT_LAYER, "ogr")
if not walk_layer.isValid():
    raise Exception("Saved walk network failed to load.")

QgsProject.instance().addMapLayer(walk_layer)

print("Walk network saved and loaded:", OUT_GPKG)
print("Feature count:", walk_layer.featureCount())
