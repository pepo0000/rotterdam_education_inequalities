import processing
from qgis.core import QgsProject

BUURT_LAYER_NAME = "rotterdam_buurten_trimmed"   # change if needed
HEX_SIZE = 300  # meters

proj = QgsProject.instance()
buurten = proj.mapLayersByName(BUURT_LAYER_NAME)[0]

# Reproject to Dutch metric CRS if needed
if buurten.crs().authid() != "EPSG:28992":
    buurten = processing.run(
        "native:reprojectlayer",
        {
            "INPUT": buurten,
            "TARGET_CRS": "EPSG:28992",
            "OUTPUT": "memory:"
        }
    )["OUTPUT"]

# Dissolve to a single mask polygon
city = processing.run(
    "native:dissolve",
    {
        "INPUT": buurten,
        "FIELD": [],
        "OUTPUT": "memory:"
    }
)["OUTPUT"]

extent = city.extent()

# Create hexagon grid
hex_grid = processing.run(
    "native:creategrid",
    {
        "TYPE": 4,  # Hexagon (polygon)
        "EXTENT": extent,
        "HSPACING": HEX_SIZE,
        "VSPACING": HEX_SIZE,
        "HOVERLAY": 0,
        "VOVERLAY": 0,
        "CRS": city.crs(),
        "OUTPUT": "memory:"
    }
)["OUTPUT"]

# Clip hexagons to Rotterdam buurten mask
hex_clip = processing.run(
    "native:clip",
    {
        "INPUT": hex_grid,
        "OVERLAY": city,
        "OUTPUT": "memory:"
    }
)["OUTPUT"]

hex_clip.setName("hex_grid_rotterdam")
QgsProject.instance().addMapLayer(hex_clip)

print("Hex grid created:", hex_clip.featureCount(), "cells")
