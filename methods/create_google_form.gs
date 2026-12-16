/**
 * Builds the Google Form "Dodajte svoj pčelinjak" for the Honey forage map, with a linked
 * response sheet. The questions are those in methods/google_form.md; do not rename them,
 * because scripts/18_apiary_submissions.py reads the answers by the start of each title.
 *
 * How to run (once, about 2 minutes):
 *   1. Open https://script.google.com while signed in to the Google account that should
 *      own the form, and click "New project".
 *   2. Replace the code in the editor with this whole file, click Save, then Run (function
 *      createApiaryForm). Allow the access Google asks for (Forms, Sheets).
 *   3. Open "Execution log". Copy the last line, the one that starts with FORM =, and send
 *      it to Claude: it goes into docs/app.js so that the map can open the form with the
 *      location already filled in.
 */
function createApiaryForm() {
  const MUNICIPALITIES = ['Andrijevica', 'Bar', 'Berane', 'Bijelo Polje', 'Budva', 'Cetinje',
    'Danilovgrad', 'Gusinje', 'Herceg Novi', 'Kolašin', 'Kotor', 'Mojkovac', 'Nikšić', 'Petnjica',
    'Plav', 'Pljevlja', 'Plužine', 'Podgorica', 'Rožaje', 'Šavnik', 'Tivat', 'Tuzi', 'Ulcinj',
    'Zeta', 'Žabljak'];
  const MONTHS = ['Januar', 'Februar', 'Mart', 'April', 'Maj', 'Jun', 'Jul', 'Avgust',
    'Septembar', 'Oktobar', 'Novembar', 'Decembar'];

  const form = FormApp.create('Medonosna karta Crne Gore: dodajte svoj pčelinjak');
  setTexts_(form);
  form.setCollectEmail(false)
    .setLimitOneResponsePerUser(false)   // no Google sign-in needed
    .setAllowResponseEdits(false)
    .setProgressBar(true);

  form.addTextItem().setTitle('Naziv pčelinjaka ili gazdinstva').setRequired(true)
    .setHelpText('Npr. „Pčelinjak Vuković“ ili „Gazdinstvo Medena livada“.');
  form.addMultipleChoiceItem().setTitle('Vrsta').setRequired(true)
    .setChoiceValues(['Pčelinjak', 'Poljoprivredno gazdinstvo']);
  const loc = form.addTextItem().setTitle('Lokacija na mapi')
    .setHelpText('Ako ste došli sa karte, koordinate su već upisane. Inače: u Google Maps dugo pritisnite ' +
      'na mjesto pčelinjaka i zalijepite koordinate (npr. 42.7765, 19.4720) ili link.');
  const place = form.addTextItem().setTitle('Mjesto (selo ili zaselak)').setRequired(true);
  const mun = form.addListItem().setTitle('Opština').setRequired(true).setChoiceValues(MUNICIPALITIES);
  form.addTextItem().setTitle('Broj košnica')
    .setValidation(FormApp.createTextValidation().requireNumberBetween(1, 5000)
      .setHelpText('Upišite broj, npr. 40').build());
  form.addMultipleChoiceItem().setTitle('Način držanja')
    .setChoiceValues(['Stacionarno, cijele godine na ovom mjestu', 'Selim košnice (ovo je jedno od mjesta)']);
  form.addCheckboxItem().setTitle('Mjeseci kada su košnice ovdje')
    .setChoiceValues(['Cijele godine'].concat(MONTHS));
  form.addCheckboxItem().setTitle('Proizvodi').showOtherOption(true)
    .setChoiceValues(['Livadski med', 'Bagremov med', 'Kestenov med', 'Lipov med', 'Med od žalfije',
      'Vrijeskov med', 'Maginjin med', 'Šumski med (medljikovac)', 'Polen', 'Propolis', 'Matični mliječ',
      'Rojevi i matice', 'Vosak']);
  form.addMultipleChoiceItem().setTitle('Prodaja na kućnom pragu')
    .setChoiceValues(['Da', 'Ne']);
  form.addTextItem().setTitle('Telefon za kupce (objavljuje se)')
    .setHelpText('Neobavezno. Upišite samo ako želite da vas kupci zovu.')
    .setValidation(FormApp.createTextValidation().requireTextMatchesPattern('^\\+?[0-9 /()-]{6,20}$')
      .setHelpText('Unesite broj, npr. +382 67 123 456').build());
  form.addTextItem().setTitle('Web ili društvene mreže');
  form.addMultipleChoiceItem().setTitle('Prikaz na karti').setRequired(true)
    .setChoiceValues(['Tačna lokacija', 'Približna lokacija (oko 1 km)', 'Ne prikazuj na karti (samo za analizu paše)']);
  form.addTextItem().setTitle('E-mail za kontakt (ne objavljuje se)').setHelpText(EMAIL_HELP)
    .setValidation(FormApp.createTextValidation().requireTextIsEmail().build());
  addConsent_(form);

  const sheet = SpreadsheetApp.create('Medonosna karta: prijave pčelinjaka');
  form.setDestination(FormApp.DestinationType.SPREADSHEET, sheet.getId());

  // entry ids for the link from the map that fills in the location, the place and the municipality
  const url = form.createResponse()
    .withItemResponse(loc.createResponse('KOORDINATE'))
    .withItemResponse(place.createResponse('MJESTO'))
    .withItemResponse(mun.createResponse('Andrijevica'))
    .toPrefilledUrl();
  const id = v => (url.match(new RegExp('entry\\.(\\d+)=' + v)) || [])[1] || '';
  Logger.log('Uređivanje forme: ' + form.getEditUrl());
  Logger.log('Tabela sa odgovorima: ' + sheet.getUrl());
  Logger.log('FORM = ' + JSON.stringify({
    url: form.getPublishedUrl(), loc: id('KOORDINATE'), place: id('MJESTO'), mun: id('Andrijevica')
  }));
}

