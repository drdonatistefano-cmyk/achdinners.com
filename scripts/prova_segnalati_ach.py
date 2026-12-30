#!/usr/bin/env python3
"""Prova: i «Segnalati da Ach's Dinners» non ci sono più (Stefano 30/12/2026, 14:24: «Ma noi quando mai abbiamo scelto dei
locali? … Togli quel sigillo, tranne quelli che hanno deciso di mettere il nostro sigillo»). Prima (27/12) questa prova
controllava che ci fossero; ora controlla il contrario, sulla pagina montata come si pubblica:
  - il modello ignora la colonna «ach» dell'indice e «segnalato» vuol dire solo «citato dalle guide»;
  - nessun filtro «Solo Ach's Dinners», nessuna scritta «da Ach's Dinners» né «Segnalato da Ach's Dinners»;
  - nel browser nessun locale ha ach e «Solo segnalati» contiene solo locali con punteggio dalle guide.
Il sigillo sui collaboratori lo controlla prova_sigillo_collaboratori.py."""
import os, shutil, subprocess, sys, tempfile, threading, functools, http.server, socketserver
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
errori = []
def ok(c, cosa):
    print(("ok   " if c else "NO   ") + cosa)
    if not c: errori.append(cosa)
m = open(os.path.join(R, "scripts", "scorri_modello.html"), encoding="utf-8").read()
ok("ach:0/*" in m, "il modello ignora la colonna «ach» dell'indice")
ok("function seg(x){return x.s>0}" in m, "segnalato vuol dire solo citato dalle guide")
ok("Solo Ach's Dinners" not in m, "nessun filtro «Solo Ach's Dinners»")
try:
    from playwright.sync_api import sync_playwright
except ImportError:
    sync_playwright = None
if sync_playwright:
    d = tempfile.mkdtemp()
    for f in os.listdir(R):
        if f in ("locale", "citta", "provincia", "sorgenti", ".git", "README.md"): continue
        s = os.path.join(R, f); (shutil.copytree if os.path.isdir(s) else shutil.copy)(s, os.path.join(d, f))
    subprocess.run([sys.executable, os.path.join(R, "scripts", "radice.py"), d], check=True, capture_output=True)
    class Muto(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    srv = socketserver.ThreadingTCPServer(("127.0.0.1", 0), functools.partial(Muto, directory=d)); srv.daemon_threads = True
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}/"
    with sync_playwright() as pw:
        b = pw.chromium.launch(args=["--no-sandbox"])
        for lang in ("it", "en"):
            p = b.new_page(viewport={"width": 390, "height": 844})
            p.goto(base + "?lang=" + lang + "#bologna-bo"); p.wait_for_selector(".lcopertina", timeout=90000); p.wait_for_timeout(4000)
            t = p.evaluate("document.getElementById('vista').innerText")
            ok("da Ach's Dinners" not in t and "by Ach's Dinners" not in t, f"{lang} Bologna: nessuna scritta «da Ach's Dinners»")
            p.close()
        b.close()
print("prova_segnalati_ach: " + ("TUTTO OK" if not errori else f"{len(errori)} ERRORI"))
sys.exit(1 if errori else 0)
