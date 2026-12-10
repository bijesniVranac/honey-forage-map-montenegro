"""Phase 4: apiary site score (0-100) and candidate sites. Run with QGIS Python.

score = 50% forage within 3 km + 15% road access + 15% water + 10% shelter from bura (N-NE wind) + 10% gentle slope
Weights are expert estimates. Exclusion distances follow the Montenegrin rulebook 320-1882/15-4 of 4 Feb 2016, Article 5
(1000 m industry, 500 m tourist facilities in season, 100 m motorway/railway/airport, 50 m road edge for >20 colonies).
National parks are flagged, not excluded: no beekeeping rule for them was found.
"""
from pathlib import Path
import numpy as np, pandas as pd, geopandas as gpd
from osgeo import gdal, ogr
from scipy.ndimage import distance_transform_edt as edt, uniform_filter
from scipy.signal import fftconvolve
gdal.UseExceptions()
ROOT = Path(__file__).resolve().parents[1]; PRO = ROOT / "data/processed"
SITE, GPKG = ROOT / "data/raw/osm/site_layers.gpkg", PRO / "honey_forage.gpkg"
MONTHS = range(4, 13)
ref = gdal.Open(str(PRO / "elevation.tif")); gt, prj = ref.GetGeoTransform(), ref.GetProjection()
el = ref.ReadAsArray().astype("float32"); ny, nx = el.shape
slope = gdal.Open(str(PRO / "slope.tif")).ReadAsArray()
cf = gdal.Open(str(PRO / "cover_frac.tif")); band = {cf.GetRasterBand(i + 1).GetDescription(): i + 1 for i in range(cf.RasterCount)}
frac = lambda n: cf.GetRasterBand(band[n]).ReadAsArray().astype("float32")


def ras(layer, where=None, path=SITE):
    d = gdal.GetDriverByName("MEM").Create("", nx, ny, 1, gdal.GDT_Byte); d.SetGeoTransform(gt); d.SetProjection(prj)
    s = ogr.Open(str(path)); l = s.GetLayerByName(layer)
    if where:
        l.SetAttributeFilter(where)
    n = l.GetFeatureCount()
    gdal.RasterizeLayer(d, [1], l, burn_values=[1], options=["ALL_TOUCHED=TRUE"])
    return d.ReadAsArray().astype(bool), n


def dist(*masks):
    m = np.logical_or.reduce(masks)
    return edt(~m).astype("float32") * 30 if m.any() else np.full((ny, nx), 1e6, "float32")


def save(x, name, desc):
    d = gdal.GetDriverByName("GTiff").Create(str(PRO / name), nx, ny, 1, gdal.GDT_Byte, ["COMPRESS=DEFLATE", "TILED=YES"])
    d.SetGeoTransform(gt); d.SetProjection(prj); x = np.rint(np.clip(x, 0, 100)).astype("uint8"); x[~land] = 255
    b = d.GetRasterBand(1); b.SetNoDataValue(255); b.SetDescription(desc); b.WriteArray(x); d.BuildOverviews("AVERAGE", [2, 4, 8, 16])


land = gdal.Open(str(PRO / "forage_potential.tif")).ReadAsArray() != 255
country, _ = ras("municipalities", path=GPKG)
# 3 km mean. Land abroad is unknown and left out; sea and lakes count as zero forage.
water = frac("water") >= 50
known = (country | water | (el <= 0)).astype("float32")
r = 100; yy, xx = np.ogrid[-r:r + 1, -r:r + 1]; disk = ((yy ** 2 + xx ** 2) <= r * r).astype("float32")
den = np.maximum(fftconvolve(known, disk, "same"), disk.sum() * 0.3)
f3 = {}
for m in MONTHS:
    a = gdal.Open(str(PRO / f"forage_{m:02d}.tif")).ReadAsArray().astype("float32"); a[a == 255] = 0
    f3[m] = np.clip(fftconvolve(a, disk, "same") / den, 0, 100).astype("float32")
    save(f3[m], f"forage3km_{m:02d}.tif", f"Mean forage within 3 km, month {m}")
season = sum(f3.values()) / len(MONTHS)
s_for = np.clip(season / np.percentile(season[land], 99), 0, 1)
print("3 km season mean percentiles", np.percentile(season[land], [5, 25, 50, 75, 95, 99]).round(1))

drive, _ = ras("roads", "highway NOT IN ('track') OR other_tags IS NULL OR (other_tags NOT LIKE '%grade4%' AND other_tags NOT LIKE '%grade5%')")
main_road, _ = ras("roads", "highway <> 'track'")
mway, _ = ras("roads", "highway LIKE 'motorway%'"); rail, _ = ras("railways"); aero, _ = ras("aerodromes")
d_road = dist(drive)
s_road = np.clip((1500 - d_road) / 1000, 0, 1)          # full up to 500 m, zero at 1.5 km
streams, _ = ras("streams", "waterway IN ('river','stream') AND (other_tags IS NULL OR (other_tags NOT LIKE '%\"intermittent\"=>\"yes\"%' AND other_tags NOT LIKE '%\"tunnel\"%'))")
spring, _ = ras("springs"); lake, _ = ras("lakes")
d_wat = dist(streams, spring, lake)
s_wat = np.clip((2000 - d_wat) / 1700, 0, 1)            # full up to 300 m, zero at 2 km
# shelter: angle of terrain rising towards N-NE (10-50 degrees azimuth) within 1 km
sh = np.zeros((ny, nx), "float32")
for az in (10, 30, 50):
    best = np.zeros((ny, nx), "float32")
    for k in range(3, 34, 3):
        dx, dy = round(k * np.sin(np.radians(az))), round(k * np.cos(np.radians(az)))
        up = np.full((ny, nx), -9999, "float32"); up[dy:, :nx - dx] = el[:ny - dy, dx:]
        best = np.maximum(best, np.degrees(np.arctan2(up - el, 30 * np.hypot(dx, dy))))
    sh += best / 3
