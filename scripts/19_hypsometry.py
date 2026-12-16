"""Start view of the web app: elevation tints in the manner of old printed maps, 0 to 2500 m, with soft hill shading.

Run with QGIS Python (python-qgis-ltr.bat) after 16_web_data.py. Reads data/processed/elevation.tif
(Copernicus DEM GLO-30, 30 m, made by 06_base_grid.py) and writes docs/data2/relief.jpg, which the
app lays under the roads and places of the start view. Outside Montenegro the app covers it.
"""
from pathlib import Path
import json
import numpy as np
from osgeo import gdal
gdal.UseExceptions()
ROOT = Path(__file__).resolve().parents[1]; PRO = ROOT / "data/processed"; OUT = ROOT / "docs/data2"
meta = json.load(open(OUT / "meta.json", encoding="utf8")); x0, y0, x1, y1 = meta["bounds3857"]
RES = 90   # metres per pixel in Web Mercator

# classic hypsometric tints: green lowlands, yellow hills, light brown to dark brown mountains, pale top
STOPS = [(0, "6f9f62"), (100, "86b06c"), (200, "a3c47c"), (400, "c9da93"), (600, "e7e8a8"), (800, "f2e0a0"),
         (1000, "eccb8a"), (1250, "dfb077"), (1500, "cf9566"), (1750, "bb7d59"), (2000, "a3694f"),
         (2250, "8e5c4c"), (2500, "e9e3dc")]
LEGEND = [0, 200, 600, 1000, 1500, 2000, 2500]

dem = gdal.Warp("", str(PRO / "elevation.tif"), format="MEM", dstSRS="EPSG:3857", outputBounds=(x0, y0, x1, y1),
                xRes=RES, yRes=RES, resampleAlg="average", dstNodata=-9999)
z = dem.GetRasterBand(1).ReadAsArray().astype("float32")
nodata = z <= -9000
z = np.clip(np.where(nodata, 0, z), 0, 2500)

# colour: straight line between the stops
h = np.array([s[0] for s in STOPS], "float32")
rgb = np.array([[int(s[1][i:i + 2], 16) for i in (0, 2, 4)] for s in STOPS], "float32")
img = np.stack([np.interp(z, h, rgb[:, i]) for i in range(3)], -1)

# hill shading from the north-west, mixed in softly so that the tints stay readable
hs = gdal.DEMProcessing("", dem, "hillshade", format="MEM", azimuth=315, altitude=45, zFactor=1.6, computeEdges=True)
shade = hs.GetRasterBand(1).ReadAsArray().astype("float32") / 255
light = 0.62 + 0.5 * shade                 # flat ground about 1.0, shadows darker, sunny slopes lighter
img = np.clip(img * light[..., None], 0, 255)
img[nodata] = (238, 240, 236)             # the app's background colour
img = img.astype("uint8")

mem = gdal.GetDriverByName("MEM").Create("", img.shape[1], img.shape[0], 3, gdal.GDT_Byte)
mem.SetGeoTransform(dem.GetGeoTransform()); mem.SetProjection(dem.GetProjection())
for i in range(3):
    mem.GetRasterBand(i + 1).WriteArray(img[..., i])
out = OUT / "relief.jpg"
gdal.GetDriverByName("JPEG").CreateCopy(str(out), mem, options=["QUALITY=82"])
Path(str(out) + ".aux.xml").unlink(missing_ok=True)
print(out.name, img.shape, out.stat().st_size // 1024, "KB")
print("legend:", [(m, "#" + "".join(f"{int(np.interp(m, h, rgb[:, i])):02x}" for i in range(3))) for m in LEGEND])
