"""Prova (11/12/2026, chat Cobra): il flusso «Pagine per Google», che parte a ogni guida nuova, rifà anche Scorri.
Prima prova_scorri cadeva di notte: la guida nuova arrivava con il file della lingua nuovo e scorri/index.html restava indietro."""
import pathlib
import sys

R = pathlib.Path(__file__).resolve().parents[1]
f = (R / ".github/workflows/pagine.yml").read_text(encoding="utf-8")
ok = ("python3 scripts/scorri_dinners.py" in f and "git add scorri/index.html" in f
      and "'index.html'" in f.split("paths:")[1].split("\n")[0]
      and f.index("scorri_dinners.py") < f.index("git add scorri/index.html"))
print("prova_flusso_scorri: " + ("riuscita" if ok else "FALLITA — pagine.yml non rifà Scorri quando cambia la guida"))
sys.exit(0 if ok else 1)