// ------------------------------------------------------------------ privacy (Zakon o zaštiti podataka o ličnosti, Sl. list CG 133/26)
const PRIVACY_URL = 'https://bijesnivranac.github.io/honey-forage-map-montenegro/privatnost.html';
const EMAIL_HELP = 'Neobavezno. Koristimo ga samo da vas pitamo nešto o prijavi i javimo kad je pčelinjak na karti.';
const TITLE = 'Medonosna karta Crne Gore: dodajte svoj pčelinjak';

function setTexts_(form) {
  form.setDescription(
    'Besplatan upis pčelinjaka ili poljoprivrednog gazdinstva na Medonosnu kartu Crne Gore. Traje oko 3 minuta.\n\n' +
    'Ko obrađuje podatke: autor Medonosne karte Crne Gore (rukovalac; kontakt u politici privatnosti).\n' +
    'Zašto: da se pčelinjak prikaže na karti onako kako izaberete i da se procijeni gustina pčelinjaka. Osnov je vaša saglasnost.\n' +
    'Šta se objavljuje: naziv, mjesto, opština, broj košnica, proizvodi i telefon za kupce ako ga upišete; lokacija tačno, približno (oko 1 km) ili nikako, kako izaberete. Prijava se pojavljuje na karti odmah po slanju, označena kao neprovjerena dok je ne pregledamo. E-mail se nikad ne objavljuje.\n' +
    'Gdje se čuva: u Google Forms i Google Sheets (Google LLC), i na serverima van Crne Gore, npr. u SAD.\n' +
    'Koliko dugo: dok ne povučete saglasnost, a najduže 3 godine od posljednje potvrde.\n' +
    'Vaša prava: pristup, ispravka, brisanje, ograničenje, prenosivost i povlačenje saglasnosti u bilo kom trenutku, jednim e-mailom; ' +
    'pritužba Agenciji za zaštitu ličnih podataka i slobodan pristup informacijama. Povlačenje ne utiče na zakonitost obrade prije povlačenja.\n' +
    'Formu mogu popuniti osobe sa najmanje 16 godina.\n\n' +
    'Politika privatnosti i uslovi korišćenja: ' + PRIVACY_URL);
  form.setConfirmationMessage('Hvala! Pčelinjak je već na karti (osvježite stranicu karte), uz oznaku „još nije provjereno“ dok ga ne pregledamo. ' +
    'Saglasnost možete povući kad hoćete: kontakt je u politici privatnosti, ' + PRIVACY_URL);
}

// three separate consents, each given by its own tick (članovi 8, 9 i 50 stav 1 tačka 1)
function addConsent_(form) {
  form.addCheckboxItem().setTitle('Saglasnost za objavu').setRequired(true)
    .setHelpText('Možete je povući u bilo kom trenutku, jednim e-mailom; tada brišemo vaše podatke.')
    .setChoiceValues(['Saglasan/na sam da se podaci iz ove forme, prema mom izboru u pitanju „Prikaz na karti“, objave na Medonosnoj karti Crne Gore i koriste za procjenu gustine pčelinjaka']);
  form.addCheckboxItem().setTitle('Saglasnost za čuvanje van Crne Gore').setRequired(true)
    .setHelpText('Google može čuvati odgovore u SAD i drugim zemljama za koje možda ne postoji odluka o adekvatnosti zaštite. ' +
      'Tamo zaštita podataka može biti slabija nego u Crnoj Gori: državni organi mogu imati drugačiji pristup podacima, a vi teže ostvariti svoja prava.')
    .setChoiceValues(['Upoznat/a sam sa ovim rizicima i izričito pristajem da se moji odgovori čuvaju kod Googlea, i van Crne Gore']);
  form.addCheckboxItem().setTitle('Potvrda').setRequired(true)
    .setChoiceValues(['Imam najmanje 16 godina, upisujem svoj pčelinjak (ili imam dozvolu vlasnika) i pročitao/la sam Politiku privatnosti i uslove korišćenja']);
}

