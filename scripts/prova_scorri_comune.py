"""Prova: la guida apre un comune dall'indirizzo (10/12/2026, Stefano 10:38 «I filtri dei ristoranti non è per comune»).

Events manda a achdinners.com/#<comune>-<pv> (per esempio #bologna-bo): la guida deve aprire «Sei dentro a» quel comune e
mostrare solo i suoi locali, non quelli della provincia (#cerca=Bologna prendeva anche Valsamoggia).
Senza Playwright controlla solo che il modello abbia la regola.
uso: python3 scripts/prova_scorri_comune.py   (dalla cartella di achdinners.com)
"""
import os
import subprocess
import sys
import time

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIFETTI = []
for f in ("scripts/scorri_modello.html", "scorri/index.html"):
    t = open(os.path.join(R, f), encoding="utf-8").read()
    if "slugC(y.c,y.p)===h" not in t or "apriComune(x.p,x.c)" not in t:
        DIFETTI.append(f"{f}: manca l'apertura del comune da «#<comune>-<pv>»")

try:
    from playwright.sync_api import sync_playwright
except ImportError:
    sync_playwright = None

if sync_playwright and not DIFETTI:
    srv = subprocess.Popen([sys.executable, "-m", "http.server", "8893", "-d", R], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1.5)
    try:
        with sync_playwright() as p:
            b = p.chromium.launch()
            for h, nome in (("bologna-bo", "Bologna"), ("valsamoggia-bo", "Valsamoggia"), ("imola-bo", "Imola")):
                pg = b.new_page(locale="it-IT")
                err = []
                pg.on("pageerror", lambda e: err.append(str(e)))
                pg.goto(f"http://localhost:8893/scorri/#{h}", wait_until="networkidle")
                pg.wait_for_timeout(2500)
                testa = pg.evaluate("()=>{const v=document.querySelector('#vista');return v?v.innerText.slice(0,200):''}")
                if "SEI DENTRO A" not in testa.upper() or nome not in testa:
                    DIFETTI.append(f"#{h}: non apre il comune {nome} ({testa[:80]!r})")
                if err:
                    DIFETTI.append(f"#{h}: errori JavaScript {err[:2]}")
                pg.close()
            b.close()
    finally:
        srv.terminate()

for d in DIFETTI:
    print("FALLITA", d)
print("prova_scorri_comune: " + ("riuscita" if not DIFETTI else "FALLITA"))
sys.exit(1 if DIFETTI else 0)
