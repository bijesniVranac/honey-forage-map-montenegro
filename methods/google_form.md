# Prijava pčelinjaka: Google forma

Pčelari i poljoprivredna gazdinstva sami upisuju svoj pčelinjak preko Google forme. Karta čita odgovore direktno iz Google tabele preko male Apps Script web aplikacije, pa se novi pčelinjak vidi odmah (vidi „Prijave odmah na karti“). Dok ta veza nije podešena ili ako ne odgovara, karta prikazuje datoteku `docs/data2/apiaries.json`, koju pravi `scripts/18_apiary_submissions.py` iz izvezenog CSV-a. Skripta čita odgovore **po početku naslova pitanja**, pa naslove ne treba mijenjati.

## Pravljenje forme (jednom)

Najbrže je pokrenuti skriptu [create_google_form.gs](create_google_form.gs): ona napravi formu sa svim pitanjima ispod, tabelu za odgovore i ispiše red `FORM = {...}` koji ide u `docs/app.js` (konstanta `FORM`). Uputstvo je na vrhu te skripte.

Ako formu praviš ručno, podešavanja su:

1. **Settings → Responses:** *Collect email addresses*: **Do not collect**; *Limit to 1 response*: isključeno (da ne traži Google prijavu); *Allow response editing*: isključeno.
2. **Settings → Presentation:** *Show progress bar* uključeno; potvrdna poruka: „Hvala! Pčelinjak je već na karti (osvježite stranicu karte), uz oznaku „još nije provjereno“ dok ga ne pregledamo.“
3. **Responses → Link to Sheets:** nova tabela.
4. **⋮ → Get pre-filled link:** u „Lokacija na mapi“ upiši `KOORDINATE`, u „Mjesto“ `MJESTO`, u „Opština“ izaberi Andrijevica, pa iz dobijenog linka prepiši tri broja `entry.…` u `FORM` u `docs/app.js`.

## Pitanja (tim redom)

| # | Naslov pitanja (tačno ovako) | Tip | Obavezno | Opcije / validacija |
|---|---|---|---|---|
| 1 | `Naziv pčelinjaka ili gazdinstva` | Short answer | da | |
| 2 | `Vrsta` | Multiple choice | da | `Pčelinjak` · `Poljoprivredno gazdinstvo` |
| 3 | `Lokacija na mapi` | Short answer | ne | koordinate ili Google Maps link; popunjava se sama kad se dođe sa karte |
| 4 | `Mjesto (selo ili zaselak)` | Short answer | da | |
| 5 | `Opština` | Dropdown | da | 25 opština, kao na karti |
| 6 | `Broj košnica` | Short answer | ne | broj od 1 do 5000 |
| 7 | `Način držanja` | Multiple choice | ne | `Stacionarno, cijele godine na ovom mjestu` · `Selim košnice (ovo je jedno od mjesta)` |
| 8 | `Mjeseci kada su košnice ovdje` | Checkboxes | ne | `Cijele godine`, pa `Januar` … `Decembar` |
| 9 | `Proizvodi` | Checkboxes | ne | livadski, bagremov, kestenov, lipov, med od žalfije, vrijeskov, maginjin, šumski med (medljikovac), polen, propolis, matični mliječ, rojevi i matice, vosak, uz **Other** |
| 10 | `Prodaja na kućnom pragu` | Multiple choice | ne | `Da` · `Ne` |
| 11 | `Telefon za kupce (objavljuje se)` | Short answer | ne | regex `^\+?[0-9 /()-]{6,20}$` |
| 12 | `Web ili društvene mreže` | Short answer | ne | |
| 13 | `Prikaz na karti` | Multiple choice | da | `Tačna lokacija` · `Približna lokacija (oko 1 km)` · `Ne prikazuj na karti (samo za analizu paše)` |
| 14 | `E-mail za kontakt (ne objavljuje se)` | Short answer | ne | Email |
| 15 | `Saglasnost za objavu` | Checkboxes | da | jedna opcija; uz napomenu da se može povući |
| 16 | `Saglasnost za čuvanje van Crne Gore` | Checkboxes | da | izričita saglasnost za čuvanje kod Googlea van Crne Gore, uz opis rizika (član 50 stav 1 tačka 1) |
| 17 | `Potvrda` | Checkboxes | da | najmanje 16 godina, svoj pčelinjak, pročitana politika privatnosti (član 9) |

