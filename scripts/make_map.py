#!/usr/bin/env python3
"""make_map.py <data folder> <country> <out.json> [river names...]
Outline map for the `place` card. Data: Natural Earth (public domain), github.com/nvkelso/natural-earth-vector/geojson, downloaded into <data folder> the first time:
c.json = ne_50m_admin_0_countries, r.json = ne_10m_rivers_lake_centerlines. Map units: x = longitude * cos(country's latitude), y = -latitude."""
import json, math, os, sys, urllib.request
D, name, out, rivers = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4:]
os.makedirs(D, exist_ok=True)
for f, n in (("c", "ne_50m_admin_0_countries"), ("r", "ne_10m_rivers_lake_centerlines")):
    if not os.path.exists(f"{D}/{f}.json"): urllib.request.urlretrieve(f"https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/{n}.geojson", f"{D}/{f}.part"); os.rename(f"{D}/{f}.part", f"{D}/{f}.json")
F = json.load(open(f"{D}/c.json"))["features"]
rings = lambda g: [r for p in ([g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]) for r in p]
me = [f for f in F if f["properties"]["ADMIN"] == name][0]; big = max(rings(me["geometry"]), key=len)
X = [p[0] for p in big]; Y = [p[1] for p in big]; mx, my = (min(X) + max(X)) / 2, (min(Y) + max(Y)) / 2; c = math.cos(math.radians(my))
def path(r, tol, close=True):
    q = [r[0]]
    for p in r[1:-1]:
        if math.dist(p, q[-1]) >= tol: q.append(p)
    q.append(r[-1]); return "M" + "L".join(f"{p[0] * c:.3f} {-p[1]:.3f}" for p in q) + ("Z" if close else "")
rest = []
for f in F:
    if f is me: continue
    for r in rings(f["geometry"]):
        xs = [p[0] for p in r]; ys = [p[1] for p in r]
        if max(xs) < mx - 75 or min(xs) > mx + 75 or max(ys) < my - 48 or min(ys) > my + 48 or max(max(xs) - min(xs), max(ys) - min(ys)) < .5: continue
        near = abs((min(xs) + max(xs)) / 2 - mx) < 16 and abs((min(ys) + max(ys)) / 2 - my) < 16
        rest.append(path(r, .05 if near else .25))
inside = lambda r: [p for p in r if min(Y) <= p[1] <= max(Y)]      # only the part of the river inside the country
riv = [path(inside(r), .01, False) for f in json.load(open(f"{D}/r.json"))["features"] if f["properties"].get("name") in rivers and f["geometry"] for r in ([f["geometry"]["coordinates"]] if f["geometry"]["type"] == "LineString" else f["geometry"]["coordinates"]) if len(inside(r)) > 1]
json.dump(dict(cos=c, box=[min(X) * c, -max(Y), max(X) * c, -min(Y)], country="".join(path(r, 0) for r in rings(me["geometry"])), rest="".join(rest), rivers="".join(riv)), open(out, "w")); print(out, len("".join(rest)) // 1024, "KB of outlines")
