"""Confini ISTAT dei comuni (openpolis/geojson-italy, CC BY 4.0, gratis): controlla(voci) dice quali punti cadono fuori
dal loro comune, di quanti km e in quale comune cadono. Cartella dei confini: variabile CONFINI o /home/claude/confini/src/geojson."""
import json,re,unicodedata,sys,collections
from shapely.geometry import shape,Point
from shapely.strtree import STRtree
def norm(s):
    s=s.split("/")[0]; s=unicodedata.normalize("NFD",s.lower()); s="".join(c for c in s if unicodedata.category(c)!="Mn"); return re.sub(r"[^a-z0-9]","",s)
F=json.load(open(__import__("os").environ.get("CONFINI","/home/claude/confini/src/geojson")+"/limits_IT_municipalities.geojson"))["features"]
G={};tutti=[];nomi=[]
for f in F:
    p=f["properties"];g=shape(f["geometry"]);G.setdefault((norm(p["name"]),p["prov_acr"].lower()),[]).append(g);G.setdefault((norm(p["name"]),None),[]).append(g);tutti.append(g);nomi.append(p["name"]+" ("+p["prov_acr"]+")")
T=STRtree(tutti)
def dove(la,lo):
    pt=Point(lo,la)
    for i in T.query(pt):
        if tutti[i].contains(pt): return nomi[i]
    return "mare/fuori Italia"
def controlla(voci):
    """voci: (chiave, nome comune, sigla pv o None, lat, lon) -> fuori, ignoti"""
    fuori=[];ignoti=0
    for k,com,pv,la,lo in voci:
        gs=G.get((norm(com),pv)) or G.get((norm(com),None))
        if not gs: ignoti+=1;continue
        pt=Point(lo,la)
        if any(g.buffer(0.003).contains(pt) for g in gs): continue
        d=min(g.distance(pt) for g in gs)*111
        fuori.append((round(d,1),k,com,pv,la,lo,dove(la,lo)))
    fuori.sort(reverse=True);return fuori,ignoti
