"""Phase 7: A1 main map and A4 monthly atlas. Run INSIDE QGIS with the project open; rebuilds both layouts and exports them.

Usage in the QGIS Python console:  DO = {"a1", "a4"}; exec(open(r"...scripts/15_print_maps.py", encoding="utf8").read())
"""
import csv, os, datetime
from qgis.core import *
from qgis.PyQt.QtCore import Qt, QRectF, QVariant
from qgis.PyQt.QtGui import QColor, QFont, QPainter
BASE = "C:/Users/User/OneDrive/QGIS_projekti/honey_forage_map/"
DO = globals().get("DO", {"a1", "a4"}); DPI = globals().get("DPI", 300)
AUTHOR = "Djordje"
prj = QgsProject.instance(); root = prj.layerTreeRoot()
assert prj.fileName().replace("\\", "/") == BASE + "honey_forage_map.qgz"
GP = BASE + "data/processed/honey_forage.gpkg|layername="
REF = BASE + "data/processed/osm_reference.gpkg|layername="
OUT = BASE + "output/print/"; os.makedirs(OUT, exist_ok=True)
MON = {4: "April", 5: "Maj", 6: "Jun", 7: "Jul", 8: "Avgust", 9: "Septembar", 10: "Oktobar", 11: "Novembar", 12: "Decembar"}
TITLE = {4: "April: paša tek počinje i svuda je vrlo slaba", 5: "Maj: najjača paša je u južnim nizijama", 6: "Jun: jaka paša od Cetinja do Šavnika",
         7: "Jul: vrhunac paše u planinama oko Šavnika", 8: "Avgust: paša se drži od Nikšića do Šavnika", 9: "Septembar: najviše ostaje kod Cetinja, Tuzi i Nikšića",
         10: "Oktobar: najjača paša je na primorju", 11: "Novembar: pašu ima samo primorje, cvjeta maginja", 12: "Decembar: na primorju još cvjeta maginja"}
INK, GREY, HI = "#222222", "#666666", "#b35806"
CITE = "Beloica, J. i Medarević, M. (ur.) (2023). Atlas medonosnih biljaka Crne Gore. Ministarstvo poljoprivrede, šumarstva i vodoprivrede Crne Gore"
# complete source list; keep in step with SOURCES.md and docs/sources.js
SRC = ("Izvori podataka.  Biljke i cvjetanje: " + CITE + " (glavni izvor); Jovančević i dr. (1991), Medonosne biljke u Biogradskoj gori i okolini; "
       "Univerzitet Crne Gore, Pčelarstvo, IV dio (nastavni materijal); Britvec, Ljubičić i Šimunić, Medonosno bilje kamenjarskih pašnjaka otoka Krka, Cresa i Paga; "
       "Pandža i Turčinov, Medonosne biljke otoka Piškere i okolnih otočića; JU „Priroda“ (Hrvatska); CROSBI 966603; FloraVeg.EU.  "
       "Zemljište i teren: © ESA WorldCover project 2021, sadrži izmijenjene podatke Copernicus Sentinel (CC BY 4.0); Copernicus Global Land Service LC100 2019 (CC BY 4.0); "
       "Copernicus DEM GLO-30, © DLR e.V. 2010–2014 i © Airbus Defence and Space GmbH 2014–2018, program COPERNICUS Evropske unije i ESA.  "
       "Provjera: GBIF.org, nalazi preuzeti 10.12.2026; Copernicus HR-VPP.  Putevi, mjesta i granice: © OpenStreetMap saradnici (ODbL), preko Geofabrik i Overpass API; mala karta: Natural Earth.")
RULE = "  Udaljenost pčelinjaka: Pravilnik 320-1882/15-4 (2016), član 5."
LIMIT = ("Karta je procjena modela, a ne mjerenje. Pokrivenost zemljišta je procjena sa satelitskih snimaka, medenje se mijenja iz godine u godinu, "
         "a od oktobra do decembra hladnoća i kiša često sprečavaju let pčela.")
