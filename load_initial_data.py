from osgeo import ogr

# === Add basemap to QGIS ===
# OpenStreetMap basemap
osm_url = 'type=xyz&url=https://tile.openstreetmap.org/{z}/{x}/{y}.png&zmax=19&zmin=0'
basemap = QgsRasterLayer(osm_url, 'OpenStreetMap', 'wms')

if basemap.isValid():
    QgsProject.instance().addMapLayer(basemap)
    print("Basemap added!")

path_to_gpkg = "/raw_data/WijkBuurtkaart_2025_v1/wijkenbuurten_2025_v1.gpkg" #ADD YOUR FILEPATH HERE

layer_name = "buurten"

gpkg_layer = path_to_gpkg + "|layername=" + layer_name

vlayer = QgsVectorLayer(gpkg_layer, layer_name, "ogr")

if not vlayer.isValid():
    print("Layer failed to load!")
else:
    urban_wijken = (
        'WK059901',  # Stadscentrum / Centrum
        'WK059903',  # Delfshaven
        'WK059904',  # Overschie
        'WK059905',  # Noord
        'WK059906',  # Hillegersberg-Schiebroek
        'WK059908',  # Kralingen-Crooswijk
        'WK059910',  # Feijenoord
        'WK059912',  # IJsselmonde
        'WK059914',  # Prins Alexander
        'WK059915',  # Charlois
        'WK059918',  # Spaanse Polder
        'WK059919',  # Nieuw-Mathenesse
        'WK059921',  # Waalhaven-Eemhaven 
        'WK059924',  # Rotterdam-Noord-West
        'WK059925',  # Rivium
        'WK059926',  # Bedrijventerrein Schieveen
    )

    wijk_filter = ", ".join(f"'{w}'" for w in urban_wijken)

    vlayer.setSubsetString(f'"wijkcode" IN ({wijk_filter})')
    
    keep_fields = ['fid', 'buurtcode', 'buurtnaam', 'wijkcode', 'gemeentenaam', 'meest_voorkomende_postcode']  # fields to keep

    result = processing.run("native:retainfields", {
        'INPUT': vlayer,
        'FIELDS': keep_fields,
        'OUTPUT': '/data_processed/rotterdam_buurten_trimmed.gpkg'   #ADD YOUR FILEPATH HERE
    })
    
    path_to_gpkg = result['OUTPUT']

    layer_name = "rotterdam_buurten_trimmed"

    gpkg_layer = path_to_gpkg + "|layername=" + layer_name

    buurten_trimmed_layer = QgsVectorLayer(gpkg_layer, layer_name, "ogr")
    QgsProject.instance().addMapLayer(buurten_trimmed_layer)
    
    buurten_trimmed_layer.setOpacity(0.65)
    buurten_trimmed_layer.triggerRepaint()

