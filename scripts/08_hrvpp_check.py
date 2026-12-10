"""Phase 3 check: how start of season (HR-VPP SOSD, season 1) moves with altitude.

The public VITO map service only serves coloured tiles (no values). The colour key is not published
with the service, so colours are only used as ordered date classes. Run with QGIS Python.
"""
import math, time, urllib.parse, urllib.request
from pathlib import Path
import numpy as np, pandas as pd
from osgeo import gdal
gdal.UseExceptions()
ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data/raw/hrvpp"; RAW.mkdir(parents=True, exist_ok=True)
Z, R = 10, 20037508.342789244
def txy(lat, lon):
    n = 2 ** Z
    return int((lon + 180) / 360 * n), int((1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * n)
x0, y0 = txy(43.6, 18.4); x1, y1 = txy(41.8, 20.4)
W = 2 * R / 2 ** Z
elev = gdal.Warp("", str(ROOT / "data/processed/elevation.tif"), format="MEM", dstSRS="EPSG:3857", resampleAlg="average",
    outputBounds=(x0 * W - R, R - (y1 + 1) * W, (x1 + 1) * W - R, R - y0 * W), width=(x1 - x0 + 1) * 256, height=(y1 - y0 + 1) * 256).ReadAsArray()
land = gdal.Warp("", str(ROOT / "data/processed/forage_potential.tif"), format="MEM", dstSRS="EPSG:3857",
    outputBounds=(x0 * W - R, R - (y1 + 1) * W, (x1 + 1) * W - R, R - y0 * W), width=elev.shape[1], height=elev.shape[0], dstNodata=255).ReadAsArray() != 255
for year in (2021, 2023):
    img = np.zeros((*elev.shape, 3), int)
    for x in range(x0, x1 + 1):
        for y in range(y0, y1 + 1):
            f = RAW / f"sosd_{year}_{Z}_{x}_{y}.png"
            if not f.exists():
                q = dict(SERVICE="WMS", VERSION="1.1.1", REQUEST="GetMap", LAYERS="CLMS_HRVPP_VPP_SOSD_SEASON1_10M", SRS="EPSG:3857",
                    BBOX=f"{x*W-R:.6f},{R-(y+1)*W:.6f},{(x+1)*W-R:.6f},{R-y*W:.6f}", WIDTH=256, HEIGHT=256, FORMAT="image/png", TIME=f"{year}-01-01", STYLES="")
                f.write_bytes(urllib.request.urlopen(urllib.request.Request("https://phenology.vgt.vito.be/wms?" + urllib.parse.urlencode(q),
                    headers={"User-Agent": "honey-gis-download/1.0"}), timeout=90).read()); time.sleep(0.2)
            d = gdal.Open(str(f)); ct = d.GetRasterBand(1).GetColorTable()
            lut = np.array([ct.GetColorEntry(i)[:3] if i < ct.GetCount() else (0, 0, 0) for i in range(256)])
            img[(y - y0) * 256:(y - y0 + 1) * 256, (x - x0) * 256:(x - x0 + 1) * 256] = lut[d.ReadAsArray()]
    t = pd.DataFrame(img[land], columns=list("rgb")); t["el"] = elev[land]
    g = t.groupby(["r", "g", "b"]).el.describe(percentiles=[.1, .5, .9]).round(); g["share"] = (g["count"] / len(t) * 100).round(1)
    print(year); print(g[g.share >= .3].sort_values("50%")[["share", "10%", "50%", "90%"]].to_string())
    t["bin"] = (t.el // 300 * 300).astype(int)
    k = t.groupby(["bin", "r", "g", "b"]).size().unstack([1, 2, 3]).fillna(0)
    k = k.div(k.sum(axis=1), axis=0).mul(100).round().astype(int); print(k.loc[:, k.max() >= 5].to_string())
