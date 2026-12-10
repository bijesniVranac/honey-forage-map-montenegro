"""Phase 8b: extra layers for the web app (roads, parks, hives, plant records, colour surfaces). Run with QGIS Python after 16_web_data.py."""
from pathlib import Path
import json
import numpy as np, geopandas as gpd
from shapely.geometry import MultiLineString
from shapely.ops import linemerge
from osgeo import gdal
gdal.UseExceptions()
ROOT = Path(__file__).resolve().parents[1]; PRO = ROOT / "data/processed"; OUT = ROOT / "docs/data2"; GPKG = PRO / "honey_forage.gpkg"
meta = json.load(open(OUT / "meta.json", encoding="utf8")); x0, y0, x1, y1 = meta["bounds3857"]
def dump(name, o): (OUT / name).write_text(json.dumps(o, ensure_ascii=False, separators=(",", ":")), encoding="utf8"); print(name, (OUT / name).stat().st_size // 1024, "KB")
# roads: one merged geometry per category, simplified
r = gpd.read_file(PRO / "osm_reference.gpkg", layer="roads")
def road(cat, tol):
    g = r[r.category.str.startswith(str(cat))].geometry; parts = [p for x in g for p in (x.geoms if x.geom_type == "MultiLineString" else [x])]
    m = linemerge(MultiLineString(parts)); s = gpd.GeoSeries([m], crs=r.crs).explode().simplify(tol).to_crs(4326)
    c = [[[round(a, 4), round(b, 4)] for a, b, *_ in l.coords] for l in s]
    return dict(type="Feature", properties=dict(k=cat), geometry=dict(type="MultiLineString", coordinates=c))
dump("roads_main.geojson", dict(type="FeatureCollection", features=[road(3, 25), road(2, 25), road(1, 25)]))
dump("roads_local.geojson", dict(type="FeatureCollection", features=[road(4, 30)]))
# national parks
mun = gpd.read_file(GPKG, layer="municipalities").to_crs(32634)
p = gpd.read_file(ROOT / "data/raw/osm/site_layers.gpkg", layer="protected").to_crs(32634); p = p[p.name.fillna("").str.startswith("Nacionalni park")]
p = p[["name", "geometry"]].dissolve("name").reset_index(); print(list(p.name)); p["geometry"] = p.make_valid().intersection(mun.union_all()).simplify(100)
(OUT / "parks.geojson").unlink(missing_ok=True); p.to_crs(4326).to_file(OUT / "parks.geojson", driver="GeoJSON", COORDINATE_PRECISION=4); (OUT / "parks.geojson").stat()
# hives: a label point per municipality
h = gpd.read_file(GPKG, layer="forage_pressure").to_crs(32634); pt = h.representative_point().to_crs(4326)
dump("hives.json", [[n, int(v), round(g.x, 4), round(g.y, 4)] for n, v, g in zip(h.name, h.hives, pt)])
# GBIF records of the key species, by position in meta.json
g = gpd.read_file(GPKG, layer="gbif_key_species"); ix = {s["l"]: i for i, s in enumerate(meta["species"])}
f = sorted({(ix[s], round(a, 4), round(b, 4)) for s, a, b in zip(g.species, g.lon, g.lat)}); print(len(g), "records,", len(f), "points"); dump("finds.json", f)
# more roads, fetched by the app only when switched on
dump("roads_street.geojson", dict(type="FeatureCollection", features=[road(5, 15), road(6, 15)]))
dump("roads_track.geojson", dict(type="FeatureCollection", features=[road(7, 25)]))
SITE = ROOT / "data/raw/osm/site_layers.gpkg"
q = gpd.read_file(SITE, layer="railways").to_crs(32634); q = q[q.intersects(mun.union_all())]
parts = [p for x in q.geometry for p in (x.geoms if x.geom_type == "MultiLineString" else [x])]
s = gpd.GeoSeries([linemerge(MultiLineString(parts))], crs=32634).explode().simplify(20).to_crs(4326)
dump("rail.geojson", dict(type="Feature", properties={}, geometry=dict(type="MultiLineString", coordinates=[[[round(a, 4), round(b, 4)] for a, b, *_ in l.coords] for l in s])))
# springs, fountains, wells: [lon, lat]
q = gpd.read_file(SITE, layer="springs").to_crs(32634); q = q[q.within(mun.union_all())].to_crs(4326)
dump("springs.json", sorted({(round(a.x, 4), round(a.y, 4)) for a in q.geometry}))
# other named places: 3 = part of a town, 4 = locality
q = gpd.read_file(PRO / "osm_reference.gpkg", layer="places"); q = q[q.category.isin(["gradsko naselje", "lokalitet"]) & q.name.str.contains(r"[^\W\d_]")].to_crs(4326)
dump("places2.json", [[n, round(g.x, 4), round(g.y, 4), 3 if c == "gradsko naselje" else 4] for n, g, c in zip(q.name, q.geometry, q.category)])
# the sites that are best in one month only
q = gpd.read_file(GPKG, layer="apiary_sites"); q = q[q.site_id > 40].to_crs(4326)
dump("sites2.json", [dict(id=int(x.site_id), p=x.nearest_place, o=x.municipality, e=int(x.elevation), m=int(x.picked_for.split()[1]), c=[round(x.geometry.x, 4), round(x.geometry.y, 4)]) for _, x in q.iterrows()])
# colour surfaces, 250 m, most common class
ref = gdal.Open(str(PRO / "forage_potential.tif")); pot = ref.ReadAsArray(); land = pot != 255
read = lambda n: gdal.Open(str(PRO / n)).ReadAsArray()
def surface(name, c, colours):
    c = np.where(land, c, 0).astype("uint8")
    d = gdal.GetDriverByName("MEM").Create("", ref.RasterXSize, ref.RasterYSize, 1, gdal.GDT_Byte); d.SetGeoTransform(ref.GetGeoTransform()); d.SetProjection(ref.GetProjection()); d.GetRasterBand(1).WriteArray(c); d.GetRasterBand(1).SetNoDataValue(0)
    w = gdal.Warp("", d, format="MEM", dstSRS="EPSG:3857", outputBounds=(x0, y0, x1, y1), xRes=250, yRes=250, resampleAlg="mode", dstNodata=0)
    t = gdal.ColorTable(); t.SetColorEntry(0, (0, 0, 0, 0)); [t.SetColorEntry(i + 1, tuple(bytes.fromhex(x)) + (255,)) for i, x in enumerate(colours)]
    b = w.GetRasterBand(1); b.DeleteNoDataValue(); b.SetColorTable(t); b.SetColorInterpretation(gdal.GCI_PaletteIndex)
    gdal.GetDriverByName("PNG").CreateCopy(str(OUT / name), w, options=["ZLEVEL=9"]); Path(str(OUT / name) + ".aux.xml").unlink(missing_ok=True); print(name, (OUT / name).stat().st_size // 1024, "KB", np.bincount(w.ReadAsArray().ravel()))
surface("season.png", np.digitize(pot, [20, 35, 50, 65]) + 1, ["ffffd4", "d9f0a3", "78c679", "238443", "004529"])
v = read("best_month.tif"); surface("best.png", np.where(v == 255, 0, v.astype(int) - 3), ["fde725", "90d743", "35b779", "21918c", "31688e", "443983", "440154"])   # April .. October
v = read("apiary_score.tif"); surface("score.png", np.where(v == 255, 0, np.where(v == 0, 1, np.digitize(v, [40, 60, 75]) + 2)), ["bdbdbd", "ffffcc", "a1dab4", "41b6c4", "225ea8"])
surface("elevation.png", np.digitize(read("elevation.tif"), [200, 600, 1000, 1400, 1800]) + 1, ["ffffb2", "fed98e", "fe9929", "d95f0e", "993404", "4d1a02"])
sl = read("slope.tif"); surface("slope.png", np.digitize(sl, [5, 15, 25, 35]) + 1, ["feebe2", "fbb4b9", "f768a1", "c51b8a", "7a0177"])
asp = read("aspect.tif"); surface("aspect.png", np.where(sl < 5, 1, (np.floor(((asp + 45) % 360) / 90)).astype(int) + 2), ["d9d9d9", "4575b4", "fee090", "d73027", "fdae61"])  # flat, N, E, S, W
fr = read("cover_frac.tif").astype(int)   # tree shrub grass crop built bare water wetland moss conifer broadleaf mixed open
k = [fr[9], fr[10], fr[11] + fr[12], fr[1], fr[2] + fr[8], fr[3], fr[4], fr[5], fr[6] + fr[7]]
surface("cover.png", np.argmax(np.stack(k), 0) + 1, ["00441b", "41ab5d", "a6dba0", "c7a22b", "f7f39a", "e78ac3", "d7301f", "bdbdbd", "2b7bba"])
