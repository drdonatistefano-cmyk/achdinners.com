#!/usr/bin/env python3
"""Prova: le iconcine nel foglio dei filtri si vedono tutte (Stefano 30/12/2026: «le iconcine qui non funzionano»).

Le icone delle guide (Michelin, Forchette, Bib Gourmand, Chiocciola…) esistevano ma non avevano un colore: il tratto
restava trasparente e nel cerchietto non si vedeva niente. Qui si controlla:
  - nel modello: ogni icona disegnata (ICP) ha il suo colore --ic-<nome> e la regola data-ic; il tratto ha un ripiego;
  - nel browser: si apre «Filtri» su Ristoranti e su Pizzerie, e ogni iconcina dei riquadri ha un tratto colorato,
    non trasparente, diverso dallo sfondo del suo cerchietto.
"""
import os, re, shutil, subprocess, sys, tempfile, threading, functools, http.server, socketserver

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MOTORE = os.environ.get("MOTORE", "chromium")
errori = 0
def ok(c, cosa):
    global errori
    print(("ok   " if c else "NO   ") + cosa)
    if not c: errori += 1

m = open(os.path.join(R, "scripts", "scorri_modello.html"), encoding="utf-8").read()
nomi = set()
for blocco in re.findall(r"(?:const ICP=\{|Object\.assign\(ICP,\{)(.*?)\}\)?;", m, re.S):
    nomi |= set(re.findall(r"^\s*([a-z]+):'", blocco, re.M))
ok(len(nomi) > 30, f"il modello ha le icone ({len(nomi)})")
senza = sorted(n for n in nomi if f'--ic-{n}:' not in m or f'svg.i[data-ic="{n}"]{{--c:var(--ic-{n})}}' not in m)
# le icone usate solo in posti che non passano da .ic-colore possono restare senza colore proprio, ma il ripiego le copre
ok("svg.i[data-ic]{stroke:var(--c,var(--ic-forch))}" in m, "il tratto delle icone ha un colore di ripiego")
usate = set(re.findall(r'"([a-z]+)"', re.search(r"function icGuida\(v\)\{(.*?)\}\n", m).group(1)))
ok(not (usate & set(senza)), "ogni icona delle guide ha il suo colore" + (f" (mancano: {sorted(usate & set(senza))})" if usate & set(senza) else ""))

try:
    from playwright.sync_api import sync_playwright
except ImportError:
    sync_playwright = None

def serve():
    d = tempfile.mkdtemp()
    for f in os.listdir(R):
        if f in ("locale", "citta", "provincia", "sorgenti", ".git", "README.md"): continue
        s = os.path.join(R, f)
        (shutil.copytree if os.path.isdir(s) else shutil.copy)(s, os.path.join(d, f))
    subprocess.run([sys.executable, os.path.join(R, "scripts", "radice.py"), d], check=True, capture_output=True)
    class Muto(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    srv = socketserver.ThreadingTCPServer(("127.0.0.1", 0), functools.partial(Muto, directory=d)); srv.daemon_threads = True
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{srv.server_address[1]}/"

GUARDA = """()=>{const v=[...document.querySelectorAll('#filtrifoglio .fti svg.i')];
  const tr=c=>{const x=c.match(/[\\d.]+/g)||[];return c==='none'||(x.length>3&&+x[3]===0)};
  return {n:v.length,vuote:v.filter(s=>{const st=getComputedStyle(s).stroke;const bg=getComputedStyle(s.parentElement).backgroundColor;
    return tr(st)||st===bg}).map(s=>s.dataset.ic+' · '+(s.closest('.ftile')||{}).textContent)}}"""

if sync_playwright:
    base = serve()
    with sync_playwright() as pw:
        b = pw.webkit.launch() if MOTORE == "webkit" else pw.chromium.launch(args=["--no-sandbox"])
        for lang, url in (("it", "scorri/"), ("en", "scorri/?lang=en")):
            ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, has_touch=True)
            p = ctx.new_page(); p.goto(base + url); p.wait_for_function("document.querySelectorAll('#vista .voce').length>3", timeout=60000)
            for sez in ("ris", "piz"):
                p.evaluate("s=>{const b=[...document.querySelectorAll('#sezioni button,.ltab button')].find(x=>(s==='piz')===/Pizz/.test(x.textContent));if(b)b.click()}", sez)
                p.wait_for_timeout(300)
                p.evaluate("document.querySelector('.filtrib').click()"); p.wait_for_timeout(500)
                g = p.evaluate(GUARDA)
                ok(g["n"] >= 8, f"{lang} {sez}: il foglio dei filtri ha le iconcine ({g['n']})")
                ok(not g["vuote"], f"{lang} {sez}: tutte le iconcine si vedono" + (f" — vuote: {g['vuote'][:6]}" if g["vuote"] else ""))
                p.keyboard.press("Escape"); p.evaluate("(document.getElementById('filtrifoglio')||{}).hidden=true"); p.wait_for_timeout(200)
            ctx.close()
        b.close()
else:
    print("(playwright non c'è: solo le prove sul modello)")
print("FINE:", "tutto bene" if not errori else f"{errori} errori")
sys.exit(1 if errori else 0)
