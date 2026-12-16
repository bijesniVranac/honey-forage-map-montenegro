"use strict";
const $ = s => document.querySelector(s);
const MONTH = { 1: "januar", 2: "februar", 3: "mart", 4: "april", 5: "maj", 6: "jun", 7: "jul", 8: "avgust", 9: "septembar", 10: "oktobar", 11: "novembar", 12: "decembar" };
const IN_MONTH = { 4: "aprilu", 5: "maju", 6: "junu", 7: "julu", 8: "avgustu", 9: "septembru", 10: "oktobru", 11: "novembru", 12: "decembru" };
const OF_MONTH = { 4: "aprila", 5: "maja", 6: "juna", 7: "jula", 8: "avgusta", 9: "septembra", 10: "oktobra", 11: "novembra", 12: "decembra" };
const SHORT = { 4: "apr", 5: "maj", 6: "jun", 7: "jul", 8: "avg", 9: "sep", 10: "okt", 11: "nov", 12: "dec" };
const WORD = ["", "vrlo slaba", "slaba", "srednja", "dobra", "odlična"];
const LIMITS = [20, 35, 50, 65];                       // same classes as the print maps
const COAST = ["Bar", "Budva", "Herceg Novi", "Kotor", "Tivat", "Ulcinj"];
const CREDIT = 'Paša: Atlas medonosnih biljaka Crne Gore (2023), ESA WorldCover, Copernicus, CGLS, GBIF, OpenStreetMap, MONSTAT | <a href="#izvori" id="creditlink">Svi izvori</a> | <a href="privatnost.html">Privatnost i uslovi</a>';
const wide = () => innerWidth >= 800;
const CREDIT_SHORT = 'Paša: Atlas medonosnih biljaka Crne Gore (2023) i drugi | <a href="#izvori" id="creditlink"><b>Svi izvori</b></a> | <a href="privatnost.html">Privatnost</a>';
// The Google Form where beekeepers add their apiary (methods/google_form.md). The entry ids let the map
// fill in the location, the place and the municipality. While url is empty, the "Dodaj pčelinjak" parts stay hidden.
const FORM = { url: "https://docs.google.com/forms/d/e/1FAIpQLSchSv-GftAfiKZv9qsUYSjjfzu5t_suiFFa2vyz2EoiveCclA/viewform", loc: "763528597", place: "864937445", mun: "952975674",
  // the Apps Script web app that reads the answers sheet (setupLiveMap in methods/create_google_form.gs): new
  // apiaries show at once. It sends only what beekeepers allowed to publish. Empty: only data2/apiaries.json.
  live: "https://script.google.com/macros/s/AKfycbzz96ZwMPM4dfidkYLv-ZKnn18Fl287CS8xCJe_afIEpriu9J58ajlMnYz47yvh--Sc/exec" };
const today = new Date().getMonth() + 1;
let month = today >= 4 ? today : 6;                    // January-March: start with June
let map, meta, places, sites, routes, muns, country, grid, roads, parks, hives, finds, marker, spot = null, town = null, ready = false;

const esc = s => String(s).replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
const plain = s => s.toLowerCase().replace(/đ/g, "dj").normalize("NFD").replace(/[̀-ͯ]/g, "");
const cls = v => LIMITS.filter(l => v >= l).length + 1;
const bees = n => `<span class="bees" role="img" aria-label="${n} od 5 pčelica">${[1, 2, 3, 4, 5].map(i => `<span class="${i > n ? "off" : ""}" aria-hidden="true">🐝</span>`).join("")}</span>`;
const getJSON = u => fetch(u).then(r => { if (!r.ok) throw Error(u); return r.json(); });
function toast(t) {
  $("#toast")?.remove();
  const d = document.createElement("div"); d.id = "toast"; d.role = "status"; d.textContent = t;
  document.body.append(d); setTimeout(() => d.remove(), 4000);
}

// ---------- fixed parts of the page
if (!wide()) $("#legend").open = false;
$("#mlabels").innerHTML = Object.keys(SHORT).map(m => `<button type="button" data-m="${m}" aria-label="${MONTH[m]}">${SHORT[m]}</button>`).join("");
$("#sources").innerHTML = SOURCES.map(([h, list]) => `<h3>${h}</h3><ul>${list.map(([t, d, u]) =>
  `<li><strong>${u ? `<a href="${u}" target="_blank" rel="noopener">${esc(t)}</a>` : esc(t)}</strong><br>${esc(d)}</li>`).join("")}</ul>`).join("");
document.querySelectorAll("[data-size]").forEach(s => fetch(s.closest("a").href, { method: "HEAD" }).then(r => {
  const b = +r.headers.get("content-length"); if (r.ok && b) s.textContent = `(${Math.max(1, Math.round(b / 1e6))} MB)`;
}).catch(() => {}));

document.addEventListener("click", e => {
  const t = e.target, o = t.closest("[data-open]"), m = t.closest("[data-m]");
  if (o) { o.closest("dialog")?.close(); const d = $("#" + o.dataset.open); d.showModal(); d.scrollTop = 0; if (o.textContent.includes("Svi izvori")) $("#izvori").scrollIntoView(); }
  if (t.id === "creditlink") { e.preventDefault(); $("#about").showModal(); $("#izvori").scrollIntoView(); }
  if (t.matches("dialog .close")) t.closest("dialog").close();
  if (t.matches("#card .close")) closeCard();
  if (t.tagName === "DIALOG") t.close();
  if (m) setMonth(+m.dataset.m, true);
});
document.addEventListener("keydown", e => { if (e.key === "Escape" && !document.querySelector("dialog[open]")) { closeCard(); closeLayers(); } });
$("#month").addEventListener("input", e => setMonth(+e.target.value, true));

// ---------- month
const imageUrl = m => `data2/m${String(m).padStart(2, "0")}.png`;
function setMonth(m, user) {
  month = m;
  $("#month").value = m; $("#month").setAttribute("aria-valuetext", MONTH[m]); $("#mname").textContent = MONTH[m];
  document.querySelectorAll("#mlabels button").forEach(b => b.classList.toggle("on", +b.dataset.m === m));
  if (ready && (user || surface === "forage")) setSurface("forage");   // choosing a month shows the forage of that month
  if (spot && !$("#card").hidden) showSpot(spot);
}

