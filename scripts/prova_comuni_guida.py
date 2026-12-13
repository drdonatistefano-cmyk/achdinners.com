#!/usr/bin/env python3
"""Prova di comuni_guida.py (13/12/2026): su un indice finto, (1) i nomi come slugC della pagina (accenti, apostrofi, spazi);
(2) niente doppioni, in ordine; (3) con meno di 1000 comuni non scrive niente; (4) «Pagine per Google» lo rifà, lo salva e avvisa Events se cambia."""
import json, os, sys, tempfile
QUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, QUI)
import comuni_guida as C
errori = []
def ok(c, cosa):
    print(("ok   " if c else "NO   ") + cosa)
    if not c: errori.append(cosa)
ok(C.slug_t("Sant'Agata de' Goti") == "sant-agata-de-goti", "slug con apostrofi")
ok(C.slug_t("Forlì") == "forli" and C.slug_t("Reggio nell'Emilia") == "reggio-nell-emilia", "slug con accenti")
with tempfile.TemporaryDirectory() as d:
    n = 1200
    ix = {"dz": {"c": ["", "Forlì"] + [f"Comune {i}" for i in range(n)], "p": ["", "FC", "BO"]},
          "col": {"c": [1, 1, 0] + list(range(2, n + 2)), "p": [1, 1, 2] + [2] * n}}
    json.dump({"idx": "ix.json"}, open(os.path.join(d, "manifest.json"), "w")); json.dump(ix, open(os.path.join(d, "ix.json"), "w"))
    l = C.comuni(d)
    ok(l == sorted(set(l)) and "forli-fc" in l and len(l) == n + 1, "niente doppioni, righe senza comune saltate")
    ok(C.scrivi(d) == 0 and os.path.exists(os.path.join(d, "comuni.json")), "scrive comuni.json")
    ix["col"] = {"c": [1], "p": [1]}; json.dump(ix, open(os.path.join(d, "ix.json"), "w")); os.remove(os.path.join(d, "comuni.json"))
    ok(C.scrivi(d) == 1 and not os.path.exists(os.path.join(d, "comuni.json")), "elenco corto: non scrive")
Y = open(os.path.join(os.path.dirname(QUI), ".github", "workflows", "pagine.yml"), encoding="utf-8").read()
ok("scripts/comuni_guida.py ." in Y and "comuni.json" in Y.split("git add -A", 1)[1].split("\n", 1)[0], "«Pagine per Google» lo rifà e lo salva")
ok("comuni.json" in Y.split("Avvisa Events", 1)[1], "l'avviso a Events guarda anche comuni.json")
print("prova_comuni_guida:", "riuscita" if not errori else f"{len(errori)} errori"); sys.exit(1 if errori else 0)
