#!/usr/bin/env python3
"""Contorni di regioni, province, zone e comuni per le sagome di Luoghi (Stefano 3/12 19:59: «prova a disegnare i contorni
delle zone, delle regioni, delle province, dei comuni; ci sono solo puntini adesso»).
Fonte: confini ISTAT nella versione di openpolis (github.com/openpolis/geojson-italy, licenza CC BY 4.0), gratis.
Le province e le zone si fanno unendo i comuni come li assegna la guida (così combaciano con la guida anche dove le
province sono cambiate, per esempio in Sardegna). Uscita: scorri/contorni/{r,p,z,c}.json, ogni voce
{chiave: [latmin, latmax, lonmin, lonmax, "percorso SVG nel riquadro 100×100, come le sagome"]}.
Uso: python3 scripts/contorni.py CARTELLA_DI_geojson-italy/geojson"""
import glob, json, math, os, re, sys, unicodedata
from shapely.geometry import shape, MultiPolygon, Polygon
from shapely.ops import unary_union
RADICE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = sys.argv[1] if len(sys.argv) > 1 else "/home/claude/confini/src/geojson"
OUT = os.path.join(RADICE, "scorri", "contorni")
def norm(s):
    s = s.split("/")[0].split(" - ")[0]
    s = unicodedata.normalize("NFD", s.lower()); s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]", "", s)
gj = lambda f: json.load(open(os.path.join(SRC, f)))["features"]
ix = json.load(open(glob.glob(os.path.join(RADICE, "ix1.*.json"))[0]))
ex = json.load(open(glob.glob(os.path.join(RADICE, "extra.*.json"))[0]))
g = open(os.path.join(RADICE, "index.html")).read(); a = g.index("const AGZONE=") + 13
AGZONE = json.loads(g[a:g.index(";\n", a)])
regp = ix["regp"]
# comuni dei confini, per nome normalizzato
per_nome = {}
for f in gj("limits_IT_municipalities.geojson"):
    p = f["properties"]; per_nome.setdefault(norm(p["name"]), []).append((p["prov_acr"], norm(p["reg_name"]), shape(f["geometry"])))
COM, manca = {}, []
for nome, pr, la, lo in ex["comuni"]:
    c = per_nome.get(norm(nome), [])
    scelto = [x for x in c if x[0] == pr] or [x for x in c if x[1] == norm(regp.get(pr, ""))] or (c if len(c) == 1 else [])
    if not scelto and c:  # stesso nome in più regioni: il più vicino al punto della guida
        scelto = [min(c, key=lambda x: x[2].centroid.distance(shape({"type": "Point", "coordinates": [lo, la]})))]
    if scelto: COM[pr + "|" + nome] = scelto[0][2]
    else: manca.append(pr + "|" + nome)
def voce(geo, tol=0.006, dec=1):
    if geo.is_empty: return None
    lo0, la0, lo1, la1 = geo.bounds
    cl = math.cos((la0 + la1) / 2 * math.pi / 180); w = max((lo1 - lo0) * cl, .005); h = max(la1 - la0, .005)
    sc = 88 / max(w, h); ox = (100 - w * sc) / 2; oy = (100 - h * sc) / 2
    geo = geo.simplify(max(w, h) * tol / cl if cl else 0.001, preserve_topology=True)
    pol = list(geo.geoms) if isinstance(geo, MultiPolygon) else [geo] if isinstance(geo, Polygon) else [x for x in getattr(geo, "geoms", []) if isinstance(x, Polygon)]
    d = []
    for p in pol:
        if p.area < (max(w, h) ** 2) * 0.0004 / cl: continue   # isolotti troppo piccoli per vedersi
        pts = [(ox + (x - lo0) * cl * sc, oy + (la1 - y) * sc) for x, y in p.exterior.coords]
        s = "M" + " ".join((f"{x:.1f} {y:.1f}" if dec else f"{round(x)} {round(y)}") for x, y in pts[:-1]) + "Z"
        d.append(re.sub(r"\.0\b", "", s))
    return [round(la0, 4), round(la1, 4), round(lo0, 4), round(lo1, 4), "".join(d)] if d else None
os.makedirs(OUT, exist_ok=True)
uscita = {}
uscita["c"] = {k: v for k, v in ((k, voce(gm, 0.02, 0)) for k, gm in COM.items()) if v}   # i comuni più semplici: pesano meno
prov = {}
for k, gm in COM.items(): prov.setdefault(k.split("|")[0], []).append(gm)
uscita["p"] = {p: voce(unary_union(l).buffer(0)) for p, l in prov.items()}
reg = {}
for f in gj("limits_IT_regions.geojson"): reg[norm(f["properties"]["reg_name"])] = shape(f["geometry"])
uscita["r"] = {r: voce(reg[norm(r)]) for r in sorted(set(regp.values())) if norm(r) in reg}
uscita["z"] = {}
for z in AGZONE:
    l = [COM[k] for k in z["c"] if k in COM]
    if l: uscita["z"][z["n"]] = voce(unary_union(l).buffer(0.0005).buffer(-0.0005))
for liv, d in uscita.items():
    d = {k: v for k, v in d.items() if v}
    t = json.dumps(d, ensure_ascii=False, separators=(",", ":"))
    open(os.path.join(OUT, liv + ".json"), "w").write(t)
    print(f"{liv}: {len(d)} contorni, {len(t)//1024} KB")
print(f"comuni della guida senza contorno: {len(manca)}", manca[:15])