// ---------- values under a point, read from a small grid picture (1 km cells)
function valuesAt(lng, lat) {
  const [x0, , , y1] = meta.bounds3857, R = 6378137;
  const cx = Math.floor((R * lng * Math.PI / 180 - x0) / meta.gridPx);
  const cy = Math.floor((y1 - R * Math.log(Math.tan(Math.PI / 4 + lat * Math.PI / 360))) / meta.gridPx);
  if (cx < 0 || cy < 0 || cx >= meta.gridW || cy >= meta.gridH) return null;
  const px = k => { const i = ((cy + k * meta.gridH) * meta.gridW + cx) * 4; return [grid[i], grid[i + 1], grid[i + 2]]; };
  const v = [...px(0), ...px(1), ...px(2)];
  if (v[0] === 255) return null;
  const [r, g, b] = px(3), bits = r | g << 8 | b << 16;
  return { v, species: meta.species.filter((_, i) => bits >> i & 1) };
}
function nearestPlace(lng, lat) {
  let best = null, bd = 1e9; const k = Math.cos(lat * Math.PI / 180);
  for (const p of places.p) { const d = ((p[2] - lng) * k) ** 2 + (p[3] - lat) ** 2; if (d < bd) { bd = d; best = p; } }
  return { name: best[0], town: places.m[best[1]], km: Math.sqrt(bd) * 111.2 };
}
function inRing(x, y, ring) {
  let c = false;
  for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
    const [a, b] = ring[i], [d, e] = ring[j];
    if ((b > y) !== (e > y) && x < (d - a) * (y - b) / (e - b) + a) c = !c;
  }
  return c;
}
const municipalityAt = (x, y) => muns.features.find(f => (f.geometry.type === "Polygon" ? [f.geometry.coordinates] : f.geometry.coordinates)
  .some(p => inRing(x, y, p[0]) && !p.slice(1).some(h => inRing(x, y, h))))?.properties;
const period = s => s.a === s.b ? MONTH[s.a] : `${MONTH[s.a]} – ${MONTH[s.b]}`;
const flowerList = l => `<ul class="flowers">${l.map(s => `<li><span>${esc(s.n)} <em lang="la" class="sub">${esc(s.l)}</em></span><span>${period(s)}</span></li>`).join("")}</ul>`;
const pressure = r => r >= 2 ? "mnogo više nego u prosjeku" : r >= 1.25 ? "više nego u prosjeku" : r >= .8 ? "oko prosjeka" : r >= .5 ? "manje nego u prosjeku" : "mnogo manje nego u prosjeku";

// ---------- card
function closeCard() {
  $("#card").hidden = true; spot = null; marker?.remove();
  history.replaceState(null, "", location.pathname + location.search);
}
function card(html) { const c = $("#card"); c.innerHTML = `<button type="button" class="close" aria-label="Zatvori">✕</button>${html}`; c.hidden = false; $("#layers").hidden = true; }

// ---------- beekeepers add their apiary
let picking = false;                                   // the next tap on the map chooses the apiary's place
function formUrl(s) {
  if (!FORM.url || !s) return FORM.url;
  const q = new URLSearchParams({ usp: "pp_url" }), pl = nearestPlace(s.lng, s.lat), mu = municipalityAt(s.lng, s.lat);
  if (FORM.loc) q.set(`entry.${FORM.loc}`, `${s.lat.toFixed(5)}, ${s.lng.toFixed(5)}`);
  if (FORM.place && pl.km < 3) q.set(`entry.${FORM.place}`, pl.name);
  if (FORM.mun && mu) q.set(`entry.${FORM.mun}`, mu.name);
  return `${FORM.url}?${q}`;
}
const addLink = (s, main) => FORM.url ? `<div class="row"><a class="${main ? "main" : ""}" href="${esc(formUrl(s))}" target="_blank" rel="noopener"><span aria-hidden="true">➕</span>&nbsp;Prijavi pčelinjak na ovom mjestu</a></div>` : "";
if (FORM.url) {
  $("#addbtn").hidden = false; document.querySelectorAll(".addinfo").forEach(e => { e.hidden = false; });
  $("#addform").href = FORM.url;
}
// to find the apiary, the beekeeper gets the map with all roads and places (the start view)
const toBase = () => { closeCard(); closeLayers(); Object.assign(STATE, BASE_ON); setSurface("base"); };
$("#addpick").onclick = () => { $("#add").close(); picking = true; toBase(); toast("Dodirni mjesto pčelinjaka na karti. Približi kartu prstima da budeš precizniji."); };
$("#addhere").onclick = () => {
  $("#add").close(); toBase();
  if (!navigator.geolocation) return toast("Ovaj telefon ne daje lokaciju.");
  toast("Tražim tvoju lokaciju…"); picking = true;
  navigator.geolocation.getCurrentPosition(p => { $("#toast")?.remove(); goTo(p.coords.longitude, p.coords.latitude); },
    () => { picking = false; toast("Lokacija nije dostupna. Uključi lokaciju ili izaberi mjesto na karti."); }, { enableHighAccuracy: true, timeout: 15000 });
};

// ---------- an apiary that a beekeeper has added
const KIND = { pcelinjak: "Pčelinjak", gazdinstvo: "Poljoprivredno gazdinstvo" };
const monthList = m => m === "1-12" ? "cijele godine" : m.split(",").map(n => MONTH[n]).join(", ");
function apiaryCard(a) {
  spot = null; marker?.remove();
  const [lng, lat] = a.c;
  card(`<h2>${esc(a.n)}</h2>
    <p class="sub">${esc(KIND[a.t] || KIND.pcelinjak)}${a.p ? `, ${esc(a.p)}` : ""}${a.o ? `, opština ${esc(a.o)}` : ""}</p>
    <p class="${a.v ? "sub" : "warn"}">${a.v ? "✓ Provjereno" : `Upisao pčelar ${esc(a.d ? a.d.split("-").reverse().join(".") + "." : "")}, još nije provjereno.`}</p>
    ${a.a ? `<p class="sub">Lokacija je približna (oko 1 km).</p>` : ""}
    ${a.k ? `<p><strong>Košnica:</strong> ${a.k}</p>` : ""}
    ${a.h ? `<p>${a.h === "selidba" ? "Pčelar seli košnice; ovo je jedno od mjesta." : "Košnice su ovdje stacionarno."}</p>` : ""}
    ${a.m ? `<p><strong>Košnice su ovdje:</strong> ${monthList(a.m)}</p>` : ""}
    ${a.pr ? `<p><strong>Proizvodi:</strong></p><p class="tags">${a.pr.map(x => `<span>${esc(x)}</span>`).join("")}</p>` : ""}
    ${a.s ? `<p>🍯 Prodaja na kućnom pragu</p>` : ""}
    <div class="row">${a.tel ? `<a class="main" href="tel:${esc(a.tel.replace(/[^\d+]/g, ""))}">📞 ${esc(a.tel)}</a>` : ""}${a.web && /^https?:\/\//.test(a.web) ? `<a href="${esc(a.web)}" target="_blank" rel="noopener">Web</a>` : ""}</div>
    <div class="row"><button type="button" id="apispot">Paša na ovom mjestu</button>${a.a ? "" : `<a href="https://www.google.com/maps/dir/?api=1&destination=${lat},${lng}" target="_blank" rel="noopener">Otvori u navigaciji</a>`}</div>
    <p class="sub">Podatke je upisao pčelar preko forme „Dodaj pčelinjak“.</p>`);
  $("#apispot").onclick = () => showSpot({ lng, lat }, true);
  $("#card").focus({ preventScroll: true });
}

