"""Put the apiaries and farms that beekeepers submit through the Google Form on the web map.

Usage:
    python scripts/18_apiary_submissions.py [path/to/form_responses.csv] [--offline]

Plain Python 3, no QGIS needed. Without a path it takes the newest CSV in
data/raw/forms/ (Google Forms: Responses -> ⋮ -> Download responses (.csv), or
in the linked sheet File -> Download -> CSV). The form is described in
methods/google_form.md.

For every answer it:
  1. skips it without the consent box;
  2. finds the location: coordinates or a Google Maps link from the form, else
     the village through Nominatim (OpenStreetMap; 1 request a second, as its
     usage policy asks), marked as approximate;
  3. keeps it only if the point is inside Montenegro;
  4. applies the beekeeper's choice: exact, approximate (snapped to a 0.01°
     grid, about 1 km) or not shown at all;
  5. flags possible duplicates (same phone, or a similar name within 1 km);
  6. keeps the private review table data/raw/forms/pcelinjaci_pregled.csv
     (not published) where you set status to provjereno or odbijeno and can
     correct lon/lat by hand; the script keeps these edits on the next run;
  7. writes the public layer docs/data2/apiaries.json and a report
     data/raw/forms/izvjestaj_<date>.md.
The contact e-mail is never written anywhere.
"""
import csv
import datetime as dt
import difflib
import json
import math
import re
import sys
import time
import unicodedata
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FORMS = ROOT / "data" / "raw" / "forms"
REVIEW = FORMS / "pcelinjaci_pregled.csv"
OUT = ROOT / "docs" / "data2" / "apiaries.json"
COUNTRY = ROOT / "docs" / "data2" / "country.json"
MUNS = ROOT / "docs" / "data2" / "municipalities.geojson"
USER_AGENT = "honey-forage-map-update/1.0"
GRID = 0.01          # approximate locations are snapped to this grid (degrees)
DUP_KM, DUP_NAME = 1.0, 0.85

FIELDS = ["id", "poslato", "status", "naziv", "vrsta", "mjesto", "opstina", "lon", "lat", "lokacija_iz",
          "prikaz", "kosnica", "drzanje", "mjeseci", "proizvodi", "prodaja", "telefon", "web",
          "duplikat_od", "napomena"]
# question -> column, matched on the start of the header with case and accents ignored
QUESTIONS = {
    "timestamp": ["timestamp", "vremenska oznaka", "временска ознака", "zeitstempel", "marca temporal"],
    "name": ["naziv"], "kind": ["vrsta"], "location": ["lokacija na mapi"], "place": ["mjesto"],
    "mun": ["opstina"], "hives": ["broj kosnica"], "keeping": ["nacin drzanja"], "months": ["mjeseci"],
    "products": ["proizvodi"], "sale": ["prodaja"], "phone": ["telefon"], "web": ["web"],
    "show": ["prikaz na karti"],
}
# the three separate consents of the form (Zakon o zaštiti podataka o ličnosti, članovi 8, 9 i 50);
# an answer counts only if every one of them is ticked. The single "Saglasnost" of the first version
# of the form did not cover storage outside Montenegro, so such answers are skipped.
CONSENTS = ["saglasnost za objavu", "saglasnost za cuvanje van crne gore", "potvrda"]
MONTHS = ["januar", "februar", "mart", "april", "maj", "jun", "jul", "avgust", "septembar",
          "oktobar", "novembar", "decembar"]


def plain(s):
    s = unicodedata.normalize("NFKD", (s or "").lower().replace("đ", "dj"))
    return "".join(c for c in s if not unicodedata.combining(c)).strip()


def column_map(header):
    cols = {}
    for key, starts in QUESTIONS.items():
        cols[key] = next((h for h in header if any(plain(h).startswith(s) for s in starts)
                          and h not in cols.values()), None)
    cols = {k: v for k, v in cols.items() if v}
    found = [next((h for h in header if plain(h).startswith(c)), None) for c in CONSENTS]
    cols["_consent"] = found if all(found) else []
    return cols


