"""Phase 8: light data files for the web app in docs/data2. Run with QGIS Python."""
from pathlib import Path
import csv, json
import numpy as np, pandas as pd, geopandas as gpd
from osgeo import gdal, ogr, osr
from scipy.signal import fftconvolve
gdal.UseExceptions()
ROOT = Path(__file__).resolve().parents[1]; PRO = ROOT / "data/processed"; OUT = ROOT / "docs/data2"; OUT.mkdir(parents=True, exist_ok=True)
GPKG = PRO / "honey_forage.gpkg"; MONTHS = range(4, 13)
COL = [(255, 255, 212), (217, 240, 163), (120, 198, 121), (35, 132, 67), (0, 69, 41)]; LIM = [20, 35, 50, 65]
mun = gpd.read_file(GPKG, layer="municipalities")
x0, y0, x1, y1 = mun.to_crs(3857).total_bounds; pad = 1000
x0, y0 = np.floor((x0 - pad) / 1000) * 1000, np.floor((y0 - pad) / 1000) * 1000; x1, y1 = np.ceil((x1 + pad) / 1000) * 1000, np.ceil((y1 + pad) / 1000) * 1000
mun.to_crs(3857).to_file(OUT / "_m.gpkg", driver="GPKG")
def warp(src, px, alg): return gdal.Warp("", src, format="MEM", dstSRS="EPSG:3857", outputBounds=(x0, y0, x1, y1), xRes=px, yRes=px, resampleAlg=alg, dstNodata=255)
def land(px):
    w, h = int((x1 - x0) / px), int((y1 - y0) / px); d = gdal.GetDriverByName("MEM").Create("", w, h, 1, gdal.GDT_Byte); d.SetGeoTransform((x0, px, 0, y1, 0, -px))
    s = osr.SpatialReference(); s.ImportFromEPSG(3857); d.SetProjection(s.ExportToWkt()); v = ogr.Open(str(OUT / "_m.gpkg")); gdal.RasterizeLayer(d, [1], v.GetLayer(0), burn_values=[1]); return d.ReadAsArray().astype(bool)
def png(path, bands, table=None):
    h, w = bands[0].shape; d = gdal.GetDriverByName("MEM").Create("", w, h, len(bands), gdal.GDT_Byte)
    for i, b in enumerate(bands): d.GetRasterBand(i + 1).WriteArray(b.astype("uint8"))
    if table:
        ct = gdal.ColorTable(); [ct.SetColorEntry(i, c) for i, c in enumerate(table)]; d.GetRasterBand(1).SetColorTable(ct); d.GetRasterBand(1).SetColorInterpretation(gdal.GCI_PaletteIndex)
    gdal.GetDriverByName("PNG").CreateCopy(str(path), d, options=["ZLEVEL=9"]); Path(str(path) + ".aux.xml").unlink(missing_ok=True)
# month overlays, 5 classes, 250 m
l250, l1k = land(250), land(1000); grid = []
for m in MONTHS:
    src = str(PRO / f"forage3km_{m:02d}.tif")
    a = warp(src, 250, "average").ReadAsArray(); c = np.where((a == 255) | ~l250, 0, np.digitize(a, LIM) + 1)
    png(OUT / f"m{m:02d}.png", [c], [(0, 0, 0, 0)] + [k + (255,) for k in COL])
    g = warp(src, 1000, "average").ReadAsArray(); grid.append(np.where(l1k, g, 255))
# species within 3 km: at least 10% of the land has suitability 30 or more
sp = list(csv.DictReader(open(PRO / "species.csv", encoding="utf-8-sig"))); fl = {r["latin_name"]: r for r in csv.DictReader(open(PRO / "flowering.csv", encoding="utf-8-sig"))}
fp = gdal.Warp("", str(PRO / "forage_potential.tif"), format="MEM", xRes=300, yRes=300, resampleAlg="near"); ok = (fp.ReadAsArray() != 255).astype("float32")
r = 10; Y, X = np.ogrid[-r:r + 1, -r:r + 1]; disk = (Y ** 2 + X ** 2 <= r * r).astype("float32"); den = np.maximum(fftconvolve(ok, disk, "same"), 1)
bits = np.zeros(l1k.shape, "uint32"); meta = []
for k, s in enumerate(sp):
    f = PRO / "suitability" / (s["latin_name"].replace(" ", "_") + ".tif")
    if not f.exists(): f = next((PRO / "suitability").glob(s["latin_name"].replace(" ", "_").lower() + "*.tif"))
    ds = gdal.Open(str(f)); a = ds.ReadAsArray(); good = ((a != 255) & (a >= 30)).astype("float32")
    t = gdal.GetDriverByName("MEM").CreateCopy("", ds); q = gdal.GetDriverByName("MEM").Create("", ds.RasterXSize, ds.RasterYSize, 1, gdal.GDT_Float32); q.SetGeoTransform(ds.GetGeoTransform()); q.SetProjection(ds.GetProjection()); q.GetRasterBand(1).WriteArray(good)
    c = gdal.Warp("", q, format="MEM", xRes=300, yRes=300, resampleAlg="average"); share = fftconvolve(c.ReadAsArray()[:ok.shape[0], :ok.shape[1]] * ok, disk, "same") / den
    c.GetRasterBand(1).WriteArray(share.astype("float32")); s1 = gdal.Warp("", c, format="MEM", dstSRS="EPSG:3857", outputBounds=(x0, y0, x1, y1), xRes=1000, yRes=1000, resampleAlg="bilinear").ReadAsArray()
    hit = (s1 >= .10) & l1k; bits |= hit.astype("uint32") << k
    fr = fl[s["latin_name"]]; meta.append(dict(n=s["local_name"].split(" (")[0] + (" (medljika)" if s["latin_name"] == "Abies alba" else ""), l=s["latin_name"], a=int(fr["start_month"]), b=int(fr["end_month"]), v=int(s["nectar_value"]) if s["nectar_value"].isdigit() else 3))
    print(s["latin_name"], f"{hit.sum() / l1k.sum():.0%}")
