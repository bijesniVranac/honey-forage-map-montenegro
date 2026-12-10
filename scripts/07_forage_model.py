"""Phase 2: suitability (0-100) per species, total forage score and GBIF check. Run with QGIS Python.

suitability = land cover x altitude x aspect x (steepness) x region
total       = sum of suitability x Atlas value x assumed abundance, rescaled to 0-100
Rules are in data/processed/species_rules.csv; weights and abundance are expert estimates, not Atlas values.
"""
from pathlib import Path
import numpy as np, pandas as pd, geopandas as gpd
from osgeo import gdal, ogr
from scipy.ndimage import gaussian_filter, maximum_filter
gdal.UseExceptions()
PRO = Path(__file__).resolve().parents[1] / "data/processed"
GPKG = PRO / "honey_forage.gpkg"
OUT = PRO / "suitability"; OUT.mkdir(exist_ok=True)
ref = gdal.Open(str(PRO / "elevation.tif")); gt, prj = ref.GetGeoTransform(), ref.GetProjection()
el = ref.ReadAsArray().astype("float32"); ny, nx = el.shape
slope = gdal.Open(str(PRO / "slope.tif")).ReadAsArray(); slope[slope < 0] = 0
asp = gdal.Open(str(PRO / "aspect.tif")).ReadAsArray()
cold = (1 - np.cos(np.radians(asp - 202.5))) / 2 * np.clip(slope / 15, 0, 1)   # 0 = warm or flat, 1 = cold slope
cold = cold.astype("float32"); del asp
cf = gdal.Open(str(PRO / "cover_frac.tif"))
band = {cf.GetRasterBand(i + 1).GetDescription(): i + 1 for i in range(cf.RasterCount)}


def rasterize(where=None):
    d = gdal.GetDriverByName("MEM").Create("", nx, ny, 1, gdal.GDT_Byte); d.SetGeoTransform(gt); d.SetProjection(prj)
    src = ogr.Open(str(GPKG)); lyr = src.GetLayerByName("municipalities")
    if where:
        lyr.SetAttributeFilter(where)
    gdal.RasterizeLayer(d, [1], lyr, burn_values=[1])
    return d.ReadAsArray()


def save(a, path, desc):
    d = gdal.GetDriverByName("GTiff").Create(str(path), nx, ny, 1, gdal.GDT_Byte, ["COMPRESS=DEFLATE", "TILED=YES"])
    d.SetGeoTransform(gt); d.SetProjection(prj)
    b = d.GetRasterBand(1); b.SetNoDataValue(255); b.SetDescription(desc); b.WriteArray(a)


country = rasterize().astype(bool)
water = cf.GetRasterBand(band["water"]).ReadAsArray()
land = country & (water < 50)
# region weights with a soft ~3 km transition, computed inside the country
REG = {}
for r in ("primorje", "središnji", "sjever"):
    REG[r] = gaussian_filter(rasterize(f"region = '{r}'").astype("float32"), 50)   # 50 cells = 1.5 km
tot = sum(REG.values()) + 1e-6
for r in REG:
    REG[r] = REG[r] / tot

