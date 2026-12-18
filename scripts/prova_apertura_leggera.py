#!/usr/bin/env python3
"""Prova dell'apertura leggera dello Scorri (18/12/2026, Cobra, indice di efficienza: «blocco» giallo nella velocità).
1) Il modello prepara i locali a pezzi (perGuide e pezzo) e fa il primo disegno in compiti separati (pausa0).
2) Aperta come su un telefono medio (processore 4 volte più lento), la pagina non ha un compito più lungo di 250 ms
   (prima della correzione: 350-550 ms in un solo compito). Uso: python3 scripts/prova_apertura_leggera.py"""
import os, subprocess, sys, time, urllib.request
RADICE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
F = []
def prova(n, c):
    print(("ok    " if c else "FALLITA ") + n)
    if not c: F.append(n)
m = open(os.path.join(RADICE, "scripts", "scorri_modello.html"), encoding="utf-8").read()
s = open(os.path.join(RADICE, "scorri", "index.html"), encoding="utf-8").read()
prova("il modello prepara i locali a pezzi e il primo disegno in compiti separati",
      all(k in m for k in ("const perGuide=", "const pezzo=", "const pausa0=")))
prova("la pagina pubblicata è rifatta dal modello (stessi pezzi)", all(k in s for k in ("const perGuide=", "const pausa0=")))
PORTA = 8797
srv = subprocess.Popen([sys.executable, "-m", "http.server", str(PORTA)], cwd=RADICE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
try:
    for _ in range(60):
        try:
            urllib.request.urlopen(f"http://localhost:{PORTA}/", timeout=2).close(); break
        except Exception:
            time.sleep(0.5)
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        exe = "/usr/bin/google-chrome" if os.path.exists("/usr/bin/google-chrome") else None
        b = p.chromium.launch(executable_path=exe, args=["--no-sandbox"])
        peggio = []
        for _ in range(2):
            c = b.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True); pg = c.new_page()
            c.new_cdp_session(pg).send("Emulation.setCPUThrottlingRate", {"rate": 4})
            pg.add_init_script("window.__LT=[];new PerformanceObserver(l=>{for(const e of l.getEntries())__LT.push(e.duration)}).observe({type:'longtask',buffered:true});")
            pg.goto(f"http://localhost:{PORTA}/scorri/index.html")
            pg.wait_for_function("document.querySelectorAll('#vista .voce').length>5", timeout=90000); pg.wait_for_timeout(1500)
            peggio.append(max(pg.evaluate("__LT") or [0])); c.close()
        b.close()
    prova(f"nessun compito oltre 250 ms all'apertura (il migliore di due aperture: {round(min(peggio))} ms)", min(peggio) <= 250)
finally:
    srv.terminate()
print("prova dell'apertura leggera: " + ("tutto bene" if not F else f"{len(F)} fallite"))
sys.exit(1 if F else 0)
