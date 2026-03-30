from qgis.core import (
    QgsProject,
    QgsStyle,
    QgsSymbol,
    QgsRendererRange,
    QgsGraduatedSymbolRenderer
)

import numpy as np
import pandas as pd

path_to_gpkg = r"\data_processed\building_density_by_buurt.gpkg" #ADD YOUR FILEPATH HERE

layer_name = "building_density"

gpkg_layer = path_to_gpkg + "|layername=" + layer_name

buurten_trimmed_layer = QgsVectorLayer(gpkg_layer, layer_name, "ogr")
QgsProject.instance().addMapLayer(buurten_trimmed_layer)

buurten_trimmed_layer.setOpacity(0.65)
buurten_trimmed_layer.triggerRepaint()

# ---------------- SETTINGS ----------------
source_layer_name = "building_density"
new_layer_name = "building_pct_coverage"
field_name = "building_cov_pct"

# ---------------- GET SOURCE LAYER ----------------
project = QgsProject.instance()
source_layers = project.mapLayersByName(source_layer_name)

if not source_layers:
    raise Exception(f"Layer not found: {source_layer_name}")

source_layer = source_layers[0]

# ---------------- CREATE NEW LAYER ----------------
new_layer = source_layer.clone()
new_layer.setName(new_layer_name)
project.addMapLayer(new_layer)
# ---------------- READ VALUES ----------------
values_field = []
for f in new_layer.getFeatures():
    val = f[field_name]
    if val is not None:
        values_field.append(val)

if not values_field:
    raise Exception(f"No valid values found in field: {field_name}")

# ---------------- CLASS BREAK FUNCTION ----------------
def make_integer_range(data, n=8):
    decimal_threshold = 10
    series = pd.Series(data).dropna()

    min_val, max_val = series.min(), series.max()
    perc_95 = np.percentile(series, 95)
    use_decimals = perc_95 < decimal_threshold

    edges = list(np.percentile(series, np.linspace(0, 100, n + 1)))

    labels = []
    for i in range(len(edges) - 1):
        start, end = edges[i], edges[i + 1]

        if use_decimals:
            start_fmt = f"{start:.1f}"
            end_fmt = f"{end:.1f}"
        else:
            start_fmt = str(int(round(start)))
            end_fmt = str(int(round(end)))

        if i == 0:
            labels.append(f"< {end_fmt}")
            edges[i] = edges[i] - 1
        elif i == len(edges) - 2:
            labels.append(f"> {start_fmt}")
            edges[i + 1] = edges[i + 1] + 1
        else:
            labels.append(f"{start_fmt} – {end_fmt}")

    bins = []
    for i in range(len(edges) - 1):
        start, end = edges[i], edges[i + 1]
        if use_decimals:
            bins.append((round(start, 1), round(end, 1), labels[i]))
        else:
            bins.append((int(round(start)), int(round(end)), labels[i]))

    return bins

# ---------------- CREATE COLOR RAMP ----------------
style = QgsStyle().defaultStyle()
color_ramp = style.colorRamp("YlOrRd")

if color_ramp is None:
    raise Exception("Color ramp 'YlOrRd' not found.")

ranges = make_integer_range(values_field, n=8)

# ---------------- BUILD RENDERER ----------------
renderer_ranges = []
num_classes = len(ranges)

for i, (low, high, label) in enumerate(ranges):
    fraction = i / (num_classes - 1) if num_classes > 1 else 0
    color = color_ramp.color(fraction)

    symbol = QgsSymbol.defaultSymbol(new_layer.geometryType())
    symbol.setColor(color)

    renderer_range = QgsRendererRange(low, high, symbol, label)
    renderer_ranges.append(renderer_range)

renderer = QgsGraduatedSymbolRenderer(field_name, renderer_ranges)
renderer.setMode(QgsGraduatedSymbolRenderer.Custom)

# ---------------- APPLY RENDERER TO NEW LAYER ----------------
new_layer.setRenderer(renderer)
new_layer.triggerRepaint()
iface.mapCanvas().refresh()