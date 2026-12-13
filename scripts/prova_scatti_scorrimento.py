#!/usr/bin/env python3
"""Prova degli scatti di Dinners (13/12/2026, coordinamento; Stefano «vanno a scatti»): il gestore dello scorrimento
dell'elenco legge scrollTop/scrollHeight una sola volta per fotogramma (requestAnimationFrame), non a ogni movimento:
leggerle subito dopo l'arrivo di nuove schede costringeva il telefono a ricalcolare lo stile (fotogramma da 50-66 ms)."""
import os, re, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
errori = []
for f in ("scripts/scorri_modello.html", "scorri/index.html"):
    t = open(os.path.join(R, f), encoding="utf-8").read()
    if re.search(r'P\.addEventListener\("scroll",function\(\)\{if\(P\.scrollTop\+P\.clientHeight\*2>P\.scrollHeight', t):
        errori.append(f"{f}: il gestore dello scorrimento legge le misure a ogni movimento")
    if "rqA=requestAnimationFrame" not in t:
        errori.append(f"{f}: manca la lettura una volta per fotogramma")
for e in errori:
    print("NO  ", e)
print("prova_scatti_scorrimento:", "riuscita" if not errori else f"{len(errori)} errori")
sys.exit(1 if errori else 0)
