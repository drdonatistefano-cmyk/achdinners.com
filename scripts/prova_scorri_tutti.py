"""Prova: la scheda «Tutti» (ristoranti e pizzerie insieme) col filtro «Vicino a» (10/12/2026, Stefano 15:16 «fai la 2 ma
ridimensiona i tasti affinché l'estetica sul telefono sia garantita»).

Controlla che:
- da #vicino= (il sigillo di Events) la guida apra la scheda «Tutti», con ristoranti e pizzerie insieme e i temi nascosti;
- il numero di «Tutti» sia la somma di ristoranti e pizzerie;
- sul telefono (360, 390, 430 px) le quattro caselle stiano nella riga, nessun nome tagliato;
- senza il filtro «Vicino a» la scheda sparisca e si torni ai ristoranti.
Senza Playwright controlla solo che il modello abbia la scheda.
uso: python3 scripts/prova_scorri_tutti.py   (dalla cartella di achdinners.com)
"""
import os
import subprocess
import sys
import time

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIFETTI = []
for f in ("scripts/scorri_modello.html", "scorri/index.html"):
    t = open(os.path.join(R, f), encoding="utf-8").read()
    if 'SEZ_TUTTI={k:"tutti"' not in t or "sezVisibili()" not in t or 'stato.sez="tutti"' not in t:
        DIFETTI.append(f"{f}: manca la scheda «Tutti»")

try:
    from playwright.sync_api import sync_playwright
except ImportError:
    sync_playwright = None

U = "http://localhost:8894/scorri/#vicino=44.49654,11.34230,3,Oratorio di San Filippo Neri"
MISURA = """()=>{const v=innerWidth;return [...document.querySelectorAll('#sezioni>*')].map(e=>{const q=e.getBoundingClientRect(),b=e.querySelector('b');
  return {k:e.dataset.k||'agg',n:+((e.querySelector('small')||{}).textContent||'0').replace(/\\D/g,''),l:q.left,r:q.right,v:v,tagliato:b?b.scrollWidth>b.clientWidth+1:false,on:e.classList.contains('on')}})}"""
if sync_playwright and not DIFETTI:
    srv = subprocess.Popen([sys.executable, "-m", "http.server", "8894", "-d", R], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    # 11/12/2026 (prove_server_pronto del privato): si chiede al server se è pronto, non un tempo fisso
    import urllib.request as _ur
    for _ in range(60):
        try:
            _ur.urlopen("http://localhost:8894/", timeout=2).close()
            break
        except Exception:
            time.sleep(0.5)
    try:
        with sync_playwright() as p:
            b = p.chromium.launch()
            for w in (360, 390, 430):
                c = b.new_context(viewport={"width": w, "height": 844}, is_mobile=True, device_scale_factor=2, locale="it-IT")
                pg = c.new_page(); err = []
                pg.on("pageerror", lambda e: err.append(str(e)))
                pg.goto(U, wait_until="networkidle"); pg.wait_for_timeout(3500)
                m = pg.evaluate(MISURA)
                k = {x["k"]: x for x in m}
                if "tutti" not in k:
                    DIFETTI.append(f"{w}px: manca la scheda «Tutti» col filtro «Vicino a»"); c.close(); continue
                if not k["tutti"]["on"]:
                    DIFETTI.append(f"{w}px: da #vicino= la guida non apre «Tutti»")
                if k["tutti"]["n"] != k["rico"]["n"] + k["piz"]["n"] or not k["piz"]["n"]:
                    DIFETTI.append(f"{w}px: «Tutti» {k['tutti']['n']} non è ristoranti {k['rico']['n']} + pizzerie {k['piz']['n']}")
                for x in m:
                    if x["l"] < 0 or x["r"] > w:
                        DIFETTI.append(f"{w}px: la casella {x['k']} esce dalla riga ({x['l']:.0f}-{x['r']:.0f})")
                    if x["tagliato"]:
                        DIFETTI.append(f"{w}px: il nome della scheda {x['k']} è tagliato")
                if pg.evaluate("getComputedStyle(document.getElementById('tempo')).display") != "none":
                    DIFETTI.append(f"{w}px: in «Tutti» i temi restano visibili")
                testo = pg.evaluate("document.getElementById('vista').innerText")
                if "Pizzeria" not in testo or "Ristorante" not in testo:
                    DIFETTI.append(f"{w}px: in «Tutti» non ci sono sia ristoranti sia pizzerie")
                if w == 390:
                    pg.get_by_text("Azzera tutto").first.click(); pg.wait_for_timeout(800)
                    ks = pg.evaluate("[...document.querySelectorAll('#sezioni button[role=tab]')].map(b=>b.dataset.k+(b.classList.contains('on')?'*':''))")
                    if ks != ["rico*", "piz"]:
                        DIFETTI.append(f"senza filtro le schede sono {ks}, attese ristoranti (scelta) e pizzerie")
                if err:
                    DIFETTI.append(f"{w}px: errori nella pagina: {err[:2]}")
                c.close()
            b.close()
    finally:
        srv.terminate()

if DIFETTI:
    print("prova_scorri_tutti: DIFETTI"); [print(" -", d) for d in DIFETTI]; sys.exit(1)
print("prova_scorri_tutti: riuscita")
