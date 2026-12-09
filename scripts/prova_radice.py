#!/usr/bin/env python3
"""Prova di scripts/radice.py (Scorri pagina principale di achdinners.com, guida di prima in /classica/).
Costruisce in una cartella temporanea la copia come la fa .github/workflows/pubblica.yml, la serve in locale e controlla:
radice = Scorri indicizzabile con titolo, descrizione e canonico della guida, contatore delle visite; Scorri alla radice
carica i locali e i contorni senza errori; /classica/ = la guida di prima (noindex) che carica i suoi locali;
#metodo va alla classica; ?lang=en resta nella guida nuova, tradotta; #cerca=Nome e ?ref=P2#cerca=Bologna restano sullo Scorri e cercano;
/scorri/ rimanda alla radice; un secondo passaggio si ferma; il repository non cambia."""
import http.server, os, shutil, socketserver, subprocess, sys, tempfile, threading
from playwright.sync_api import sync_playwright
RADICE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RADICE, "scripts")); import radice
ok, ko = [], []
prova = lambda n, c: (ok if c else ko).append(n)
t = tempfile.mkdtemp(); site = os.path.join(t, "_site")
shutil.copytree(RADICE, site, ignore=shutil.ignore_patterns(".git", ".github", "README.md", "_site"))
prima = open(os.path.join(RADICE, "index.html"), encoding="utf-8").read()
n, cl = radice.scambia(site)
prova("il repository non cambia", open(os.path.join(RADICE, "index.html"), encoding="utf-8").read() == prima)
prova("radice: è Scorri", radice.SEGNO in n and "window.P=" in n)
prova("radice: indicizzabile", 'name="robots"' not in n[:n.index("</head>")])
prova("radice: titolo e descrizione della guida", "<title>Ach’s Dinners Guide</title>" in n and 'name="description"' in n)
prova("radice: canonico achdinners.com", 'rel="canonical" href="https://achdinners.com/"' in n)
prova("radice: contatore delle visite", "achdinners.goatcounter.com" in n)
prova("radice: nessun indirizzo «../»", '"../' not in n and "(../" not in n)
prova("classica: noindex e base /", 'name="robots" content="noindex"' in cl and '<base href="/">' in cl)
prova("classica: è la guida di prima", "function waDin(" in cl)
import re as _re
_js = _re.search(r'"\./(en\.[0-9a-f]{10}\.js)"', n); _no = _re.search(r'"\./(en\.note\.[0-9a-f]{10}\.json)"', n); _gu = _re.search(r'"\./(en\.guida\.[0-9a-f]{10}\.json)"', n)
prova("radice: inglese con i file della guida di questa pubblicazione", bool(_js and _no and _gu) and _js.group(1) in cl and _no.group(1) in cl
      and all(os.path.exists(os.path.join(site, x.group(1))) for x in (_js, _no, _gu)))
prova("/scorri/ rimanda alla radice", "location.replace" in open(os.path.join(site, "scorri", "index.html")).read())
try: radice.scambia(site); prova("secondo passaggio fermato", False)
except SystemExit: prova("secondo passaggio fermato", True)
class Zitto(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
os.chdir(site)
srv = socketserver.TCPServer(("127.0.0.1", 0), Zitto); porta = srv.server_address[1]
threading.Thread(target=srv.serve_forever, daemon=True).start()
U = f"http://127.0.0.1:{porta}/"
with sync_playwright() as p:
    b = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
    def apri(url, attesa):
        pg = b.new_page(viewport={"width": 390, "height": 844}, has_touch=True); err = []
        pg.on("pageerror", lambda e: err.append(str(e)))
        pg.on("response", lambda r: err.append(f"{r.status} {r.url}") if r.status >= 400 and "favicon" not in r.url and "goatcounter" not in r.url and "zgo.at" not in r.url else None)
        pg.goto(url); pg.wait_for_timeout(attesa); return pg, err
    pg, err = apri(U, 6000)
    prova("radice: Scorri carica i locali", pg.locator("#vista .voce").count() > 5)
    prova("radice: nessun errore né file mancante", not err)
    if err: print("   ", err[:5])
    pg.locator('nav.basso button[data-v="luoghi"]').click(); pg.wait_for_timeout(2500)
    prova("radice: contorni caricati da scorri/contorni/", pg.locator(".tile .sag .conf").count() > 0)
    pg.close()
    pg, err = apri(U + "classica/", 7000)
    prova("classica: la guida carica i suoi locali", pg.locator("button.card").count() > 5)
    prova("classica: nessun errore né file mancante", not err)
    if err: print("   ", err[:5])
    pg.close()
    pg, _ = apri(U + "#metodo", 2500); prova("#metodo va alla classica", "/classica/" in pg.url and pg.url.endswith("#metodo")); pg.close()
    pg, _ = apri(U + "?lang=en", 6000)
    prova("?lang=en resta nella guida nuova ed è in inglese", "/classica/" not in pg.url and pg.evaluate("document.documentElement.lang") == "en"
          and "List" in pg.inner_text("nav.basso") and pg.inner_text("#langbtn .lc").strip() == "IT"); pg.close()
    pg, _ = apri(U + "#cerca=Osteria", 6000)
    prova("#cerca=Osteria resta sullo Scorri e cerca", "/classica/" not in pg.url and pg.locator("#q").count() and pg.input_value("#q") == "Osteria"); pg.close()
    pg, _ = apri(U + "?ref=P2#cerca=Bologna", 6000)
    prova("link delle lettere (?ref=P2#cerca=Bologna) resta sullo Scorri", "/classica/" not in pg.url and pg.locator("#q").count() > 0); pg.close()
    pg, _ = apri(U + "scorri/#cerca=Trattoria", 6000)
    prova("/scorri/ porta alla radice con lo stesso #", pg.url.rstrip("/").endswith("#cerca=Trattoria") and "/scorri/" not in pg.url); pg.close()
    b.close()
srv.shutdown(); shutil.rmtree(t, ignore_errors=True)
for x in ko: print("FALLITA:", x)
print(f"{len(ok)} su {len(ok) + len(ko)} riuscite"); sys.exit(1 if ko else 0)
