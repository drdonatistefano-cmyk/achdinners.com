#!/usr/bin/env python3
"""I locali col punto fuori dal loro comune (10/12/2026, Stefano 15:34-15:46: punti lontani dentro «entro 3 km»; «correggi
tutto quello che c'è da correggere in tutti i siti»).

Ogni punto si confronta col confine ISTAT del comune del locale. Se sta fuori di oltre 1 km è quasi sempre un locale
omonimo trovato altrove (una pizzeria di Montese messa in Abruzzo, ristoranti di Sinnai e Sestu messi a 40 km): la guida
non lo usa per «Vicino a» né per la mappa (punti-fuori-comune.json, nella radice del sito); il locale resta nell'elenco del suo comune.
I dati della guida (archivio, guida_trasparente) non si toccano: l'elenco si rifà quando cambiano.
uso: python3 scripts/esporta_punti_dinners.py /tmp/punti_dinners.json
     CONFINI=cartella/geojson python3 scripts/punti_fuori_comune.py /tmp/punti_dinners.json"""
import json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from confini_comuni import controlla
R = pathlib.Path(__file__).resolve().parents[1]
SOGLIA_KM = 1.0
V = json.loads(pathlib.Path(sys.argv[1]).read_text())
fuori, ignoti = controlla([(x[2] + "|" + str(x[7]), x[1], x[2].lower(), x[3], x[4]) for x in V])
P = {f[1]: [f[0], f[6]] for f in fuori if f[0] > SOGLIA_KM}
(R / "punti-fuori-comune.json").write_text(json.dumps({"soglia_km": SOGLIA_KM, "locali": len(V), "punti": dict(sorted(P.items()))},
    ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
print(f"locali col punto {len(V)}: fuori dal comune di oltre {SOGLIA_KM:g} km {len(P)}; comune non riconosciuto {ignoti}")
