Data source 1. CBS Wijken en Buurten geometry via PDOK

1. Head to https://www.cbs.nl/nl-nl/dossier/nederland-regionaal/geografische-data/wijk-en-buurtkaart-2025 and download the zip WijkBuurtkaart_2025_v1 in the section downloads on the webpage

2. Unzip the archive

3. Move the file wijkenbuurten_2025_v1.gpkg to the /raw_data/WijkBuurtkaart_2025_v1 directory in the project


Data source 2. CBS Kerncijfers wijken en buurten 2023 for neighbourhood statistics

1. Data already present in /raw_data/cbs_kerncijfers_2023 directory in the project


Data source 3. DUO Open Onderwijsdata for school locations

1. Data already present in /raw_data directory in the project


Data source 4. PDOK BGT for building-density calculations

1. Head to https://app.pdok.nl/lv/bgt/download-viewer/

2. On the map select the area around Rotterdam by creating a polygon. This is done by clicking on specific points of the map to mark the angles of the polygon until it is joined back together

3. Pick "gmllight" from formaat

4. Pick only "pand" from features

5. Click "Maak download" and then "Download"

6. Unzip the file extract.zip and move the file bgt_pand.gml to /raw_data/bgt directory in the project


Data source 5. Sentinel-2 satellite imagery from Copernicus for NDVI-based greenery measures

1. Head to https://browser.dataspace.copernicus.eu/

2. Create an account in order to use all of the search functions

3. Use the "Create area of interest" tool from the toolbar on the right to select Rotterdam

4. In the search menu on the left, pick "Sentinel-2", then select cloud cover at 18%, and then choose L2A

5. Scroll down and in the time range choose a range between 10th and 20th of June 2025 

6. Download the following imagery "S2B_MSIL2A_20250618T104619_N0511_R051_T31UET_20250618T130630.SAFE" with the download button on the bottom right of the result in the search

7. Unzip the archive "S2B_MSIL2A_20250618T104619_N0511_R051_T31UET_20250618T130630.SAFE"

8. Head inside the newly created folder of the same name and then follow this directory path "GRANULE->L2A_T31UET_A043263_20250618T104619->IMG_DATA->R10m

9. Copy the following files to the /raw_data directory in the project: T31UET_20250618T104619_B04_10m.jp2 and T31UET_20250618T104619_B08_10m.jp2


Data source 6. GEOFABRIk for road network

1. Head to https://download.geofabrik.de/europe/netherlands/zuid-holland.html

2. Download the zipped shapefile zuid-holland-latest-free.shp.zip

3. Move the following five files to /raw_data/zuid-holland-osm directory in the project:
gis_osm_roads_free_1.cpg
gis_osm_roads_free_1.dbf
gis_osm_roads_free_1.prj
gis_osm_roads_free_1.shp
gis_osm_roads_free_1.shx
