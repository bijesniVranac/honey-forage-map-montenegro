"""Phase 1: build data/processed/atlas_species_list.csv from the Atlas table (printed pp. 232-254).

Needs xpdf `pdftotext` on PATH. Usage: python scripts/01_extract_species.py <atlas.pdf>
Only facts (names, months, ratings, page numbers) are extracted; no Atlas prose is stored.
"""
import csv, re, subprocess, sys
from pathlib import Path

PDF = sys.argv[1]
OUT = Path(__file__).resolve().parents[1] / "data" / "processed" / "atlas_species_list.csv"
PAGE_OFFSET = 10            # printed page = PDF page - 10
FIRST, LAST = 242, 264      # PDF pages holding the table

raw = subprocess.run(["pdftotext", "-table", "-f", str(FIRST), "-l", str(LAST), "-enc", "UTF-8", PDF, "-"],
                     capture_output=True).stdout.decode("utf-8")
COLS = ["Latinski naziv", "Familija", "Početak", "Kraj", "Nektar", "Polen", "Medljika", "Med ", "Crnogorski nazivi", "Srpski nazivi"]
KEYS = ["latin_name", "family", "flowering_start", "flowering_end", "nectar_value", "pollen_value", "honeydew_value", "honey_kg_ha", "local_name"]
rows, bad = [], []
for n, page in enumerate(raw.split("\f")):
    lines = page.split("\n")
    head = next((l for l in lines if "Latinski naziv" in l), None)
    if head is None:
        continue
    pos = [head.index(c) for c in COLS]
    body = lines[lines.index(head) + 1:]
    for i, l in enumerate(body):
        m = re.match(r"\s*(\d+)\s+[A-Z×]", l)
        if not m:
            continue
        rec = {"atlas_id": int(m.group(1))}
        for k, key in enumerate(KEYS):
            rec[key] = l[pos[k]:pos[k + 1]].strip()
        # Montenegrin names wrap onto following lines
        for l2 in body[i + 1:]:
            if re.match(r"\s*\d+\s+[A-Z×]", l2):
                break
            extra = l2[pos[8]:pos[9]].strip()
            if extra and rec["local_name"].endswith(","):
                rec["local_name"] += " " + extra
        rec["atlas_page"] = FIRST + n - PAGE_OFFSET
        if not re.fullmatch(r"[0-3/]|n\.p\.", rec["nectar_value"]) or not re.fullmatch(r"[0-3/]|n\.p\.", rec["pollen_value"]):
            bad.append(rec)
        rows.append(rec)

ids = [r["atlas_id"] for r in rows]
print("rows", len(rows), "missing ids", sorted(set(range(1, 552)) - set(ids)), "duplicates", len(ids) - len(set(ids)))
for b in bad:
    print("CHECK", b)
OUT.parent.mkdir(parents=True, exist_ok=True)
with OUT.open("w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, ["atlas_id"] + KEYS + ["atlas_page"])
    w.writeheader()
    w.writerows(rows)
