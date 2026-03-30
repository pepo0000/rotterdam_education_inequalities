import pandas as pd
from qgis.core import QgsVectorLayer, QgsVectorFileWriter, QgsProject

# --- Load CSV ---
csv_path = r"\data_processed\rotterdam_kerncijfers_2023_clean.csv" #ADD YOUR FILEPATH HERE
cbs = pd.read_csv(csv_path, dtype={"buurt_code": str})

# Strip whitespace from join key just in case
cbs["buurt_code"] = cbs["buurt_code"].str.strip()

# --- Get your buurt layer ---
# Option A: use the currently active/selected layer
layer = QgsProject.instance().mapLayersByName("rotterdam_buurten_trimmed")[0]


# --- Set your join field name here (from Step 1) ---
layer_join_field = "buurtcode"   # ← change to match your layer, e.g. "BU_CODE"

# --- Join CBS data to layer features ---
# Build a lookup dict from CBS: buurt_code → row as dict
cbs_lookup = cbs.set_index("buurt_code").to_dict(orient="index")

# Start editing and add new fields
layer.startEditing()

# Add CBS columns as new fields (skip buurt_code since it's the join key)
cbs_cols = [c for c in cbs.columns if c != "buurt_code"]

from qgis.core import QgsField
from PyQt5.QtCore import QVariant

for col in cbs_cols:
    # Determine field type from pandas dtype
    dtype = cbs[col].dtype
    if pd.api.types.is_integer_dtype(dtype):
        qtype = QVariant.Int
    elif pd.api.types.is_float_dtype(dtype):
        qtype = QVariant.Double
    else:
        qtype = QVariant.String

    # Only add field if it doesn't already exist
    if layer.fields().indexFromName(col) == -1:
        layer.addAttribute(QgsField(col, qtype))

layer.updateFields()

# Fill in the values for each feature
for feature in layer.getFeatures():
    buurt_code = str(feature[layer_join_field]).strip()

    if buurt_code in cbs_lookup:
        row = cbs_lookup[buurt_code]
        for col, val in row.items():
            if col == "buurt_code":
                continue
            field_idx = layer.fields().indexFromName(col)
            if field_idx != -1:
                # Convert NaN to None (NULL in QGIS)
                layer.changeAttributeValue(
                    feature.id(),
                    field_idx,
                    None if pd.isna(val) else val
                )

layer.commitChanges()
print("Join complete.")

# --- Export to GeoPackage ---
output_path = r"\data_processed\rotterdam_buurten_cbs.gpkg" #ADD YOUR FILEPATH HERE

error = QgsVectorFileWriter.writeAsVectorFormat(
    layer,
    output_path,
    "UTF-8",
    layer.crs(),
    "GPKG"
)

if error[0] == QgsVectorFileWriter.NoError:
    print(f"Saved to: {output_path}")
else:
    print(f"Export error: {error}")