zero = np.zeros_like(grid[0])
png(OUT / "grid.png", [np.vstack([grid[i], grid[i + 3], grid[i + 6], bits >> 8 * i & 255]) for i in range(3)])   # April-June, July-September, October-December, plants
# vectors
r5 = lambda v: round(float(v), 4)
mp = gpd.read_file(GPKG, layer="forage_pressure"); mp["geometry"] = mp.geometry.simplify_coverage(120) if hasattr(mp.geometry, "simplify_coverage") else mp.simplify(120)
w = mp[["name", "hives", "rel_pressure", "geometry"]].to_crs(4326); w.to_file(OUT / "municipalities.geojson", driver="GeoJSON", COORDINATE_PRECISION=4)
# outline of the country, used by the app to hide everything outside it
cn = mp.geometry.union_all().buffer(0); cn = [list(p.exterior.coords) for p in gpd.GeoSeries([cn], crs=mp.crs).explode().to_crs(4326)]
cn = [[[r5(a), r5(b)] for a, b, *_ in q] for q in cn]; print("country parts", len(cn), sum(map(len, cn)), "points")
json.dump([[q] for q in cn], open(OUT / "country.json", "w", encoding="utf8"), separators=(",", ":"))
st = gpd.read_file(GPKG, layer="apiary_sites"); st = st[st.site_id <= 40].to_crs(4326); ml = [f"forage_{m:02d}" for m in MONTHS]
json.dump([dict(id=int(s.site_id), p=s.nearest_place, o=s.municipality, e=int(s.elevation), c=[r5(s.geometry.x), r5(s.geometry.y)], f=[int(s[k]) for k in ml]) for _, s in st.iterrows()], open(OUT / "sites.json", "w", encoding="utf8"), ensure_ascii=False, separators=(",", ":"))
pl = gpd.read_file(PRO / "osm_reference.gpkg", layer="places"); pl = pl[pl.category.isin(["grad", "selo", "zaselak"])].to_crs(4326); pl["o"] = pl.category.map({"grad": 0, "selo": 1, "zaselak": 2}); pl["name"] = pl.name.str.split(" - ").str[0].str.replace("Ċ", "Ć").replace({"Petrovac na Moru": "Petrovac"})  # Montenegrin name only
pl = pl.sort_values(["o", "name"]).drop_duplicates(["name", "municipality"]); mi = sorted(pl.municipality.unique())
json.dump(dict(m=mi, p=[[n, mi.index(o), r5(g.x), r5(g.y), int(k)] for n, o, g, k in zip(pl.name, pl.municipality, pl.geometry, pl.o)]), open(OUT / "places.json", "w", encoding="utf8"), ensure_ascii=False, separators=(",", ":"))
rt = gpd.read_file(GPKG, layer="migration_routes"); rt["geometry"] = rt.simplify(150); rt = rt.to_crs(4326); plans = pd.read_csv(PRO / "migration_plans.csv", encoding="utf-8-sig").set_index("town")
routes = {}
for t, p in plans.iterrows():
    q = rt[rt.town == t].sort_values("leg")
    routes[t] = dict(g=int(p.gain_pct), h=float(p.total_hours), legs=[dict(m=int(x.month), f=x.from_place, t=x.to_place, e=int(x.to_elevation), km=round(x.km), min=int(x.minutes), c=[[r5(a), r5(b)] for a, b, *_ in x.geometry.coords]) for _, x in q.iterrows()])
json.dump(routes, open(OUT / "routes.json", "w", encoding="utf8"), ensure_ascii=False, separators=(",", ":"))
# EPSG:3857 bounds and image corners in lon/lat
k = 180 / 20037508.342789244; lat = lambda y: float(np.degrees(2 * np.arctan(np.exp(y / 6378137)) - np.pi / 2)); W, N, E, S = x0 * k, lat(y1), x1 * k, lat(y0)
json.dump(dict(bounds3857=[x0, y0, x1, y1], gridPx=1000, gridW=l1k.shape[1], gridH=l1k.shape[0], corners=[[W, N], [E, N], [E, S], [W, S]], species=meta), open(OUT / "meta.json", "w", encoding="utf8"), ensure_ascii=False)
(OUT / "_m.gpkg").unlink()
for f in sorted(OUT.iterdir()): print(f.name, round(f.stat().st_size / 1024), "KB")