today = datetime.date.today().strftime("%d.%m.%Y.")

# ---- flowering calendar as vector SVG
sp = {r["latin_name"]: r for r in csv.DictReader(open(BASE + "data/processed/species.csv", encoding="utf-8-sig"))}
fl = {r["latin_name"]: (int(r["start_month"]), int(r["end_month"]) + 12 * (int(r["end_month"]) < int(r["start_month"]))) for r in csv.DictReader(open(BASE + "data/processed/flowering.csv", encoding="utf-8-sig"))}
MS = list(range(3, 15)); MN = "mar apr maj jun jul avg sep okt nov dec jan feb".split()
def calendar_svg(path, month=None):
    rows = sorted(fl.items(), key=lambda k: (k[1], k[0])); rh, x0, cw = 8, 104, 10; W, H = x0 + cw * 12, 10 + rh * len(rows)
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}mm" height="{H}mm" font-family="Arial">']
    if month:
        s.append(f'<rect x="{x0 + (month - 3) * cw}" y="0" width="{cw}" height="{H}" fill="#fee0b6"/>')
    for i, m in enumerate(MN):
        b = month == MS[i]; s.append(f'<text x="{x0 + (i + .5) * cw}" y="6.5" font-size="5.2" text-anchor="middle" fill="{INK}" font-weight="{"bold" if b else "normal"}">{m}</text>')
    for k, (lat, (a, b)) in enumerate(rows):
        y = 10 + k * rh; on = month is None or a <= month <= b; col = INK if on else "#999999"
        name = sp[lat]["local_name"].split(" (")[0] + (" (medljika)" if lat == "Abies alba" else "")
        s.append(f'<line x1="0" y1="{y}" x2="{W}" y2="{y}" stroke="#dddddd" stroke-width="0.25"/>')
        s.append(f'<text x="0" y="{y + 5.7}" font-size="5.2" fill="{col}" font-weight="{"bold" if on and month else "normal"}">{name}</text>')
        s.append(f'<text x="46" y="{y + 5.7}" font-size="5" fill="{col}" font-style="italic">{lat}</text>')
        s.append(f'<rect x="{x0 + (a - 3) * cw}" y="{y + 1.8}" width="{(b - a + 1) * cw}" height="{rh - 3.6}" fill="{HI if on else "#cccccc"}"/>')
    open(path, "w", encoding="utf8").write("\n".join(s + ["</svg>"]))
calendar_svg(OUT + "calendar.svg")
for m in MON:
    calendar_svg(OUT + f"calendar_{m:02d}.svg", m)

# ---- print-only layers, hidden from the layer tree
def font(sz, bold=False, it=False):
    f = QFont("Arial"); f.setPointSizeF(sz); f.setBold(bold); f.setItalic(it); return f
def tfmt(sz, bold=False, col=INK, buf=0.8):
    t = QgsTextFormat.fromQFont(font(sz, bold)); t.setSize(sz); t.setSizeUnit(QgsUnitTypes.RenderPoints); t.setColor(QColor(col))
    b = QgsTextBufferSettings(); b.setEnabled(buf > 0); b.setSize(buf); b.setColor(QColor("white")); t.setBuffer(b); return t
for l in list(prj.mapLayers().values()):
    if l.customProperty("print_layer"):
        prj.removeMapLayer(l)
def vec(src, name, renderer, sub=None, label=None):
    l = QgsVectorLayer(src, "print " + name); assert l.isValid(), src
    if sub: l.setSubsetString(sub)
    l.setRenderer(renderer)
    if label:
        l.setLabeling(QgsVectorLayerSimpleLabeling(label)); l.setLabelsEnabled(True)
    l.setCustomProperty("print_layer", True); l.setFlags(l.flags() | QgsMapLayer.Private); prj.addMapLayer(l, False); return l