s_sh = np.clip(sh / 10, 0, 1)
s_sl = np.clip((25 - slope) / 15, 0, 1)
score = 50 * s_for + 15 * s_road + 15 * s_wat + 10 * s_sh + 10 * s_sl
closed = frac("tree_broadleaf") + frac("tree_conifer") + frac("tree_mixed") > 70
score[closed] *= 0.8                                    # shaded ground under closed forest

ind, ni = ras("built", "landuse IN ('industrial','quarry','landfill')")
urb, _ = ras("built", "landuse IN ('residential','commercial','retail','military')")
t1, _ = ras("tourism_pt"); t2, _ = ras("tourism_pg")
crop = uniform_filter(frac("crop"), 33)                 # share of crops within about 500 m
strict, ns = ras("protected", "name LIKE '%ezervat%' OR name LIKE '%olila%' OR name LIKE '%solana%'")
np_mask, _ = ras("protected", "name LIKE 'Nacionalni park%'")
EX = {"industry 1000 m": dist(ind) < 1000, "tourism 500 m": dist(t1, t2) < 500, "motorway, rail, airport 100 m": dist(mway, rail, aero) < 100,
      "road under 50 m": dist(main_road) < 60, "road over 2 km": d_road > 2000, "settlement": urb | (uniform_filter(frac("built"), 7) > 15),
      "crops over 50%": crop > 50, "slope over 25": slope > 25, "strict reserve": strict, "stream or lake": streams | lake}
ex = np.zeros((ny, nx), bool)
for n, m in EX.items():
    print(f"excluded by {n}: {m[land].mean() * 100:.1f}% of land"); ex |= m
score[ex] = 0
print(f"excluded in total: {ex[land].mean() * 100:.1f}%; industry polygons {ni}, reserves {ns}")
save(score, "apiary_score.tif", "Apiary site score 0-100, 0 = excluded")

sm = uniform_filter(np.where(land, score, 0).astype("float32"), 3); sm[ex | ~land] = 0
pl = gpd.read_file(SITE, layer="places"); pl = pl[pl.name.notna() & pl.place.isin(["village", "hamlet", "town", "city"])]
mun = gpd.read_file(GPKG, layer="municipalities")


def pick(rank, n, taken, gap):
    """Best cells by rank, at least `gap` metres from each other and from `taken`."""
    rr = rank.copy(); g = int(gap // 30); out = []
    def block(R, C):
        y0, y1, x0, x1 = max(R - g, 0), min(R + g + 1, ny), max(C - g, 0), min(C + g + 1, nx)
        Y, X = np.ogrid[y0:y1, x0:x1]; rr[y0:y1, x0:x1][(Y - R) ** 2 + (X - C) ** 2 <= g * g] = 0
    for R, C in taken:
        block(R, C)
    while len(out) < n:
        R, C = np.unravel_index(rr.argmax(), rr.shape)
        if rr[R, C] <= 0:
            break
        out.append((int(R), int(C))); block(R, C)
    return out


sites = [(p, "season") for p in pick(sm, 40, [], 5000)]
ok = sm >= 60                                           # still a good site in other respects
for m in MONTHS:
    for p in pick(np.where(ok, f3[m], 0).astype("float32"), 10 if m < 12 else 0, [q for q, k in sites if k != "season"], 5000):
        if all(np.hypot(p[0] - q[0], p[1] - q[1]) * 30 >= 2000 for q, _ in sites):
            sites.append((p, f"month {m}"))
rows = []
for (R, C), kind in sites:
    v = {f"forage_{m:02d}": round(float(f3[m][R, C])) for m in MONTHS}
    rows.append(dict(picked_for=kind, score=round(float(score[R, C])), elevation=round(float(el[R, C])), **v,
        best_month=max(MONTHS, key=lambda m: f3[m][R, C]), road_m=round(float(d_road[R, C])), water_m=round(float(d_wat[R, C])),
        national_park=bool(np_mask[R, C]), x=gt[0] + (C + .5) * 30, y=gt[3] - (R + .5) * 30))
g = pd.DataFrame(rows); g = gpd.GeoDataFrame(g, geometry=gpd.points_from_xy(g.x, g.y), crs=32634).drop(columns=["x", "y"])
g = g.sjoin(mun[["name", "geometry"]].rename(columns={"name": "municipality"}), how="left").drop(columns="index_right")
g = g.sjoin_nearest(pl[["name", "geometry"]].rename(columns={"name": "nearest_place"}), distance_col="place_m").drop(columns="index_right")
g = g[~g.index.duplicated()]; g = g.assign(k=g.picked_for != "season").sort_values(["k", "score"], ascending=[True, False]).drop(columns="k").reset_index(drop=True); g["place_m"] = g.place_m.round(); g["nearest_place"] = g.nearest_place.str.split(" - ").str[0]
g["site_id"] = g.index + 1
g.to_file(GPKG, layer="apiary_sites", driver="GPKG")
g.drop(columns="geometry").to_csv(PRO / "apiary_sites.csv", index=False, encoding="utf-8-sig")
print(g.drop(columns="geometry").head(25).to_string()); print(len(g), g.picked_for.value_counts().to_dict(), g.national_park.sum())
v = sm[land & ~ex]; print("score percentiles on allowed land", np.percentile(v, [10, 50, 90, 99]).round(), "share of land with score>=70:", round((score[land] >= 70).mean() * 100, 1))
