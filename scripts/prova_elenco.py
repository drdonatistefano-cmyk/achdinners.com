#!/usr/bin/env python3
"""Prova della modalità «Elenco» (29/12/2026, chat Dinners; Stefano: «Porta su Dinners la modalità Elenco di Places,
esattamente uguale… seconda riga: comune, tipo di locale, fascia di prezzo, guida più importante e aperto oggi solo dove
lo sappiamo»). Controlli di coordinamento/places/ELENCO-PER-LE-ALTRE-GUIDE.md, a 360/390/768/1024/1470 px, in italiano
e in inglese:
  - il pulsante è il primo della riga dei filtri; sul telefono solo l'icona, da 700 px icona e parola; tre misure in giro:
    schede grandi → schede medie → elenco (le medie chieste da Stefano il 29/12 sera);
  - righe alte 50-60 px, almeno 9 righe a 390×844, nome su una riga, niente esce dallo schermo, Foto a destra ≥ 44×44;
  - seconda riga: comune, poi tipo · fascia (solo dove c'è) · guida; mai «undefined»;
  - la scelta resta dopo il ricaricamento e vale anche nella pagina del comune e nei Luoghi;
  - tornando alla griglia le schede sono le stesse.
Motore: MOTORE=webkit per Safari (il motore di Safari si scarica solo dove la rete lo permette, per esempio su GitHub).
Le foto delle videate si salvano in FOTO_ELENCO (cartella), se indicata."""
import os, shutil, subprocess, sys, tempfile, threading, functools, http.server, socketserver
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MOTORE = os.environ.get("MOTORE", "chromium")
FOTO = os.environ.get("FOTO_ELENCO", "")
errori = []
def ok(c, cosa):
    print(("ok   " if c else "NO   ") + f"[{MOTORE}] " + cosa)
    if not c: errori.append(cosa)
m = open(os.path.join(R, "scripts", "scorri_modello.html"), encoding="utf-8").read()
ok('localStorage.getItem("ach-forma")' in m.split("<style")[0] and 'f==="medio"' in m.split("<style")[0], "la scelta si legge prima del disegno (nella testa)")
ok("function rigaElenco" in m and "html.fitto .voce{" in m and "Ach's Guides</span>" not in m, "il modello ha l'Elenco e la copertina dice Ach's Dinners")
try:
    from playwright.sync_api import sync_playwright
except ImportError:
    sync_playwright = None
MISURA = """()=>{const v=[...document.querySelectorAll('#vista .voce')].filter(e=>e.offsetParent);const H=innerHeight;
  const vis=v.filter(e=>{const r=e.getBoundingClientRect();return r.top>=0&&r.bottom<=H});
  const al=v.slice(0,12).map(e=>Math.round(e.getBoundingClientRect().height));
  const h4=v.slice(0,12).map(e=>Math.round(e.querySelector('h4').getBoundingClientRect().height));
  const fo=v.slice(0,12).map(e=>{const a=e.querySelector('a.vfoto');if(!a)return [0,0];const r=a.getBoundingClientRect();return [Math.round(r.width),Math.round(r.height),Math.round(innerWidth-r.right)]});
  const riga=v.slice(0,40).map(e=>(e.querySelector('.rigaV')||{}).textContent||'');
  const fuori=v.slice(0,20).filter(e=>e.getBoundingClientRect().right>innerWidth+1).length;
  return {n:v.length,vis:vis.length,al:al,h4:h4,fo:fo,riga:riga,fuori:fuori,sw:document.documentElement.scrollWidth,w:innerWidth,
          fitto:document.documentElement.classList.contains('fitto'),img:document.querySelectorAll('#vista .voce img').length}}"""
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
def calma(p, massimo=9000):
    """Aspetta che la pagina sia ferma (schede presenti e niente che cambia per 1,2 secondi), al massimo quanto si aspettava prima (Cobra 2/1/2027: erano 8-10 secondi fissi)."""
    prima, fermo, t = None, 0, 0
    while t < massimo:
        p.wait_for_timeout(300); t += 300
        ora = p.evaluate("()=>[document.readyState,document.querySelectorAll('#vista .voce,#vista .tile,#vista h3').length,document.documentElement.outerHTML.length,performance.getEntriesByType('resource').length,typeof P!=='undefined'&&!!P.ULT].join()")
        fermo = fermo + 300 if ora == prima and ora.startswith("complete") and ora.endswith("true") and ",0," not in ora[:12] else 0
        prima = ora
        if fermo >= 1200: return
