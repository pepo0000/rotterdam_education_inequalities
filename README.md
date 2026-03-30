Guide to reproduce analysis. Keep in mind to change the file paths accordingly. Look for the "#ADD YOUR FILEPATH HERE" comment


CHAPTER 1: Exploratory analysis and data processing



Step 1: Follow the data downloading guide to download all of the needed data


Step 2: Create new QGIS project


Step 3: Load the initial buurten geometry and statistics from cbs

1\. Run load\_initial\_data.py in QGIS

2\. Run explore\_kerncijfers.py in a computer terminal (not inside QGIS)

3\. Run merge\_kaart\_kerncijfers.py in QGIS


Step 4: Load school locations from DUO data

1. Run get_schools_vo.pu in QGIS

2. Run get_schools_basis.pu in QGIS


Step 5: Calculate building density based on data from BGT

1. Run building_density.py in a computer terminal (not inside QGIS)

2. Run visualise_building_coverage.py in QGIS


Step 6: Compute the NDVI index for each neighbourhood based on satellite imagery from Copernicus

1. Run get_green_ndvi.py in a computer terminal (not inside QGIS)

2. Run ndvi_stats.py in QGIS

3. Run visualise_greenery.py in QGIS


Step 7: Calculate the walking distance and the network of schools based on a hexagon grid. Road networks obtained from GEOFABRIK

1. Run create_hex_grid.py in QGIS

2. Run compute_accessibility_per_hex.py in QGIS

3. Run load_clip_street_network.py in QGIS

4. Run create_walk_network.py in QGIS

5. Run compute_walking_per_hex.py in a computer terminal (not inside QGIS)


Step 8: Finalise analysis and generate the final data

1. Run loading_buurt_hex_access.py in QGIS

2. Run final_data_processing.py in QGIS

3. Run export_shapefiles_website.py in QGIS


