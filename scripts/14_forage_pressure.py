"""Phase 6: hives per municipality (Agricultural Census 2024, MONSTAT, Table 25) against available forage. Run with QGIS Python.

effective forage area = land area x mean forage potential (0-100) / 100; pressure = hives / effective forage area.
relative pressure = pressure / national pressure (1 = Montenegro average). It ranks municipalities; it is not a carrying capacity.
"""
from pathlib import Path
import subprocess, re
import geopandas as gpd, pandas as pd
ROOT = Path(__file__).resolve().parents[1]; PRO = ROOT / "data/processed"; GPKG = PRO / "honey_forage.gpkg"
txt = subprocess.run(["C:/Program Files/Git/ucrt64/bin/pdftotext.exe", "-raw", "-enc", "UTF-8", "-f", "16", "-l", "16", str(ROOT / "data/raw/monstat/final.pdf"), "-"], capture_output=True).stdout.decode("utf8", "replace")
m = gpd.read_file(GPKG, layer="municipalities")
asc = lambda s: s.lower().translate(str.maketrans("čćšžđ", "ccszd"))
hives = {}
for n in m.name:
    ln = [l.strip() for l in txt.splitlines() if re.match(re.escape(n if n == "Nikšić" else asc(n)).replace("nikšić", "niks"), asc(l)) or (n == "Nikšić" and asc(l).startswith("niks"))]
    assert len(ln) == 1, (n, ln)
    t = ln[0].split()
    hives[n] = int(t[-2] + t[-1]) if len(t[-2]) <= 2 and t[-2].isdigit() and len(t[-1]) == 3 else int(t[-1])
tot = sum(hives.values()); print(hives, tot)
assert tot == 113794, "must equal the census total for Montenegro"
m["hives"] = m.name.map(hives)
m["hives_km2"] = (m.hives / m.land_km2).round(1)
eff = m.land_km2 * m.forage_mean / 100
nat = m.hives.sum() / eff.sum()
m["pressure"] = (m.hives / eff).round(1); m["rel_pressure"] = (m.hives / eff / nat).round(2)
season = m[[f"forage_{k:02d}" for k in range(4, 13)]].mean(axis=1)
eff2 = m.land_km2 * season / 100; m["rel_pressure_season"] = (m.hives / eff2 / (m.hives.sum() / eff2.sum())).round(2)
m.to_file(GPKG, layer="forage_pressure", driver="GPKG")
c = m.drop(columns="geometry").sort_values("rel_pressure", ascending=False)
c.to_csv(PRO / "forage_pressure.csv", index=False, encoding="utf-8-sig")
print(c[["name", "hives", "hives_km2", "forage_mean", "pressure", "rel_pressure", "rel_pressure_season"]].to_string())
print("national per km2", round(tot / m.land_km2.sum(), 1), "per effective km2", round(nat, 1), "rank corr of both versions", round(m.rel_pressure.rank().corr(m.rel_pressure_season.rank()), 2))
print(c.groupby("region")[["hives", "land_km2"]].sum())