single = QgsSingleSymbolRenderer
def lab(field, sz, bold=False, isx=False, dist=.8, buf=.8, col=INK):
    s = QgsPalLayerSettings(); s.fieldName = field; s.isExpression = isx; s.setFormat(tfmt(sz, bold, col, buf)); s.placement = QgsPalLayerSettings.OrderedPositionsAroundPoint; s.dist = dist
    return s
fill = lambda c, o="no", w="0.2": QgsFillSymbol.createSimple({"color": c, "outline_style": o, "outline_color": "#444444", "outline_width": w})
mask = vec(GP + "municipalities", "mask", QgsInvertedPolygonRenderer(single(fill("white"))))
SEATS = "','".join(["Herceg Novi", "Plav", "Rožaje", "Andrijevica", "Berane", "Podgorica", "Bar", "Bijelo Polje", "Budva", "Cetinje", "Danilovgrad", "Kolašin", "Kotor", "Mojkovac", "Nikšić", "Pljevlja", "Plužine", "Tivat", "Ulcinj - Ulqin", "Šavnik", "Žabljak", "Gusinje", "Petnjica", "Tuzi"])
def mk(size): return QgsMarkerSymbol.createSimple({"name": "square", "color": "white", "outline_color": "#111111", "outline_width": "0.3", "size": str(size)})
def borders(w): return single(QgsFillSymbol.createSimple({"style": "no", "outline_color": "#444444", "outline_width": str(w)}))
muA1 = vec(GP + "municipalities", "borders A1", borders(.45)); muA4 = vec(GP + "municipalities", "borders A4", borders(.2))
tnA1 = vec(REF + "places", "towns A1", single(mk(2.6)), f"category='grad' and name in ('{SEATS}')", lab("regexp_replace(name,' - .*','')", 20, True, True, 1.4, 1.2))
tnA4 = vec(REF + "places", "towns A4", single(mk(1.2)), f"category='grad' and name in ('{SEATS}')", lab("regexp_replace(name,' - .*','')", 7, False, True, .7, .6))
rd = vec(REF + "roads", "roads", single(QgsLineSymbol.createSimple({"color": "#8c8c8c", "width": "0.45"})), "category in ('1 auto-put','2 magistralni put')")
st = vec(GP + "apiary_sites", "sites", single(QgsMarkerSymbol.createSimple({"name": "circle", "color": "#d7301f", "outline_color": "white", "outline_width": "0.6", "size": "6"})), "site_id <= 10", lab("site_id", 18, True, False, 1.2, 1.2, "#99000d"))
WORLD = QgsApplication.pkgDataPath() + "/resources/data/world_map.gpkg|layername=countries"
cf = QgsRuleBasedRenderer.Rule(None)
cf.appendChild(QgsRuleBasedRenderer.Rule(fill("#b35806", "solid"), filterExp="\"NAME\"='Montenegro'")); cf.appendChild(QgsRuleBasedRenderer.Rule(fill("#e0e0e0", "solid"), filterExp="ELSE"))
wl = vec(WORLD, "world", QgsRuleBasedRenderer(cf), None, None)
L = lambda n: prj.mapLayersByName(n)[0]
relief, pot = L("Senčenje reljefa"), L("Potencijal paše")
extent = QgsRectangle(L("Opštine").extent()); extent.grow(2000)

# ---- helpers
mm = QgsUnitTypes.LayoutMillimeters
def new_layout(name, w, h):
    lm = prj.layoutManager()
    old = lm.layoutByName(name)
    if old: lm.removeLayout(old)
    y = QgsPrintLayout(prj); y.initializeDefaults(); y.setName(name); y.pageCollection().pages()[0].setPageSize(QgsLayoutSize(w, h, mm)); lm.addLayout(y); return y
