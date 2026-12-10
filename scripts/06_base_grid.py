"""Phase 2: municipalities and the common 30 m grid (EPSG:32634). Run with QGIS Python.

Writes honey_forage.gpkg (municipalities, gbif) and aligned rasters in data/processed:
elevation, slope, aspect, and cover_frac (share of each land cover class per cell, in percent).
"""
import json
from pathlib import Path
import numpy as np
import geopandas as gpd, pandas as pd
from osgeo import gdal
from shapely.geometry import LineString
from shapely.ops import polygonize, unary_union
gdal.UseExceptions()
ROOT = Path(__file__).resolve().parents[1]
RAW, PRO = ROOT / "data/raw", ROOT / "data/processed"
TMP = PRO / "tmp"; TMP.mkdir(exist_ok=True)
GPKG = PRO / "honey_forage.gpkg"
COAST = ["Herceg Novi", "Kotor", "Tivat", "Budva", "Bar", "Ulcinj"]
CENTRE = ["Podgorica", "Tuzi", "Zeta", "Cetinje", "Danilovgrad", "Nikšić"]

rows = []
for el in json.load((RAW / "osm/municipalities_overpass.json").open(encoding="utf-8"))["elements"]:
    ring = lambda role: unary_union(list(polygonize(unary_union([LineString([(p["lon"], p["lat"]) for p in m["geometry"]])
        for m in el["members"] if m["type"] == "way" and m["role"] in role]))))
    g, inner = ring(("outer", "")), ring(("inner",))
    if not inner.is_empty:
        g = g.difference(inner)
    n = el["tags"]["name"]
    for pre in ("Opština ", "Glavni grad ", "Prijestolnica "):
        n = n.replace(pre, "")
    n = n.split(" - ")[0]
    rows.append(dict(name=n, region="primorje" if n in COAST else "središnji" if n in CENTRE else "sjever", geometry=g))
mun = gpd.GeoDataFrame(rows, crs=4326).to_crs(32634)
mun["geometry"] = mun.buffer(0)
mun["area_km2"] = mun.area / 1e6
mun.to_file(GPKG, layer="municipalities", driver="GPKG")
print(len(mun), "municipalities,", round(mun.area_km2.sum()), "km2 incl. any territorial sea;", mun.region.value_counts().to_dict())

g = pd.read_csv(RAW / "gbif/gbif_key_species.csv")
pts = gpd.GeoDataFrame(g, geometry=gpd.points_from_xy(g.lon, g.lat), crs=4326).to_crs(32634)
pts.to_file(GPKG, layer="gbif_key_species", driver="GPKG")

b = mun.total_bounds
x0, y0 = [int((v - 4000) // 30 * 30) for v in b[:2]]
x1, y1 = [int((v + 4000) // 30 * 30 + 30) for v in b[2:]]
nx, ny = (x1 - x0) // 30, (y1 - y0) // 30
OPT = ["COMPRESS=DEFLATE", "TILED=YES", "BIGTIFF=IF_SAFER"]
kw = dict(dstSRS="EPSG:32634", outputBounds=(x0, y0, x1, y1), multithread=True)
print("grid", nx, ny, (x0, y0, x1, y1))
gdal.Warp(str(PRO / "elevation.tif"), [str(p) for p in sorted((RAW / "dem").glob("*.tif"))], xRes=30, yRes=30,
          resampleAlg="bilinear", outputType=gdal.GDT_Float32, dstNodata=-9999, creationOptions=OPT, **kw)
gdal.DEMProcessing(str(PRO / "slope.tif"), str(PRO / "elevation.tif"), "slope", creationOptions=OPT)
gdal.DEMProcessing(str(PRO / "aspect.tif"), str(PRO / "elevation.tif"), "aspect", zeroForFlat=True, creationOptions=OPT)

wc10 = str(TMP / "wc10.tif")
gdal.Warp(wc10, [str(p) for p in sorted((RAW / "worldcover").glob("*.tif"))], xRes=10, yRes=10, resampleAlg="near",
          outputType=gdal.GDT_Byte, dstNodata=0, creationOptions=OPT, **kw)
ft = TMP / "ft30.tif"
gdal.Warp(str(ft), str(RAW / "cgls/forest_type_2019.tif"), xRes=30, yRes=30, resampleAlg="near", creationOptions=OPT, **kw)
CL = {10: "tree", 20: "shrub", 30: "grass", 40: "crop", 50: "built", 60: "bare", 80: "water", 90: "wetland", 100: "moss"}
names = list(CL.values()) + ["tree_conifer", "tree_broadleaf", "tree_mixed", "tree_open"]
out = gdal.GetDriverByName("GTiff").Create(str(PRO / "cover_frac.tif"), nx, ny, len(names), gdal.GDT_Byte, OPT)
ref = gdal.Open(str(PRO / "elevation.tif"))
out.SetGeoTransform(ref.GetGeoTransform()); out.SetProjection(ref.GetProjection())
src, fts = gdal.Open(wc10), gdal.Open(str(ft))
STEP = 600
for y in range(0, ny, STEP):
    h = min(STEP, ny - y)
    a = src.ReadAsArray(0, y * 3, nx * 3, h * 3).reshape(h, 3, nx, 3)
    f = fts.ReadAsArray(0, y, nx, h)
    for i, c in enumerate(CL):
        fr = np.rint((a == c).sum(axis=(1, 3)) * 100 / 9).astype("uint8")
        out.GetRasterBand(i + 1).WriteArray(fr, 0, y)
        if c == 10:
            con, bro = f == 1, f == 4
            opn = f == 0                # no closed forest at 100 m: maquis, scrub, open woodland
            mix = ~(con | bro | opn)
            for j, m in enumerate((con, bro, mix, opn)):
                out.GetRasterBand(len(CL) + 1 + j).WriteArray(np.where(m, fr, 0).astype("uint8"), 0, y)
for i, n in enumerate(names):
    out.GetRasterBand(i + 1).SetDescription(n)
out.FlushCache(); out = None

# elevation of GBIF records: evidence for species whose altitude the Atlas does not state
d = gdal.Open(str(PRO / "elevation.tif")); el = d.GetRasterBand(1).ReadAsArray()
for sp, s in pts.groupby("species"):
    c = ((s.geometry.x - x0) // 30).astype(int); r = ((y1 - s.geometry.y) // 30).astype(int)
    ok = (c >= 0) & (c < nx) & (r >= 0) & (r < ny) & ~(s.uncertainty_m > 500)
    v = el[r[ok], c[ok]]
    print(f"{sp:28s} n={ok.sum():4d}", np.percentile(v, [0, 5, 25, 50, 75, 95, 100]).round().astype(int) if ok.sum() else "")
