from pathlib import Path
import numpy as np
import rasterio

data_dir = Path(r"") #ADD YOUR FILEPATH HERE
b04_path = data_dir / "raw_data" / "T31UET_20250618T104619_B04_10m.jp2"
b08_path = data_dir / "raw_data" / "T31UET_20250618T104619_B08_10m.jp2"
ndvi_path = data_dir / "data_processed" / "ndvi.tif"
veg_path = data_dir / "data_processed" / "veg_binary.tif"

with rasterio.open(b04_path) as red_src, rasterio.open(b08_path) as nir_src:
    red = red_src.read(1).astype("float32")
    nir = nir_src.read(1).astype("float32")
    profile = red_src.profile.copy()


    
den = nir + red
ndvi = np.full(red.shape, np.nan, dtype="float32")
valid = den != 0
ndvi[valid] = (nir[valid] - red[valid]) / den[valid]

# inspect stats
vals = ndvi[np.isfinite(ndvi)]
print("NDVI min/max:", np.nanmin(vals), np.nanmax(vals))
print("NDVI p05/p50/p95:", np.nanpercentile(vals, 5), np.nanpercentile(vals, 50), np.nanpercentile(vals, 95))

# save NDVI
profile.update(dtype="float32", count=1, nodata=np.nan)
profile.update(dtype="float32", nodata=np.nan)

profile.update(
    driver="GTiff",
    dtype="float32",
    count=1,
    nodata=np.nan
)

with rasterio.open(ndvi_path, "w", **profile) as dst:
    dst.write(ndvi, 1)

# start with a softer urban threshold
thr = 0.18
veg = np.where(np.isfinite(ndvi) & (ndvi >= thr), 1, 0).astype("uint8")

profile.update(dtype="uint8", count=1, nodata=0)
with rasterio.open(veg_path, "w", **profile) as dst:
    dst.write(veg, 1)

print("Saved:", ndvi_path, veg_path)
