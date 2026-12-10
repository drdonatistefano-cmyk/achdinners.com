"""Prova (10/12/2026, Stefano 15:46): i locali col punto fuori dal loro comune non entrano in «Vicino a» né nella mappa.
- punti-fuori-comune.json c'è, ha i punti e un esempio noto (la pizzeria Santa Reparata di Montese, messa a Civitella del
  Tronto, a 342 km);
- il modello e la pagina generata lo leggono e tolgono il punto a quei locali."""
import json, pathlib, sys
R = pathlib.Path(__file__).resolve().parents[1]
D = []
f = R / "punti-fuori-comune.json"
if not f.exists():
    D.append("manca punti-fuori-comune.json (scripts/punti_fuori_comune.py)")
else:
    P = json.loads(f.read_text())["punti"]
    if len(P) < 100: D.append(f"troppo pochi punti scartati: {len(P)}")
    if not any(v[1].startswith("Civitella del Tronto") and k.startswith("MO|") for k, v in P.items()):
        D.append("la pizzeria di Montese messa a Civitella del Tronto non è scartata")
for g in ("scripts/scorri_modello.html", "scorri/index.html"):
    t = (R / g).read_text(encoding="utf-8")
    if 'fetch("../punti-fuori-comune.json")' not in t or 'if(fc[x.p+"|"+x.k]){x.la=null' not in t:
        D.append(f"{g}: non legge punti-fuori-comune.json")
for x in D: print("FALLITA", x)
print("prova_punti_fuori_comune: " + ("riuscita" if not D else "FALLITA")); sys.exit(1 if D else 0)
