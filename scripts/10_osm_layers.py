"""Phase 4: pull the OSM layers needed for apiary siting into data/raw/osm/site_layers.gpkg. Run with QGIS Python.

Source: data/raw/osm/montenegro.osm.pbf (download.geofabrik.de/europe/montenegro, ODbL).
"""
from pathlib import Path
from osgeo import gdal
gdal.UseExceptions()
gdal.SetConfigOption("OSM_USE_CUSTOM_INDEXING", "NO")
ROOT = Path(__file__).resolve().parents[1]
PBF = str(ROOT / "data/raw/osm/montenegro.osm.pbf")
OUT = ROOT / "data/raw/osm/site_layers.gpkg"
OUT.unlink(missing_ok=True)
tag = lambda k, *v: "(" + " OR ".join(f"other_tags LIKE '%\"{k}\"=>\"{x}\"%'" for x in v) + ")"
DRIVE = "('motorway','trunk','primary','secondary','tertiary','unclassified','residential','service','track','living_street','motorway_link','trunk_link','primary_link','secondary_link','tertiary_link','road')"
Q = {
 "roads": ("lines", f"SELECT osm_id, name, highway, other_tags FROM lines WHERE highway IN {DRIVE}"),
 "railways": ("lines", "SELECT osm_id, name FROM lines WHERE railway IN ('rail','narrow_gauge')"),
 "streams": ("lines", "SELECT osm_id, name, waterway, other_tags FROM lines WHERE waterway IN ('river','stream','canal')"),
 "lakes": ("multipolygons", "SELECT osm_id, name, natural, other_tags FROM multipolygons WHERE natural = 'water'"),
 "springs": ("points", f"SELECT osm_id, name, other_tags FROM points WHERE {tag('natural', 'spring')} OR {tag('amenity', 'drinking_water')} OR {tag('man_made', 'water_well')}"),
 "places": ("points", "SELECT osm_id, name, place, other_tags FROM points WHERE place IN ('city','town','village','hamlet','suburb')"),
 "built": ("multipolygons", "SELECT osm_id, name, landuse FROM multipolygons WHERE landuse IN ('residential','industrial','commercial','retail','military','quarry','landfill')"),
 "tourism_pt": ("points", f"SELECT osm_id, name, other_tags FROM points WHERE {tag('tourism', 'hotel', 'motel', 'guest_house', 'hostel', 'apartment', 'camp_site', 'resort', 'chalet')}"),
 "tourism_pg": ("multipolygons", "SELECT osm_id, name, tourism FROM multipolygons WHERE tourism IN ('hotel','motel','guest_house','hostel','apartment','camp_site','resort','chalet')"),
 "aerodromes": ("multipolygons", "SELECT osm_id, name FROM multipolygons WHERE aeroway = 'aerodrome'"),
 "protected": ("multipolygons", "SELECT osm_id, name, boundary, leisure, other_tags FROM multipolygons WHERE boundary IN ('national_park','protected_area') OR leisure = 'nature_reserve'"),
}
for i, (name, (layer, sql)) in enumerate(Q.items()):
    gdal.VectorTranslate(str(OUT), PBF, format="GPKG", SQLStatement=sql, layerName=name, dstSRS="EPSG:32634",
                         accessMode="update" if i else None, geometryType="PROMOTE_TO_MULTI" if layer != "points" else None, skipFailures=True)
    ds = gdal.OpenEx(str(OUT)); print(name, ds.GetLayerByName(name).GetFeatureCount()); ds = None
ds = gdal.OpenEx(str(OUT))
for f in ds.GetLayerByName("protected"):
    print(f["name"], f["boundary"], f["leisure"], round(f.GetGeometryRef().Area() / 1e6, 1), (f["other_tags"] or "")[:110])
for f in ds.GetLayerByName("aerodromes"):
    print("aerodrome", f["name"])
