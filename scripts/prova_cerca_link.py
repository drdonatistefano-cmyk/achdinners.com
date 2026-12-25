#!/usr/bin/env python3
"""Prova dei link condivisi «#cerca=Nome Comune» (bottone WhatsApp, Invia, lettere): 26/12/2026, chat Dinners.
Il 20/12 il link aperto da zero mostrava «Nessun risultato» e 0 locali: i nomi dei locali non segnalati arrivano dopo la
prima schermata e, con l'elenco filtrato vuoto, la pagina non si ridisegnava. Qui, sulla pagina montata come si pubblica
(radice.py in una cartella temporanea), nel browser:
  #cerca=Trattoria Crotto Torino   → compare «Trattoria Crotto» (locale non segnalato: il nome arriva dopo)
  #cerca=Osteria Francescana Modena → compare subito (locale segnalato)
Senza Playwright controlla solo che il modello ridisegni con una ricerca in corso."""
import os, shutil, subprocess, sys, tempfile, threading, functools, http.server, socketserver
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
errori = []
def ok(c, cosa):
    print(("ok   " if c else "NO   ") + cosa)
    if not c: errori.append(cosa)
m = open(os.path.join(R, "scripts", "scorri_modello.html"), encoding="utf-8").read()
ok("if((vuoti||stato.q)&&" in m, "il modello ridisegna quando arrivano i nomi e c'è una ricerca in corso")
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
            p = b.new_page(viewport={"width": 390, "height": 844}); p.goto(base + h, wait_until="load"); p.wait_for_timeout(9000)
            t = p.evaluate("(document.querySelector('#vista')||{}).innerText||''"); p.close(); return t
        t = vedi("#cerca=Trattoria%20Crotto%20Torino")
        ok("Trattoria Crotto" in t, "il link #cerca di un locale non segnalato lo trova (nome arrivato dopo)")
        t = vedi("#cerca=Osteria%20Francescana%20Modena")
        ok("Osteria Francescana" in t, "il link #cerca di un locale segnalato lo trova")
        b.close()
    srv.shutdown(); shutil.rmtree(d, ignore_errors=True)
else:
    print("(Playwright assente: provato solo il modello)")
print("prova_cerca_link: " + ("TUTTO OK" if not errori else "%d ERRORI" % len(errori)))
sys.exit(1 if errori else 0)
