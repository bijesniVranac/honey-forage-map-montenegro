"""Phase 1b: flowering months for the 22 key species, with every source kept side by side.

Writes data/processed/flowering.csv and copies the adopted months into species.csv.
Rule: the Atlas decides; where its species page and table disagree, the span backed by the
sources nearest to Montenegro is adopted. FloraVeg gives Europe-wide spans and is a check only.
"""
import csv
from pathlib import Path

P = Path(__file__).resolve().parents[1] / "data" / "processed"
BG = "Biogradska gora study (600-1300 m; canupub.me/soxd)"
KO = "Kornati islets (hrcak.srce.hr/file/402682)"
UCG = "Univ. of Montenegro bee-forage notes"
# species: adopted start, end, Atlas page, Atlas table, FloraVeg.EU, local/regional evidence, confidence
T = {
"Salvia officinalis": (5, 6, "5-6", "5-7", "2-5", f"4-5 {KO}; late April-early May start on Krk/Cres/Pag (hrcak.srce.hr/file/160000)", "medium"),
"Paliurus spina-christi": (5, 6, "5", "5-8", "4-6", f"5 {KO}; 4-7 Kvarner coast (ju-priroda.hr/en/?p=3977)", "medium"),
"Castanea sativa": (6, 7, "6-7", "6", "4-5 (implausible)", f"starts in June, over 20 days ({UCG})", "high"),
"Satureja montana": (7, 10, "7-10", "7-10", "6-9", f"8-10 {KO}", "high"),
"Satureja subspicata": (8, 10, "8-10", "8-10", "7-9", "", "medium"),
"Moltkia petraea": (5, 7, "5-7", "5-7", "not given", "June-July sampling of Croatian unifloral honey (bib.irb.hr/966603, search abstract)", "medium"),
"Frangula rupestris": (5, 5, "5", "5", "4-6", "", "medium"),
"Prunus spinosa": (4, 5, "4-5", "4-5", "2-4", f"3-5 {KO}", "high"),
"Salix caprea": (3, 5, "3-5", "(3) 4-5", "2-5", f"starts as cornelian cherry ends ({UCG})", "high"),
"Acer pseudoplatanus": (4, 6, "4-6", "4-6", "3-5", f"April-May start group, 48 days {BG}", "high"),
"Rubus ulmifolius": (5, 7, "5-6 (genus)", "5-7", "4-7", f"6-8 {KO}", "medium"),
"Rubus idaeus": (5, 6, "5", "5", "4-6", f"4-6 weeks depending on cultivar ({UCG}); June added because wild raspberry grows in the mountains (our estimate)", "low"),
"Tilia cordata": (6, 7, "6-7", "6-7", "4-6", f"June-July start group {BG}", "high"),
"Trifolium repens": (5, 9, "5-9", "5-9", "3-10", f"June to late autumn ({UCG})", "high"),
"Lotus corniculatus": (5, 9, "4-9", "4-9", "3-9", f"flushes in May, August, September ({UCG}); 5-7 Krk/Cres/Pag (hrcak.srce.hr/file/160000)", "medium"),
"Thymus pulegioides": (5, 8, "no species page", "5-8", "5-8", f"T. serpyllum June-July ({UCG})", "high"),
"Origanum vulgare": (6, 9, "6-9", "7-9", "5-9", f"June-July start group {BG}", "medium"),
"Epilobium angustifolium": (6, 8, "6-8", "6-8", "5-8", f"June-July start group {BG}", "high"),
"Vaccinium myrtillus": (5, 7, "6-7", "6-7", "5-7", f"starts in May, 65 days {BG}", "medium"),
"Abies alba": (7, 9, "7-9 honeydew", "7-9 honeydew", "honeydew not given", "", "medium"),
"Arbutus unedo": (10, 2, "10-2 (honey section: 10-12)", "10-2", "not checked", "", "medium"),
"Hedera helix": (9, 10, "9-10", "9-10", "not checked", f"8-10 {KO}; 9-11 Krk/Cres/Pag (hrcak.srce.hr/file/160000)", "high"),
}
M = ["", "januar", "februar", "mart", "april", "maj", "jun", "jul", "avgust", "septembar", "oktobar", "novembar", "decembar"]
with (P / "flowering.csv").open("w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f)
    w.writerow(["latin_name", "start_month", "end_month", "atlas_species_page", "atlas_table", "floraveg_europe", "regional_evidence", "confidence"])
    for k, v in T.items():
        w.writerow([k, *v])
rows = list(csv.DictReader((P / "species.csv").open(encoding="utf-8-sig")))
assert {r["latin_name"] for r in rows} == set(T)
for r in rows:
    r["flowering_start"], r["flowering_end"] = M[T[r["latin_name"]][0]], M[T[r["latin_name"]][1]]
with (P / "species.csv").open("w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, rows[0].keys()); w.writeheader(); w.writerows(rows)
print(len(rows), "species written")
