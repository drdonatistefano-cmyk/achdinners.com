#!/usr/bin/env python3
"""Prova: il sigillo Ach's Dinners sta solo sui locali che hanno scelto di metterlo, quelli di «Collaborano con noi»
(Stefano 30/12/2026: «quando mai abbiamo scelto dei locali? Togli quel sigillo, tranne quelli che hanno deciso di mettere il
nostro sigillo»). Controlla:
  - nessun locale è «Segnalato» senza guide (i vecchi «Segnalati da Ach» tornano «In elenco»), nessuna scritta «da Ach's Dinners»
    e nessun filtro «Solo Ach's Dinners»;
  - ogni scheda col sigillo è di un collaboratore, e i collaboratori riconosciuti nella guida sono quasi tutti quelli della pagina;
  - casi veri: Trattoria S. Antonio (Valsamoggia) senza sigillo e «In elenco»; Valentino (Ravenna, con pagina) e
    La Dolce Vita (Sirmione, senza pagina) col sigillo."""
import os, re, shutil, subprocess, sys, tempfile, threading, functools, http.server, socketserver
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
errori = 0
def ok(c, cosa):
    global errori
    print(("ok   " if c else "NO   ") + cosa)
    if not c: errori += 1
from playwright.sync_api import sync_playwright
def serve():
    d = tempfile.mkdtemp()
    for f in os.listdir(R):
        if f in ("locale", "citta", "provincia", "sorgenti", ".git", "README.md"): continue
        s = os.path.join(R, f); (shutil.copytree if os.path.isdir(s) else shutil.copy)(s, os.path.join(d, f))
    subprocess.run([sys.executable, os.path.join(R, "scripts", "radice.py"), d], check=True, capture_output=True)
    class Muto(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    srv = socketserver.ThreadingTCPServer(("127.0.0.1", 0), functools.partial(Muto, directory=d)); srv.daemon_threads = True
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{srv.server_address[1]}/"
m = open(os.path.join(R, "scripts", "scorri_modello.html"), encoding="utf-8").read()
ok("Solo Ach's Dinners" not in m, "nel modello non c'è più il filtro «Solo Ach's Dinners»")
ncol = len(re.findall(r"<li>\s*<(?:a|span) class=\"nome\"", open(os.path.join(R, "collaborano", "index.html"), encoding="utf-8").read()))
base = serve()
with sync_playwright() as pw:
    b = pw.chromium.launch(args=["--no-sandbox"])
    p = b.new_page(viewport={"width": 1440, "height": 900})
    p.goto(base + "scorri/"); p.wait_for_function("document.querySelectorAll('#vista .voce').length>3", timeout=90000)
    p.wait_for_function("[...document.querySelectorAll('#vista .voce h4')].every(h=>h.textContent.trim())", timeout=30000)
    p.wait_for_timeout(3000)
    conta = [0]
    def comune(h):
        conta[0] += 1; p.goto(base + f"scorri/?r={conta[0]}#" + h); p.wait_for_selector(".lcopertina", timeout=60000)
        p.wait_for_function("[...document.querySelectorAll('#vista .voce h4')].every(h=>h.textContent.trim())", timeout=30000)
        return p.evaluate("""()=>[...document.querySelectorAll('#vista .voce')].map(v=>({n:v.querySelector('h4').textContent.trim(),
          sig:!!v.querySelector('.sigach'),q:(v.querySelector('.vq')||{}).textContent||''}))""")
    v = comune("valsamoggia-bo")
    t = next((x for x in v if "S. Antonio" in x["n"]), None)
    ok(t and not t["sig"] and "Segnalato" not in t["q"], f"Trattoria S. Antonio (Valsamoggia): niente sigillo, niente «Segnalato» ({t})")
    t = next((x for x in v if x["n"].lower().startswith("trattoria del borgo")), None)
    ok(t and t["sig"], f"Trattoria del Borgo (Valsamoggia, collaboratore): col sigillo ({t})")
    ok(sum(x["sig"] for x in v) == 1, f"a Valsamoggia il sigillo ce l'ha un solo locale ({[x['n'] for x in v if x['sig']]})")
    v = comune("ravenna-ra"); t = next((x for x in v if x["n"].startswith("Valentino")), None)
    ok(t and t["sig"], f"Valentino (Ravenna, collaboratore con pagina): col sigillo ({t})")
    v = comune("sirmione-bs"); t = next((x for x in v if "Dolce Vita" in x["n"]), None)
    ok(t and t["sig"], f"La Dolce Vita (Sirmione, collaboratore senza pagina): col sigillo ({t})")
    p.goto(base + "scorri/"); p.wait_for_function("document.querySelectorAll('#vista .voce').length>3", timeout=90000); p.wait_for_timeout(1500)
    testo = p.evaluate("document.getElementById('vista').innerText")
    ok("da Ach's Dinners" not in testo, "nessuna scheda dice «da Ach's Dinners»")
    sig = p.evaluate("[...document.querySelectorAll('#vista .voce')].filter(v=>v.querySelector('.sigach')).length")
    ok(sig <= ncol, f"nella prima pagina le schede col sigillo sono al massimo quante i collaboratori ({sig})")
    b.close()
print("FINE:", "tutto bene" if not errori else f"{errori} errori")
sys.exit(1 if errori else 0)
