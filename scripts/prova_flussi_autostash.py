#!/usr/bin/env python3
"""Prova (13/12/2026, Cobra): nei flussi di questo repository ogni «git pull --rebase» ha «--autostash».

«Pagine per Google» salva solo alcuni file: gli altri file rifatti restano modificati e «git pull --rebase» si rifiuta
(«cannot pull with rebase: You have unstaged changes»). Il 13/12 alle 17:58 il giro è fallito così, tre tentativi su tre.
"""
import glob, os, re, sys

RADICE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
male = []
for f in sorted(glob.glob(os.path.join(RADICE, ".github", "workflows", "*.yml"))):
    for n, riga in enumerate(open(f, encoding="utf-8"), 1):
        codice = riga.split(" #")[0]
        for m in re.finditer(r"git pull[^|&;]*--rebase[^|&;]*", codice):
            if "--autostash" not in m.group(0):
                male.append(f"{os.path.relpath(f, RADICE)}:{n}: {riga.strip()[:100]}")
for x in male:
    print("NO   " + x)
print("ok   ogni «git pull --rebase» dei flussi ha «--autostash»" if not male else f"{len(male)} da correggere")
sys.exit(1 if male else 0)