/**
 * Brings the form made by createApiaryForm in line with the privacy law: new description and
 * confirmation, e-mail help, and three separate consent questions in place of the single one.
 * Run it once (Run -> updateApiaryForm). Answers already given are kept.
 */
function updateApiaryForm() {
  const files = DriveApp.getFilesByName(TITLE);
  let form = null;
  while (files.hasNext()) { const f = files.next(); if (f.getMimeType() === MimeType.GOOGLE_FORMS) { form = FormApp.openById(f.getId()); break; } }
  if (!form) throw new Error('Forma "' + TITLE + '" nije nađena u vašem Google Drive-u.');
  setTexts_(form);
  form.getItems().forEach(it => {
    const t = it.getTitle();
    if (t.indexOf('E-mail za kontakt') === 0) it.setHelpText(EMAIL_HELP);
    if (t === 'Saglasnost' || t.indexOf('Saglasnost za') === 0 || t === 'Potvrda') form.deleteItem(it);
  });
  addConsent_(form);
  Logger.log('Forma je usklađena: ' + form.getPublishedUrl());
}

// ------------------------------------------------------------------ live layer on the map
/**
 * Lets the map show new apiaries as soon as they are sent. Run once (Run -> setupLiveMap), then
 * publish this project as a web app (see methods/google_form.md, "Prijave odmah na karti"):
 *   Deploy -> New deployment -> type Web app; Execute as: Me; Who has access: Anyone.
 * The web app returns only what the beekeeper allowed to be published: no e-mail, no time of
 * sending, nothing from answers without all three consents or with "Ne prikazuj na karti", and
 * approximate locations rounded to 0.01° (about 1 km) here, so the exact point never leaves the sheet.
 * In the response sheet, column "Status na karti": write "odbijeno" to take an entry off the map,
 * "provjereno" to mark it as checked. Empty means shown, marked "još nije provjereno".
 */
const STATUS_TITLE = 'Status na karti';
const MNE = { w: 18.4, e: 20.4, s: 41.8, n: 43.6 };   // a box around Montenegro; the map checks the border itself
const GRID = 0.01;

function setupLiveMap() {
  updateApiaryForm();
  const files = DriveApp.getFilesByName(TITLE);
  let form = null;
  while (files.hasNext()) { const f = files.next(); if (f.getMimeType() === MimeType.GOOGLE_FORMS) { form = FormApp.openById(f.getId()); break; } }
  const ss = SpreadsheetApp.openById(form.getDestinationId());
  const sh = ss.getSheets().find(s => s.getFormUrl()) || ss.getSheets()[0];
  const head = sh.getRange(1, 1, 1, sh.getLastColumn()).getValues()[0];
  if (head.indexOf(STATUS_TITLE) < 0) sh.getRange(1, head.length + 1).setValue(STATUS_TITLE).setNote('odbijeno = ne prikazuj na karti; provjereno = prikaži kao provjereno; prazno = prikaži kao neprovjereno');
  PropertiesService.getScriptProperties().setProperty('SHEET', ss.getId());
  Logger.log('Spremno. Sada: Deploy -> New deployment -> Web app, Execute as: Me, Who has access: Anyone. Pošalji Claudeu URL koji se završava sa /exec.');
}

function doGet() {
  const cache = CacheService.getScriptCache();
  let body = cache.get('feed');
  if (!body) {
    body = JSON.stringify(feed_());
    try { cache.put('feed', body, 60); } catch (e) { /* too big to cache: fine */ }
  }
  return ContentService.createTextOutput(body).setMimeType(ContentService.MimeType.JSON);
}

function plain_(s) {
  return String(s == null ? '' : s).toLowerCase().replace(/đ/g, 'dj').normalize('NFD').replace(/[\u0300-\u036f]/g, '').trim();
}

