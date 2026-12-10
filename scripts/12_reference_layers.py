"""Orientation layers for the QGIS project: all named places and all drivable roads by category. Run with QGIS Python.

Source: OpenStreetMap (Geofabrik Montenegro extract, ODbL). Output: data/processed/osm_reference.gpkg (places, roads).
"""
from pathlib import Path
import geopandas as gpd, pandas as pd
from osgeo import gdal
gdal.UseExceptions(); gdal.SetConfigOption("OSM_USE_CUSTOM_INDEXING", "NO")
ROOT = Path(__file__).resolve().parents[1]
PBF, SITE = ROOT / "data/raw/osm/montenegro.osm.pbf", ROOT / "data/raw/osm/site_layers.gpkg"
OUT, TMP = ROOT / "data/processed/osm_reference.gpkg", ROOT / "data/raw/osm/places_all.gpkg"
OUT.unlink(missing_ok=True); TMP.unlink(missing_ok=True)
KIND = {"city": "grad", "town": "grad", "village": "selo", "hamlet": "zaselak", "isolated_dwelling": "zaselak",
        "suburb": "gradsko naselje", "neighbourhood": "gradsko naselje", "quarter": "gradsko naselje", "locality": "lokalitet"}
L = "','".join(KIND)
for i, t in enumerate(("points", "multipolygons")):
    gdal.VectorTranslate(str(TMP), str(PBF), format="GPKG", layerName=t, dstSRS="EPSG:32634", accessMode="update" if i else None, skipFailures=True,
                         SQLStatement=f"SELECT osm_id, name, place, other_tags FROM {t} WHERE place IN ('{L}')")
tag = lambda s, k: s.str.extract(f'"{k}"=>"([^"]*)"')[0]
mun = gpd.read_file(ROOT / "data/processed/honey_forage.gpkg", layer="municipalities")[["name", "geometry"]].rename(columns={"name": "municipality"})

pts, pol = gpd.read_file(TMP, layer="points"), gpd.read_file(TMP, layer="multipolygons")
print("points", len(pts), pts.place.value_counts().to_dict(), "polygons", len(pol))
pol["geometry"] = pol.representative_point()
have = set(zip(pts.name, pts.place))
p = pd.concat([pts, pol[[(n, k) not in have for n, k in zip(pol.name, pol.place)]]], ignore_index=True)
t = p.other_tags.fillna("")
CYR = dict(zip("абвгдђежзијклљмнњопрстћуфхцчџшАБВГДЂЕЖЗИЈКЛЉМНЊОПРСТЋУФХЦЧЏШ",
    "a b v g d đ e ž z i j k l lj m n nj o p r s t ć u f h c č dž š A B V G D Đ E Ž Z I J K L Lj M N Nj O P R S T Ć U F H C Č Dž Š".split()))
latin = tag(t, "name:cnr-Latn").fillna(tag(t, "name:sr-Latn"))
iscyr = p.name.fillna("").str.contains("[а-яА-Яђјљњћџ]")
p["name"] = [l if c and isinstance(l, str) else "".join(CYR.get(ch, ch) for ch in n) if c else n for n, l, c in zip(p.name, latin, iscyr)]
p["name"] = p.name.replace({"Petrovac na Moru": "Petrovac", "Petrovac na moru": "Petrovac", "Ulcinj - Ulqin": "Ulcinj"})   # local names, requested by the user
p["category"] = p.place.map(KIND); p["population"] = pd.to_numeric(tag(t, "population"), errors="coerce")
p = p[p.name.notna()][["osm_id", "name", "place", "category", "population", "geometry"]]
p = p.set_crs(32634, allow_override=True).sjoin(mun, predicate="within").drop(columns="index_right")
p = p[~((p.category == "grad") & p.duplicated(["name", "category", "municipality"]))]
p.to_file(OUT, layer="places", driver="GPKG", mode="w"); print("places", len(p), p.category.value_counts().to_dict(), "from cyrillic", int(iscyr.sum()))

r = gpd.read_file(SITE, layer="roads"); t = r.other_tags.fillna("")
base = r.highway.str.replace("_link", "")
CAT = {"motorway": "1 auto-put", "trunk": "2 magistralni put", "primary": "2 magistralni put", "secondary": "3 regionalni put", "tertiary": "4 lokalni put",
       "unclassified": "4 lokalni put", "road": "4 lokalni put", "residential": "5 ulica ili seoski put", "living_street": "5 ulica ili seoski put",
       "service": "6 prilazni put", "track": "7 makadam i kolski put"}
r["category"] = base.map(CAT); r["surface"] = tag(t, "surface"); r["tracktype"] = tag(t, "tracktype"); r["ref"] = tag(t, "ref"); r["access"] = tag(t, "access")
r["maxspeed"] = pd.to_numeric(tag(t, "maxspeed"), errors="coerce"); r["oneway"] = tag(t, "oneway")
r = r.drop(columns="other_tags"); r["length_km"] = (r.length / 1000).round(3)
inside = r.intersects(mun.union_all()); r = r[inside]
r.to_file(OUT, layer="roads", driver="GPKG", mode="w"); print(r.groupby("category").length_km.agg(["count", "sum"]).round().to_string())
