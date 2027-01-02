#!/usr/bin/env python3
"""La guida in inglese (Stefano 9/12/2026: «deve esserci il tasto in inglese … dappertutto»).

Apre la guida su telefono e PC con ?lang=en, sulla copia come la pubblica .github/workflows/pubblica.yml (scripts/radice.py:
la guida alla radice, con i nomi dei file inglesi di oggi, che cambiano quando la guida si ricostruisce di notte), passa da ogni vista (elenco, ogni sezione e tema, filtri,
menu del Dove, pesi e filosofie delle guide, 25 schede di locali, Luoghi a ogni livello, un comune, mappa, cerca, la mia
guida, lo scorrimento) e raccoglie TUTTE le scritte della pagina (testi e aria-label/title/placeholder). Una scritta che è
ancora italiana è un difetto: si aggiunge la traduzione in scripts/scorri_en.json e si rilancia scripts/scorri_dinners.py.
Non sono difetti i nomi propri: locali, comuni, province, regioni, zone e i nomi delle guide e delle testate.
Prova anche il pulsante: IT → EN traduce senza ricaricare, EN → IT torna all'italiano, e la scelta resta.
Uso: python3 scripts/prova_scorri_inglese.py [--elenco FILE] [--tutte FILE]   (prepara da sé la copia e il server su :8797)
"""
import json, os, re, subprocess, sys, time, urllib.request
from playwright.sync_api import sync_playwright
RADICE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORTA = 8797
U = f"http://localhost:{PORTA}/"
difetti, viste = [], {}

# parole che in un testo inglese non ci devono essere (prese da sole, come parole intere)
ITA = re.compile(r"\b(e|il|lo|gli|del|della|dello|dei|delle|degli|nel|nella|nei|negli|sul|sulla|per|con|non|che|una|uno|sono|è|più|"
                 r"locali|locale|guida|cerca|chiudi|apri|scegli|torna|vedi|mostra|elenco|luoghi|comune|comuni|provincia|"
                 r"regione|regioni|vicino|filtri|tema|temi|pizzerie|ristoranti|salvati|mia|tua|tuo|ancora|nessun|nessuna|qui|"
                 r"prenota|invia|sito|indirizzo|citato|citata|fonti|anni|anno|tutti|tutte|tutto|segnalato|segnalata|segnalati|stelle|altri|altre|lavora|"
                 r"cucina|scheda|schede|zona|zone|cosa|quando|oggi|aperto|chiuso|carico|copia|azzera|mappa|strada|scorri)\b", re.I)

RACCOGLI = r"""(nomi)=>{const N=new Set(nomi);const out=new Set();
 const w=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT);let n;
 while(n=w.nextNode()){const p=n.parentNode;if(!p||/^(SCRIPT|STYLE|TEXTAREA)$/.test(p.nodeName)||p.closest('[data-noen]'))continue;
   const t=n.nodeValue.trim();if(t&&/[A-Za-zÀ-ÿ]{2}/.test(t)&&!N.has(t))out.add(t)}
 for(const e of document.querySelectorAll('[aria-label],[title],[placeholder]')){if(e.closest('[data-noen]'))continue;
   for(const a of ['aria-label','title','placeholder']){const v=(e.getAttribute(a)||'').trim();if(v&&!N.has(v))out.add(v)}}
 return [...out]}"""
NOMI = r"""()=>{const s=new Set();try{for(const x of P.L()){for(const k of ['n','c','p','r','z','cu'])if(x[k])s.add(String(x[k]).trim());if(x.c&&x.p)s.add(x.c+' ('+x.p+')')}}catch(e){}
 try{for(const l of EX.luoghi)s.add(String(l[0]).trim())}catch(e){}
 try{for(const k in LEG)if(LEG[k]&&LEG[k][0])s.add(String(LEG[k][0]).trim())}catch(e){}
 try{for(const k in D.provn)s.add(D.provn[k])}catch(e){}
 for(const e of document.querySelectorAll('.lnome,.pgnome,.vn,.nome'))s.add(e.textContent.trim());return [...s]}"""