function feed_() {
  const ss = SpreadsheetApp.openById(PropertiesService.getScriptProperties().getProperty('SHEET'));
  const sh = ss.getSheets().find(s => s.getFormUrl()) || ss.getSheets()[0];
  const rows = sh.getDataRange().getValues(), head = rows.shift().map(plain_);
  const col = start => head.findIndex(h => h.indexOf(start) === 0);
  const C = { ts: 0, name: col('naziv'), kind: col('vrsta'), loc: col('lokacija na mapi'), place: col('mjesto'),
    mun: col('opstina'), hives: col('broj kosnica'), keep: col('nacin drzanja'), months: col('mjeseci'),
    prod: col('proizvodi'), sale: col('prodaja'), tel: col('telefon'), web: col('web'), show: col('prikaz na karti'),
    status: col(plain_(STATUS_TITLE)) };
  const consents = ['saglasnost za objavu', 'saglasnost za cuvanje van crne gore', 'potvrda'].map(col);
  if (consents.indexOf(-1) >= 0) return [];   // the form has not been updated to the three consents yet
  const MONTHS = ['januar', 'februar', 'mart', 'april', 'maj', 'jun', 'jul', 'avgust', 'septembar', 'oktobar', 'novembar', 'decembar'];
  const out = [];
  rows.forEach((r, i) => {
    const v = k => C[k] >= 0 ? String(r[C[k]] == null ? '' : r[C[k]]).trim() : '';
    const status = plain_(v('status')), show = plain_(v('show'));
    if (!v('name') || consents.some(c => !String(r[c]).trim()) || status.indexOf('odbij') === 0 || show.indexOf('ne ') === 0) return;
    const approx = show.indexOf('pribl') === 0;
    let c = coords_(v('loc'));
    if (c && approx) c = c.map(x => Math.round(Math.round(x / GRID) * GRID * 100) / 100);
    const m = plain_(v('months')), nums = MONTHS.map((n, j) => new RegExp('\\b' + n + '\\b').test(m) ? j + 1 : 0).filter(Boolean);
    const web = v('web'), hives = v('hives').replace(/\D/g, '');
    const item = {
      id: 'G' + (i + 2), n: v('name'), t: plain_(v('kind')).indexOf('poljo') === 0 ? 'gazdinstvo' : 'pcelinjak',
      c: c, a: approx || !c, p: v('place'), o: v('mun'), k: hives ? Number(hives) : null,
      h: plain_(v('keep')).indexOf('selim') === 0 ? 'selidba' : plain_(v('keep')).indexOf('stac') === 0 ? 'stacionarno' : '',
      m: m.indexOf('cijele godine') >= 0 || nums.length === 12 ? '1-12' : nums.join(','),
      pr: v('prod').split(/;|,\s*(?=[A-ZČĆŠŽĐ])/).map(x => x.trim()).filter(String),
      s: plain_(v('sale')) === 'da', tel: v('tel'), web: web && !/^https?:\/\//.test(web) ? 'https://' + web.replace(/^\/+/, '') : web,
      v: status.indexOf('provjer') === 0,
      d: r[0] && r[0].getTime ? Utilities.formatDate(r[0], 'Europe/Podgorica', 'yyyy-MM-dd') : ''
    };
    Object.keys(item).forEach(k => { const x = item[k]; if ((x === '' || x === null || x === false || (Array.isArray(x) && !x.length)) && ['id', 'n', 'c', 'v'].indexOf(k) < 0) delete item[k]; });
    out.push(item);
  });
  return out;
}

// [lon, lat] from "42.77, 19.47" or a Google Maps link; null if none or not near Montenegro
function coords_(text) {
  text = String(text || '').trim();
  if (!text) return null;
  if (/^https?:\/\/(maps\.app\.goo\.gl|goo\.gl)\//.test(text)) {      // short link: ask where it leads, once
    const cache = CacheService.getScriptCache(), key = 'u' + Utilities.base64EncodeWebSafe(text).slice(0, 200);
    let to = cache.get(key);
    if (!to) {
      try { const h = UrlFetchApp.fetch(text, { followRedirects: false, muteHttpExceptions: true }).getAllHeaders(); to = h.Location || h.location || ''; } catch (e) { to = ''; }
      cache.put(key, to || '-', 21600);
    }
    text = to === '-' ? '' : to;
  }
  try { text = decodeURIComponent(text); } catch (e) { /* keep as is */ }
  const pats = [/!3d(-?\d+\.\d+)!4d(-?\d+\.\d+)/, /@(-?\d+\.\d+),(-?\d+\.\d+)/,
    /[?&](?:q|query|ll|destination)=(-?\d+\.\d+),\s*(-?\d+\.\d+)/, /^\s*(-?\d{1,2}[.,]\d+)\s*[,; ]\s*(-?\d{1,2}[.,]\d+)\s*$/];
  const inBox = (x, y) => x > MNE.w && x < MNE.e && y > MNE.s && y < MNE.n;
  for (const p of pats) {
    const m = text.match(p);
    if (!m) continue;
    let lat = Number(m[1].replace(',', '.')), lon = Number(m[2].replace(',', '.'));
    if (!inBox(lon, lat) && inBox(lat, lon)) { const t = lat; lat = lon; lon = t; }
    return inBox(lon, lat) ? [Math.round(lon * 1e5) / 1e5, Math.round(lat * 1e5) / 1e5] : null;
  }
  return null;
}
