// Keeps the app and its data on the phone, so it opens with a weak signal. Change V when files change.
const V = "hf-2", FILES = ["./", "index.html", "style.css", "app.js", "sources.js", "lib/maplibre-gl.js", "lib/maplibre-gl.css", "data/meta.json", "data/places.json", "data/sites.json", "data/routes.json", "data/municipalities.geojson", "data/grid.png", "data/roads_main.geojson", "data/parks.geojson", "data/hives.json", "data/finds.json", ...["Regular", "Bold"].flatMap(f => ["0-255", "256-511"].map(r => `lib/fonts/Noto Sans ${f}/${r}.pbf`)), ...[4, 5, 6, 7, 8, 9].map(m => `data/m0${m}.png`)];
self.addEventListener("install", e => e.waitUntil(caches.open(V).then(c => c.addAll(FILES)).then(() => self.skipWaiting())));
self.addEventListener("activate", e => e.waitUntil(caches.keys().then(k => Promise.all(k.filter(n => n !== V).map(n => caches.delete(n)))).then(() => self.clients.claim())));
self.addEventListener("fetch", e => {
  const u = new URL(e.request.url);
  if (e.request.method !== "GET" || u.origin !== location.origin || u.pathname.endsWith(".pdf")) return;
  e.respondWith(caches.open(V).then(async c => {
    const hit = await c.match(e.request, { ignoreSearch: true });
    const net = fetch(e.request).then(r => { if (r.ok) c.put(e.request, r.clone()); return r; });
    if (hit) { net.catch(() => {}); return hit; }
    return net;
  }));
});
