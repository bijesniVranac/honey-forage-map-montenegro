"""Phase 1: write data/processed/species.csv, the 22 key species used for mapping.

Months, ratings and family come from atlas_species_list.csv (Atlas table, pp. 232-254).
Habitat, altitude and region are paraphrased from the species pages. Blank altitude = not stated in the Atlas.
`region` is our assignment; notes say so where the Atlas does not name the region for Montenegro.
"""
import csv
from pathlib import Path

P = Path(__file__).resolve().parents[1] / "data" / "processed"
atlas = list(csv.DictReader((P / "atlas_species_list.csv").open(encoding="utf-8-sig")))
A, B, C = "primorje", "središnji", "sjever"
EST = "region: our estimate"
# latin prefix: (local name, habitat, alt_min, alt_max, regions, notes, extra pages)
KEY = {
"Salvia officinalis": ("žalfija (pelin)", "sunny limestone rocky pasture", "", "", [A, B], f"species page says May-June, table May-July; {EST}", "184-185"),
"Paliurus spina-christi": ("drača", "maquis and pseudomaquis, degraded hornbeam woodland", 0, 1500, [A, B], "CONFLICT: species page says May only, table May-August; 1500 m only on south slopes", "136-137"),
"Castanea sativa": ("pitomi kesten", "deciduous forest on acid soils", 0, 1000, [A, B], "mostly below 550 m; Boka Kotorska and Skadar Lake; species page says June-July, table June", "46-47"),
"Satureja montana": ("vrijesak", "warm dry rocky pasture, scree, limestone", 0, 1200, [A, B], EST, "190-191"),
"Satureja subspicata": ("vrijesak (S. subspicata)", "exposed ridges, dry meadows, rocky ground", 0, 1200, [A, B], EST, "192-193"),
"Moltkia petraea": ("modro lasinje", "limestone cliffs, rock crevices, scree", "", "", [A, B, C], "Balkan endemic; coast, Cijevna and Piva canyons", "126-127"),
"Frangula rupestris": ("slatkogora (slatkobrst)", "karst scrub, limestone rock, oak to lower beech belt", 400, 1500, [B, C], "Atlas also gives 2000 m in brackets", "98-99"),
"Prunus spinosa": ("trnjina", "scrub, hedges, abandoned pasture, forest edge", 0, 1600, [A, B, C], EST, "160-161"),
"Salix caprea": ("iva", "clearings, forest edge, moist open sites", 0, 1700, [B, C], "species page says March-May, table (March) April-May", "178-179"),
"Acer pseudoplatanus": ("gorski javor", "mixed beech and fir forest, montane to subalpine belt", "", "", [C], EST, "32-33"),
"Rubus ulmifolius": ("kupina", "forest edge, clearings, roadsides", "", "", [A, B, C], f"genus page says May-June, table May-July; {EST}", "166"),
"Rubus idaeus": ("malina", "clearings, burnt areas, forest roads, montane to subalpine belt", "", "", [C], f"orchards at 400-800 m; {EST}", "172-173"),
"Tilia cordata": ("lipa", "mixed broadleaf forest, settlements", 0, 1200, [B, C], EST, "206-207"),
"Trifolium repens": ("bijela djetelina", "mesophilous meadow and pasture", "", "", [B, C], f"lowland to subalpine; {EST}", "218-219"),
"Lotus corniculatus": ("zvjezdan", "dry to mesic meadow and pasture", "", "", [B, C], f"lowland to mountain; {EST}", "112-113"),
"Thymus pulegioides": ("majčina dušica", "open sunny grassland and rocky ground", "", "", [B, C], f"habitat from genus page; {EST}", "204"),
"Origanum vulgare": ("vranilovka", "dry meadow, open woodland, forest edge", 0, 1300, [B, C], f"species page says June-September, table July-September; {EST}", "132-133"),
"Epilobium angustifolium": ("ćiprovina", "forest clearings, burnt areas, scree", "", "", [C], f"lowland to high mountain; {EST}", "84-85"),
"Vaccinium myrtillus": ("borovnica", "acid coniferous and mixed forest, subalpine heath", "", "", [C], EST, "220-221"),
"Abies alba": ("jela (medljika)", "fir and mixed fir-beech-spruce forest", 800, 1500, [C], "honeydew July-September, not nectar; Atlas also gives 1800 m in brackets", "22-23"),
"Arbutus unedo": ("maginja (planika)", "maquis, garrigue, evergreen scrub, edge of holm oak woodland, burnt areas, acid soils", 0, 700, [A], "Atlas: never as high as 700 m in Montenegro; GBIF records reach 340 m; cold weather often stops bees during its bloom", "35-37"),
"Hedera helix": ("bršljan", "forests, forest edge, hedges, walls in settlements, cool moist humus soils", 0, 1450, [A, B, C], "only old climbing plants flower; important winter store; region: our estimate", "103-105"),
}
F = ["latin_name", "local_name", "family", "flowering_start", "flowering_end", "nectar_value", "pollen_value",
     "honeydew", "habitat", "altitude_min", "altitude_max", "region", "notes", "atlas_page"]
out = []
for k, (loc, hab, lo, hi, reg, note, pages) in KEY.items():
    m = [r for r in atlas if r["latin_name"].startswith(k + " ")]
    assert len(m) == 1, (k, m)
    r = m[0]
    out.append(dict(latin_name=k, local_name=loc, family=r["family"], flowering_start=r["flowering_start"],
        flowering_end=r["flowering_end"].replace("sptembar", "septembar"), nectar_value=r["nectar_value"],
        pollen_value=r["pollen_value"], honeydew="ne" if r["honeydew_value"] == "/" else "da", habitat=hab,
        altitude_min=lo, altitude_max=hi, region="/".join(reg), notes=note, atlas_page=f"{pages}; {r['atlas_page']}"))
with (P / "species.csv").open("w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, F); w.writeheader(); w.writerows(out)
print(len(out), "species; altitude missing:", sum(o["altitude_max"] == "" for o in out))
for o in out: print(o["latin_name"], o["flowering_start"], o["flowering_end"], o["nectar_value"], o["pollen_value"], o["honeydew"], o["atlas_page"])
