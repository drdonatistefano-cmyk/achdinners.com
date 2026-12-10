#!/usr/bin/env python3
"""Prova di scripts/radice.py (la guida nuova è la pagina principale di achdinners.com; dal 9/12/2026 la guida classica non
si pubblica più). Costruisce in una cartella temporanea la copia come la fa .github/workflows/pubblica.yml, la serve in locale
e controlla: radice = guida nuova indicizzabile con titolo, descrizione e canonico della guida, contatore delle visite; carica
i locali e i contorni senza errori; /classica/ e mappa.html rimandano alla guida; i vecchi indirizzi #metodo, #guide,
#fonti, #mappa, #mia=… si aprono nella guida nuova; #cerca=Nome e ?ref=P2#cerca=Bologna cercano; ?lang=en è in inglese;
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
n = radice.scambia(site); cl = prima
prova("il repository non cambia", open(os.path.join(RADICE, "index.html"), encoding="utf-8").read() == prima)
prova("radice: è Scorri", radice.SEGNO in n and "window.P=" in n)
prova("radice: indicizzabile", 'name="robots"' not in n[:n.index("</head>")])
prova("radice: titolo e descrizione della guida", "<title>Ach’s Dinners Guide</title>" in n and 'name="description"' in n)
prova("radice: canonico achdinners.com", 'rel="canonical" href="https://achdinners.com/"' in n)
prova("radice: contatore delle visite", "achdinners.goatcounter.com" in n)
prova("radice: nessun indirizzo «../»", '"../' not in n and "(../" not in n)
rimando = open(os.path.join(site, "classica", "index.html"), encoding="utf-8").read()
prova("classica: rimanda alla guida (noindex)", 'location.replace("/"+location.search+location.hash)' in rimando and "noindex" in rimando and "waDin" not in rimando)
prova("vecchie pagine per Google: rimandano, noindex, senza lingua.js", all('location.replace("/"' in open(os.path.join(site, d, x, "index.html"), encoding="utf-8").read()
      and "noindex" in open(os.path.join(site, d, x, "index.html"), encoding="utf-8").read() and "/lingua.js" not in open(os.path.join(site, d, x, "index.html"), encoding="utf-8").read()
      for d in ("citta", "provincia", "locale") for x in sorted(os.listdir(os.path.join(site, d)))[:5]))
prova("mappa del sito: solo la guida", "sitemap-guida.xml" in open(os.path.join(site, "sitemap.xml")).read() and "sitemap-pagine" not in open(os.path.join(site, "sitemap.xml")).read())
prova("mappa.html: rimanda alla mappa della guida", 'location.replace("/"+location.search+"#mappa")' in open(os.path.join(site, "mappa.html"), encoding="utf-8").read())
import re as _re
_js = _re.search(r'"\./(en\.[0-9a-f]{10}\.js)"', n); _no = _re.search(r'"\./(en\.note\.[0-9a-f]{10}\.json)"', n); _gu = _re.search(r'"\./(en\.guida\.[0-9a-f]{10}\.json)"', n)
prova("radice: inglese con i file della guida di questa pubblicazione", bool(_js and _no and _gu) and _js.group(1) in cl and _no.group(1) in cl
      and all(os.path.exists(os.path.join(site, x.group(1))) for x in (_js, _no, _gu)))
prova("en.json coi file inglesi di questa pubblicazione", os.path.exists(os.path.join(site, "en.json")) and _js.group(1) in open(os.path.join(site, "en.json")).read())
prova("le altre pagine ricevono lingua.js", all('<script src="/lingua.js">' in open(os.path.join(site, f), encoding="utf-8").read()
      for f in ("chi-siamo/index.html", "privacy/index.html", "collaborano/index.html")))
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
    pg, _ = apri(U + "classica/#metodo", 6000)
    prova("/classica/#metodo arriva alla guida e apre Come funziona", "/classica/" not in pg.url and pg.locator("#guidefoglio:not([hidden]) .clas-air").count() > 0); pg.close()
    pg, _ = apri(U + "#guide", 6000)
    prova("#guide apre Come lavorano le guide", pg.locator("#guidefoglio:not([hidden])").count() > 0 and "Come lavorano le guide" in pg.inner_text("#guidefoglio")); pg.close()
    pg, _ = apri(U + "#fonti", 6000); prova("#fonti apre Come lavorano le guide", pg.locator("#guidefoglio:not([hidden])").count() > 0); pg.close()
    # 10/12/2026 (Stefano 11:27: le vecchie pagine per Google «devono sparire»): rimandano alla guida
    pg, _ = apri(U + "citta/alba-cn/", 8000)
    prova("/citta/alba-cn/ apre «Sei dentro a» Alba nella guida", pg.url.endswith("/#alba-cn") and "Alba" in pg.inner_text("#vista")[:400]
          and pg.evaluate("document.body.classList.contains('inluogo')")); pg.close()
    pg, _ = apri(U + "locale/piazza-duomo-alba/", 7000)
    prova("/locale/… cerca il locale nella guida", "#cerca=Piazza%20Duomo" in pg.url and pg.locator("#q").count() > 0); pg.close()
    pg, _ = apri(U + "provincia/cn/", 7000)
    prova("/provincia/… cerca la provincia nella guida", pg.url.endswith("#cerca=Cuneo")); pg.close()
    pg, _ = apri(U + "mappa.html", 7000)
    prova("mappa.html apre la mappa della guida", pg.url.endswith("/#mappa") and pg.locator('nav.basso button.on[data-v="mappa"]').count() > 0); pg.close()
    import base64, json as _json
    cod = base64.b64encode(_json.dumps({"v": 1, "n": "Amici", "f": ["Locale di prova|Bologna|BO", "Altro|Roma|RM"]}).encode()).decode().replace("+", "-").replace("/", "_").rstrip("=")
    pg, _ = apri(U + "#mia=" + cod, 6000)
    salv = pg.evaluate("JSON.parse(localStorage.getItem('dinners-mia')||'{}')")
    prova("#mia=… aggiunge i preferiti dell'amico a La mia guida", len(salv.get("fav", [])) == 2 and salv.get("nome") == "Amici"
          and pg.locator('nav.basso button.on[data-v="salvati"]').count() > 0 and "#mia=" not in pg.url); pg.close()
    pg, _ = apri(U + "?lang=en", 6000)
    prova("?lang=en resta nella guida nuova ed è in inglese", "/classica/" not in pg.url and pg.evaluate("document.documentElement.lang") == "en"
          and "List" in pg.inner_text("nav.basso") and pg.inner_text("#langbtn .lc").strip() == "IT"); pg.close()
    pg, _ = apri(U + "#cerca=Osteria", 6000)
    prova("#cerca=Osteria cerca nella guida", pg.locator("#q").count() and pg.input_value("#q") == "Osteria"); pg.close()
    pg, _ = apri(U + "?ref=P2#cerca=Bologna", 6000)
    prova("link delle lettere (?ref=P2#cerca=Bologna) cerca nella guida", pg.locator("#q").count() > 0); pg.close()
    pg, _ = apri(U + "scorri/#cerca=Trattoria", 6000)
    prova("/scorri/ porta alla radice con lo stesso #", pg.url.rstrip("/").endswith("#cerca=Trattoria") and "/scorri/" not in pg.url); pg.close()
    b.close()
srv.shutdown(); shutil.rmtree(t, ignore_errors=True)
for x in ko: print("FALLITA:", x)
print(f"{len(ok)} su {len(ok) + len(ko)} riuscite"); sys.exit(1 if ko else 0)
