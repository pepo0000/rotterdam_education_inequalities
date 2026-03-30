from qgis.core import (
    QgsProject,
    QgsVectorLayer,
    QgsFeature,
    QgsField,
    QgsFields,
    QgsVectorFileWriter,
    QgsWkbTypes
)
from qgis.PyQt.QtCore import QVariant
import os

# --------------------------------------------------
# SETTINGS
# --------------------------------------------------
BUURT_LAYER_NAME = "buurt_access_final"
HEX_LAYER_NAME = "hex_access_all"

OUT_DIR = r"\shapefiles_outputs" #ADD YOUR FILEPATH HERE
os.makedirs(OUT_DIR, exist_ok=True)

BUURT_OUT = os.path.join(OUT_DIR, "buurt_web.shp")
HEX_OUT = os.path.join(OUT_DIR, "hex_web.shp")

# --------------------------------------------------
# FIELD MAPS: source_field -> shapefile_field
# --------------------------------------------------
BUURT_FIELDS = [
    ("fid", "gisco_id"),
    ("buurtcode", "buurtcode"),
    ("buurtnaam", "name_en"),
    ("pct_at_least_secondary_education", "pct_secedu"),
    ("dist_po_walk_min_mean", "po_walkmn"),
    ("dist_vo_walk_min_mean", "vo_walkmn"),
    ("n_po_1km_walk_mean", "po1km_avg"),
    ("n_vo_3km_walk_mean", "vo3km_avg"),
    ("avg_income_per_inhabitant", "inc_avg"),
    ("pct_work_participation", "work_part"),
    ("pct_heritage_outside_nl", "pct_herout"),
    ("pct_born_outside_nl", "pct_brnout"),
    ("building_density", "bldg_dens"),
    ("ndvi_mean", "ndvi_mean"),
]

HEX_FIELDS = [
    ("fid", "gisco_id"),
    ("id", "name_en"),
    ("dist_po_walk_min", "po_walkmn"),
    ("dist_vo_walk_min", "vo_walkmn"),
    ("n_po_1km_walk", "po1km_cnt"),
    ("n_vo_3km_walk", "vo3km_cnt"),
]

# --------------------------------------------------
# HELPERS
# --------------------------------------------------
def get_layer(name):
    layers = QgsProject.instance().mapLayersByName(name)
    if not layers:
        raise Exception(f"Layer '{name}' not found in the current QGIS project.")
    return layers[0]

def field_type_for_export(src_field):
    qtype = src_field.type()
    if qtype in (
        QVariant.Int,
        QVariant.LongLong,
        QVariant.UInt,
        QVariant.ULongLong
    ):
        return QVariant.Int
    elif qtype == QVariant.Double:
        return QVariant.Double
    else:
        return QVariant.String

def field_length_precision(src_field):
    qtype = src_field.type()
    if qtype == QVariant.Double:
        return 20, 6
    elif qtype in (
        QVariant.Int,
        QVariant.LongLong,
        QVariant.UInt,
        QVariant.ULongLong
    ):
        return 10, 0
    else:
        length = src_field.length() if src_field.length() and src_field.length() > 0 else 80
        return min(length, 80), 0

def export_selected_fields(src_layer, field_map, out_path, out_name):
    src_fields = src_layer.fields()

    # validate requested source fields
    missing = [src for src, short in field_map if src_fields.indexFromName(src) == -1]
    if missing:
        raise Exception(
            f"Missing fields in layer '{src_layer.name()}': {missing}\n"
            f"Available fields: {[f.name() for f in src_fields]}"
        )

    geom_str = QgsWkbTypes.displayString(src_layer.wkbType())
    crs_authid = src_layer.crs().authid()
    mem_uri = f"{geom_str}?crs={crs_authid}"
    mem_layer = QgsVectorLayer(mem_uri, out_name, "memory")
    mem_dp = mem_layer.dataProvider()

    # create output fields
    new_fields = QgsFields()
    for src_name, short_name in field_map:
        src_field = src_fields.field(src_fields.indexFromName(src_name))
        qtype = field_type_for_export(src_field)
        length, precision = field_length_precision(src_field)
        new_field = QgsField(short_name, qtype, len=length, prec=precision)
        new_fields.append(new_field)

    mem_dp.addAttributes(new_fields)
    mem_layer.updateFields()

    # copy features with selected attributes only
    out_features = []
    for i, feat in enumerate(src_layer.getFeatures(), start=1):
        new_feat = QgsFeature(mem_layer.fields())
        new_feat.setGeometry(feat.geometry())

        attrs = []
        for src_name, short_name in field_map:
            if src_name == "fid" and src_fields.indexFromName("fid") == -1:
                attrs.append(i)
            else:
                attrs.append(feat[src_name])
        new_feat.setAttributes(attrs)
        out_features.append(new_feat)

    mem_dp.addFeatures(out_features)
    mem_layer.updateExtents()

    # remove existing shapefile if present
    for ext in [".shp", ".shx", ".dbf", ".prj", ".cpg", ".qix"]:
        p = out_path.replace(".shp", ext)
        if os.path.exists(p):
            os.remove(p)

    opts = QgsVectorFileWriter.SaveVectorOptions()
    opts.driverName = "ESRI Shapefile"
    opts.fileEncoding = "UTF-8"

    error = QgsVectorFileWriter.writeAsVectorFormatV3(
        mem_layer,
        out_path,
        QgsProject.instance().transformContext(),
        opts
    )

    if error[0] == QgsVectorFileWriter.NoError:
        print(f"Saved to: {out_path}")
    else:
        print(f"Export error: {error}")

    # add exported shapefile to QGIS
    shp_layer = QgsVectorLayer(out_path, out_name, "ogr")
    if not shp_layer.isValid():
        raise Exception(f"Could not load exported shapefile: {out_path}")
    QgsProject.instance().addMapLayer(shp_layer)

    print(f"Exported: {out_path}")

# --------------------------------------------------
# RUN
# --------------------------------------------------
buurt_layer = get_layer(BUURT_LAYER_NAME)
hex_layer = get_layer(HEX_LAYER_NAME)

export_selected_fields(buurt_layer, BUURT_FIELDS, BUURT_OUT, "buurt_web")
export_selected_fields(hex_layer, HEX_FIELDS, HEX_OUT, "hex_web")

print("Done.")