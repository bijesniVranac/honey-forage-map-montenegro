"""Phase 5: seasonal migration plans (April-December) with drive times. Run with QGIS Python.

For every municipal seat: hives winter at a home site (best season forage within 15 km of the seat), then each month may stand
at any candidate site or at home. Exact dynamic programming maximises
    sum(monthly forage) - 5 per move - 3 per hour driven with hives - 1 per hour of inspection driving (2 return trips a month)
(our estimates; sensitivity is printed). Sites over 2.5 km from mapped water or over 1 km from the road network are left out. Speeds are estimates for a loaded van or light truck, by road class and surface.
"""
from pathlib import Path
import numpy as np, pandas as pd, geopandas as gpd, shapely
from osgeo import gdal
from scipy.ndimage import uniform_filter
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra, connected_components
from scipy.spatial import cKDTree
gdal.UseExceptions()
ROOT = Path(__file__).resolve().parents[1]; PRO = ROOT / "data/processed"
REF, GPKG = PRO / "osm_reference.gpkg", PRO / "honey_forage.gpkg"
N = 9; MONTHS = list(range(4, 13)); FIX, HOUR, VISIT, TRIPS = 5, 3, 1, 2
SPEED = {"1": 75, "2": 50, "3": 40, "4": 28, "5": 22, "6": 15, "7": 12}
SOFT = ("unpaved", "gravel", "ground", "dirt", "compacted", "earth", "grass", "fine_gravel", "rock", "pebblestone", "sand", "mud")

# ---- network: every OSM vertex is a node, so bridges do not connect to what they cross
r = gpd.read_file(REF, layer="roads")
r = r[~r.access.isin(["private", "no"]) & ~r.tracktype.isin(["grade4", "grade5"])].explode(index_parts=False).reset_index(drop=True)
v = r.category.str[0].map(SPEED).astype(float)
v = np.where(r.surface.isin(SOFT), np.minimum(v, 18), v)
v = np.minimum(v, r.maxspeed.fillna(200).clip(lower=10))
xy, idx = shapely.get_coordinates(r.geometry.values, return_index=True)
key, inv = np.unique(np.rint(xy * 10).astype(np.int64), axis=0, return_inverse=True); inv = inv.ravel()
node = key / 10.0
same = idx[1:] == idx[:-1]; a, b, e = inv[:-1][same], inv[1:][same], idx[1:][same]
km = np.hypot(*(node[a] - node[b]).T) / 1000; mins = km / v[e] * 60
one = ((r.oneway == "yes") | r.highway.isin(["motorway"])).values[e]
A = np.r_[a, b[~one]]; B = np.r_[b, a[~one]]; T = np.r_[mins, mins[~one]]; K = np.r_[km, km[~one]]
ok = A != B; A, B, T, K = A[ok], B[ok], T[ok], K[ok]
d = pd.DataFrame(dict(A=A, B=B, T=T, K=K)).sort_values("T").drop_duplicates(["A", "B"])
n = len(node); G = coo_matrix((d["T"], (d.A, d.B)), shape=(n, n)).tocsr()
GK = coo_matrix((d.K, (d.A, d.B)), shape=(n, n)).tocsr()
_, lab = connected_components(G, directed=True, connection="strong")
main = np.flatnonzero(lab == np.bincount(lab).argmax()); tree = cKDTree(node[main])
print(f"nodes {n}, in main network {len(main) / n * 100:.1f}%")