rules = pd.read_csv(PRO / "species_rules.csv").merge(pd.read_csv(PRO / "species.csv", encoding="utf-8-sig"), on="latin_name")
assert len(rules) == 20
pts = gpd.read_file(GPKG, layer="gbif_key_species")
pts = pts[~(pd.to_numeric(pts.uncertainty_m, errors="coerce") > 250)].copy()
pts["c"] = ((pts.geometry.x - gt[0]) // 30).astype(int); pts["r"] = ((gt[3] - pts.geometry.y) // 30).astype(int)
pts = pts[(pts.c.between(0, nx - 1)) & (pts.r.between(0, ny - 1))]
pts = pts[land[pts.r, pts.c]].drop_duplicates(["species", "r", "c"])
rng = np.random.default_rng(1)
LR, LC = np.nonzero(land); pick = rng.choice(len(LR), 20000, replace=False); bg = (LR[pick], LC[pick])


def auc(p, n):
    s = np.sort(n)
    return ((np.searchsorted(s, p, "left") + np.searchsorted(s, p, "right")) / 2 / len(s)).mean()


total = np.zeros((ny, nx), "float32"); stat = []
for _, s in rules.iterrows():
    cover = np.zeros((ny, nx), "float32")
    for k in ("tree_broadleaf", "tree_conifer", "tree_mixed", "tree_open", "shrub", "grass", "crop", "built", "bare", "wetland"):
        if s[k]:
            cover += cf.GetRasterBand(band[k]).ReadAsArray() * np.float32(s[k] / 100)
    hi0 = s.alt_zero_high
    e = np.clip((el - s.alt_zero_low) / max(s.alt_full_low - s.alt_zero_low, 1), 0, 1)
    f = np.clip((hi0 - el) / max(hi0 - s.alt_full_high, 1), 0, 1)
    if s.latin_name.startswith("Paliurus"):       # Atlas p. 136: up to 1500 m on south slopes only
        south = (cold < 0.15) & (slope > 10)
        f = np.where(south, np.clip((1500 - el) / 900, 0, 1), f)
    a = 1 - abs(s.aspect) * (cold if s.aspect > 0 else 1 - cold) if s.aspect else 1
    suit = cover * e * f * a
    if s.steep:
        suit *= np.clip(slope / 25, 0.1, 1)
    regs = s.region.split("/")
    if s.latin_name == "Frangula rupestris":      # GBIF has many coastal records
        regs = list(REG)
    suit *= sum(REG[r] for r in regs)
    suit = np.clip(suit, 0, 1); suit[~land] = 0
    nect = 3 if s.latin_name == "Abies alba" else float(s.nectar_value)   # honeydew rating 3 stands in for nectar
    value = (nect + 0.5 * float(s.pollen_value)) / 4.5
    total += (suit * value * s.abundance).astype("float32")
    b = np.rint(suit * 100).astype("uint8"); b[~land] = 255
    save(b, OUT / (s.latin_name.replace(" ", "_") + ".tif"), s.latin_name)
    q = pts[pts.species == s.latin_name]; oth = pts[pts.species != s.latin_name]
    near = maximum_filter(suit, 5)     # best cell within ~60 m, same for records and background
    v = near[q.r, q.c]
    stat.append(dict(latin_name=s.latin_name, value=round(value, 2), abundance=s.abundance, n_gbif=len(q),
        altitude_basis=s.altitude_basis, pct_points_suitable=round((v >= .1).mean() * 100) if len(q) else "",
        pct_land_suitable=round((near[land] >= .1).mean() * 100), auc_vs_land=round(auc(v, near[bg]), 2) if len(q) else "",
        auc_vs_other_records=round(auc(v, near[oth.r, oth.c]), 2) if len(q) else ""))
st = pd.DataFrame(stat); st.to_csv(PRO / "validation_gbif.csv", index=False, encoding="utf-8-sig")
print(st.to_string())
top = np.percentile(total[land], 99.5)
score = np.clip(total / top * 100, 0, 100)
sc = np.rint(score).astype("uint8"); sc[~land] = 255
save(sc, PRO / "forage_potential.tif", "Forage potential 0-100")
print("score percentiles", np.percentile(sc[land], [5, 20, 40, 50, 60, 80, 95]), "land km2", land.sum() * 9e-4)
mun = gpd.read_file(GPKG, layer="municipalities"); ids = gdal.GetDriverByName("MEM").Create("", nx, ny, 1, gdal.GDT_Byte)
ids.SetGeoTransform(gt); ids.SetProjection(prj)
for i, n in enumerate(mun.name):
    src = ogr.Open(str(GPKG)); ly = src.GetLayerByName("municipalities"); ly.SetAttributeFilter(f"name = '{n}'")
    gdal.RasterizeLayer(ids, [1], ly, burn_values=[i + 1])
idm = ids.ReadAsArray()
mun["forage_mean"] = [round(float(score[(idm == i + 1) & land].mean()), 1) for i in range(len(mun))]
mun["land_km2"] = [round(float(((idm == i + 1) & land).sum() * 9e-4)) for i in range(len(mun))]
mun.to_file(GPKG, layer="municipalities", driver="GPKG")
print(mun[["name", "region", "area_km2", "land_km2", "forage_mean"]].sort_values("forage_mean", ascending=False).to_string())
for lo, hi in ((0, 300), (300, 600), (600, 900), (900, 1200), (1200, 1500), (1500, 1800), (1800, 2600)):
    m = land & (el >= lo) & (el < hi); print(lo, hi, round(m.sum() * 9e-4), round(float(score[m].mean()), 1))
