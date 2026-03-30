from qgis.core import (
    QgsSpatialIndex,
    QgsVectorLayer,
    QgsField
)
from qgis.PyQt.QtCore import QVariant
import processing

HEX_LAYER_NAME = "hex_grid_rotterdam"
PO_LAYER_NAME = "schools_bo"
VO_LAYER_NAME = "schools_vo"

proj = QgsProject.instance()
hex_layer = proj.mapLayersByName(HEX_LAYER_NAME)[0]
schools_po = proj.mapLayersByName(PO_LAYER_NAME)[0]
schools_vo = proj.mapLayersByName(VO_LAYER_NAME)[0]

# Reproject schools to hex CRS if needed
if schools_po.crs() != hex_layer.crs():
    schools_po = processing.run(
        "native:reprojectlayer",
        {"INPUT": schools_po, "TARGET_CRS": hex_layer.crs(), "OUTPUT": "memory:"}
    )["OUTPUT"]

if schools_vo.crs() != hex_layer.crs():
    schools_vo = processing.run(
        "native:reprojectlayer",
        {"INPUT": schools_vo, "TARGET_CRS": hex_layer.crs(), "OUTPUT": "memory:"}
    )["OUTPUT"]

po_feats = list(schools_po.getFeatures())
vo_feats = list(schools_vo.getFeatures())

po_index = QgsSpatialIndex()
for f in po_feats:
    po_index.addFeature(f)

vo_index = QgsSpatialIndex()
for f in vo_feats:
    vo_index.addFeature(f)

po_by_id = {f.id(): f for f in po_feats}
vo_by_id = {f.id(): f for f in vo_feats}

# Add fields
prov = hex_layer.dataProvider()
prov.addAttributes([
    QgsField("dist_po_m", QVariant.Double),
    QgsField("dist_vo_m", QVariant.Double),
    QgsField("n_po_1km", QVariant.Int),
    QgsField("n_vo_3km", QVariant.Int),
])
hex_layer.updateFields()

idx_dpo = hex_layer.fields().indexFromName("dist_po_m")
idx_dvo = hex_layer.fields().indexFromName("dist_vo_m")
idx_npo = hex_layer.fields().indexFromName("n_po_1km")
idx_nvo = hex_layer.fields().indexFromName("n_vo_3km")

PO_THRESHOLD = 1000   # m
VO_THRESHOLD = 3000   # m

hex_layer.startEditing()

for feat in hex_layer.getFeatures():
    geom = feat.geometry()
    centroid = geom.pointOnSurface()

    # nearest primary
    po_ids = po_index.nearestNeighbor(centroid.asPoint(), 1)
    dist_po = None
    if po_ids:
        dist_po = centroid.distance(po_by_id[po_ids[0]].geometry())

    # nearest secondary
    vo_ids = vo_index.nearestNeighbor(centroid.asPoint(), 1)
    dist_vo = None
    if vo_ids:
        dist_vo = centroid.distance(vo_by_id[vo_ids[0]].geometry())

    # counts within thresholds (using buffers)
    po_buf = centroid.buffer(PO_THRESHOLD, 16)
    vo_buf = centroid.buffer(VO_THRESHOLD, 16)

    po_cand = po_index.intersects(po_buf.boundingBox())
    vo_cand = vo_index.intersects(vo_buf.boundingBox())

    n_po = sum(1 for fid in po_cand
               if po_buf.intersects(po_by_id[fid].geometry()))
    n_vo = sum(1 for fid in vo_cand
               if vo_buf.intersects(vo_by_id[fid].geometry()))

    hex_layer.changeAttributeValue(feat.id(), idx_dpo, dist_po)
    hex_layer.changeAttributeValue(feat.id(), idx_dvo, dist_vo)
    hex_layer.changeAttributeValue(feat.id(), idx_npo, n_po)
    hex_layer.changeAttributeValue(feat.id(), idx_nvo, n_vo)

hex_layer.commitChanges()
hex_layer.triggerRepaint()

hex_out = r"\data_processed\hex_grid_rotterdam.gpkg" #ADD YOUR FILEPATH HERE
opts = QgsVectorFileWriter.SaveVectorOptions()
opts.driverName = "GPKG"
error = QgsVectorFileWriter.writeAsVectorFormatV3(hex_layer, hex_out, QgsProject.instance().transformContext(), opts)

if error[0] == QgsVectorFileWriter.NoError:
    print("Export successful")

print("Accessibility metrics computed for hex grid.")