function showSpot(s, focus) {
  const keep = spot === s ? $("#card").scrollTop : 0;
  spot = s;
  const d = valuesAt(s.lng, s.lat), pl = nearestPlace(s.lng, s.lat), mu = municipalityAt(s.lng, s.lat);
  marker?.remove(); marker = new maplibregl.Marker({ color: "#b3261e" }).setLngLat([s.lng, s.lat]).addTo(map);
  if (!d) { card(`<h2>Ovdje nema podataka</h2><p>Dodirni mjesto na kopnu u Crnoj Gori.</p>`); return; }
  const adding = picking; picking = false;
  const c = d.v.map(cls), k = month - 4, top = Math.max(...d.v);
  const best = d.v.map((v, i) => [v, i + 4]).filter(([v]) => v >= 20 && v >= top * .85).map(([, m]) => MONTH[m]);
  const blooms = x => x.a <= x.b ? x.a <= month && month <= x.b : month >= x.a || month <= x.b;
  const now = d.species.filter(blooms).sort((a, b) => b.v - a.v), other = d.species.filter(x => !blooms(x));
  history.replaceState(null, "", `#${s.lat.toFixed(4)},${s.lng.toFixed(4)},${month}`);
  card(`<h2>${s.site ? `Predloženo mjesto br. ${s.site.id}` : pl.km < .3 ? esc(pl.name) : `Kod mjesta ${esc(pl.name)}`}</h2>
    <p class="sub">${s.site ? `kod mjesta ${esc(s.site.p)}, ${s.site.e} m, ${s.site.m ? `najbolje: ${MONTH[s.site.m]}, ` : ""}` : ""}opština ${esc(mu ? mu.name : pl.town)}</p>
    ${adding ? `${addLink(s, true)}<p class="sub">Forma se otvara sa ovom lokacijom. Ako tačka nije dobra, zatvori karticu i dodirni tačnije mjesto.</p>` : ""}
    <h3>Jačina paše u ${IN_MONTH[month]}: ${WORD[c[k]]}</h3>${bees(c[k])}
    <div class="months">${c.map((n, i) => `<button type="button" data-m="${i + 4}" class="${i === k ? "on" : ""}" aria-label="${MONTH[i + 4]}: ${n} od 5">${SHORT[i + 4]}<b>${n}</b></button>`).join("")}</div>
    <p>${best.length ? `<strong>Najbolji mjeseci:</strong> ${best.join(", ")}` : "Paša je ovdje vrlo slaba tokom cijele sezone."}</p>
    ${month > 9 ? "<p>U ovo doba hladnoća i kiša često sprečavaju let pčela.</p>" : ""}
    <h3>Šta cvjeta u ${IN_MONTH[month]}, u krugu od 3 km (procjena)</h3>
    ${now.length ? flowerList(now) : "<p>Nijedna od 22 praćene biljaka.</p>"}
    ${other.length ? `<details><summary>U drugim mjesecima (${other.length})</summary>${flowerList(other)}</details>` : ""}
    ${mu ? `<p class="sub">Košnica u opštini: ${Number(mu.hives).toLocaleString("de-DE")} (popis 2024). U odnosu na pašu, to je ${pressure(mu.rel_pressure)}.</p>` : ""}
    <div class="row"><button type="button" class="main" id="share">Podijeli lokaciju</button><a href="https://www.google.com/maps/dir/?api=1&destination=${s.lat.toFixed(5)},${s.lng.toFixed(5)}" target="_blank" rel="noopener">Otvori u navigaciji</a></div>
    ${adding ? "" : addLink(s)}
    <p class="sub">Ovo je procjena. Izvori: Atlas medonosnih biljaka Crne Gore (2023) i drugi.</p><button type="button" class="link" style="padding:0" data-open="about">Svi izvori podataka</button>`);
  $("#card").scrollTop = keep;
  $("#share").onclick = async () => {
    const data = { title: "Medonosna karta Crne Gore", text: `${pl.name}: paša u ${IN_MONTH[month]} je ${WORD[c[k]]}`, url: location.href };
    try { if (navigator.share) await navigator.share(data); else { await navigator.clipboard.writeText(data.url); toast("Link je kopiran."); } }
    catch (e) { if (e.name !== "AbortError") toast("Dijeljenje nije uspjelo. Kopiraj adresu iz pregledača."); }
  };
  if (focus) $("#card").focus({ preventScroll: true });
}
const pad = () => wide() ? { top: 80, left: 430, right: 410, bottom: 50 } : { top: 70, left: 30, right: 30, bottom: Math.round(map.getContainer().clientHeight * .55) };
function goTo(lng, lat) {
  map.fitBounds([[lng - .04, lat - .03], [lng + .04, lat + .03]], { padding: pad(), maxZoom: 13, animate: !matchMedia("(prefers-reduced-motion:reduce)").matches });
  showSpot({ lng, lat }, true);
}

// ---------- my location, search
$("#locate").onclick = () => {
  if (!ready) return;
  if (!navigator.geolocation) return toast("Ovaj telefon ne daje lokaciju.");
  toast("Tražim tvoju lokaciju…");
  navigator.geolocation.getCurrentPosition(p => { $("#toast")?.remove(); goTo(p.coords.longitude, p.coords.latitude); },
    () => toast("Lokacija nije dostupna. Uključi lokaciju na telefonu i dozvoli je."), { enableHighAccuracy: true, timeout: 15000 });
};
$("#find").onclick = () => { $("#search").showModal(); $("#q").focus(); };
$("#q").oninput = () => {
  const q = plain($("#q").value.trim());
  if (q.length < 2 || !places) { $("#results").innerHTML = ""; return; }
  const hit = places.p.map((p, i) => ({ p, i, n: plain(p[0]) })).filter(h => h.n.includes(q))
    .sort((a, b) => (b.n === q) - (a.n === q) || b.n.startsWith(q) - a.n.startsWith(q) || a.p[4] - b.p[4]).slice(0, 12);
  $("#results").innerHTML = hit.length ? hit.map(h => `<li><button type="button" data-i="${h.i}"><strong>${esc(h.p[0])}</strong>, opština ${esc(places.m[h.p[1]])}</button></li>`).join("") : "<li>Nema takvog mjesta. Provjeri naziv.</li>";
};
$("#results").onclick = e => { const b = e.target.closest("button"); if (b && ready) { const p = places.p[+b.dataset.i]; $("#search").close(); goTo(p[2], p[3]); } };

