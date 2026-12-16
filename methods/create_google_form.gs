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
  form.setDescription('Besplatan upis pčelinjaka ili poljoprivrednog gazdinstva na Medonosnu kartu Crne Gore. ' +
      'Sami birate da li se lokacija prikazuje tačno, približno (oko 1 km) ili se ne prikazuje. ' +
      'E-mail se nikad ne objavljuje. Svaki unos provjeravamo prije nego što ga označimo kao provjeren.')
    .setCollectEmail(false)
    .setLimitOneResponsePerUser(false)   // no Google sign-in needed
    .setAllowResponseEdits(false)
    .setProgressBar(true)
    .setConfirmationMessage('Hvala! Pčelinjak će se pojaviti na karti kad pregledamo prijavu, obično za nekoliko dana.');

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
  form.addTextItem().setTitle('E-mail za kontakt (ne objavljuje se)')
    .setValidation(FormApp.createTextValidation().requireTextIsEmail().build());
  form.addCheckboxItem().setTitle('Saglasnost').setRequired(true)
    .setChoiceValues(['Saglasan/na sam da se navedeni podaci, prema izboru iz pitanja „Prikaz na karti“, objave na Medonosnoj karti Crne Gore']);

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