def km(a, b):
    lon1, lat1, lon2, lat2 = map(math.radians, (*a, *b))
    h = math.sin((lat2 - lat1) / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2
    return 6371 * 2 * math.asin(math.sqrt(h))


# ------------------------------------------------------------------ geometry
def in_ring(x, y, ring):
    inside, j = False, len(ring) - 1
    for i in range(len(ring)):
        (xi, yi), (xj, yj) = ring[i][:2], ring[j][:2]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
            inside = not inside
        j = i
    return inside


def in_polys(x, y, polys):
    return any(in_ring(x, y, p[0]) and not any(in_ring(x, y, h) for h in p[1:]) for p in polys)


COUNTRY_POLYS = json.load(open(COUNTRY, encoding="utf-8"))
MUN_FEATURES = json.load(open(MUNS, encoding="utf-8"))["features"]


def in_mne(lon, lat):
    return in_polys(lon, lat, COUNTRY_POLYS)


def municipality_at(lon, lat):
    for f in MUN_FEATURES:
        g = f["geometry"]
        if in_polys(lon, lat, [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]):
            return f["properties"]["name"]
    return ""


# ------------------------------------------------------------------ location
COORD_PATTERNS = [
    r"!3d(-?\d+\.\d+)!4d(-?\d+\.\d+)",                     # place links: lat, lon
    r"@(-?\d+\.\d+),(-?\d+\.\d+)",                          # map view: lat, lon
    r"[?&](?:q|query|ll|destination)=(-?\d+\.\d+),\s*(-?\d+\.\d+)",
    r"^\s*(-?\d{1,2}[.,]\d+)\s*[,; ]\s*(-?\d{1,2}[.,]\d+)\s*$",  # "42.7765, 19.4720"
]


def coords_from_text(text, offline):
    text = (text or "").strip()
    if not text:
        return None
    if re.match(r"https?://(maps\.app\.goo\.gl|goo\.gl)/", text) and not offline:
        try:   # a short link: follow it to the full Google Maps address
            req = urllib.request.Request(text, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=15) as r:
                text = r.geturl()
        except Exception:
            return None
    text = urllib.parse.unquote(text)
    for pat in COORD_PATTERNS:
        m = re.search(pat, text)
        if m:
            lat, lon = (float(g.replace(",", ".")) for g in m.groups())
            if not in_mne(lon, lat) and in_mne(lat, lon):
                lat, lon = lon, lat                          # pasted as lon, lat
            return (lon, lat) if in_mne(lon, lat) else None
    return None


_last = [0.0]


def nominatim(query, offline):
    if offline or not query.strip():
        return None
    wait = 1.05 - (time.time() - _last[0])
    if wait > 0:
        time.sleep(wait)
    _last[0] = time.time()
    url = "https://nominatim.openstreetmap.org/search?" + urllib.parse.urlencode(
        {"q": query, "format": "jsonv2", "countrycodes": "me", "limit": 1})
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": USER_AGENT}), timeout=20) as r:
            hits = json.load(r)
    except Exception as e:
        print("  geocoder error:", e)
        return None
    if hits:
        lon, lat = float(hits[0]["lon"]), float(hits[0]["lat"])
        return (lon, lat) if in_mne(lon, lat) else None
    return None


def locate(row, offline):
    """(lon, lat, how) or None."""
    xy = coords_from_text(row["location"], offline)
    if xy:
        return (*xy, "forma")
    xy = nominatim(f"{row['place']}, {row['mun']}, Montenegro", offline)
    return (*xy, "selo (Nominatim), približno") if xy else None


# ------------------------------------------------------------------ parsing
def split_choices(v):
    """Google exports ticked boxes joined by ', ' (an 'Other' answer may contain commas too)."""
    parts = [p.strip() for p in re.split(r";|,\s*(?=[A-ZČĆŠŽĐ])", v or "") if p.strip()]
    return parts


def parse(raw, cols):
    g = lambda k: (raw.get(cols.get(k, ""), "") or "").strip()
    raw = {k: v for k, v in raw.items() if k is not None}
    row = {k: g(k) for k in QUESTIONS}
    row["kind"] = "gazdinstvo" if plain(row["kind"]).startswith("poljo") else "pcelinjak"
    s = plain(row["show"])
    row["show"] = "skriveno" if s.startswith("ne ") else "priblizno" if s.startswith("pribl") else "tacno"
    hv = re.sub(r"\D", "", row["hives"])
    row["hives"] = str(int(hv)) if hv else ""
    k = plain(row["keeping"])
    row["keeping"] = "selidba" if k.startswith("selim") else "stacionarno" if k.startswith("stac") else ""
    m = plain(row["months"])
    nums = [i + 1 for i, name in enumerate(MONTHS) if re.search(r"\b" + name + r"\b", m)]
    row["months"] = "1-12" if "cijele godine" in m or len(nums) == 12 else ",".join(map(str, nums))
    row["products"] = "|".join(split_choices(row["products"]))
    row["sale"] = {"da": "da", "ne": "ne"}.get(plain(row["sale"])[:2], "")
    if row["web"] and not re.match(r"https?://", row["web"]):
        row["web"] = "https://" + row["web"].lstrip("/")
    row["consent"] = all((raw.get(h) or "").strip() for h in cols["_consent"]) if cols["_consent"] else False
    return row


def iso_time(ts):
    """Google Forms timestamps depend on the form's language; store them as ISO."""
    ts = re.sub(r"\s*GMT[+-]?\d*$", "", (ts or "").strip())
    for f in ("%Y/%m/%d %I:%M:%S %p", "%d.%m.%Y. %H:%M:%S", "%d.%m.%Y %H:%M:%S", "%d. %m. %Y. %H:%M:%S",
              "%d. %m. %Y %H:%M:%S", "%m/%d/%Y %H:%M:%S", "%d/%m/%Y %H:%M:%S", "%Y-%m-%d %H:%M:%S", "%Y/%m/%d %H:%M:%S"):
        try:
            return dt.datetime.strptime(ts, f).strftime("%Y-%m-%d %H:%M:%S")
        except ValueError:
            pass
    return ts


def phone_digits(p):
    d = re.sub(r"\D", "", p or "")
    return d[-8:] if len(d) >= 8 else ""


def norm_name(n):
    n = re.sub(r"\b(pcelinjak|pcelarstvo|gazdinstvo|domacinstvo|med|medovi|farma|pg)\b", " ", plain(n))
    return re.sub(r"[^a-z0-9]+", " ", n).strip()


def find_duplicate(rec, others):
    ph, nm = phone_digits(rec["telefon"]), norm_name(rec["naziv"])
    here = (float(rec["lon"]), float(rec["lat"])) if rec["lon"] else None
    for o in others:
        if o["id"] == rec["id"] or o["status"] == "odbijeno" or o["duplikat_od"]:
            continue
        if ph and ph == phone_digits(o["telefon"]):
            return o["id"], "isti telefon"
        if here and o["lon"] and km(here, (float(o["lon"]), float(o["lat"]))) <= DUP_KM:
            r = difflib.SequenceMatcher(None, nm, norm_name(o["naziv"])).ratio()
            if r >= DUP_NAME:
                return o["id"], f"sličan naziv ({r:.2f}) do {DUP_KM:g} km"
    return "", ""


# ------------------------------------------------------------------ store
def read_review():
    if not REVIEW.exists():
        return []
    with open(REVIEW, encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def public_layer(rows):
    out = []
    for r in rows:
        if r["status"] not in ("na_provjeri", "provjereno") or r["prikaz"] == "skriveno" or r["duplikat_od"] or not r["lon"]:
            continue
        lon, lat = float(r["lon"]), float(r["lat"])
        approx = r["prikaz"] == "priblizno" or "približno" in r["lokacija_iz"]
        if r["prikaz"] == "priblizno":
            lon, lat = round(round(lon / GRID) * GRID, 2), round(round(lat / GRID) * GRID, 2)
        item = {"id": r["id"], "n": r["naziv"], "t": r["vrsta"], "c": [round(lon, 5), round(lat, 5)],
                "a": approx, "p": r["mjesto"], "o": r["opstina"], "k": int(r["kosnica"]) if r["kosnica"] else None,
                "h": r["drzanje"], "m": r["mjeseci"], "pr": [x for x in r["proizvodi"].split("|") if x],
                "s": r["prodaja"] == "da", "tel": r["telefon"], "web": r["web"],
                "v": r["status"] == "provjereno", "d": r["poslato"][:10]}
        out.append({k: v for k, v in item.items() if v not in ("", None, [], False) or k in ("id", "n", "c", "v")})
    out.sort(key=lambda x: x["id"])
    return out


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    offline = "--offline" in sys.argv
    src = Path(args[0]) if args else max((p for p in FORMS.glob("*.csv") if p != REVIEW),
                                         key=lambda p: p.stat().st_mtime, default=None)
    if not src or not src.exists():
        sys.exit(f"Nema CSV-a sa odgovorima. Stavi ga u {FORMS} ili navedi putanju.")
    with open(src, encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh)
        cols = column_map(reader.fieldnames or [])
        answers = list(reader)
    missing = [k for k in ("timestamp", "name", "mun", "show") if k not in cols] + ([] if cols["_consent"] else ["saglasnosti"])
    if missing:
        sys.exit(f"U CSV-u nema kolona za: {missing}. Provjeri naslove pitanja (methods/google_form.md).")

    rows = read_review()
    known = {(r["poslato"], plain(r["naziv"])) for r in rows}
    next_no = max([int(r["id"][1:]) for r in rows] + [0]) + 1
    rep = {"new": [], "dup": [], "unlocated": [], "no_consent": 0, "old": 0}
    for raw in answers:
        a = parse(raw, cols)
        when = iso_time(a["timestamp"])
        if (when, plain(a["name"])) in known:
            rep["old"] += 1
            continue
        if not a["consent"] or not a["name"]:
            rep["no_consent"] += 1
            continue
        print("•", a["name"])
        loc = locate(a, offline)
        rec = {"id": f"A{next_no:04d}", "poslato": when, "status": "na_provjeri", "naziv": a["name"],
               "vrsta": a["kind"], "mjesto": a["place"], "opstina": a["mun"],
               "lon": f"{loc[0]:.5f}" if loc else "", "lat": f"{loc[1]:.5f}" if loc else "",
               "lokacija_iz": loc[2] if loc else "nije nađena", "prikaz": a["show"], "kosnica": a["hives"],
               "drzanje": a["keeping"], "mjeseci": a["months"], "proizvodi": a["products"], "prodaja": a["sale"],
               "telefon": a["phone"], "web": a["web"], "duplikat_od": "", "napomena": ""}
        if loc and not rec["opstina"]:
            rec["opstina"] = municipality_at(loc[0], loc[1])
        elif loc and municipality_at(loc[0], loc[1]) not in ("", rec["opstina"]):
            rec["napomena"] = f"tačka je u opštini {municipality_at(loc[0], loc[1])}"
        rec["duplikat_od"], why = find_duplicate(rec, rows)
        if why:
            rec["napomena"] = "; ".join(x for x in (rec["napomena"], why) if x)
        next_no += 1
        rows.append(rec)
        known.add((when, plain(a["name"])))
        rep["dup" if rec["duplikat_od"] else "unlocated" if not loc else "new"].append(rec)

    FORMS.mkdir(parents=True, exist_ok=True)
    with open(REVIEW, "w", encoding="utf-8-sig", newline="") as fh:   # with BOM, so Excel shows č, ć, š, ž
        w = csv.DictWriter(fh, fieldnames=FIELDS)
        w.writeheader()
        w.writerows({k: r.get(k, "") for k in FIELDS} for r in rows)
    layer = public_layer(rows)
    OUT.write_text(json.dumps(layer, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

    stamp = dt.datetime.now().strftime("%Y-%m-%d_%H%M")
    line = lambda r: f"- **{r['naziv']}** ({r['vrsta']}), {r['mjesto']}, {r['opstina']} · {r['lokacija_iz']} · prikaz: {r['prikaz']} · `{r['id']}`" + (f" · {r['napomena']}" if r["napomena"] else "")
    text = [f"# Prijave pčelinjaka {stamp}", "",
            f"Izvor: `{src.name}`, {len(answers)} odgovora, od toga ranije obrađeno {rep['old']}. "
            f"Na karti je sada {len(layer)} pčelinjaka i gazdinstava.", "",
            f"## Novo ({len(rep['new'])}, status na_provjeri)", ""] + ([line(r) for r in rep["new"]] or ["- nema"])
    text += ["", f"## Mogući duplikati ({len(rep['dup'])}): nisu na karti, provjeri ručno", ""] + ([line(r) + f" → `{r['duplikat_od']}`" for r in rep["dup"]] or ["- nema"])
    text += ["", f"## Bez lokacije ({len(rep['unlocated'])}): upiši lon i lat u pcelinjaci_pregled.csv", ""] + ([line(r) for r in rep["unlocated"]] or ["- nema"])
    text += ["", f"Preskočeno bez sve tri saglasnosti ili bez naziva: {rep['no_consent']}.", "",
             "Sljedeći korak: provjeri nove unose, u `data/raw/forms/pcelinjaci_pregled.csv` upiši status "
             "`provjereno` ili `odbijeno`, ponovo pokreni skriptu i objavi `docs/data2/apiaries.json`."]
    report = FORMS / f"izvjestaj_{stamp}.md"
    report.write_text("\n".join(text) + "\n", encoding="utf-8")
    print(f"\nnovo {len(rep['new'])}, duplikati {len(rep['dup'])}, bez lokacije {len(rep['unlocated'])}, "
          f"preskočeno {rep['no_consent']}; na karti {len(layer)}")
    print("izvještaj:", report.relative_to(ROOT))


if __name__ == "__main__":
    main()
