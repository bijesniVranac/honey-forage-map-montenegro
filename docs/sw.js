// Keeps the app and its data on the phone, so it opens with a weak signal. Raise V when files change.
const V = "hf-11", FONTS = ["Regular", "Bold"].flatMap(f => ["0-255", "256-511"].map(r => `lib/fonts/Noto Sans ${f}/${r}.pbf`));
const FILES = ["./", "style.css", "app.js", "sources.js", "lib/maplibre-gl.js", "lib/maplibre-gl.css", ...FONTS, ...["meta.json", "places.json", "sites.json", "routes.json", "municipalities.geojson", "country.json", "grid.png", "relief.jpg", "roads_main.geojson", "parks.geojson", "hives.json", "finds.json", "m04.png", "m05.png", "m06.png", "m07.png", "m08.png", "m09.png", "m10.png", "m11.png", "m12.png"].map(f => "data2/" + f)];
self.addEventListener("install", e => e.waitUntil(caches.open(V).then(c => c.addAll(FILES.map(f => new Request(f, { cache: "reload" })))).then(() => self.skipWaiting())));
self.addEventListener("activate", e => e.waitUntil((async () => {
  const old = (await caches.keys()).filter(n => n !== V);
  await Promise.all(old.map(n => caches.delete(n)));
  await self.clients.claim();
  // an open page of an older version is reloaded once, so nobody stays on the old one
  if (old.length) for (const c of await self.clients.matchAll({ type: "window" })) c.navigate(c.url).catch(() => {});
})()));
self.addEventListener("fetch", e => {
  const u = new URL(e.request.url);
  if (e.request.method !== "GET" || u.origin !== location.origin || u.pathname.endsWith(".pdf")) return;
  const code = e.request.mode === "navigate" || /\/(app|sources)\.js$|\/style\.css$|\/apiaries\.json$/.test(u.pathname);
  e.respondWith((async () => {
    const c = await caches.open(V), hit = await c.match(e.request, { ignoreSearch: true });
    const net = (code ? fetch(u.href, { cache: "no-cache" }) : fetch(e.request)).then(r => { if (r.ok) c.put(code ? u.origin + u.pathname : e.request, r.clone()); return r; });
    if (!hit) return net;
    net.catch(() => {});
    // the page itself: the newest version, unless the signal is too slow; data: at once from the phone
    return code ? Promise.race([net.catch(() => hit), new Promise(ok => setTimeout(() => ok(hit), 4000))]) : hit;
  })());
});