## Usklađenost sa Zakonom o zaštiti podataka o ličnosti

Zakon („Sl. list CG“, br. 133/26) traži da pčelar u trenutku prikupljanja dobije osnovne informacije (član 14) i da saglasnost bude jasno odvojena od ostalog (član 8). Zato opis forme kratko kaže ko obrađuje podatke, zašto, gdje se čuvaju, koliko dugo i koja su prava, i vodi na [politiku privatnosti](../docs/privatnost.html). Saglasnosti su tri, svaka sa svojim kvadratićem. Skripta prihvata samo odgovor u kome su označene sve tri. Formu napravljenu prvom verzijom skripte uskladiš funkcijom `updateApiaryForm` iz [create_google_form.gs](create_google_form.gs).

Zahtjev za brisanje ili povlačenje saglasnosti: obriši red u Google tabeli (karta ga skloni najkasnije za minut), a ako je unos i u `apiaries.json`, u `pcelinjaci_pregled.csv` upiši `odbijeno`, pokreni skriptu i objavi `apiaries.json`, pa odgovori pčelaru u roku od mjesec dana. Preuzeti CSV obriši poslije obrade.

## Kako se odgovori koriste

- **Privatnost.** Lokacija pčelinjaka je osjetljiva (krađe košnica), zato pčelar bira prikaz. „Približna“ se na karti pomjera na najbliži čvor mreže od 0,01° (oko 1 km). „Ne prikazuj“ se ne objavljuje uopšte; koristi se samo za kasniju analizu (npr. pravilo o razmaku između pčelinjaka).
- **Objavljuje se:** naziv, vrsta, mjesto, opština, lokacija (prema izboru), broj košnica, način držanja, mjeseci, proizvodi, prodaja, telefon za kupce, web.
- **Ne objavljuje se nikad:** e-mail i vrijeme slanja. Izvezeni CSV i pregledna tabela su u `data/raw/forms/`, koji ne ide na GitHub.
- Bez sve tri saglasnosti skripta unos preskače.
- Svaki novi unos dobija status `na_provjeri`, a u aplikaciji piše „Prijavio pčelar, još nije provjereno“. Kad ga provjeriš, u `data/raw/forms/pcelinjaci_pregled.csv` promijeni `status` u `provjereno` (ili `odbijeno` da se skloni sa karte) i ponovo pokreni skriptu.

## Prijave odmah na karti

Funkcije `setupLiveMap` i `doGet` u [create_google_form.gs](create_google_form.gs) prave malu web aplikaciju koja iz tabele odgovora šalje karti samo ono što se objavljuje: bez e-maila i vremena slanja, bez odgovora kojima fali neka od tri saglasnosti ili kod kojih piše „Ne prikazuj na karti“, a približnu lokaciju zaokruži na 0,01° prije slanja, pa tačna tačka nikad ne napušta tabelu. Odgovor se čuva u kešu 1 minut.

Podešavanje (jednom, oko 5 minuta, u istom Apps Script projektu u kome je napravljena forma):

1. Zamijeni kod cijelom datotekom `create_google_form.gs` i sačuvaj.
2. Pokreni `setupLiveMap` i dozvoli pristup koji Google traži. Funkcija uskladi formu sa zakonom (isto što i `updateApiaryForm`) i doda kolonu **Status na karti** u tabelu.
3. **Deploy → New deployment →** tip **Web app**; *Execute as*: **Me**; *Who has access*: **Anyone**. Klikni Deploy i kopiraj URL koji se završava sa `/exec`.
4. Taj URL ide u `docs/app.js`, u `FORM.live`.

Kad kasnije mijenjaš kod, izaberi **Deploy → Manage deployments → Edit → New version**, da URL ostane isti.

Pregled: u koloni **Status na karti** upiši `provjereno` (na karti piše „✓ Provjereno“) ili `odbijeno` (unos se skloni sa karte). Prazno znači da se prikazuje uz „još nije provjereno“. Unos bez koordinata karta stavlja u selo koje je pčelar naveo, kao približnu lokaciju. Mogući duplikati se ovdje ne traže; za to i dalje služi `scripts/18_apiary_submissions.py`.