def place(y, it, x, t, w, h): y.addLayoutItem(it); it.attemptMove(QgsLayoutPoint(x, t, mm)); it.attemptResize(QgsLayoutSize(w, h, mm)); return it
def text(y, s, x, t, w, h, sz, bold=False, it=False, col=INK, html=False, align=Qt.AlignLeft):
    l = QgsLayoutItemLabel(y); l.setText(s); f = QgsTextFormat.fromQFont(font(sz, bold, it)); f.setSize(sz); f.setColor(QColor(col)); l.setTextFormat(f); l.setMarginX(0); l.setMarginY(0); l.setHAlign(align)
    return place(y, l, x, t, w, h)
def line(y, x, t, w, th=.4):
    s = QgsLayoutItemShape(y); s.setShapeType(QgsLayoutItemShape.Rectangle); s.setSymbol(fill("#444444")); return place(y, s, x, t, w, th)
def swatches(y, x, t, size, gap, fs, title):
    text(y, title, x, t, 60 * fs / 8, fs * .6, fs, True)
    items = [i for i in pot.renderer().shader().rasterShaderFunction().colorRampItemList()][::-1]
    for k, i in enumerate(items):
        s = QgsLayoutItemShape(y); s.setShapeType(QgsLayoutItemShape.Rectangle); s.setSymbol(QgsFillSymbol.createSimple({"color": i.color.name(), "outline_color": "#666666", "outline_width": "0.15"})); place(y, s, x, t + fs * .75 + k * gap, size * 1.6, size)
        text(y, i.label, x + size * 1.6 + size * .5, t + fs * .75 + k * gap + (size - fs * .4) / 2, 60 * fs / 8, fs * .6, fs)
    return t + fs * .75 + len(items) * gap
def scalebar(y, mp, x, t, seg, n, sz, h):
    b = QgsLayoutItemScaleBar(y); b.setLinkedMap(mp); b.applyDefaultSize(); b.setStyle("Line Ticks Up"); b.setUnits(QgsUnitTypes.DistanceKilometers); b.setUnitsPerSegment(seg); b.setNumberOfSegments(n); b.setNumberOfSegmentsLeft(0); b.setUnitLabel("km")
    f = QgsTextFormat.fromQFont(font(sz)); f.setSize(sz); b.setTextFormat(f); b.setHeight(h); y.addLayoutItem(b); b.attemptMove(QgsLayoutPoint(x, t, mm)); return b
def picture(y, path, x, t, w, h):
    p = QgsLayoutItemPicture(y); p.setPicturePath(path); p.setResizeMode(QgsLayoutItemPicture.Zoom); p.setPictureAnchor(QgsLayoutItem.UpperLeft); return place(y, p, x, t, w, h)
def mapitem(y, x, t, w, h, scale, layers, cx=None, cy=None):
    m = QgsLayoutItemMap(y); place(y, m, x, t, w, h); m.setCrs(prj.crs()); c = extent.center(); cx = cx or c.x(); cy = cy or c.y()
    m.setExtent(QgsRectangle(cx - w / 2 * scale / 1000, cy - h / 2 * scale / 1000, cx + w / 2 * scale / 1000, cy + h / 2 * scale / 1000)); m.setLayers(layers); m.setKeepLayerSet(True); m.setFrameEnabled(False); m.setBackgroundEnabled(False); return m
def locator(y, x, t, w, h):
    m = QgsLayoutItemMap(y); place(y, m, x, t, w, h); m.setCrs(QgsCoordinateReferenceSystem("EPSG:3035")); m.setLayers([wl]); m.setKeepLayerSet(True)
    tr = QgsCoordinateTransform(QgsCoordinateReferenceSystem("EPSG:4326"), m.crs(), prj); c = tr.transform(QgsPointXY(17.5, 45)); half = 950000
    m.setExtent(QgsRectangle(c.x() - half, c.y() - half * h / w, c.x() + half, c.y() + half * h / w)); m.setFrameEnabled(True); return m
