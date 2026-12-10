#!/usr/bin/env python3
"""L'inglese nelle altre pagine di achdinners.com (Stefano 9/12/2026 15:50: «sì inglese»: Chi siamo, Privacy, Collaborano
con noi, pagine per Google di locali, città e province).

Costruisce in una cartella temporanea la copia come la fa .github/workflows/pubblica.yml (scripts/radice.py: ogni pagina riceve
lingua.js e /en.json dice i nomi dei file inglesi), la serve in locale e apre con ?lang=en: Chi siamo, Privacy, Collaborano e
la pagina dell'app (dal 10/12/2026 le vecchie pagine per Google di città, province e locali rimandano alla guida). Ogni scritta ancora italiana è un difetto (stesso
controllo di scripts/prova_scorri_inglese.py); non lo sono i nomi propri (locali, comuni, indirizzi, luoghi vicini, titoli
delle fonti, nomi delle guide e dei premi). Prova anche il pulsante: c'è, porta all'inglese senza ricaricare e torna all'italiano.
Uso: python3 scripts/prova_lingua_pagine.py [--elenco FILE]
"""
import http.server, json, os, shutil, socketserver, sys, tempfile, threading
from playwright.sync_api import sync_playwright
RADICE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RADICE, "scripts"))
import radice
from prova_scorri_inglese import RACCOGLI, italiana as _italiana
import re


def italiana(t, propri):
    """Come nella guida; in più la fonte fra parentesi in fondo a una nota tradotta resta com'è (en_build.py la lascia in italiano)."""
    return _italiana(re.sub(r"\s*\([^()]*\)\.?$", "", t), propri)

PROPRI = r"""()=>{const s=new Set();
 for(const e of document.querySelectorAll('h1,.cname,.com,.addr,.nlink b,.nlink,ul.fonti a,.b,.kick,.marchio,.altri a,.briciole a,a[href^="mailto:"],address,a.nome,.ind,[data-nome]'))
   {const t=e.textContent.trim();if(t)s.add(t)}
 for(const e of document.querySelectorAll('.tk[title]'))s.add(e.getAttribute('title').trim());
 for(const e of document.querySelectorAll('.cname')){const n=e.firstChild;if(n&&n.nodeType===3)s.add(n.nodeValue.trim())}
 return [...s]}"""

difetti, viste = [], {}


def pagine_campione(site):
    def scegli(cartella, n):
        nomi = sorted(os.listdir(os.path.join(site, cartella)))
        passo = max(1, len(nomi) // n)
        return [f"{cartella}/{x}/" for x in nomi[::passo][:n]]
    fisse = ["chi-siamo/", "privacy/", "collaborano/"] + (["app/"] if os.path.exists(os.path.join(site, "app", "index.html")) else [])
    return fisse   # 10/12/2026: città, province e locali (vecchie pagine per Google) ora rimandano alla guida


def main():
    t = tempfile.mkdtemp(); site = os.path.join(t, "_site")
    shutil.copytree(RADICE, site, ignore=shutil.ignore_patterns(".git", ".github", "README.md", "_site"))
    radice.scambia(site)
    if not os.path.exists(os.path.join(site, "en.json")): difetti.append("la pubblicazione non scrive /en.json")

    class Zitto(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    os.chdir(site)
    srv = socketserver.TCPServer(("127.0.0.1", 0), Zitto); porta = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    U = f"http://127.0.0.1:{porta}/"
    elenco = pagine_campione(site)
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
        # il pulsante, su Chi siamo
        pg = b.new_page(viewport={"width": 390, "height": 844}, locale="it-IT")
        pg.goto(U + "chi-siamo/"); pg.wait_for_timeout(800)
        if not pg.locator("#langbtn").count(): difetti.append("Chi siamo: manca il pulsante IT/EN")
        else:
            pg.evaluate("window.__noRicarica=1"); pg.locator("#langbtn").click(); pg.wait_for_timeout(2000)
            if pg.evaluate("window.__noRicarica") != 1 or pg.evaluate("document.documentElement.lang") != "en":
                difetti.append("Chi siamo: EN non traduce la pagina senza ricaricarla")
            if "About" not in pg.inner_text("h1"): difetti.append(f"Chi siamo: il titolo resta «{pg.inner_text('h1')}»")
            with pg.expect_navigation(): pg.locator("#langbtn").click()
            pg.wait_for_timeout(800)
            if pg.evaluate("document.documentElement.lang") != "it": difetti.append("Chi siamo: IT non torna all'italiano")
        pg.close()
        for rel in elenco:
            pg = b.new_page(viewport={"width": 1280, "height": 900}, locale="it-IT"); err = []
            pg.on("pageerror", lambda e: err.append(str(e)))
            pg.goto(U + rel + "?lang=en"); pg.wait_for_timeout(1500)
            pg.mouse.click(5, 5); pg.wait_for_timeout(1500)   # al primo tocco arrivano le note tradotte delle citazioni
            pg.evaluate("document.querySelectorAll('details').forEach(d=>d.open=true)"); pg.wait_for_timeout(500)
            if pg.evaluate("document.documentElement.lang") != "en": difetti.append(f"{rel}: non è in inglese")
            if not pg.locator("#langbtn").count(): difetti.append(f"{rel}: manca il pulsante IT/EN")
            propri = set(pg.evaluate(PROPRI))
            for x in pg.evaluate(RACCOGLI, list(propri)):
                if italiana(x, propri): viste.setdefault(x, rel)
            if err: difetti.append(f"{rel}: errore {err[:2]}")
            pg.close()
        b.close()
    srv.shutdown(); os.chdir(RADICE); shutil.rmtree(t, ignore_errors=True)
    diz = json.load(open(os.path.join(RADICE, "scripts", "scorri_en.json"), encoding="utf-8"))
    tieni = set(diz.get("RESTANO", []))
    rimaste = {k: v for k, v in viste.items() if k not in tieni}
    if "--elenco" in sys.argv:
        json.dump(rimaste, open(sys.argv[sys.argv.index("--elenco") + 1], "w"), ensure_ascii=False, indent=0)
    for k, v in sorted(rimaste.items()): difetti.append(f"ancora in italiano ({v}): «{k[:160]}»")
    print(f"pagine provate: {len(elenco)}; scritte ancora in italiano: {len(rimaste)}")
    if difetti:
        print("\n".join(difetti[:300])); print(f"DIFETTI: {len(difetti)}"); sys.exit(1)
    print("TUTTO OK: le altre pagine sono in inglese e il pulsante IT/EN funziona")


if __name__ == "__main__":
    main()
