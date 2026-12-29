#!/usr/bin/env python3
"""Prova dei «Segnalati da Ach's Dinners» (27/12/2026, chat Dinners; decisioni di Stefano del 27/12).
Sulla pagina montata come si pubblica (radice.py in una cartella temporanea), nel browser:
  - l'indice ha la colonna «ach» e nessun locale con punteggio dalle guide ce l'ha;
  - nel comune di Bologna l'elenco mette prima i segnalati dalle guide, poi tutti gli altri insieme, i locali di Ach in mezzo (29/12 sera);
  - la scheda breve di un Segnalato da Ach dice «Ach's Dinners</span></span> Segnalato» (in inglese «Recommended · Ach's Dinners»);
  - il filtro «Segnalati da Ach's Dinners» esiste e mostra solo loro.
Senza Playwright controlla solo l'indice."""
import os, glob, json, shutil, subprocess, sys, tempfile, threading, functools, http.server, socketserver
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
errori = []
def ok(c, cosa):
    print(("ok   " if c else "NO   ") + cosa)
    if not c: errori.append(cosa)
m = open(os.path.join(R, "scripts", "scorri_modello.html"), encoding="utf-8").read()
ok(m.count("x.ach&&!(x.s>0)") >= 3 and "Ach's Dinners</span></span> Segnalato" in m,   # 29/12 sera: tolto il titolo, le schede li riconoscono ancora
   "scheda breve, scheda completa, vista a tutto schermo e presentazione conoscono i Segnalati da Ach")
idx = json.load(open(glob.glob(os.path.join(R, "idx.*.json"))[0]))
C = idx["col"]
ok("ach" in C and len(C["ach"]) == len(C["n"]), "l'indice ha la colonna «ach» per tutti i locali")
if "ach" in C:
    n = sum(C["ach"]); doppi = sum(1 for a, s in zip(C["ach"], C["s"]) if a and s > 0)
    ok(n > 5000, f"Segnalati da Ach nell'indice: {n}")
    ok(doppi == 0, "nessun Segnalato da Ach ha anche punteggio dalle guide")
try:
    from playwright.sync_api import sync_playwright
except ImportError:
    sync_playwright = None
if sync_playwright and "ach" in C:
    d = tempfile.mkdtemp()
    for f in os.listdir(R):
        if f in ("locale", "sorgenti", ".git", "README.md"): continue
        s = os.path.join(R, f)
        (shutil.copytree if os.path.isdir(s) else shutil.copy)(s, os.path.join(d, f))
    subprocess.run([sys.executable, os.path.join(R, "scripts", "radice.py"), d], check=True, capture_output=True)
    class Muto(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):   # muto: le righe di ogni file servito non servono alla prova
            pass
    srv = socketserver.TCPServer(("127.0.0.1", 0), functools.partial(Muto, directory=d)); threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}/"
    chrome = next((p for p in ("/usr/bin/google-chrome", "/usr/bin/chromium") if os.path.exists(p)), None)
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path=chrome, args=["--no-sandbox"]) if chrome else pw.chromium.launch()
        p = b.new_page(viewport={"width": 390, "height": 844}); p.goto(base, wait_until="load"); p.wait_for_timeout(9000)
        # ordine nel comune di Bologna (29/12/2026 sera, Stefano): prima i segnalati dalle guide, poi tutti gli altri insieme,
        # i locali di Ach mescolati agli altri (non più un gruppo loro in testa)
        o = p.evaluate("""()=>{const r=P.ordinatiSez(P.stato.sez).filter(x=>x.c==="Bologna");return r.map(x=>x.s>0?0:x.ach?1:2)}""")
        resto = [v for v in o if v]
        ok(o == [0] * o.count(0) + resto and 1 in resto and 2 in resto and resto != sorted(resto),
           f"Bologna: segnalati dalle guide, poi gli altri con i locali di Ach in mezzo ({o.count(0)}/{o.count(1)}/{o.count(2)})")
        # filtro: solo loro, e la scheda breve dice «Ach's Dinners»
        p.evaluate("""()=>{P.stato.f={segni:["🧭 Solo Ach's Dinners"]};P.stato.q="";P.tutto()}"""); p.wait_for_timeout(1500)
        n, tutti = p.evaluate("()=>[P.ULT.length,P.ULT.every(x=>x.ach&&!(x.s>0))]")
        ok(n > 5000 and tutti, f"filtro «Segnalati da Ach's Dinners»: {n} locali, solo loro")
        testo = p.evaluate("(document.querySelector('#vista')||document.body).innerText")
        ok("Ach's Dinners" in testo, "le schede brevi dicono «Ach's Dinners»")
        p.close(); b.close()
    srv.shutdown(); shutil.rmtree(d, ignore_errors=True)
print("prova_segnalati_ach: " + ("TUTTO OK" if not errori else "%d ERRORI" % len(errori)))
sys.exit(1 if errori else 0)
