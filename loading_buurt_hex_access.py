#Load the buurt layer
path_to_gpkg = r"\data_processed\buurt_access_all.gpkg" #ADD YOUR FILEPATH HERE

layer_name = "buurt_access_all"

gpkg_layer = path_to_gpkg + "|layername=" + layer_name

buurten_trimmed_layer = QgsVectorLayer(gpkg_layer, layer_name, "ogr")
QgsProject.instance().addMapLayer(buurten_trimmed_layer)

buurten_trimmed_layer.setOpacity(0.65)
buurten_trimmed_layer.triggerRepaint()

#load the hex layer
path_to_gpkg = r"\data_processed\hex_access_all.gpkg" #ADD YOUR FILEPATH HERE

layer_name = "hex_access_all"

gpkg_layer = path_to_gpkg + "|layername=" + layer_name

buurten_trimmed_layer = QgsVectorLayer(gpkg_layer, layer_name, "ogr")
QgsProject.instance().addMapLayer(buurten_trimmed_layer)

buurten_trimmed_layer.setOpacity(0.65)
buurten_trimmed_layer.triggerRepaint()