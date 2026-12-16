# Honey Forage Map of Montenegro

**Live map: https://bijesnivranac.github.io/honey-forage-map-montenegro/** (in Montenegrin, made for phones)

Where and when honey bees find the best forage in Montenegro, month by month from April to December.

[![The web map on a computer: forage strength in October, with proposed apiary sites](output/phase8/racunar.png)](https://bijesnivranac.github.io/honey-forage-map-montenegro/)

## Problem

Beekeepers decide each year where to place hives and when to move them, mostly from experience. Montenegro has 113,794 hives (Agricultural Census 2024) and very different conditions over short distances, from the coast to 2,500 m. This project puts flowering, habitat, terrain, roads and hive numbers on one map that a beekeeper can read on a phone.

## Key source: Atlas of Honey Plants of Montenegro

> Beloica, J. i Medarević, M. (ur.) (2023). *Atlas medonosnih biljaka Crne Gore*. Ministarstvo poljoprivrede, šumarstva i vodoprivrede Crne Gore.

The Atlas is the main expert source. It was used for the choice of the 22 key plants, their flowering months, their nectar and pollen value, and their habitats and altitude belts. Page numbers are in [species.csv](data/processed/species.csv). Only facts are cited: **no text or photographs from the Atlas were copied into this project**, and the Atlas itself is not in this repository.

## Data

| Data | Source | Licence / use |
|---|---|---|
| Plants and flowering | the Atlas, plus supplementary studies listed in [SOURCES.md](SOURCES.md) | facts cited |
| Land cover | © ESA WorldCover project 2021, contains modified Copernicus Sentinel data | CC BY 4.0 |
| Forest type | Copernicus Global Land Service, LC100 2019 | CC BY 4.0 |
| Elevation, slope, aspect | Copernicus DEM GLO-30, © DLR e.V. 2010–2014 and © Airbus Defence and Space GmbH 2014–2018, provided under COPERNICUS by the European Union and ESA | Copernicus DEM licence |
| Plant records (1,239) | GBIF.org | CC BY 4.0 / CC BY-NC 4.0, by record |
| Start of season (check) | Copernicus HR-VPP | free and open |
| Roads, places, water, borders | © OpenStreetMap contributors | ODbL 1.0 |
| Hives by municipality | MONSTAT, Agricultural Census 2024 | source cited |
| Background of the web map | OpenFreeMap, © OpenMapTiles | attribution on the map |

The complete list, with links, is in [SOURCES.md](SOURCES.md).

## Methods

All analysis runs on one 30 m grid (EPSG:32634). The scripts are in [scripts/](scripts), numbered in order.

1. **Forage potential.** Each plant gets a suitability from land cover, altitude, aspect, steepness and region. Suitabilities are weighted by nectar and pollen value and an assumed abundance, then summed to a score of 0–100.
2. **Calendar.** Flowering months from the Atlas, with flowering later by 3 days per 100 m of altitude (an assumption), give a map for each month. One scale is used for all months.
3. **Apiary sites.** Forage within 3 km (50%), road (15%), water (15%), shelter from the cold north wind (10%) and gentle slope (10%). Unsuitable land is excluded, partly by the distances in the national rulebook.
4. **Migration.** Dynamic programming finds the best site for each month, for each municipality, with driving times on the OpenStreetMap network.
5. **Forage pressure.** Hives per municipality against available forage.

## Results

![Forage strength by month, April to December](output/phase3_calendar_preview.png)

- **Forage moves.** It is strongest in the southern lowlands in May, in the mountains in July and on the coast in October. Good or excellent forage covers 4% of the land in May, 30% in July and 17% in September.
- **94 apiary sites** are proposed: 40 for the whole season and 54 for a single month.
- **Moving hives pays off in 24 of 25 municipalities**, with a median gain of 65% more modelled forage than staying at home.
- **Hives do not follow forage.** Relative to forage, Tivat, Podgorica and Budva have more than twice the national average; Žabljak, Plužine and Kolašin have less than a third of it.
- **Check against GBIF:** for the 16 plants with at least 20 usable records, the median AUC against random land is 0.74 (0.47 to 0.96). It is weak for common meadow plants, and the rules were tuned with the same records, so this is not an independent test.

Print maps: [A1 main map](docs/download/medonosna_karta_A1.pdf) and [A4 monthly atlas](docs/download/mjesecni_atlas_A4.pdf).

## Limitations

- These are model estimates, not measurements. Nectar flow changes from year to year.
- Land cover is estimated from satellite images. Plant weights, abundance and site weights are expert estimates.
- Only 22 plants are counted. From October to December, cold and rain often keep bees from flying.
- Existing apiaries, land ownership and forage across the border are not included.

## Beekeepers add their apiaries

The app opens on a map with roads and places over elevation tints in the style of old maps (green lowlands, yellow and brown hills and mountains, pale peaks, 0 to 2,500 m, from Copernicus DEM GLO-30 with hillshade; `scripts/19_hypsometry.py` builds `docs/data2/relief.jpg`), so that beekeepers can find their village; moving the month slider shows the forage. Beekeepers and farms can add their apiary through a Google Form: the "Dodaj pčelinjak" button in the web app, or the button on a place's card, which opens the form with the location, village and municipality already filled in. Each beekeeper chooses whether the location is shown exactly, approximately (about 1 km) or not at all; the contact e-mail is never published. New entries appear on the map at once: a small Google Apps Script web app (`setupLiveMap` and `doGet` in `methods/create_google_form.gs`) reads the answers sheet and returns only the published fields, with approximate locations already rounded; the owner can mark an entry checked or take it off the map in the sheet. If the web app does not answer, the map shows `docs/data2/apiaries.json`.

1. **Create the form once.** Run [methods/create_google_form.gs](methods/create_google_form.gs) in Google Apps Script (steps at the top of the file). It creates the form and its response sheet and prints a `FORM = {...}` line that goes into `docs/app.js`. The questions are listed in [methods/google_form.md](methods/google_form.md). Until `FORM.url` is set, the app hides the button.
2. **Download the answers.** In the response sheet: File → Download → CSV, saved in `data/raw/forms/` (not in this repository).
3. **Run the script.** `python scripts/18_apiary_submissions.py` (plain Python 3). It finds each location (coordinates or a Google Maps link from the form, else the village through Nominatim), drops points outside Montenegro, flags possible duplicates and writes the public layer `docs/data2/apiaries.json` and a report in `data/raw/forms/`.
4. **Check and publish.** New entries are shown as "not yet checked". In the private table `data/raw/forms/pcelinjaci_pregled.csv` set `status` to `provjereno` or `odbijeno`, run the script again, then commit `docs/data2/apiaries.json` and push.

Privacy: the form and [docs/privatnost.html](docs/privatnost.html) (privacy policy and terms of use) follow the Montenegrin Zakon o zaštiti podataka o ličnosti ("Sl. list CG" 133/26): information at collection, three separate consents (publication, storage by Google outside Montenegro, age 16+), retention of at most three years, and the rights of the beekeeper. The site sets no cookies and has no tracking. A form made with the first version of the script is updated with `updateApiaryForm` in the same file.

Test: `python scripts/18_apiary_submissions.py methods/google_form_test.csv` (seven sample answers: three on the map, one hidden, one duplicate, one outside Montenegro, one without consent). Delete `data/raw/forms/` and reset `docs/data2/apiaries.json` to `[]` afterwards.

## How it was made

Made by [bijesniVranac](https://github.com/bijesniVranac) together with Claude, which ran QGIS 3.44 through the QGIS MCP server and wrote the Python scripts and the web app (MapLibre GL JS).

## Credits and licences

Code: [MIT licence](LICENSE). Data stay under the licences of their sources; derived data contain information from OpenStreetMap (ODbL), and some GBIF records are for non-commercial use only.

## Kratko na crnogorskom

Medonosna karta Crne Gore pokazuje gdje je i kada najbolja pčelinja paša, od aprila do decembra. Dodirni mjesto na [karti](https://bijesnivranac.github.io/honey-forage-map-montenegro/) i vidjećeš koliko je jaka paša i šta cvjeta u krugu od 3 km. Karta predlaže i mjesta za pčelinjak i selidbu košnica kroz sezonu. Pčelari i gazdinstva mogu i sami upisati svoj pčelinjak preko dugmeta „Dodaj pčelinjak“. Glavni izvor je Atlas medonosnih biljaka Crne Gore (2023). Sve je procjena, a ne mjerenje.
