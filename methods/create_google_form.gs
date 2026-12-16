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
    'Šta se objavljuje: naziv, mjesto, opština, broj košnica, proizvodi i telefon za kupce ako ga upišete; lokacija tačno, približno (oko 1 km) ili nikako, kako izaberete. E-mail se nikad ne objavljuje.\n' +
    'Gdje se čuva: u Google Forms i Google Sheets (Google LLC), i na serverima van Crne Gore, npr. u SAD.\n' +
    'Koliko dugo: dok ne povučete saglasnost, a najduže 3 godine od posljednje potvrde.\n' +
    'Vaša prava: pristup, ispravka, brisanje, ograničenje, prenosivost i povlačenje saglasnosti u bilo kom trenutku, jednim e-mailom; ' +
    'pritužba Agenciji za zaštitu ličnih podataka i slobodan pristup informacijama. Povlačenje ne utiče na zakonitost obrade prije povlačenja.\n' +
    'Formu mogu popuniti osobe sa najmanje 16 godina.\n\n' +
    'Politika privatnosti i uslovi korišćenja: ' + PRIVACY_URL);
  form.setConfirmationMessage('Hvala! Pčelinjak će se pojaviti na karti kad pregledamo prijavu, obično za nekoliko dana. ' +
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
