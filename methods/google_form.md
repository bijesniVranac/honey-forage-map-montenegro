# Prijava pčelinjaka: Google forma

Pčelari i poljoprivredna gazdinstva sami upisuju svoj pčelinjak preko Google forme. Odgovori se izvoze kao CSV, a `scripts/18_apiary_submissions.py` ih pretvara u sloj „Prijavljeni pčelinjaci i gazdinstva“ u web aplikaciji. Skripta čita odgovore **po početku naslova pitanja**, pa naslove ne treba mijenjati.

## Pravljenje forme (jednom)

Najbrže je pokrenuti skriptu [create_google_form.gs](create_google_form.gs): ona napravi formu sa svim pitanjima ispod, tabelu za odgovore i ispiše red `FORM = {...}` koji ide u `docs/app.js` (konstanta `FORM`). Uputstvo je na vrhu te skripte.

Ako formu praviš ručno, podešavanja su:

1. **Settings → Responses:** *Collect email addresses*: **Do not collect**; *Limit to 1 response*: isključeno (da ne traži Google prijavu); *Allow response editing*: isključeno.
2. **Settings → Presentation:** *Show progress bar* uključeno; potvrdna poruka: „Hvala! Pčelinjak će se pojaviti na karti kad pregledamo prijavu, obično za nekoliko dana.“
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
| 15 | `Saglasnost` | Checkboxes | da | jedna opcija, saglasnost za objavu |

## Kako se odgovori koriste

- **Privatnost.** Lokacija pčelinjaka je osjetljiva (krađe košnica), zato pčelar bira prikaz. „Približna“ se na karti pomjera na najbliži čvor mreže od 0,01° (oko 1 km). „Ne prikazuj“ se ne objavljuje uopšte; koristi se samo za kasniju analizu (npr. pravilo o razmaku između pčelinjaka).
- **Objavljuje se:** naziv, vrsta, mjesto, opština, lokacija (prema izboru), broj košnica, način držanja, mjeseci, proizvodi, prodaja, telefon za kupce, web.
- **Ne objavljuje se nikad:** e-mail i vrijeme slanja. Izvezeni CSV i pregledna tabela su u `data/raw/forms/`, koji ne ide na GitHub.
- Bez saglasnosti skripta unos preskače.
- Svaki novi unos dobija status `na_provjeri`, a u aplikaciji piše „Prijavio pčelar, još nije provjereno“. Kad ga provjeriš, u `data/raw/forms/pcelinjaci_pregled.csv` promijeni `status` u `provjereno` (ili `odbijeno` da se skloni sa karte) i ponovo pokreni skriptu.
