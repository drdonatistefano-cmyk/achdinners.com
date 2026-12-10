"""Prova (10/12/2026, Stefano 15:46): «Da vedere qui vicino» usa i punti veri dei luoghi di Places.
- il file extra del manifest esiste e ha i luoghi;
- nessun punto è condiviso da 3 o più luoghi (il segno dei luoghi messi al centro del comune: prima erano 176 punti così,
  42 luoghi tutti in piazza a Firenze);
- nessun luogo sul centro del comune di Firenze (prima ce n'erano 42).
"""
import collections, json, pathlib, sys
R = pathlib.Path(__file__).resolve().parents[1]
D = []
man = json.loads((R / "manifest.json").read_text())
f = R / man["extra"]
if not f.exists():
    D.append(f"manca {man['extra']}")
else:
    L = json.loads(f.read_text())["luoghi"]
    if len(L) < 1000: D.append(f"troppo pochi luoghi: {len(L)}")
    c = collections.Counter((round(l[4], 4), round(l[5], 4)) for l in L)
    tanti = [(k, n) for k, n in c.items() if n >= 3]
    if tanti: D.append(f"{len(tanti)} punti condivisi da 3+ luoghi (centro del comune?): {tanti[:3]}")
    if (43.7692, 11.2559) in c: D.append("ci sono luoghi sul centro del comune di Firenze")
for x in D: print("FALLITA", x)
print("prova_luoghi_vicini: " + ("riuscita" if not D else "FALLITA")); sys.exit(1 if D else 0)