# ---- candidate sites and home sites
sites = gpd.read_file(GPKG, layer="apiary_sites")
gap0 = tree.query(np.c_[sites.geometry.x, sites.geometry.y])[0]
sites = sites[(sites.water_m <= 2500) & (gap0 <= 1000)].reset_index(drop=True); print("sites used", len(sites))
SEAT = {"Zeta": "Golubovci"}
mun = gpd.read_file(GPKG, layer="municipalities")
pl = gpd.read_file(REF, layer="places")
def band(f): return gdal.Open(str(PRO / f)).ReadAsArray().astype("float32")
gt = gdal.Open(str(PRO / "elevation.tif")).GetGeoTransform()
f3 = {m: band(f"forage3km_{m:02d}.tif") for m in MONTHS}; score = band("apiary_score.tif"); el = band("elevation.tif")
score[score == 255] = 0
season = sum(np.where(f == 255, 0, f) for f in f3.values())
seats, rows = [], []
for mn in sorted(mun.name):
    c = pl[(pl.name.str.split(" - ").str[0] == SEAT.get(mn, mn)) & pl.place.isin(["city", "town", "village", "suburb"])]
    c = c[c.municipality == mn] if (c.municipality == mn).any() else c
    if c.empty:
        print("no seat point:", mn); continue
    seats.append((mn, c.sort_values("population", ascending=False).geometry.iloc[0]))
Y, X = np.ogrid[:score.shape[0], :score.shape[1]]
home = []
for mn, p in seats:
    C, R = (p.x - gt[0]) / 30, (gt[3] - p.y) / 30
    m = ((Y - R) ** 2 + (X - C) ** 2 <= 500 ** 2) & (score > 0)
    m = m & (score >= 60) if (m & (score >= 60)).any() else m
    s = np.where(m, season, -1); rr, cc = np.unravel_index(s.argmax(), s.shape)
    home.append(dict(label=f"matično mjesto {mn}", x=gt[0] + (cc + .5) * 30, y=gt[3] - (rr + .5) * 30, elevation=float(el[rr, cc]),
                     **{f"forage_{q:02d}": float(f3[q][rr, cc]) for q in MONTHS}))
S = pd.DataFrame(dict(label=[f"{a} ({b})" for a, b in zip(sites.nearest_place, sites.municipality)], site_id=sites.site_id, x=sites.geometry.x, y=sites.geometry.y,
                      elevation=sites.elevation, **{f"forage_{m:02d}": sites[f"forage_{m:02d}"] for m in MONTHS}))
P = pd.concat([S, pd.DataFrame(home)], ignore_index=True); P["site_id"] = P.site_id.fillna(0).astype(int)
gap, nn = tree.query(P[["x", "y"]].values); P["node"] = main[nn]; P["gap_m"] = gap.round()
sx = np.array([[p.x, p.y] for _, p in seats]); seat_node = main[tree.query(sx)[1]]
print("site to road gap m, max", P.gap_m.max(), "over 500 m:", P[P.gap_m > 500].label.tolist())
src = np.unique(np.r_[P.node, seat_node]); pos = {q: i for i, q in enumerate(src)}
D, pred = dijkstra(G, indices=src, return_predecessors=True)
drive = np.array([[D[pos[i], j] for j in P.node] for i in P.node]) / 60 + (P.gap_m.values[:, None] + P.gap_m.values[None, :]) / 1000 / 8
np.fill_diagonal(drive, 0)
td = lambda a, b: D[pos[seat_node[[s[0] for s in seats].index(a)]], seat_node[[s[0] for s in seats].index(b)]] / 60
for q in [("Podgorica", "Nikšić"), ("Podgorica", "Žabljak"), ("Podgorica", "Pljevlja"), ("Bar", "Podgorica"), ("Nikšić", "Plužine"), ("Bijelo Polje", "Berane")]:
    print("drive check", q, round(td(*q), 2), "h")

# ---- optimal plan per seat
F = P[[f"forage_{m:02d}" for m in MONTHS]].values
ns = len(S)
visit = np.array([[D[pos[a], j] for j in P.node] for a in seat_node]) / 60 + P.gap_m.values / 1000 / 8   # seat to site, hours
def plan(h, fix, hour, vis=VISIT, maxleg=4.0):
    use = np.r_[np.arange(ns), h]; hi = len(use) - 1
    c = drive[np.ix_(use, use)]; cost = fix * (c > 0) + hour * c; cost[c > maxleg] = 1e6
    np.fill_diagonal(cost, 0)
    val = np.full(len(use), -1e9); val[hi] = 0                # winter at home
    gain = F[use] - (vis * 2 * TRIPS * visit[h - ns, use])[:, None]
    back = []
    for k in range(N):
        t = val[:, None] - cost; back.append(t.argmax(0)); val = t.max(0) + gain[:, k]
    val = val - cost[:, hi]; j = int(val.argmax()); seq = [j]
    for k in range(N - 1, 0, -1):
        j = int(back[k][j]); seq.append(j)
    return [int(use[q]) for q in seq[::-1]]