// ---------- layers
// what is on the map: only the borders of municipalities at the start; the user switches on the rest
// the start view is the map of roads and places (the user asked for it on 16.12.2026); the rest is switched on by the user
const BASE_ON = { town: true, village: true, road1: true, road2: true, road3: true, apiaries: true };
const STATE = { mun: true, ...BASE_ON };
const LAYERS = [                                       // key, name, sign, colour, map layers
  ["Mjesta", [["town", "Gradovi", "dot", "#222", ["town", "towndot"]], ["village", "Sela", "dot small", "#222", ["village", "villagedot"]], ["hamlet", "Zaseoci", "dot small", "#777", ["hamlet", "hamletdot"]], ["quarter", "Gradska naselja", "dot small", "#6a51a3", ["quarter", "quarterdot"]], ["locality", "Lokaliteti", "dot small", "#a6761d", ["locality", "localitydot"]]]],
  ["Putevi", [["road1", "Auto-put", "line", "#08306b", ["road1", "road1c"]], ["road2", "Magistralni putevi", "line", "#cb181d", ["road2", "road2c"]], ["road3", "Regionalni putevi", "line", "#f16913", ["road3", "road3c"]], ["road4", "Lokalni putevi", "line thin", "#111"], ["road5", "Ulice i prilazni putevi", "line thin", "#737373"], ["road7", "Makadam i kolski putevi", "line dash", "#7f3b08"], ["rail", "Željeznica", "line dash", "#111"]]],
  ["Pčelarstvo", [["sites", "Mjesta za pčelinjak", "dot", "#d7301f"], ["sites2", "Mjesta dobra samo u jednom mjesecu", "dot", "#fdae61"], ["route", "Selidba kroz sezonu", "line", "#762a83", ["route", "routecase", "stops"]], ["apiaries", "Pčelinjaci koje su upisali pčelari", "dot", "#8c2d04"], ["hives", "Broj košnica po opštinama", "", ""],["finds", "Nalazi sve 22 biljke (GBIF)", "dot", "#c51b7d"]]],
  ["Vode i priroda", [["water", "Rijeke i jezera", "line", "#2b7bba", ["water2", "waterway2"]], ["springs", "Izvori, česme i bunari", "dot small", "#2b7bba"], ["parks", "Nacionalni parkovi", "line", "#8c510a", ["parks", "parksline", "parksname"]]]],
  ["Granice", [["mun", "Granice opština", "line thin", "#333"]]]
];
const ALL = LAYERS.flatMap(g => g[1]), IDS = Object.fromEntries(ALL.map(l => [l[0], l[4] || [l[0]]]));
ALL.forEach(l => { STATE[l[0]] ??= false; });
const FIVE = [["#004529", "odlična"], ["#238443", "dobra"], ["#78c679", "srednja"], ["#d9f0a3", "slaba"], ["#ffffd4", "vrlo slaba"]];
const SURFACES = {
  base: ["Karta sa putevima i mjestima", [["#e9e3dc", "2500 m"], ["#a3694f", "2000 m"], ["#cf9566", "1500 m"], ["#eccb8a", "1000 m"], ["#e7e8a8", "600 m"], ["#a3c47c", "200 m"], ["#6f9f62", "0 m (more)"]]],
  forage: ["Jačina paše po mjesecu", FIVE],
  season: ["Paša za cijelu sezonu", FIVE],
  best: ["Najbolji mjesec za pašu", [["#fde725", "april"], ["#90d743", "maj"], ["#35b779", "jun"], ["#21918c", "jul"], ["#31688e", "avgust"], ["#443983", "septembar"], ["#440154", "oktobar"]]],
  score: ["Pogodnost za pčelinjak", [["#225ea8", "odlična"], ["#41b6c4", "dobra"], ["#a1dab4", "srednja"], ["#ffffcc", "slaba"], ["#bdbdbd", "nije pogodno"]]],
  pressure: ["Košnice u odnosu na pašu", [["#b2182b", "mnogo više od prosjeka"], ["#f4a582", "više od prosjeka"], ["#f7f7f7", "oko prosjeka"], ["#92c5de", "manje od prosjeka"], ["#2166ac", "mnogo manje od prosjeka"]]],
  plant: ["Gdje raste biljka", [["#c51b7d", "vjerovatna u krugu od 3 km"], ["dot", "zabilježen nalaz (GBIF)"]]],
  cover: ["Šume, livade i njive", [["#00441b", "četinari"], ["#41ab5d", "lišćari"], ["#a6dba0", "mješovita i rijetka šuma"], ["#c7a22b", "žbunje"], ["#f7f39a", "livade i pašnjaci"], ["#e78ac3", "njive"], ["#d7301f", "naselja"], ["#bdbdbd", "kamen i golo tlo"], ["#2b7bba", "voda i močvara"]]],
  elevation: ["Nadmorska visina", [["#4d1a02", "preko 1800 m"], ["#993404", "1400–1800 m"], ["#d95f0e", "1000–1400 m"], ["#fe9929", "600–1000 m"], ["#fed98e", "200–600 m"], ["#ffffb2", "do 200 m"]]],
  slope: ["Nagib terena", [["#7a0177", "preko 35°"], ["#c51b8a", "25–35°"], ["#f768a1", "15–25°"], ["#fbb4b9", "5–15°"], ["#feebe2", "do 5° (ravno)"]]],
  aspect: ["Strana terena", [["#d73027", "jug (prisoje)"], ["#fdae61", "zapad"], ["#fee090", "istok"], ["#4575b4", "sjever (osoje)"], ["#d9d9d9", "ravno"]]],
  none: ["Bez boja", []]
};
const LAZY = { road4: "roads_local.geojson", road5: "roads_street.geojson", road7: "roads_track.geojson", rail: "rail.geojson", springs: "springs.json", quarter: "places2.json", locality: "places2.json", sites2: "sites2.json", apiaries: "apiaries.json" };
const dots = (list, f) => collection(list.map(f));
const CONVERT = {
  springs: d => dots(d, p => feature("Point", p)),
  apiaries: (d, loud) => { apiaries = d; if (!d.length && loud) toast(FORM.url ? "Još niko nije upisao pčelinjak. Budite prvi: „Dodaj pčelinjak“ gore." : "Još nema upisanih pčelinjaka."); return dots(d, x => feature("Point", x.c, { id: x.id, v: x.v ? 1 : 0 })); },
  sites2: d => { sites2 = d; return dots(d, x => feature("Point", x.c, { id: x.id })); },
  quarter: d => dots(d.filter(p => p[3] === 3), p => feature("Point", [p[1], p[2]], { n: p[0] })), locality: d => dots(d.filter(p => p[3] === 4), p => feature("Point", [p[1], p[2]], { n: p[0] }))
};
let sites2 = [], apiaries = [], baseLabels = [];
let surface = /^#[\d.]+,[\d.]+,\d+/.test(location.hash) ? "forage" : "base", plant = 0;   // a shared link opens on its month
function applyLayers() {
  for (const k in STATE) IDS[k].forEach(id => map.getLayer(id) && map.setLayoutProperty(id, "visibility", (k === "finds" ? STATE.finds || surface === "plant" : STATE[k]) ? "visible" : "none"));
  // a place must not be written twice: our own names replace those of the background map
  baseLabels.forEach(([id, filter, outside]) => map.setFilter(id, (/village|other/.test(id) ? STATE.village || STATE.hamlet : STATE.town) ? ["all", filter, outside] : filter));
  $("#tsites").setAttribute("aria-pressed", STATE.sites); $("#troute").setAttribute("aria-pressed", STATE.route);
  document.querySelectorAll("#layers [data-k]").forEach(i => { i.checked = STATE[i.dataset.k]; });
  if (ready) for (const k in LAZY) if (STATE[k] && !loaded[k]) fetchLayer(k);
}
const loaded = {};
function setLayer(k, on) {
  if (!ready) return;
  STATE[k] = on; applyLayers();
  if (on && LAZY[k] && !loaded[k]) fetchLayer(k, true);
  else if (on && k === "sites") toast("Dodirni crvenu tačku za podatke o mjestu.");
}
// bigger files are fetched only when their layer is on; loud: the user turned it on, so say what happens
function fetchLayer(k, loud) {
  loaded[k] = true; if (loud) toast("Učitavam…");
  (k === "apiaries" ? loadApiaries() : getJSON("data2/" + LAZY[k])).then(d => { if (loud) $("#toast")?.remove(); map.getSource(k).setData(CONVERT[k] ? CONVERT[k](d, loud) : d); })
    .catch(() => { loaded[k] = false; if (loud) { setLayer(k, false); toast("Podaci se nisu učitali. Provjeri internet."); } });
}
// apiaries: straight from the form's answers when the web app answers, else the file made by scripts/18
async function loadApiaries() {
  const live = FORM.live ? await getJSON(FORM.live).catch(() => null) : null;
  if (!Array.isArray(live)) return getJSON("data2/apiaries.json");
  return live.map(a => {
    if (!a.c) {                                   // no point given: the village it names, so approximate
      const pl = places.p.find(p => plain(p[0]) === plain(a.p || "") && (!a.o || places.m[p[1]] === a.o));
      if (pl) a.c = [pl[2], pl[3]], a.a = true;
    }
    return a;
  }).filter(a => a.c && country.some(p => inRing(a.c[0], a.c[1], p[0]) && !p.slice(1).some(h => inRing(a.c[0], a.c[1], h))));
}
// back from the form in another tab: show the apiary that was just added
document.addEventListener("visibilitychange", () => { if (document.visibilityState === "visible" && FORM.live && loaded.apiaries && ready) fetchLayer("apiaries"); });
$("#tsites").onclick = () => setLayer("sites", !STATE.sites);
function setRoute(on) { setLayer("route", on); if (on) routeCard(); else closeCard(); }
$("#troute").onclick = () => ready && setRoute(!STATE.route);
function plantUrl() {                                                    // the 1 km cells where the chosen plant is likely
  const c = document.createElement("canvas"); c.width = meta.gridW; c.height = meta.gridH;
  const x = c.getContext("2d"), im = x.createImageData(c.width, c.height), n = meta.gridW * meta.gridH;
  for (let i = 0; i < n; i++) { const j = (3 * n + i) * 4; if ((grid[j] | grid[j + 1] << 8 | grid[j + 2] << 16) >> plant & 1) im.data.set([197, 27, 125, 255], i * 4); }
  x.putImageData(im, 0, 0); return c.toDataURL();
}
function surfaceUrl() { return surface === "forage" ? imageUrl(month) : surface === "plant" ? plantUrl() : `data2/${surface}.png`; }
function drawLegend() {
  const [t, list] = SURFACES[surface];
  $("#legendtitle").textContent = surface === "plant" && meta ? "Biljka: " + meta.species[plant].n : surface === "forage" ? "Jačina paše" : t;
  $("#legendlist").innerHTML = (surface === "base" ? `<li class="hint">Nadmorska visina:</li>` : "") + list.map(([c, w]) => `<li><i class="${c === "dot" ? "dot" : ""}" style="background:${c === "dot" ? "#c51b7d" : c}"></i>${w}</li>`).join("") + (surface === "base" ? `<li class="hint">Pomjeri mjesec na dnu da vidiš jačinu paše.</li>` : "");
}
function setSurface(s) {
  surface = s; drawLegend();
  if (!ready) return;
  const picture = !["none", "pressure", "base"].includes(s);
  if (picture) map.getSource("forage").updateImage({ url: surfaceUrl() });
  showBackground(); map.setLayoutProperty("relief", "visibility", s === "base" ? "visible" : "none");
  map.setLayoutProperty("forage", "visibility", picture ? "visible" : "none"); map.setLayoutProperty("pressure", "visibility", s === "pressure" ? "visible" : "none");
  map.setFilter("finds", s === "plant" ? ["==", ["get", "s"], plant] : null);
  applyLayers();
  if ($("#surface")) { $("#surface").value = s; $("#plant").hidden = s !== "plant"; }
}
const key = (kind, c) => kind ? `<i class="key ${kind}" style="--c:${c}" aria-hidden="true"></i>` : `<i class="key num" aria-hidden="true">123</i>`;
function openLayers() {
  if (!ready) return;
  closeCard();
  const p = $("#layers");
  p.innerHTML = `<button type="button" class="close" aria-label="Zatvori">✕</button><h2>Šta je na karti</h2>
    <label for="surface"><strong>Boje na karti</strong></label>
    <select id="surface">${Object.entries(SURFACES).map(([k, [t]]) => `<option value="${k}"${k === surface ? " selected" : ""}>${t}</option>`).join("")}</select>
    <select id="plant" aria-label="Izaberi biljku"${surface === "plant" ? "" : " hidden"}>${meta.species.map((s, i) => [s, i]).sort((a, b) => a[0].n.localeCompare(b[0].n, "sr-Latn")).map(([s, i]) => `<option value="${i}"${i === plant ? " selected" : ""}>${esc(s.n)} (${esc(s.l)})</option>`).join("")}</select>
    ${LAYERS.map(([g, list], n) => `<details class="group"${n < 2 || list.some(l => STATE[l[0]]) ? " open" : ""}><summary>${g}</summary>${list.map(([k, t, kind, c]) => `<label class="opt"><input type="checkbox" data-k="${k}"${STATE[k] ? " checked" : ""}><span>${t}</span>${key(kind, c)}</label>`).join("")}</details>`).join("")}
    <div class="row"><button type="button" id="resetlayers">Vrati početni prikaz</button></div><button type="button" class="link" style="padding:0" data-open="about">Svi izvori podataka</button>`;
  p.hidden = false; p.scrollTop = 0; p.focus({ preventScroll: true });
}
const closeLayers = () => { $("#layers").hidden = true; };
$("#layersbtn").onclick = () => $("#layers").hidden ? openLayers() : closeLayers();
$("#layers").onchange = e => {
  const t = e.target;
  if (t.id === "surface") setSurface(t.value);
  else if (t.id === "plant") { plant = +t.value; setSurface("plant"); }
  else if (t.dataset.k === "route") setRoute(t.checked);
  else if (t.dataset.k) setLayer(t.dataset.k, t.checked);
};
$("#layers").onclick = e => {
  if (e.target.matches(".close")) { closeLayers(); $("#layersbtn").focus(); }
  if (e.target.id === "resetlayers") { Object.assign(STATE, DEFAULTS); setSurface("base"); }
};
const DEFAULTS = { ...STATE };
drawLegend();
const hm = min => min < 60 ? `${min} min` : `${Math.floor(min / 60)} h${min % 60 ? ` ${min % 60} min` : ""}`;
const collection = f => ({ type: "FeatureCollection", features: f });
const feature = (type, coordinates, properties = {}) => ({ type: "Feature", properties, geometry: { type, coordinates } });
function routeCard() {
  spot = null; marker?.remove();
  const name = t => t.startsWith("matično mjesto ") ? `kući (${t.slice(15)})` : t;
  let body = "";
  const lines = town ? routes[town].legs.filter(l => l.m < 13) : [];
  map.getSource("route").setData(collection(lines.map(l => feature("LineString", l.c))));
  map.getSource("stops").setData(collection(lines.flatMap(l => [l.c[0], l.c.at(-1)]).map(c => feature("Point", c))));
  if (town) {
    const r = routes[town];
    if (!r.legs.length) body = `<p>Za opštinu ${esc(town)} selidba se po procjeni ne isplati. Najbolje je ostati kod kuće.</p>`;
    else body = `<p>${COAST.includes(town) ? "Selidba se po procjeni isplati, ali je procjena za primorje nesigurna." : `Oko <strong>${r.g}% više paše</strong> nego kod kuće.`} Vožnja sa košnicama u sezoni: oko ${hm(Math.round(r.h * 60))}.</p>
      <ol>${r.legs.map(l => `<li><strong>${l.m === 13 ? "Krajem decembra" : `Početkom ${OF_MONTH[l.m]}`}:</strong> ${esc(name(l.t))}${l.e ? `, ${l.e} m` : ""}. Vožnja ${l.km} km, oko ${hm(l.min)}.</li>`).join("")}</ol>
      <p class="sub">„Kući“ znači najbolje mjesto do 15 km od grada. Prije selidbe provjeri da li na mjestu već ima pčelinjaka.</p>`;
    if (lines.length) { const b = new maplibregl.LngLatBounds(); lines.forEach(l => l.c.forEach(c => b.extend(c))); map.fitBounds(b, { padding: pad() }); }
  }
  card(`<h2>Selidba kroz sezonu</h2><label for="town">Iz koje opštine krećeš?</label><select id="town"><option value="">Izaberi opštinu</option>${Object.keys(routes).sort((a, b) => a.localeCompare(b, "sr-Latn")).map(t => `<option${t === town ? " selected" : ""}>${esc(t)}</option>`).join("")}</select>${body}`);
  $("#town").onchange = e => { town = e.target.value || null; routeCard(); };
}

