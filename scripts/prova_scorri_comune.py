"""Prova: la guida apre un comune, o i locali vicini a un punto, dall'indirizzo (10/12/2026, Stefano 10:38 «I filtri dei ristoranti non è per comune»).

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
    # 11/12/2026 (prove_server_pronto del privato): si chiede al server se è pronto, non un tempo fisso
    import urllib.request as _ur
    for _ in range(60):
        try:
            _ur.urlopen("http://localhost:8893/", timeout=2).close()
            break
        except Exception:
            time.sleep(0.5)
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
            # 10:54 (Stefano «meglio distanti max 10 km»): #vicino= dal luogo di Events, entro 10 km, conteggi giusti
            pg = b.new_page(locale="it-IT")
            pg.goto("http://localhost:8893/scorri/#vicino=44.49654,11.34230,10,Oratorio di San Filippo Neri", wait_until="networkidle")
            pg.wait_for_timeout(5000)
            t = pg.evaluate("()=>document.body.innerText")
            sez = pg.evaluate("()=>[...document.querySelectorAll('#sezioni button small')].map(e=>e.textContent)")
            if "Vicino a" not in t and "per distanza" not in t:
                DIFETTI.append("#vicino=: il filtro «Vicino a» non è attivo")
            if "Valsamoggia (BO)" in t:
                DIFETTI.append("#vicino=: compare Valsamoggia, a più di 10 km da Bologna centro")
            if any(x.strip() in ("0", "") for x in sez):
                DIFETTI.append(f"#vicino=: una sezione conta 0 locali entro 10 km da Bologna centro ({sez})")
            pg.close()
            b.close()
    finally:
        srv.terminate()

for d in DIFETTI:
    print("FALLITA", d)
print("prova_scorri_comune: " + ("riuscita" if not DIFETTI else "FALLITA"))
sys.exit(1 if DIFETTI else 0)