def path(i, j):
    s, t, out = pos[P.node[i]], P.node[j], []
    while t != P.node[i]:
        out.append(t); t = pred[s, t]
    out.append(t); out = out[::-1]
    return out, sum(GK[out[q], out[q + 1]] for q in range(len(out) - 1))
legs, summ = [], []
for q, (mn, _) in enumerate(seats):
    h = ns + q; seq = plan(h, FIX, HOUR); full = [h] + seq + [h]
    tot_h = tot_km = moves = 0
    for k in range(len(full) - 1):
        i, j = full[k], full[k + 1]
        if i == j:
            continue
        nodes, dist = path(i, j); moves += 1; tot_h += drive[i, j]; tot_km += dist
        legs.append(dict(town=mn, leg=moves, month=4 + k, kind="home" if k == N else "out", from_place=P.label[i], to_place=P.label[j], to_site_id=int(P.site_id[j]), to_elevation=round(P.elevation[j]),
                         km=round(dist, 1), minutes=round(drive[i, j] * 60), geometry=shapely.LineString(node[nodes]) if len(nodes) > 1 else None))
    fs, fh = F[seq, range(N)].sum(), F[h].sum()
    summ.append(dict(town=mn, plan=" | ".join(P.label[s] for s in seq), site_ids="-".join(str(P.site_id[s]) for s in seq), moves=moves, total_km=round(tot_km), total_hours=round(tot_h, 1), visit_hours=round(2 * TRIPS * visit[q, seq].sum()), visit_hours_home=round(2 * TRIPS * visit[q, h] * N),
                     longest_hours=round(max([0] + [drive[full[k], full[k + 1]] for k in range(N + 1)]), 1), forage_plan=round(fs), forage_home=round(fh), gain_pct=round((fs / fh - 1) * 100) if fh else None))
for mn in {x["town"] for x in legs}:            # where the hives stand in August
    q = [s[0] for s in seats].index(mn); aug = plan(ns + q, FIX, HOUR)[4]
    for x in legs:
        if x["town"] == mn:
            x["summer_site"] = P.label[aug] if aug < ns else "matično mjesto"
g = gpd.GeoDataFrame(legs, crs=32634); g.to_file(GPKG, layer="migration_routes", driver="GPKG")
gpd.GeoDataFrame([dict(town=mn, elevation=round(P.elevation[ns + q]), season_forage=round(F[ns + q].sum()), geometry=shapely.Point(P.x[ns + q], P.y[ns + q])) for q, (mn, _) in enumerate(seats)], crs=32634).to_file(GPKG, layer="migration_home_sites", driver="GPKG")
Q = pd.DataFrame(summ); Q.to_csv(PRO / "migration_plans.csv", index=False, encoding="utf-8-sig")
g.drop(columns="geometry").to_csv(PRO / "migration_legs.csv", index=False, encoding="utf-8-sig")
pd.set_option("display.width", 300, "display.max_colwidth", 170); print(Q.to_string())
for fx, hr, vs in ((0, 0, 0), (5, 3, .5), (5, 3, 1), (10, 5, 1), (5, 3, 2), (15, 8, 2)):
    z = [plan(ns + q, fx, hr, vs) for q in range(len(seats))]
    print("sensitivity: move", fx, "hour", hr, "visit", vs, "| towns that move", sum(any(x != ns + q for x in s) for q, s in enumerate(z)),
          "mean forage", round(np.mean([F[s, range(N)].sum() for s in z])))
