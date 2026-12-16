// All data sources, shown on the "O projektu i izvori" page. Keep in step with SOURCES.md and the print maps.
const SOURCES = [
  ["Biljke i cvjetanje", [
    ["Beloica, J. i Medarević, M. (ur.) (2023). Atlas medonosnih biljaka Crne Gore. Ministarstvo poljoprivrede, šumarstva i vodoprivrede Crne Gore.", "Glavni izvor: izbor 22 vrste, vrijeme cvjetanja, medonosna vrijednost, staništa i visine. Koristimo činjenice; tekst i fotografije iz Atlasa nisu preneseni."],
    ["Jovančević, R. i dr. (1991). Medonosne biljke u Biogradskoj gori i okolini.", "Dopuna vremena cvjetanja u planini.", "https://canupub.me/soxd"],
    ["Univerzitet Crne Gore, nastavni materijal Pčelarstvo, IV dio.", "Dopuna vremena cvjetanja.", "https://www.ucg.ac.me/skladiste/blog_43791/objava_73791/fajlovi/IV%20dio%20pcelarstvo.docx"],
    ["Britvec, M., Ljubičić, I. i Šimunić, R. Medonosno bilje kamenjarskih pašnjaka otoka Krka, Cresa i Paga.", "Dopuna vremena cvjetanja na primorju.", "https://hrcak.srce.hr/file/160000"],
    ["Pandža, M. i Turčinov, B. Medonosne biljke otoka Piškere i okolnih otočića (Nacionalni park Kornati).", "Dopuna vremena cvjetanja na primorju.", "https://hrcak.srce.hr/file/402682"],
    ["Javna ustanova „Priroda“ (Hrvatska): drača, Paliurus spina-christi.", "Dopuna vremena cvjetanja drače.", "https://ju-priroda.hr/en/2017/04/on-world-day-to-combat-desertification-christs-thorn/"],
    ["CROSBI, zapis 966603 (hrvatski sortni med).", "Dopuna za modro lasinje, korišćen samo sažetak.", "https://www.bib.irb.hr/966603"],
    ["FloraVeg.EU", "Provjera vremena cvjetanja na nivou Evrope.", "https://floraveg.eu"]
  ]],
  ["Zemljište i teren", [
    ["ESA WorldCover 10 m 2021 v200", "Šume, livade, žbunje i njive. © ESA WorldCover project 2021, sadrži izmijenjene podatke Copernicus Sentinel. Licenca CC BY 4.0.", "https://esa-worldcover.org"],
    ["Copernicus Global Land Service, LC100 2019 (tip šume)", "Razdvajanje četinara i lišćara. Licenca CC BY 4.0.", "https://zenodo.org/records/3939050"],
    ["Copernicus DEM GLO-30", "Visina, nagib i strana terena, i boje nadmorske visine sa sjenčenjem reljefa na početnoj karti (0–2500 m). © DLR e.V. 2010–2014 i © Airbus Defence and Space GmbH 2014–2018, obezbijeđeno preko programa COPERNICUS Evropske unije i ESA; sva prava zadržana.", "https://dataspace.copernicus.eu"]
  ]],
  ["Provjera karte", [
    ["GBIF.org, nalazi ključnih vrsta u Crnoj Gori (preuzeto 10.12.2026)", "1.239 nalaza iz 19 zbirki, najviše iNaturalist (doi.org/10.15468/ab3s5x), Pl@ntNet (10.15468/mma2ec i 10.15468/gtebaa) i Observation.org (10.15468/5nilie). Korišćeno za provjeru i podešavanje karte i za prikaz nalaza u sloju „Gdje raste biljka“. Licence CC BY 4.0 i CC BY-NC 4.0.", "https://www.gbif.org"],
    ["Copernicus HR-VPP, početak vegetacije", "Provjera kašnjenja cvjetanja sa visinom. Copernicus Land Monitoring Service.", "https://land.copernicus.eu"]
  ]],
  ["Putevi, mjesta i granice", [
    ["OpenStreetMap (preko Geofabrik i Overpass API)", "Opštine, naselja, putevi, vode, zaštićena područja i vremena vožnje. © OpenStreetMap saradnici, licenca ODbL 1.0.", "https://www.openstreetmap.org/copyright"],
    ["Natural Earth", "Granice država na maloj karti položaja u kartama za štampu. Javno dobro.", "https://www.naturalearthdata.com"]
  ]],
  ["Pčelarstvo", [
    ["MONSTAT, Popis poljoprivrede 2024, konačni rezultati, saopštenje 103/2025, tabela 25", "Broj košnica po opštinama.", "https://www.monstat.org/uploads/files/popis%20poljoprivrede%202024/Saop%C5%A1tenje%20PP2024_CG.pdf"],
    ["Pravilnik broj 320-1882/15-4 od 4. februara 2016, član 5", "Najmanja udaljenost pčelinjaka od puteva, industrije i turističkih objekata.", "https://faolex.fao.org/docs/pdf/mne167865.pdf"],
    ["Prijave pčelara i gazdinstava (Google forma „Dodaj pčelinjak“, od decembra 2026)", "Sloj „Pčelinjaci koje su upisali pčelari“. Podatke upisuju sami pčelari i objavljujemo samo ono što su dozvolili; dok na kartici ne piše „Provjereno“, podaci nisu provjereni. Kad u prijavi nema koordinata, mjesto je nađeno preko servisa Nominatim (© OpenStreetMap saradnici, ODbL 1.0) i označeno kao približno.", "https://nominatim.org"]
  ]],
  ["Podloga i programi", [
    ["OpenFreeMap, © OpenMapTiles, podaci © OpenStreetMap saradnici", "Podloga na ovoj karti.", "https://openfreemap.org"],
    ["MapLibre GL JS", "Program za prikaz karte, licenca BSD-3.", "https://maplibre.org"],
    ["Noto Sans", "Slova na karti, licenca SIL Open Font License.", "https://fonts.google.com/noto"],
    ["QGIS", "Program u kome je karta urađena.", "https://qgis.org"]
  ]]
];
