from qgis.core import QgsVectorLayer, QgsRasterLayer, QgsProject, Qgis
from qgis.analysis import QgsZonalStatistics

project = QgsProject.instance()
ndvi_path = r"\data_processed\ndvi.tif" #ADD YOUR FILEPATH HERE

buurten = project.mapLayersByName("rotterdam_buurten_trimmed")[0]
ndvi = QgsRasterLayer(ndvi_path, "ndvi")

# Mean NDVI per buurt
zs_ndvi = QgsZonalStatistics(
    buurten, ndvi, "ndvi_", 1,
    Qgis.ZonalStatistic.Mean
)
zs_ndvi.calculateStatistics(None)

buurten.triggerRepaint()
print("Zonal statistics added.")
