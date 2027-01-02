#!/usr/bin/env python3
"""Prova del titolo unico (29/12/2026 sera, chat Dinners; Stefano: «Togli subito il titolo "Segnalati da Ach's Dinners"
dall'elenco. Quei locali vanno trattati come tutti gli altri: un solo titolo, "Altri locali in elenco", scritto una volta
sola, e sotto tutti i locali in ordine di distanza, senza titoli che si alternano. Vale per Ristoranti, Pizzerie e Tutti,
in ogni vista e anche in inglese»).
Sulla pagina montata come si pubblica, in italiano e in inglese:
  - elenco normale (Ristoranti, Pizzerie) e «Vicino a» (Tutti, Ristoranti, Pizzerie), dopo aver caricato altre pagine
    dell'elenco: nessun titolo «Segnalati da Ach's Dinners», nessun titolo ripetuto, «Altri locali in elenco» al massimo una volta;
  - con «Vicino a» i locali sotto «Altri locali in elenco» sono in ordine di distanza;
  - pagina del comune (Bologna): stessi controlli sui titoli.
Senza Playwright controlla solo il modello."""
import os, sys, shutil, subprocess, tempfile, threading, functools, http.server, socketserver
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
errori = []
def ok(c, cosa):
    print(("ok   " if c else "NO   ") + cosa)
    if not c: errori.append(cosa)
m = open(os.path.join(R, "scripts", "scorri_modello.html"), encoding="utf-8").read()
ok("\"Segnalati da Ach's Dinners\":" not in m and ':"Segnalati da Ach\'s Dinners"' not in m and "x.ach?\"Segnalati da Ach" not in m,
   "il modello non ha più il titolo «Segnalati da Ach's Dinners»")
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
TITOLI = "[...document.querySelectorAll('#vista h3.giorno')].map(h=>h.textContent.trim())"
VIETATI = ("Segnalati da Ach's Dinners", "Recommended by Ach's Dinners")
ALTRI = ("Altri locali in elenco", "Other places listed")
def calma(p, massimo=9000):
    """Aspetta che la pagina sia ferma (schede presenti e niente che cambia per 1,2 secondi), al massimo quanto si aspettava prima (Cobra 2/1/2027: erano 8-10 secondi fissi)."""
    prima, fermo, t = None, 0, 0
    while t < massimo:
        p.wait_for_timeout(300); t += 300
        ora = p.evaluate("()=>[document.readyState,document.querySelectorAll('#vista .voce,#vista .tile,#vista h3').length,document.documentElement.outerHTML.length,performance.getEntriesByType('resource').length,typeof P!=='undefined'&&!!P.ULT].join()")
        fermo = fermo + 300 if ora == prima and ora.startswith("complete") and ora.endswith("true") and ",0," not in ora[:12] else 0
        prima = ora
        if fermo >= 1200: return
def carica_altri(p, volte=4):
    for _ in range(volte):
        b = p.locator("#vista #altri")
        if not b.count(): break
        b.first.click(); p.wait_for_timeout(600)
def controlla(p, dove):
    t = p.evaluate(TITOLI)
    ok(t and not any(v in x for x in t for v in VIETATI), f"{dove}: nessun titolo «Segnalati da Ach's Dinners» {t[:6]}")
    ok(len(t) == len(set(t)), f"{dove}: nessun titolo ripetuto")
    ok(sum(1 for x in t if x in ALTRI) <= 1, f"{dove}: «Altri locali in elenco» al massimo una volta")
    return t
if sync_playwright:
    base = serve()
    chrome = next((q for q in ("/usr/bin/google-chrome", "/usr/bin/chromium") if os.path.exists(q)), None)
    with sync_playwright() as pw:
        motore = os.environ.get("MOTORE", "chromium")
        b = pw.webkit.launch() if motore == "webkit" else (pw.chromium.launch(executable_path=chrome, args=["--no-sandbox"]) if chrome else pw.chromium.launch())
        for lang in ("it", "en"):
            p = b.new_page(viewport={"width": 390, "height": 844})
            # elenco normale
            p.goto(base + "?lang=" + lang, wait_until="load"); calma(p, 9000)
            for sez in ("rico", "piz"):
                p.evaluate(f"P.stato.sez='{sez}';P.stato.mostra=60;P.tutto()"); p.wait_for_timeout(1200)
                carica_altri(p, 6)
                controlla(p, f"{lang} elenco {sez}")
            # Vicino a (Bologna, 10 km): pagina nuova, perché cambiare solo il «#» non ricarica la guida
            p.close(); p = b.new_page(viewport={"width": 390, "height": 844})
            p.goto(base + "?lang=" + lang + "#vicino=44.4939,11.3428,10,Bologna", wait_until="load"); calma(p, 9000)
            for sez in ("tutti", "rico", "piz"):
                p.evaluate(f"P.stato.sez='{sez}';P.stato.mostra=60;P.tutto()"); p.wait_for_timeout(1500)
                carica_altri(p, 8)
                t = controlla(p, f"{lang} Vicino a Bologna, {sez}")
                d = p.evaluate("P.ULT.filter(x=>!(x.s>0)).map(x=>x._d)")
                ok(len(d) > 10 and all(d[i] <= d[i + 1] + 1e-9 for i in range(len(d) - 1)) and any(t2 in ALTRI for t2 in t),
                   f"{lang} Vicino a Bologna, {sez}: sotto «Altri locali in elenco» {len(d)} locali in ordine di distanza")
                # 30/12/2026 (Stefano): i «Segnalati da Ach» non ci sono più, nessun locale li porta
                n_ach = p.evaluate("P.ULT.filter(x=>x.ach).length")
                ok(n_ach == 0, f"{lang} Vicino a Bologna, {sez}: nessun «Segnalato da Ach» ({n_ach})")
            # pagina del comune
            p.close(); p = b.new_page(viewport={"width": 390, "height": 844})
            p.goto(base + "?lang=" + lang + "#bologna-bo", wait_until="load"); calma(p, 10000)
            if p.evaluate("document.querySelectorAll('#vista h3.giorno').length") == 0:
                p.goto(base + "?lang=" + lang, wait_until="load"); calma(p, 9000)
                p.locator("#vista .voce .corpo>.vl").first.click(); p.wait_for_timeout(2500)
            for _ in range(6):
                b2 = p.locator("#vista button.altri")
                if not b2.count(): break
                b2.first.click(); p.wait_for_timeout(600)
            controlla(p, f"{lang} pagina del comune")
            p.close()
        b.close()
else:
    print("Playwright non c'è: controllato solo il modello")
print("TUTTO OK" if not errori else f"{len(errori)} PROBLEMI")
sys.exit(1 if errori else 0)
