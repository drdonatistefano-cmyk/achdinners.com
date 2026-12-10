#!/usr/bin/env python3
"""«Da vedere qui vicino» nella scheda del locale: i luoghi di Places col loro punto vero (10/12/2026, Stefano 15:46
«correggi tutto quello che c'è da correggere in tutti i siti»).

Prima i luoghi avevano i punti di una vecchia copia di Places, e 101 erano messi al centro del loro comune: la scheda di un
ristorante diceva «3′» per un luogo che sta dall'altra parte del comune. Ora ogni luogo prende il punto della mappa di
Places (gli stessi punti, scartati quelli fuori dal loro comune); chi ha solo il centro del comune, o non si trova più su
Places, esce dall'elenco: meglio un luogo in meno che una distanza sbagliata.

Il file extra.<impronta>.json cambia nome (impronta del contenuto, come tutti i file della guida) e manifest.json lo segue.
uso: python3 scripts/esporta_punti_places.py CARTELLA_achplaces /tmp/punti_places.json
     python3 scripts/luoghi_vicini.py /tmp/punti_places.json"""
import hashlib, json, pathlib, sys
R = pathlib.Path(__file__).resolve().parents[1]
man = json.loads((R / "manifest.json").read_text())
vecchio = R / man["extra"]
ex = json.loads(vecchio.read_text())
P = json.loads(pathlib.Path(sys.argv[1]).read_text())
per_nome = {}
for nome, com, la, lo, preciso, *_ in P:
    per_nome.setdefault((nome, com), []).append((la, lo, preciso))
nuovi, tolti, spostati = [], [], 0
for l in ex["luoghi"]:
    v = [q for q in per_nome.get((l[0], l[3]), []) if q[2]]
    if len(v) != 1:
        tolti.append(l[0] + " (" + l[3] + ")"); continue
    la, lo = round(v[0][0], 5), round(v[0][1], 5)
    if (la, lo) != (round(l[4], 5), round(l[5], 5)): spostati += 1
    nuovi.append(l[:4] + [la, lo] + l[6:])
ex["luoghi"] = nuovi
testo = json.dumps(ex, ensure_ascii=False, separators=(",", ":"))
nome = "extra." + hashlib.sha1(testo.encode()).hexdigest()[:10] + ".json"
if nome != vecchio.name:
    (R / nome).write_text(testo, encoding="utf-8")
    vecchio.unlink()   # file generato sostituito dal nuovo (stessa regola delle altre impronte della guida)
    man["extra"] = nome
    (R / "manifest.json").write_text(json.dumps(man, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
print(f"luoghi: {len(nuovi)} tenuti ({spostati} col punto corretto), {len(tolti)} tolti senza punto preciso; file {nome}")
