"""Download Phase 2 inputs into data/raw (about 460 MB). Safe to rerun: finished files are skipped.

Usage: python scripts/04_download_data.py          download everything
       python scripts/04_download_data.py --check  only test that the sources answer
"""
import csv, json, sys, time, urllib.parse, urllib.request
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
CHECK = "--check" in sys.argv
UA = {"User-Agent": "honey-gis-download/1.0"}
DEM = ["N41_00_E019", "N41_00_E020", "N42_00_E018", "N42_00_E019", "N42_00_E020", "N43_00_E018", "N43_00_E019", "N43_00_E020"]
OVERPASS = "https://overpass-api.de/api/interpreter"
Q = '[out:json][timeout:180];area["ISO3166-1"="ME"]->.a;relation(area.a)["boundary"="administrative"]["admin_level"="6"];out geom;'
FILES = [(f"https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_{t}_00_DEM/Copernicus_DSM_COG_10_{t}_00_DEM.tif",
          RAW / "dem" / f"{t}.tif") for t in DEM]
FILES += [(f"https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/ESA_WorldCover_10m_2021_v200_{t}_Map.tif",
           RAW / "worldcover" / f"{t}.tif") for t in ("N39E018", "N42E018")]


SYN = {"Epilobium angustifolium": "Chamaenerion angustifolium"}  # GBIF uses the newer name


def get(url, data=None, method=None):
    return urllib.request.urlopen(urllib.request.Request(url, data=data, headers=UA, method=method), timeout=240)


def fetch(url, dest):
    if CHECK:
        with get(url, method="HEAD") as r:
            print("ok", r.headers["Content-Length"], dest.name)
        return
    if dest.exists():
        print("already have", dest.name)
        return
    dest.parent.mkdir(parents=True, exist_ok=True)
    part = dest.with_suffix(".part")
    with get(url) as r, part.open("wb") as f:
        total, done = int(r.headers["Content-Length"]), 0
        while chunk := r.read(1 << 20):
            f.write(chunk)
            done += len(chunk)
            print(f"\r{dest.name}: {done / 1e6:.0f}/{total / 1e6:.0f} MB", end="", flush=True)
    print()
    if done != total:
        raise RuntimeError(f"{dest.name} is incomplete, run the script again")
    part.replace(dest)


def municipalities():
    dest = RAW / "osm" / "municipalities_overpass.json"
    if dest.exists():
        print("already have", dest.name)
        return
    q = Q.replace("out geom;", "out tags;") if CHECK else Q
    for attempt in range(4):        # the public server is often busy
        try:
            d = json.load(get(OVERPASS, urllib.parse.urlencode({"data": q}).encode()))
            break
        except Exception as e:
            print("Overpass busy, waiting:", e)
            if attempt == 3:
                raise
            time.sleep(10 * (attempt + 1))
    print("OSM municipalities:", len(d["elements"]))
    if len(d["elements"]) != 25:
        raise RuntimeError("expected 25 municipalities")
    if not CHECK:
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(json.dumps(d), encoding="utf-8")


def gbif():
    dest = RAW / "gbif" / "gbif_key_species.csv"
    if dest.exists():
        print("already have", dest.name)
        return
    names = [r["latin_name"] for r in csv.DictReader((ROOT / "data/processed/species.csv").open(encoding="utf-8-sig"))]
    rows = []
    for name in names:
        m = json.load(get("https://api.gbif.org/v1/species/match?" + urllib.parse.urlencode({"name": SYN.get(name, name), "kingdom": "Plantae"})))
        if m.get("rank") != "SPECIES":
            raise RuntimeError(f"GBIF has no species match for {name}")
        key, off, n = m.get("acceptedUsageKey") or m["usageKey"], 0, 0
        while True:
            p = dict(country="ME", hasCoordinate="true", hasGeospatialIssue="false", taxonKey=key,
                     limit=0 if CHECK else 300, offset=off)
            d = json.load(get("https://api.gbif.org/v1/occurrence/search?" + urllib.parse.urlencode(p)))
            for o in d["results"]:
                rows.append([name, o["decimalLongitude"], o["decimalLatitude"], o.get("coordinateUncertaintyInMeters", ""),
                             o.get("eventDate", ""), o.get("datasetKey", ""), o.get("license", ""), o["key"]])
            n, off = d["count"], off + 300
            if CHECK or d["endOfRecords"]:
                break
            time.sleep(0.3)
        print(f"GBIF {name}: {n} (match {m.get('matchType')}, {m.get('rank')})")
    if not CHECK:
        dest.parent.mkdir(parents=True, exist_ok=True)
        with dest.open("w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["species", "lon", "lat", "uncertainty_m", "event_date", "dataset_key", "license", "gbif_id"])
            w.writerows(rows)


SOURCES = f"""# Data sources (downloaded {date.today()})

| Data | Source | Licence |
|---|---|---|
| Copernicus DEM GLO-30 | copernicus-dem-30m.s3.amazonaws.com | Copernicus DEM licence, attribution to ESA / Airbus |
| ESA WorldCover 10 m 2021 v200 | esa-worldcover.org | CC BY 4.0 |
| Forest type 2019, 100 m (CGLS-LC100) | zenodo.org/records/3939050, via scripts/05_forest_type.py | CC BY 4.0 |
| Municipalities (25) | OpenStreetMap via Overpass API | ODbL 1.0 |
| Species occurrences | GBIF.org occurrence search API | per record, see the licence column |
| Honey plants | Beloica, J. i Medarević, M. (ur.) (2023). Atlas medonosnih biljaka Crne Gore. Ministarstvo poljoprivrede, šumarstva i vodoprivrede Crne Gore. | facts cited, text and photos not reproduced |
"""
failed = []
jobs = [(municipalities, ()), (gbif, ())] + [(fetch, f) for f in FILES]
for fn, args in jobs:
    try:
        fn(*args)
    except Exception as e:
        failed.append(args[1].name if args else fn.__name__)
        print("FAILED", failed[-1], e)
if not CHECK:
    (RAW / "SOURCES.md").write_text(SOURCES, encoding="utf-8")
print("FAILED: " + ", ".join(failed) + " - run the script again" if failed else "ALL DONE")