report = []
if "a1" in DO:
    y = new_layout("Glavna karta A1", 594, 841)
    mp = mapitem(y, 24, 92, 546, 660, 320000, [tnA1, st, rd, muA1, mask, pot, relief]); y.setReferenceMap(mp)
    text(y, "Najbogatija paša je od Ulcinja i Tuzi do Nikšića", 24, 24, 546, 30, 58, True)
    text(y, "Potencijal medonosne paše u Crnoj Gori: 22 ključne vrste iz Atlasa medonosnih biljaka, staništa, visina i nagib terena", 24, 54, 546, 12, 24, False, False, GREY)
    line(y, 24, 70, 546, .6)
    e = swatches(y, 405, 92, 9, 11.5, 22, "Jačina paše")
    s = QgsLayoutItemShape(y); s.setShapeType(QgsLayoutItemShape.Ellipse); s.setSymbol(fill("#d7301f")); place(y, s, 409, e + 4, 6.5, 6.5); text(y, "predložena mjesta za pčelinjak (vidi spisak)", 424, e + 2.6, 146, 10, 20)
    s = QgsLayoutItemShape(y); s.setShapeType(QgsLayoutItemShape.Rectangle); s.setSymbol(fill("#8c8c8c")); place(y, s, 405, e + 17.5, 14.4, 1); text(y, "auto-put i magistralni put", 424, e + 13.6, 146, 10, 20)
    scalebar(y, mp, 405, e + 28, 10, 4, 16, 4); text(y, "Razmjera 1 : 320 000", 405, e + 47, 120, 8, 16)
    locator(y, 24, 92, 100, 80)
    text(y, "Jadransko more", 78, 592, 70, 9, 20, False, True, "#6b8ba4")
    # flowering calendar, lower right
    text(y, "Kalendar cvjetanja 22 ključne vrste", 326, 592, 244, 10, 24, True)
    picture(y, OUT + "calendar.svg", 326, 604, 190, 151)
    # top ten sites, lower left
    text(y, "Deset najboljih mjesta za pčelinjak", 24, 625, 180, 10, 22, True)
    rows = sorted(st.getFeatures(), key=lambda f: f["site_id"])
    text(y, "\n".join(f"{f['site_id']}.  kod mjesta {f['nearest_place']} ({f['municipality']}), {f['elevation']} m" for f in rows), 24, 637, 200, 100, 18)
    line(y, 24, 765, 546, .6)
    text(y, LIMIT + " Jačina paše je ocjena od 0 do 100. Mjesta za pčelinjak treba provjeriti na terenu: vlasništvo i postojeći pčelinjaci nisu uračunati.", 24, 771, 546, 18, 16)
    text(y, SRC + RULE, 24, 787, 546, 30, 12, False, False, GREY)
    text(y, f"Koordinatni sistem: WGS 84 / UTM zona 34N (EPSG:32634)   |   Datum: {today}   |   Autor: {AUTHOR}", 24, 819, 546, 8, 13, False, False, GREY)
    y.renderContext().setDpi(DPI)
    ex = QgsLayoutExporter(y); ps = QgsLayoutExporter.PdfExportSettings(); ps.dpi = DPI
    report.append(("A1 pdf", ex.exportToPdf(OUT + "glavna_karta_A1.pdf", ps)))
    im = QgsLayoutExporter.ImageExportSettings(); im.dpi = DPI; report.append(("A1 png", ex.exportToImage(OUT + "glavna_karta_A1.png", im)))