// ---------- start
const BLANK = { version: 8, glyphs: "https://tiles.openfreemap.org/fonts/{fontstack}/{range}.pbf", sources: {}, layers: [{ id: "blank", type: "background", paint: { "background-color": "#eef0ec" } }] };
// The forage map shows at once; the background map is slipped under it when (and if) it arrives.
// Two background maps from OpenFreeMap: a pale one (positron) under the forage colours, and a colourful one with all
// roads and places (liberty) for the start view, where beekeepers look for their village. Only one is shown at a time.
const BG = { p: [], b: [] };
async function addStyle(url, prefix) {
  const r = await fetch(url);
  if (!r.ok) throw Error("style " + r.status);
  const st = latinNames(await r.json());
  if (st.sprite && !map.getStyle().sprite) map.setSprite(st.sprite);       // both styles use the same sprite
  Object.entries(st.sources).forEach(([id, src]) => map.addSource(prefix + id, src));
  // only Montenegro is shown: lettering outside it is left out, the rest is under the "outside" layer
  const inside = ["within", { type: "MultiPolygon", coordinates: country }];
  const on = prefix === "b" ? surface === "base" : surface !== "base";
  // under the elevation tints the land cover of the background map is left out
  st.layers.filter(l => l.type !== "fill-extrusion" && l.type !== "background" && !(prefix === "b" && /^(natural_earth|landcover_|park$)/.test(l.id))).forEach(l => {
    const id = prefix + l.id;
    if (l.type === "symbol") l.filter = l.filter ? ["all", l.filter, inside] : inside;
    if (/^label_(village|other|town|city)/.test(l.id)) baseLabels.push([id, l.filter, ["!", inside]]);   // the app draws its own place names
    map.addLayer({ ...l, id, ...(l.source && { source: prefix + l.source }), layout: { ...l.layout, visibility: on ? "visible" : "none" } }, l.type === "symbol" ? "routecase" : "forage");
    BG[prefix].push([id, l.layout?.visibility || "visible"]);
  });
  return st;
}
async function addBackground() {
  const base = addStyle("https://tiles.openfreemap.org/styles/liberty", "b").catch(e => { if (surface === "base") setSurface("forage"); throw e; });
  const st = await addStyle("https://tiles.openfreemap.org/styles/positron", "p");
  // a blue copy of rivers and lakes above the colours, for the "Rijeke i jezera" layer
  for (const [id, type, paint] of [["water", "fill", { "fill-color": "#2b7bba" }], ["waterway", "line", { "line-color": "#2b7bba", "line-width": ["interpolate", ["linear"], ["zoom"], 7, 1, 13, 3] }]]) {
    const l = st.layers.find(x => x.id === id);
    if (l) map.addLayer({ id: id + "2", type, source: "p" + l.source, "source-layer": l["source-layer"], filter: id === "water" ? ["all", l.filter, ["!=", ["get", "class"], "ocean"]] : l.filter, paint }, "parks");
  }
  await base;
  applyLayers();
}
function showBackground() {
  for (const k in BG) BG[k].forEach(([id, vis]) => map.getLayer(id) && map.setLayoutProperty(id, "visibility", (k === "b") === (surface === "base") ? vis : "none"));
}
// place names in Latin script only
function latinNames(style) {
  style.layers.forEach(l => { if (l.type === "symbol" && JSON.stringify(l.layout?.["text-field"] ?? "").includes("name")) l.layout["text-field"] = ["let", "n", ["to-string", ["coalesce", ["get", "name:sr-Latn"], ["get", "name:latin"], ["get", "name"]]], ["case", ["all", ["in", "Ulcinj", ["var", "n"]], ["in", "Ulqin", ["var", "n"]], ["!", ["in", "Ulcinjsk", ["var", "n"]]]], "Ulcinj", ["let", "i", ["index-of", " - ", ["var", "n"]], ["case", [">", ["var", "i"], 0], ["slice", ["var", "n"], 0, ["var", "i"]], ["var", "n"]]]]]; });
  return style;
}
function loadGrid() {
  return new Promise((ok, bad) => {
    const im = new Image();
    im.onload = () => {
      const c = document.createElement("canvas"); c.width = im.width; c.height = im.height;
      const x = c.getContext("2d", { willReadFrequently: true }); x.drawImage(im, 0, 0); ok(x.getImageData(0, 0, im.width, im.height).data);
    };
    im.onerror = bad; im.src = "data2/grid.png";
  });
}
async function start() {
  const h = location.hash.match(/^#([\d.]+),([\d.]+)(?:,(\d+))?/);
  if (h && h[3] >= 4 && h[3] <= 12) month = +h[3];
  setMonth(month);
  [meta, places, sites, routes, muns, country, roads, parks, hives, finds, grid] = await Promise.all([...["meta.json", "places.json", "sites.json", "routes.json", "municipalities.geojson", "country.json", "roads_main.geojson", "parks.geojson", "hives.json", "finds.json"].map(f => getJSON("data2/" + f)), loadGrid()]);
  map = new maplibregl.Map({
    container: "map", style: BLANK, bounds: [[18.4, 41.82], [20.4, 43.58]], fitBoundsOptions: { padding: wide() ? { top: 10, bottom: 10, left: 330, right: 395 } : { top: 56, bottom: 78, left: 8, right: 8 } },
    maxBounds: [[15, 39.5], [24, 45.5]], maxZoom: 17, dragRotate: false, pitchWithRotate: false, attributionControl: false,
    // the two fonts of the place names are kept with the app, so names also show without internet
    transformRequest: (url, type) => { const m = type === "Glyphs" && decodeURIComponent(url).match(/\/(Noto Sans (?:Regular|Bold))\/(0-255|256-511)\.pbf/); return { url: m ? new URL(`lib/fonts/${m[1]}/${m[2]}.pbf`, location.href).href : url }; },
    locale: { "NavigationControl.ZoomIn": "Približi", "NavigationControl.ZoomOut": "Udalji", "AttributionControl.ToggleAttribution": "Izvori", "Map.Title": "Karta" }
  });
  map.touchZoomRotate.disableRotation();
  map.addControl(new maplibregl.AttributionControl({ compact: !wide(), customAttribution: wide() ? CREDIT : CREDIT_SHORT }));
  if (wide()) map.addControl(new maplibregl.NavigationControl({ showCompass: false }), "bottom-right");
  map.once("style.load", () => {          // do not wait for background tiles: the forage map must show on a weak signal
    const off = { visibility: "none" }, round = { ...off, "line-cap": "round", "line-join": "round" };
    // elevation tints of the start view, as on old printed maps (scripts/19_hypsometry.py)
    map.addSource("relief", { type: "image", url: "data2/relief.jpg", coordinates: meta.corners });
    map.addLayer({ id: "relief", type: "raster", source: "relief", layout: { visibility: surface === "base" ? "visible" : "none" }, paint: { "raster-fade-duration": 0 } });
    map.addSource("forage", { type: "image", url: imageUrl(month), coordinates: meta.corners });
    map.addLayer({ id: "forage", type: "raster", source: "forage", paint: { "raster-opacity": .75, "raster-fade-duration": 0 } });
    map.addSource("mun", { type: "geojson", data: muns });
    map.addLayer({ id: "mun", type: "line", source: "mun", paint: { "line-color": "#333", "line-width": .9, "line-opacity": .7 } });
    map.addLayer({ id: "pressure", type: "fill", source: "mun", layout: off, paint: { "fill-opacity": .75, "fill-color": ["step", ["get", "rel_pressure"], "#2166ac", .5, "#92c5de", .8, "#f7f7f7", 1.25, "#f4a582", 2, "#b2182b"] } }, "mun");
    const line = (id, source, color, w, extra = {}, dash) => map.addLayer({ id, type: "line", source, layout: { ...off, "line-cap": dash ? "butt" : "round", "line-join": "round" }, paint: { "line-color": color, "line-width": ["interpolate", ["linear"], ["zoom"], 7, w[0], 13, w[1]], ...(dash && { "line-dasharray": dash }) }, ...extra });
    map.addSource("parks", { type: "geojson", data: parks });
    map.addLayer({ id: "parks", type: "fill", source: "parks", layout: off, paint: { "fill-color": "#8c510a", "fill-opacity": .15 } });
    map.addLayer({ id: "parksline", type: "line", source: "parks", layout: off, paint: { "line-color": "#8c510a", "line-width": 2.5, "line-dasharray": [2, 1] } });
    map.addSource("roads", { type: "geojson", data: roads }); Object.keys(LAZY).forEach(k => map.addSource(k, { type: "geojson", data: collection([]) }));
    line("road7", "road7", "#7f3b08", [.5, 2], {}, [2, 1.5]); line("road5", "road5", "#737373", [.4, 1.6]);
    line("road4", "road4", "#111", [.6, 2]);
    for (const [k, c, w] of [[3, "#f16913", [1.1, 4]], [2, "#cb181d", [1.7, 5.5]], [1, "#08306b", [2.6, 7]]]) {
      const filter = ["==", ["get", "k"], k];
      line(`road${k}c`, "roads", "#fff", [w[0] + 1.2, w[1] + 2], { filter }); line(`road${k}`, "roads", c, w, { filter });
    }
    line("rail", "rail", "#111", [1.2, 3], {}, [3, 1.5]);
    // hides the neighbouring countries and the sea; the borders stay above it
    map.addSource("outside", { type: "geojson", data: feature("Polygon", [[[0, 30], [40, 30], [40, 56], [0, 56], [0, 30]], ...country.map(p => p[0])]) });
    map.addLayer({ id: "outside", type: "fill", source: "outside", paint: { "fill-color": "#eef0ec", "fill-antialias": false } });
    map.moveLayer("mun");
    map.addSource("route", { type: "geojson", data: collection([]) });
    map.addSource("stops", { type: "geojson", data: collection([]) });
    map.addLayer({ id: "routecase", type: "line", source: "route", layout: round, paint: { "line-color": "#fff", "line-width": 8 } });
    map.addLayer({ id: "route", type: "line", source: "route", layout: round, paint: { "line-color": "#762a83", "line-width": 4.5 } });
    map.addLayer({ id: "stops", type: "circle", source: "stops", layout: off, paint: { "circle-radius": 8, "circle-color": "#fff", "circle-stroke-color": "#762a83", "circle-stroke-width": 4 } });
    map.addSource("sites", { type: "geojson", data: collection(sites.map(s => feature("Point", s.c, { id: s.id }))) });
    map.addLayer({ id: "sites", type: "circle", source: "sites", layout: off, paint: { "circle-radius": ["interpolate", ["linear"], ["zoom"], 7, 6, 12, 11], "circle-color": "#d7301f", "circle-stroke-color": "#fff", "circle-stroke-width": 2 } });
    map.addSource("finds", { type: "geojson", data: collection(finds.map(f => feature("Point", [f[1], f[2]], { s: f[0] }))) });
    map.addLayer({ id: "finds", type: "circle", source: "finds", layout: off, paint: { "circle-radius": 5, "circle-color": "#c51b7d", "circle-stroke-color": "#fff", "circle-stroke-width": 1.5 } });
    const label = (id, source, font, size, color, extra) => map.addLayer({ id, type: "symbol", source, layout: { "text-field": ["get", "n"], "text-font": [font], "text-size": ["interpolate", ["linear"], ["zoom"], 7, size[0], 12, size[1]], "text-optional": true, "icon-optional": true, ...extra }, paint: { "text-color": color, "text-halo-color": "#fff", "text-halo-width": 1.6 } });
    const around = { "text-variable-anchor": ["left", "right", "top", "bottom"], "text-radial-offset": .55, "text-justify": "auto" };
    const points = kind => ({ type: "geojson", data: collection(places.p.filter(p => p[4] === kind).map(p => feature("Point", [p[2], p[3]], { n: p[0], o: p[0] === places.m[p[1]] ? 0 : 1 }))) });
    map.addSource("village", points(1)); map.addSource("town", points(0)); map.addSource("hamlet", points(2));
    map.addSource("hives", { type: "geojson", data: collection(hives.map(h => feature("Point", [h[2], h[3]], { n: `${h[1].toLocaleString("de-DE")} košnica` }))) });
    map.addSource("parksname", { type: "geojson", data: collection(parks.features.map(f => { const b = new maplibregl.LngLatBounds(); (f.geometry.type === "Polygon" ? [f.geometry.coordinates] : f.geometry.coordinates).forEach(p => p[0].forEach(c => b.extend(c))); return feature("Point", b.getCenter().toArray(), { n: f.properties.name }); })) });
    const small = (id, color) => { map.addLayer({ id: id + "dot", type: "circle", source: id, layout: off, paint: { "circle-radius": ["interpolate", ["linear"], ["zoom"], 7, 1, 12, 3], "circle-color": color } }); label(id, id, "Noto Sans Regular", [10, 13], color, { ...off, ...around }); };
    small("locality", "#6b4a0f"); small("hamlet", "#555"); small("quarter", "#54278f");
    map.addLayer({ id: "springs", type: "circle", source: "springs", layout: off, paint: { "circle-radius": ["interpolate", ["linear"], ["zoom"], 7, 1.5, 12, 5], "circle-color": "#2b7bba", "circle-stroke-color": "#fff", "circle-stroke-width": ["interpolate", ["linear"], ["zoom"], 8, 0, 10, 1] } });
    // apiaries the beekeepers added: a honeycomb-brown dot, with a lighter ring while not yet checked
    map.addLayer({ id: "apiaries", type: "circle", source: "apiaries", layout: off, paint: { "circle-radius": ["interpolate", ["linear"], ["zoom"], 7, 5, 12, 9], "circle-color": "#8c2d04", "circle-stroke-color": ["case", ["==", ["get", "v"], 1], "#fff", "#f2a900"], "circle-stroke-width": 2.5 } });
    map.addLayer({ id: "sites2", type: "circle", source: "sites2", layout: off, paint: { "circle-radius": ["interpolate", ["linear"], ["zoom"], 7, 6, 12, 11], "circle-color": "#fdae61", "circle-stroke-color": "#222", "circle-stroke-width": 1.5 } });
    map.addLayer({ id: "villagedot", type: "circle", source: "village", layout: off, paint: { "circle-radius": ["interpolate", ["linear"], ["zoom"], 7, 1, 12, 3.5], "circle-color": "#222", "circle-stroke-color": "#fff", "circle-stroke-width": ["interpolate", ["linear"], ["zoom"], 8, 0, 10, 1] } });
    map.addLayer({ id: "towndot", type: "circle", source: "town", layout: off, paint: { "circle-radius": ["interpolate", ["linear"], ["zoom"], 7, 2.5, 12, 5], "circle-color": "#fff", "circle-stroke-color": "#222", "circle-stroke-width": 1.8 } });
    map.moveLayer("apiaries");   // an apiary placed at its village stays visible over the village dot
    label("village", "village", "Noto Sans Regular", [11, 14], "#222", { ...off, ...around });
    label("parksname", "parksname", "Noto Sans Bold", [12, 15], "#6b3d05", { ...off, "text-max-width": 8 });
    label("hives", "hives", "Noto Sans Bold", [12, 16], "#7a0177", { ...off, "text-allow-overlap": true });
    label("town", "town", "Noto Sans Bold", [12, 18], "#111", { ...off, ...around, "symbol-sort-key": ["get", "o"] });
    map.on("click", e => {
      const p = e.point, box = [[p.x - 16, p.y - 16], [p.x + 16, p.y + 16]];
      const hit = map.queryRenderedFeatures(box, { layers: picking ? ["sites", "sites2"] : ["apiaries", "sites", "sites2"] })[0];   // hidden layers are not hit
      if (hit?.layer.id === "apiaries") { const a = apiaries.find(x => x.id === hit.properties.id); if (a) return apiaryCard(a); }
      const s = hit && [...sites, ...sites2].find(x => x.id === hit.properties.id);
      showSpot(s ? { lng: s.c[0], lat: s.c[1], site: s } : { lng: e.lngLat.lng, lat: e.lngLat.lat }, true);
      if (!wide()) map.easeTo({ center: [spot.lng, spot.lat], offset: [0, -map.getContainer().clientHeight * .24] });   // keep the place visible above the card
    });
    ready = true; setMonth(month); setSurface(surface);
    addBackground().catch(e => console.warn("Podloga nije dostupna:", e.message));
    if (h) goTo(+h[2], +h[1]);
    Object.keys(SHORT).forEach(m => { new Image().src = imageUrl(m); });   // the other months, for instant switching
  });
}
start().catch(e => { console.error(e); toast("Karta se nije učitala. Provjeri internet i osvježi stranicu."); });
if ("serviceWorker" in navigator && location.protocol === "https:") navigator.serviceWorker.register("sw.js");
