#!/usr/bin/env python3
"""Prova: la testata della pagina di un comune («Sei dentro a») è chiara ed elegante, e i numeri si cliccano
(Stefano 30/12/2026: «troppo pesante con tutto quello scuro… più elegante, leggera» e «quei 5 ristoranti, 4 pizzerie e uno
segnalato siano cliccabili al pari dell'altro»). Si apre #monte-san-savino-ar (e #bologna-bo) su telefono e PC:
  - lo sfondo della testata è chiaro (luce media alta) e il nome è scuro;
  - ristoranti, pizzerie, segnalati (e storici) sono pulsanti: ognuno mostra nell'elenco qui sotto esattamente quei locali e
    porta la pagina giù fino all'elenco, senza aprire la scheda di un solo locale (Stefano 30/12 13:44); un secondo clic toglie la scelta;
  - ogni locale della pagina ha il suo nome (prima, aperta da un link, le schede dei non segnalati restavano senza)."""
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
LUCE = """e=>{const m=(getComputedStyle(e).backgroundImage.match(/rgba?\\([^)]*\\)/g)||[getComputedStyle(e).backgroundColor]).map(c=>c.match(/[\\d.]+/g).slice(0,3).map(Number));
  return m.reduce((a,c)=>a+(0.2126*c[0]+0.7152*c[1]+0.0722*c[2])/255,0)/m.length}"""
base = serve()
with sync_playwright() as pw:
    b = pw.chromium.launch(args=["--no-sandbox"])
    for nome, w, h in (("telefono", 390, 844), ("pc", 1440, 900)):
        for com in ("monte-san-savino-ar", "bologna-bo"):
            ctx = b.new_context(viewport={"width": w, "height": h}, has_touch=nome == "telefono"); p = ctx.new_page()
            p.goto(base + "#" + com); p.wait_for_selector(".lcopertina", timeout=90000); p.wait_for_timeout(400)
            # 30/12/2026: aperta da un link, la pagina del comune deve mostrare il nome di ogni locale (i nomi arrivano dopo)
            try: p.wait_for_function("[...document.querySelectorAll('#vista .voce h4')].every(h=>h.textContent.trim())", timeout=15000); nomi = True
            except Exception: nomi = False
            ok(nomi, f"{nome} {com}: ogni locale della pagina ha il suo nome")
            cop = p.locator(".lcopertina")
            ok(cop.evaluate(LUCE) > .82, f"{nome} {com}: la testata è chiara")
            colh = cop.locator("h2").evaluate("e=>getComputedStyle(e).color.match(/\\d+/g).slice(0,3).map(Number).reduce((a,b)=>a+b)")
            ok(colh < 200, f"{nome} {com}: il nome del comune è scuro")
            bt = p.locator(".lnum button[data-l]")
            ok(bt.count() >= 3, f"{nome} {com}: i numeri sono pulsanti ({bt.count()})")
            for k in [x for x in ("rico", "piz", "seg", "sto") if p.locator(f'.lnum button[data-l="{x}"]:not([disabled])').count()]:
                n = int(re.sub(r"\D", "", p.locator(f'.lnum button[data-l="{k}"] b').inner_text()))
                p.locator(f'.lnum button[data-l="{k}"]').click(); p.wait_for_timeout(900)
                ok(p.evaluate("document.getElementById('schermo').hidden&&document.getElementById('pagloc').hidden"), f"{nome} {com}: «{k}» non apre la scheda di un solo locale")
                g = p.evaluate("""k=>{const v=[...document.querySelectorAll('#vista .luogo-pag .voce')];const al=document.getElementById('laltri');
                  const resto=al?+al.textContent.replace(/\\D/g,''):0;const t=document.getElementById('lsel').getBoundingClientRect();
                  const b=document.querySelector('.lnum button[data-l="'+k+'"]');
                  return {n:v.length+resto,su:t.top>=0&&t.top<innerHeight*0.45,on:b&&b.classList.contains('on'),tit:document.getElementById('lsel').textContent}}""", k)
                ok(g["n"] == n, f"{nome} {com}: «{k}» mostra qui sotto la selezione dei suoi {n} locali (mostrati {g['n']})")
                ok(g["su"], f"{nome} {com}: «{k}» porta la pagina giù all'elenco")
                ok(g["on"], f"{nome} {com}: il pulsante «{k}» resta acceso")
                if k in ("seg", "sto"):
                    ok("Tutti i locali" in g["tit"], f"{nome} {com}: c'è «Tutti i locali» per tornare all'elenco intero")
            p.locator(".lnum button.on").first.click(); p.wait_for_timeout(500)
            ok(not p.locator(".lnum button.on").count(), f"{nome} {com}: un secondo clic toglie la selezione")
            ctx.close()
    b.close()
print("FINE:", "tutto bene" if not errori else f"{errori} errori")
sys.exit(1 if errori else 0)