if "a4" in DO:
    cov = QgsVectorLayer("NoGeometry?field=month:integer&field=month_name:string&field=title:string&field=calendar:string", "atlas_pages", "memory")
    fs = []
    for m, n in MON.items():
        f = QgsFeature(cov.fields()); f.setAttributes([m, n, TITLE[m], f"calendar_{m:02d}.svg"]); fs.append(f)
    cov.dataProvider().addFeatures(fs)
    o = QgsVectorFileWriter.SaveVectorOptions(); o.driverName = "GPKG"; o.layerName = "atlas_pages"; o.actionOnExistingFile = QgsVectorFileWriter.CreateOrOverwriteLayer
    QgsVectorFileWriter.writeAsVectorFormatV3(cov, GP.split("|")[0], prj.transformContext(), o)
    cov = QgsVectorLayer(GP + "atlas_pages", "print atlas pages"); assert cov.isValid(); cov.setCustomProperty("print_layer", True); cov.setFlags(cov.flags() | QgsMapLayer.Private); prj.addMapLayer(cov, False)
    y = new_layout("Mjesečni atlas A4", 210, 297)
    mp = mapitem(y, 10, 33, 190, 225, 900000, [tnA4, muA4, mask, L("Jul"), relief]); y.setReferenceMap(mp)
    top = "|".join(l.name() for l in (tnA4, muA4, mask))            # this property finds layers by name
    mp.dataDefinedProperties().setProperty(QgsLayoutObject.MapLayers, QgsProperty.fromExpression(f"'{top}|' || \"month_name\" || '|{relief.name()}'"))
    t = text(y, "[% \"title\" %]", 10, 10, 190, 11, 20, True)
    text(y, "Jačina medonosne paše po mjesecima", 10, 20.5, 150, 5, 10, False, False, GREY)
    line(y, 10, 28, 190, .3)
    swatches(y, 146, 33, 4, 5, 8.5, "Jačina paše")
    scalebar(y, mp, 146, 68, 10, 3, 7, 1.5); text(y, "1 : 900 000", 146, 78, 40, 4, 7)
    locator(y, 10, 33, 34, 27)
    text(y, "Šta cvjeta: [% lower(\"month_name\") %]", 116, 197.5, 84, 5, 9, True)
    pc = picture(y, OUT + "calendar_07.svg", 116, 203, 84, 67)
    pc.dataDefinedProperties().setProperty(QgsLayoutObject.PictureSource, QgsProperty.fromExpression(f"'{OUT}' || \"calendar\""))
    text(y, LIMIT, 10, 254, 95, 14, 6.5)
    line(y, 10, 271.5, 190, .3)
    text(y, SRC, 10, 273, 190, 15, 6, False, False, GREY)
    text(y, f"WGS 84 / UTM zona 34N (EPSG:32634)   |   {today}   |   Autor: {AUTHOR}", 10, 289, 190, 4, 6, False, False, GREY)
    at = y.atlas(); at.setCoverageLayer(cov); at.setEnabled(True); at.setSortFeatures(True); at.setSortExpression('"month"'); at.setFilenameExpression("'mjesec_' || lpad(\"month\",2,'0')"); at.setPageNameExpression('"month_name"')
    y.renderContext().setDpi(DPI)
    ps = QgsLayoutExporter.PdfExportSettings(); ps.dpi = DPI
    report.append(("A4 atlas", QgsLayoutExporter.exportToPdf(at, OUT + "mjesecni_atlas_A4.pdf", ps)))
    im = QgsLayoutExporter.ImageExportSettings(); im.dpi = 110; report.append(("A4 png", QgsLayoutExporter.exportToImage(at, OUT + "x.png", "png", im)))
# lighter PDFs for phones
if {"a1", "a4"} <= DO:
    WEB = BASE + "docs/download/"; os.makedirs(WEB, exist_ok=True); ps = QgsLayoutExporter.PdfExportSettings(); ps.dpi = 130; ps.rasterizeWholeImage = False
    report.append(QgsLayoutExporter(prj.layoutManager().layoutByName("Glavna karta A1")).exportToPdf(WEB + "medonosna_karta_A1.pdf", ps))
    report.append(QgsLayoutExporter.exportToPdf(prj.layoutManager().layoutByName("Mjesečni atlas A4").atlas(), WEB + "mjesecni_atlas_A4.pdf", ps))
print(report, prj.write())
