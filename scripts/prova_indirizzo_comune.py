#!/usr/bin/env python3
"""Prova degli indirizzi di comune che usano le altre guide (13/12/2026; Stefano 18:47 «collegamenti perfetti»).
Sulla pagina montata come si pubblica (radice.py in una cartella temporanea), nel browser:
  #bologna-bo                                  → «Sei dentro a» Bologna
  #chatillon-ao@45.74957,7.61325,Châtillon     → il comune (c'è nell'elenco)
  #comune-inesistente-ao@45.6,7.3,Prova        → i locali entro 10 km da quel punto, in ordine di distanza
Senza Playwright controlla solo che il modello abbia le due strade."""
import os, shutil, subprocess, sys, tempfile, threading, functools, http.server, socketserver
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
errori = []
def ok(c, cosa):
    print(("ok   " if c else "NO   ") + cosa)
    if not c: errori.append(cosa)
m = open(os.path.join(R, "scripts", "scorri_modello.html"), encoding="utf-8").read()
ok("slugC(y.c,y.p)===h" in m and "slugC(y.c,y.p)===k" in m and "km:10" in m, "il modello ha #comune e #comune@punto")
ok("function tondiContesto()" in m and 'class="tondo" data-g="p"' in m, "il modello ha i tondi che seguono il comune")
try:
    from playwright.sync_api import sync_playwright
except ImportError:
    sync_playwright = None
if sync_playwright:
    d = tempfile.mkdtemp()
    for f in os.listdir(R):
        if f in ("locale", "sorgenti", ".git", "README.md"): continue
        s = os.path.join(R, f)
        (shutil.copytree if os.path.isdir(s) else shutil.copy)(s, os.path.join(d, f))
    subprocess.run([sys.executable, os.path.join(R, "scripts", "radice.py"), d], check=True, capture_output=True)
    class Muto(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):   # muto: le righe di ogni file servito non servono alla prova
            pass
    H = functools.partial(Muto, directory=d)
    srv = socketserver.TCPServer(("127.0.0.1", 0), H); threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}/"
    chrome = next((p for p in ("/usr/bin/google-chrome", "/usr/bin/chromium") if os.path.exists(p)), None)
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path=chrome, args=["--no-sandbox"]) if chrome else pw.chromium.launch()
        def vedi(h):
            p = b.new_page(viewport={"width": 390, "height": 844}); p.goto(base + h, wait_until="load"); p.wait_for_timeout(6000)
            t = p.evaluate("(document.querySelector('#vista')||{}).innerText||''"); p.close(); return t
        t = vedi("#bologna-bo"); ok("SEI DENTRO A" in t.upper() and "Bologna" in t, "#bologna-bo apre Bologna")
        t = vedi("#chatillon-ao@45.74957,7.61325,Châtillon"); ok("SEI DENTRO A" in t.upper() and "Châtillon" in t, "#chatillon-ao@… apre il comune")
        t = vedi("#comune-inesistente-ao@45.6,7.3,Prova"); ok("per distanza" in t and "SEI DENTRO A" not in t.upper(), "comune senza locali: locali vicini, per distanza")
        # 14/12/2026 (Stefano: «è determinante l'interscambiabilità»): con Bologna aperta i tondi portano a Bologna nelle altre guide
        p = b.new_page(viewport={"width": 390, "height": 844}); p.goto(base + "#bologna-bo", wait_until="load"); p.wait_for_timeout(7000)
        h = p.evaluate("Object.fromEntries([...document.querySelectorAll('.guide .tondo[data-g]')].map(a=>[a.dataset.g,a.getAttribute('href')]))"); p.close()
        ok(h.get("p", "").startswith("https://achplaces.com/#bologna-bo") and h.get("e") == "https://achevents.com/?pv=bo" and h.get("s") == "https://achdishes.com/#comune-bologna", f"tondi di Bologna: {h}")
        p = b.new_page(viewport={"width": 390, "height": 844}); p.goto(base, wait_until="load"); p.wait_for_timeout(5000)
        h = p.evaluate("Object.fromEntries([...document.querySelectorAll('.guide .tondo[data-g]')].map(a=>[a.dataset.g,a.getAttribute('href')]))"); p.close()
        ok(h == {"p": "https://achplaces.com/", "e": "https://achevents.com/", "s": "https://achdishes.com/"}, f"tondi della pagina iniziale: le guide intere {h}")
        b.close()
    srv.shutdown(); shutil.rmtree(d, ignore_errors=True)
print("prova_indirizzo_comune:", "riuscita" if not errori else f"{len(errori)} errori"); sys.exit(1 if errori else 0)
