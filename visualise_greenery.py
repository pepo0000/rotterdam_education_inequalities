import processing
from qgis.core import (
    QgsProject,
    QgsRasterLayer,
    QgsRasterShader,
    QgsColorRampShader,
    QgsSingleBandPseudoColorRenderer,
    QgsPalettedRasterRenderer
)
from qgis.PyQt.QtGui import QColor

# -----------------------------
# 1. Get the already loaded buurten layer
# -----------------------------
buurt_layer_name = "rotterdam_buurten_trimmed"   # CHANGE this to your exact layer name in QGIS
matches = QgsProject.instance().mapLayersByName(buurt_layer_name)

if not matches:
    raise Exception(f"Layer '{buurt_layer_name}' not found in QGIS project.")

buurten_layer = matches[0]

# -----------------------------
# 2. Input and output paths
# -----------------------------
ndvi_path = r"\data_processed\ndvi.tif" #ADD YOUR FILEPATH HERE
veg_path  = r"\data_processed\veg_binary.tif" #ADD YOUR FILEPATH HERE

ndvi_clip_path = r"\data_processed\ndvi_rotterdam_clip.tif" #ADD YOUR FILEPATH HERE
veg_clip_path  = r"\data_processed\veg_binary_rotterdam_clip.tif" #ADD YOUR FILEPATH HERE

# -----------------------------
# 3. Clip NDVI raster by mask
# -----------------------------
processing.run("gdal:cliprasterbymasklayer", {
    'INPUT': ndvi_path,
    'MASK': buurten_layer,
    'SOURCE_CRS': None,
    'TARGET_CRS': None,
    'NODATA': -9999,
    'ALPHA_BAND': False,
    'CROP_TO_CUTLINE': True,
    'KEEP_RESOLUTION': True,
    'SET_RESOLUTION': False,
    'X_RESOLUTION': None,
    'Y_RESOLUTION': None,
    'MULTITHREADING': False,
    'OPTIONS': '',
    'DATA_TYPE': 0,
    'EXTRA': '',
    'OUTPUT': ndvi_clip_path
})

print("Clipped NDVI saved.")

# -----------------------------
# 4. Clip vegetation raster by mask
# -----------------------------
processing.run("gdal:cliprasterbymasklayer", {
    'INPUT': veg_path,
    'MASK': buurten_layer,
    'SOURCE_CRS': None,
    'TARGET_CRS': None,
    'NODATA': 0,
    'ALPHA_BAND': False,
    'CROP_TO_CUTLINE': True,
    'KEEP_RESOLUTION': True,
    'SET_RESOLUTION': False,
    'X_RESOLUTION': None,
    'Y_RESOLUTION': None,
    'MULTITHREADING': False,
    'OPTIONS': '',
    'DATA_TYPE': 0,
    'EXTRA': '',
    'OUTPUT': veg_clip_path
})

print("Clipped vegetation raster saved.")

ndvi_layer = QgsRasterLayer(ndvi_clip_path, "ndvi_rotterdam_clip")
if not ndvi_layer.isValid():
    raise Exception("Clipped NDVI layer failed to load.")

fcn = QgsColorRampShader()
fcn.setColorRampType(QgsColorRampShader.Interpolated)

items = [
    QgsColorRampShader.ColorRampItem(-0.20, QColor("#8c510a"), "Bare/water/shadow"),
    QgsColorRampShader.ColorRampItem(0.00, QColor("#f6e8c3"), "Very low"),
    QgsColorRampShader.ColorRampItem(0.15, QColor("#d9f0d3"), "Low vegetation"),
    QgsColorRampShader.ColorRampItem(0.30, QColor("#7fbf7b"), "Moderate vegetation"),
    QgsColorRampShader.ColorRampItem(0.50, QColor("#1b7837"), "High vegetation"),
]
fcn.setColorRampItemList(items)

veg_layer = QgsRasterLayer(veg_clip_path, "veg_binary_rotterdam_clip")
if not veg_layer.isValid():
    raise Exception("Clipped vegetation layer failed to load.")

classes = [
    QgsPalettedRasterRenderer.Class(0, QColor(0, 0, 0, 0), "Non-vegetation"),
    QgsPalettedRasterRenderer.Class(1, QColor("#33a02c"), "Vegetation"),
]

renderer = QgsPalettedRasterRenderer(veg_layer.dataProvider(), 1, classes)
veg_layer.setRenderer(renderer)

QgsProject.instance().addMapLayer(veg_layer)
veg_layer.triggerRepaint()

print("Loaded and styled clipped vegetation raster.")


shader = QgsRasterShader()
shader.setRasterShaderFunction(fcn)

renderer = QgsSingleBandPseudoColorRenderer(ndvi_layer.dataProvider(), 1, shader)
ndvi_layer.setRenderer(renderer)

QgsProject.instance().addMapLayer(ndvi_layer)
ndvi_layer.triggerRepaint()

print("Loaded and styled clipped NDVI.")