def su():
    """La copia come si pubblica (radice.py) in una cartella temporanea, servita su PORTA."""
    import shutil, tempfile
    sys.path.insert(0, os.path.join(RADICE, "scripts")); import radice
    t = tempfile.mkdtemp(); site = os.path.join(t, "_site")
    shutil.copytree(RADICE, site, ignore=shutil.ignore_patterns(".git", ".github", "README.md", "_site"))
    radice.scambia(site)
    srv = subprocess.Popen([sys.executable, "-m", "http.server", str(PORTA)], cwd=site, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    srv.cartella = t
    return srv


NOMEPREP = {"e", "il", "lo", "la", "del", "della", "dello", "dei", "delle", "degli", "nel", "nella", "sul", "sulla", "per", "con",
            "pizzerie", "ristoranti", "guida", "guide"}


def ha_italiano(p):
    """Parole italiane in un pezzo di testo, tranne quelle dentro un nome proprio (seguite o precedute da una parola con la
    maiuscola: «Il Golosario», «il Resto del Carlino», «Pizzerie d'Italia», «Farina Del Mio Sacco»)."""
    for m in ITA.finditer(p):
        dopo, prima = p[m.end():], p[:m.start()]
        if m.group(0) == "E": continue   # «E.g.»: la «e» italiana conta solo minuscola
        if m.group(0).lower() in NOMEPREP and re.match(r"\s+(d')?[A-ZÀ-Ý0-9]|\s*d'[A-ZÀ-Ý]", dopo): continue
        if re.search(r"[A-ZÀ-Ý][\w'’-]*\s+$", prima) and m.group(0)[0].isupper(): continue
        return True
    return False


def italiana(t, propri):
    """Una scritta è ancora italiana se almeno un suo pezzo (fra « · ») ha parole italiane e non è un nome proprio
    (locale, comune, provincia, luogo di Places, guida o testata)."""
    def norm(p): return re.sub(r"^\d+\. |\s*\+\d+$|\s*[▾×›]$", "", p.strip())
    if norm(t) in propri: return False
    return any(ha_italiano(p) and norm(p) not in propri for p in t.split(" · "))


def giro(b, w, h, nome, tocco):
    ctx = b.new_context(viewport={"width": w, "height": h}, has_touch=tocco, locale="it-IT")
    pg = ctx.new_page(); err = []
    pg.on("pageerror", lambda e: err.append(str(e)))
    pg.set_default_timeout(10000)
    nomi = set()

    def ok(dove):
        pg.wait_for_timeout(260)
        nomi.update(pg.evaluate(NOMI))
        for t in pg.evaluate(RACCOGLI, list(nomi)):
            viste.setdefault(t, f"{nome} · {dove}")
        if err: difetti.append(f"{nome} · {dove}: errore {err[:2]}"); err.clear()

    # il pulsante: la pagina si apre in italiano, EN traduce senza ricaricare, IT torna all'italiano, la scelta resta
    pg.goto(U); pg.wait_for_selector("#carica", state="detached", timeout=120000); pg.wait_for_timeout(500)
    if pg.evaluate("document.documentElement.lang") != "it": difetti.append(f"{nome}: con un browser italiano non si apre in italiano")
    if pg.inner_text("#langbtn .lc").strip() != "EN": difetti.append(f"{nome}: il pulsante non dice EN")
    pg.evaluate("window.__noRicarica=1"); pg.locator("#langbtn").click(); pg.wait_for_timeout(1500)
    if pg.evaluate("window.__noRicarica") != 1: difetti.append(f"{nome}: IT → EN ha ricaricato la pagina")
    if pg.evaluate("document.documentElement.lang") != "en": difetti.append(f"{nome}: dopo EN la pagina non è in inglese")
    if pg.inner_text("#langbtn .lc").strip() != "IT": difetti.append(f"{nome}: in inglese il pulsante non dice IT")
    if "Elenco" in pg.inner_text("nav.basso"): difetti.append(f"{nome}: dopo EN la barra in basso è ancora italiana")
    pg.reload(); pg.wait_for_selector("#carica", state="detached", timeout=120000); pg.wait_for_timeout(900)
    if pg.evaluate("document.documentElement.lang") != "en": difetti.append(f"{nome}: la scelta dell'inglese non resta")
    with pg.expect_navigation(): pg.locator("#langbtn").click()
    pg.wait_for_selector("#carica", state="detached", timeout=120000); pg.wait_for_timeout(500)
    if pg.evaluate("document.documentElement.lang") != "it" or "Elenco" not in pg.inner_text("nav.basso"):
        difetti.append(f"{nome}: EN → IT non torna all'italiano")

    pg.goto(U + "?lang=en"); pg.wait_for_selector("#carica", state="detached", timeout=120000); pg.wait_for_timeout(1500)
    pg.evaluate("window.__scorriPC=false")
    ok("apertura")
    # 27/12/2026: cambiata un'etichetta nella pagina, qui si trovavano zero sezioni e la prova passava senza provare niente
    if pg.locator("#sezioni button[data-k]").count() < 2:
        difetti.append(f"{nome}: la riga delle sezioni non ha i suoi tasti")
    for si in range(pg.locator("#sezioni button[data-k]").count()):
        pg.locator("#sezioni button[data-k]").nth(si).click(); ok(f"sezione {si}")
        for ti in range(pg.locator("#tempo .chip:not(.pesi)").count()):
            pg.locator("#tempo .chip:not(.pesi)").nth(ti).click()
            if pg.locator("#pesifoglio:not([hidden])").count(): ok(f"pesi dal tema {ti}"); pg.locator("#pesifoglio .fx").click()
            ok(f"sezione {si} tema {ti}")
    pg.locator("#dove .filtrib").click(); pg.wait_for_timeout(300)
    for g in pg.evaluate("[...document.querySelectorAll('#filtrifoglio .fgr')].map(g=>g.dataset.g)"):
        if not pg.locator(f'#filtrifoglio .fgr[data-g="{g}"].aperto').count(): pg.locator(f'#filtrifoglio .fapri[data-g="{g}"]').click()
        if pg.locator(f'#filtrifoglio .ftile[data-c="{g}"]').count():
            b_ = pg.locator(f'#filtrifoglio .ftile[data-c="{g}"]').first; b_.click(); ok(f"filtro {g}"); b_.click()
    ok("pannello Filtri"); pg.locator("#filtrifoglio [data-chiudi]").first.click(); pg.wait_for_timeout(300)
    for campo in range(pg.locator("#dove .menu").count()):
        pg.locator("#dove .menu").nth(campo).click(); pg.wait_for_timeout(300); ok(f"menu Dove {campo}")
        if pg.locator("#zonafoglio .mrow:visible").count():
            pg.locator("#zonafoglio .mrow:visible").first.click(); pg.wait_for_timeout(150)
        if pg.locator("#zonafoglio .fvedi:visible").count():
            pg.locator("#zonafoglio .fvedi:visible").first.click(); pg.wait_for_timeout(300); ok(f"menu Dove {campo} scelto")
        else: pg.keyboard.press("Escape"); pg.wait_for_timeout(200)
        if pg.locator("#dove .chip.azz").count(): pg.locator("#dove .chip.azz").click(); pg.wait_for_timeout(300)
    pg.locator("#tempo .chip.pesi").click(); pg.wait_for_timeout(300); ok("pesi")
    for i in range(min(3, pg.locator("#pesifoglio .ginfo").count())):
        pg.locator("#pesifoglio .ginfo").nth(i).click(); ok(f"filosofia {i}"); pg.keyboard.press("Escape")
    pg.locator("#pesifoglio .fvedi").click(); pg.wait_for_timeout(300)
    pg.locator('nav.basso button[data-v="elenco"]').click(); pg.wait_for_timeout(300)
    pg.evaluate("document.querySelector('.va.scheda').click()"); pg.wait_for_timeout(500)
    for i in range(25):
        ok(f"scheda {i+1}")
        if i == 2 and pg.locator("#pagloc [data-ginfo]").count():
            pg.locator("#pagloc [data-ginfo]").first.click(); ok("filosofia dalla scheda"); pg.keyboard.press("Escape")
        nx = pg.locator('#pagloc .pgnav button[data-d="1"]')
        if not nx.count() or nx.is_disabled(): break
        nx.click(); pg.wait_for_timeout(150)
    pg.keyboard.press("Escape"); pg.wait_for_timeout(300)
    pg.locator('nav.basso button[data-v="luoghi"]').click(); pg.wait_for_timeout(500)
    for lv in ("4", "3", "2", "1"):
        if pg.locator(f'.ltab button[data-lv="{lv}"]').count():
            pg.locator(f'.ltab button[data-lv="{lv}"]').click(); pg.wait_for_timeout(400); ok(f"Luoghi {lv}")
    if pg.locator(".tile").count():
        pg.locator(".tile").nth(2).click(); pg.wait_for_timeout(1200); ok("area aperta")
        if pg.locator("#schermo .aEntra").count(): pg.locator("#schermo .aEntra").first.click(); pg.wait_for_timeout(700); ok("entra")
    pg.evaluate("try{apriComune('BO','Bologna')}catch(e){}"); pg.wait_for_timeout(1200); ok("comune di Bologna")
    if pg.locator("#dove .chip.azz").count(): pg.locator("#dove .chip.azz").click(); pg.wait_for_timeout(300)
    pg.locator('nav.basso button[data-v="mappa"]').click(); pg.wait_for_timeout(1800); ok("mappa")
    pg.locator('nav.basso button[data-v="cerca"]').click(); pg.wait_for_timeout(300); ok("cerca vuota")
    for q in ("osteria", "bologna", "zzzzqqq"):
        pg.locator("#q").fill(q); pg.wait_for_timeout(600); ok(f"cerca «{q}»")
    pg.locator('nav.basso button[data-v="salvati"]').click(); pg.wait_for_timeout(400); ok("la mia guida")
    pg.locator('nav.basso button[data-v="elenco"]').click(); pg.wait_for_timeout(300)
    if pg.locator("#avvia").count():
        # 29/12/2026: in basso a destra c'è «Chiedi ad Ach» (al posto di Sfoglia): anche Ach deve parlare inglese
        pg.locator("#avvia").click(); pg.wait_for_timeout(600); ok("Chiedi ad Ach")
        pg.locator("#achAss .achX").click(); pg.wait_for_timeout(300)
    if tocco and pg.locator("#vista .voce").count():
        pg.locator("#vista .voce h4").first.click(); pg.wait_for_timeout(900)
        for i in range(6):
            ok(f"scorrimento {i+1}"); pg.keyboard.press("ArrowDown"); pg.wait_for_timeout(350)
        pg.locator("#chiudi").click()
    propri = set(nomi)
    ctx.close()
    return propri


def main():
    srv = su(); time.sleep(1)
    propri = set()
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
        for nome, w, h, t in (("telefono", 390, 844, True), ("pc", 1366, 800, False)):
            try: propri |= giro(b, w, h, nome, t)
            except Exception as e:
                import traceback; tb = traceback.extract_tb(e.__traceback__)
                riga = [f.lineno for f in tb if f.filename.endswith("inglese.py")][-1]
                difetti.append(f"{nome}: il giro si è fermato alla riga {riga}: {str(e).splitlines()[0]}")
        b.close()
    if srv:
        srv.terminate(); import shutil; shutil.rmtree(srv.cartella, ignore_errors=True)
    diz = json.load(open(os.path.join(RADICE, "scripts", "scorri_en.json"), encoding="utf-8"))
    propri |= set(diz.get("RESTANO", []))   # nomi propri e testate scritti a mano: restano in italiano
    rimaste = sorted(t for t in viste if italiana(t, propri))
    if "--elenco" in sys.argv:
        json.dump({t: viste[t] for t in rimaste}, open(sys.argv[sys.argv.index("--elenco") + 1], "w"), ensure_ascii=False, indent=0)
    if "--tutte" in sys.argv:
        json.dump(viste, open(sys.argv[sys.argv.index("--tutte") + 1], "w"), ensure_ascii=False, indent=0)
    for t in rimaste: difetti.append(f"ancora in italiano ({viste[t]}): «{t[:160]}»")
    print(f"scritte viste in inglese: {len(viste)}; ancora in italiano: {len(rimaste)}")
    if difetti:
        print("\n".join(difetti[:400])); print(f"DIFETTI: {len(difetti)}"); sys.exit(1)
    print("TUTTO OK: la guida è tutta in inglese e il pulsante IT/EN funziona")


if __name__ == "__main__":
    main()
