"""Phase 3: monthly forage rasters, April-December. Run with QGIS Python. Optional argument: days of delay per 100 m.

Flowering starts later with altitude (default 3 days per 100 m; Alpine studies report 0.9-4.6, mean 3.8 in Bavaria).
The Atlas months cover the whole altitude range of a species, so one place blooms for a part of that window:
window minus the total shift, at least 30 days. Windows of 120 days or more keep their end date.
Species that start in July or later are not shifted. All months share one 0-100 scale, set by April-September.
"""
import calendar, sys
from datetime import date
from pathlib import Path
import numpy as np, pandas as pd, geopandas as gpd
from osgeo import gdal, ogr
gdal.UseExceptions()
RATE = float(sys.argv[1]) if len(sys.argv) > 1 else 3.0
SAVE = len(sys.argv) < 2
PRO = Path(__file__).resolve().parents[1] / "data/processed"
MONTHS = range(4, 13)
ref = gdal.Open(str(PRO / "elevation.tif")); gt, prj = ref.GetGeoTransform(), ref.GetProjection()
el = ref.ReadAsArray().astype("float32"); ny, nx = el.shape
land = gdal.Open(str(PRO / "forage_potential.tif")).ReadAsArray() != 255
doy = lambda m, d: date(2025, m, d).timetuple().tm_yday
sp = (pd.read_csv(PRO / "species_rules.csv").merge(pd.read_csv(PRO / "flowering.csv", encoding="utf-8-sig"), on="latin_name")
      .merge(pd.read_csv(PRO / "validation_gbif.csv", encoding="utf-8-sig")[["latin_name", "value"]], on="latin_name"))
assert len(sp) == 22


def window(s, e):
    """Local first and last day of bloom (day of year) at elevation e."""
    S, E = doy(s.start_month, 1), doy(s.end_month, calendar.monthrange(2025, s.end_month)[1])
    if s.end_month < s.start_month:             # bloom runs into the next year
        E += 365
    if s.start_month >= 7:
        return np.full_like(e, S), np.full_like(e, E)
    lo = max(0, s.alt_full_low); T = RATE * (s.alt_full_high - lo) / 100; W = E - S + 1
    start = S + np.clip(RATE * (e - lo) / 100, 0, T * 1.2)
    end = np.full_like(e, E) if W >= 120 else start + max(W - T, 30) - 1
    return start.astype("float32"), np.maximum(end, start).astype("float32")


acc = {m: np.zeros((ny, nx), "float32") for m in MONTHS}
pts = gpd.read_file(PRO / "honey_forage.gpkg", layer="gbif_key_species")
hits = []
for _, s in sp.iterrows():
    suit = gdal.Open(str(PRO / "suitability" / (s.latin_name.replace(" ", "_") + ".tif"))).ReadAsArray().astype("float32")
    suit[suit == 255] = 0
    a, b = window(s, el)
    for m in MONTHS:
        nd = calendar.monthrange(2025, m)[1]; d0, d1 = doy(m, 1), doy(m, nd)
        acc[m] += suit * np.clip(np.minimum(b, d1) - np.maximum(a, d0) + 1, 0, None) / nd * np.float32(s.value * s.abundance)
    q = pts[pts.species == s.latin_name]
    dt = pd.to_datetime(q.event_date.astype(str).str[:10], errors="coerce"); ok = dt.notna()
    c = ((q.geometry.x - gt[0]) // 30).astype(int); r = ((gt[3] - q.geometry.y) // 30).astype(int)
    ok &= c.between(0, nx - 1) & r.between(0, ny - 1)
    d = dt[ok].dt.dayofyear.values; aa, bb = window(s, el[r[ok], c[ok]])
    if len(d):
        hits.append((s.latin_name, len(d), round(((d >= aa - 10) & (d <= bb + 10)).mean() * 100)))
top = np.percentile(np.concatenate([acc[m][land][::50] for m in range(4, 10)]), 99.5)
sc = {m: np.clip(acc[m] / top * 100, 0, 100) for m in MONTHS}
print("rate", RATE); print("land mean", {m: round(float(sc[m][land].mean()), 1) for m in MONTHS})
print("good+ (>=50) % of land", {m: round(float((sc[m][land] >= 50).mean() * 100), 1) for m in MONTHS})
best = np.stack([sc[m] for m in MONTHS]).argmax(0) + 4
print("best month % of land", {m: round(float((best[land] == m).mean() * 100), 1) for m in MONTHS})
for lo, hi in ((0, 300), (300, 600), (600, 900), (900, 1200), (1200, 1500), (1500, 1800), (1800, 2600)):
    k = land & (el >= lo) & (el < hi); print(lo, hi, {m: round(float(sc[m][k].mean())) for m in MONTHS})
if not SAVE:
    sys.exit()
print("GBIF records dated within modelled bloom +-10 days:", hits)
mun = gpd.read_file(PRO / "honey_forage.gpkg", layer="municipalities")
idr = gdal.GetDriverByName("MEM").Create("", nx, ny, 1, gdal.GDT_Byte); idr.SetGeoTransform(gt); idr.SetProjection(prj)
for i, n in enumerate(mun.name):
    src = ogr.Open(str(PRO / "honey_forage.gpkg")); ly = src.GetLayerByName("municipalities"); ly.SetAttributeFilter(f"name = '{n}'")
    gdal.RasterizeLayer(idr, [1], ly, burn_values=[i + 1])
idm = idr.ReadAsArray()


def save(x, name, desc):
    d = gdal.GetDriverByName("GTiff").Create(str(PRO / name), nx, ny, 1, gdal.GDT_Byte, ["COMPRESS=DEFLATE", "TILED=YES"])
    d.SetGeoTransform(gt); d.SetProjection(prj); x = np.rint(x).astype("uint8"); x[~land] = 255
    b = d.GetRasterBand(1); b.SetNoDataValue(255); b.SetDescription(desc); b.WriteArray(x); d.BuildOverviews("NEAREST", [2, 4, 8, 16])


for m in MONTHS:
    save(sc[m], f"forage_{m:02d}.tif", f"Forage, month {m}")
    mun[f"forage_{m:02d}"] = [round(float(sc[m][(idm == i + 1) & land].mean()), 1) for i in range(len(mun))]
save(best, "best_month.tif", "Month with the strongest forage")
mun.to_file(PRO / "honey_forage.gpkg", layer="municipalities", driver="GPKG")
print(mun[["name"] + [f"forage_{m:02d}" for m in MONTHS]].to_string())