def foto(p, nome):
    if FOTO:
        os.makedirs(FOTO, exist_ok=True); p.screenshot(path=os.path.join(FOTO, f"{MOTORE}-{nome}.png"))
if sync_playwright:
    base = serve()
    chrome = next((p for p in ("/usr/bin/google-chrome", "/usr/bin/chromium") if os.path.exists(p)), None)
    with sync_playwright() as pw:
        if MOTORE == "webkit": b = pw.webkit.launch()
        else: b = pw.chromium.launch(executable_path=chrome, args=["--no-sandbox"]) if chrome else pw.chromium.launch()
        for lang in ("it", "en"):
            for w, h in ((360, 780), (390, 844), (768, 1024), (1024, 768), (1470, 920)):
                tel = w < 700
                ctx = b.new_context(viewport={"width": w, "height": h}, device_scale_factor=2, is_mobile=tel and MOTORE != "webkit", has_touch=tel)
                p = ctx.new_page(); err = []
                p.on("pageerror", lambda e: err.append(str(e)))
                p.goto(base + "?lang=" + lang, wait_until="load"); calma(p, 9000)
                g0 = p.evaluate(MISURA)
                primo = p.evaluate("(()=>{const b=document.querySelector('#dove button');return b?b.id:''})()")
                ok(primo == "formab" and not g0["fitto"], f"{lang} {w}px: il pulsante è il primo della riga dei filtri, si parte dalla griglia")
                t = p.inner_text("#formab").strip()
                atteso = "Medium cards" if lang == "en" else "Schede medie"   # dal 29/12 23:30 la scritta c'è anche sul telefono
                ok(t == atteso, f"{lang} {w}px: scritta del pulsante «{t}» (attesa «{atteso}»)")
                # schede medie (Stefano 29/12 sera: «modalità intermedia di box»)
                p.click("#formab"); p.wait_for_timeout(900)
                Md = p.evaluate(MISURA)
                tm = p.inner_text("#formab").strip()
                ok(p.evaluate("document.documentElement.classList.contains('medio')") and Md["n"] == g0["n"], f"{lang} {w}px: schede medie accese, stesse schede")
                ok(tm == ("List" if lang == "en" else "Elenco"), f"{lang} {w}px: dalle medie il pulsante dice «{tm}»")
                ok(all(80 <= a <= 130 for a in Md["al"]) and max(Md["al"]) < min(g0["al"][:12]), f"{lang} {w}px: schede medie alte 80-130 px {Md['al']} (grandi {g0['al'][:3]})")
                ok(all(f[0] >= 44 and f[1] >= 44 and f[2] >= 0 for f in Md["fo"]) and Md["sw"] <= Md["w"] + 1 and Md["fuori"] == 0, f"{lang} {w}px: schede medie: Foto 44×44, niente esce")
                if w == 390: foto(p, f"{lang}-telefono-medie")
                if w == 1470: foto(p, f"{lang}-macbook-medie")
                p.click("#formab"); p.wait_for_timeout(900)
                M = p.evaluate(MISURA)
                ok(M["fitto"] and M["n"] == g0["n"], f"{lang} {w}px: Elenco acceso, stesse schede ({M['n']})")
                t2 = p.inner_text("#formab").strip()
                ok(t2 == ("Large cards" if lang == "en" else "Schede grandi"), f"{lang} {w}px: ora il pulsante dice «{t2}»")
                ok(all(50 <= a <= 60 for a in M["al"]), f"{lang} {w}px: righe alte 50-60 px {M['al']}")
                ok(all(x <= 26 for x in M["h4"]), f"{lang} {w}px: il nome sta su una riga {M['h4'][:6]}")
                ok(all(f[0] >= 44 and f[1] >= 44 and f[2] >= 0 for f in M["fo"]), f"{lang} {w}px: Foto a destra almeno 44×44 {M['fo'][:3]}")
                ok(M["sw"] <= M["w"] + 1 and M["fuori"] == 0, f"{lang} {w}px: niente esce dallo schermo ({M['sw']} su {M['w']})")
                ok(M["img"] == 0, f"{lang} {w}px: nessuna foto grande si carica")
                ok(all(r and "undefined" not in r and "null" not in r and "NaN" not in r for r in M["riga"]), f"{lang} {w}px: seconda riga sempre scritta, mai «undefined»")
                if w == 390:
                    foto(p, f"{lang}-telefono-elenco")
                    p.evaluate("document.querySelector('#vista .pagina').scrollTop=300"); p.wait_for_timeout(700)
                    M["vis"] = p.evaluate(MISURA)["vis"]
                    ok(M["vis"] >= 9, f"{lang} 390×844: righe intere sullo schermo dopo il primo scorrimento {M['vis']} (almeno 9)")
                    c0 = p.evaluate("P.ULT.slice(0,40).map(x=>x.c)")
                    if lang == "it": ok(all(r.startswith(c) for r, c in zip(M["riga"], c0)), "it: la seconda riga comincia dal comune")   # in inglese Firenze diventa Florence
                    fa = p.evaluate("(()=>{const i=P.ULT.findIndex(x=>x.fa);return i<0?null:[i,P.ULT[i].fa]})()")
                    ok(fa is not None, "c'è almeno un locale con la fascia di prezzo fra i primi")
                    foto(p, f"{lang}-telefono-elenco-scorsa")
                    p.evaluate("document.querySelector('#vista .pagina').scrollTop=0")
                if w == 1470: foto(p, f"{lang}-macbook-elenco")
                # la scelta resta dopo il ricaricamento
                p.reload(wait_until="load"); calma(p, 8000)
                ok(p.evaluate("document.documentElement.classList.contains('fitto')") and p.evaluate(MISURA)["al"][:1] and 50 <= p.evaluate(MISURA)["al"][0] <= 60,
                   f"{lang} {w}px: dopo il ricaricamento resta l'Elenco")
                if w in (390, 1470):
                    # pagina del comune
                    p.locator("#vista .voce .rigaV .vl").first.click(); p.wait_for_timeout(2500)
                    C = p.evaluate(MISURA)
                    ok(C["n"] > 0 and all(50 <= a <= 60 for a in C["al"]), f"{lang} {w}px: pagina del comune in Elenco ({C['n']} righe, {C['al']})")
                    foto(p, f"{lang}-{w}-comune")
                    # Luoghi
                    p.goto(base + "?lang=" + lang, wait_until="load"); calma(p, 8000)
                    p.click("nav.basso [data-v=luoghi]"); p.wait_for_timeout(2500)
                    T = p.evaluate("[...document.querySelectorAll('#vista .tile')].slice(0,8).map(e=>Math.round(e.getBoundingClientRect().height))")
                    ok(T and all(50 <= a <= 60 for a in T), f"{lang} {w}px: Luoghi in Elenco {T[:4]}")
                    foto(p, f"{lang}-{w}-luoghi")
                    p.click("nav.basso [data-v=elenco]"); p.wait_for_timeout(1500)
                # di nuovo schede grandi
                p.click("#formab"); p.wait_for_timeout(900)
                G = p.evaluate(MISURA)
                ok(not G["fitto"] and G["n"] == g0["n"] and G["al"][:3] and min(G["al"][:3]) > 100, f"{lang} {w}px: di nuovo le schede grandi, stesse schede ({G['n']})")
                if w == 390: foto(p, f"{lang}-telefono-griglia")
                ok(not err, f"{lang} {w}px: nessun errore nella pagina {err[:1]}")
                ctx.close()
        b.close()
else:
    print("Playwright non c'è: controllato solo il modello")
print("TUTTO OK" if not errori else f"{len(errori)} PROBLEMI")
sys.exit(1 if errori else 0)
