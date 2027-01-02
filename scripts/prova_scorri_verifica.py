#!/usr/bin/env python3
"""Super verifica del prototipo Scorri (Stefano 3/12 19:06: «una super verifica di tutte le funzionalità, di tutti i link,
di tutti i passaggi»). Su telefono e PC: ogni sezione × ogni tema, ogni valore di ogni filtro, ogni menu del Dove, ogni
livello di Luoghi, 40 schede di locali (‹ ›), tondi «i», pesi, mappa, cerca, la mia guida. Raccoglie tutti i link visti:
quelli interni devono rispondere, quelli esterni devono essere indirizzi https ben formati. Nessun errore di JavaScript,
nessuna scritta «undefined/NaN/null». Uso: python3 scripts/prova_scorri_verifica.py (serve il server su :8799 oppure lo avvia)."""
import re, subprocess, sys, os, time, urllib.request, urllib.parse
from playwright.sync_api import sync_playwright
RADICE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORTA = 8799
U = f"http://localhost:{PORTA}/scorri/index.html"
difetti, link = [], {}
def su():
    try: urllib.request.urlopen(f"http://localhost:{PORTA}/", timeout=3); return None
    except Exception: return subprocess.Popen([sys.executable, "-m", "http.server", str(PORTA)], cwd=RADICE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
# 29/12/2026: anche i numeri lunghi non arrotondati (3.846032703496157′ in «Da vedere qui vicino» dal 3/12 al 29/12, foto di Stefano)
BRUTTO = re.compile(r"\bundefined\b|\bNaN\b|\[object Object\]|\bnull\b|(?<![\d.])\d{1,3}\.\d{6,}(?!\d)")
def testo(pg, dove):
    t = pg.evaluate("[...document.querySelectorAll('body *:not(script):not(style)')].filter(e=>e.offsetParent&&e.childNodes.length&&[...e.childNodes].some(n=>n.nodeType==3&&n.textContent.trim())).map(e=>[...e.childNodes].filter(n=>n.nodeType==3).map(n=>n.textContent).join(' ')).join('\\n')")
    m = BRUTTO.search(t)
    if m: difetti.append(f"{dove}: scritta «{m.group(0)}» — …{t[max(0,m.start()-50):m.end()+20]!r}")
    for h in pg.evaluate("[...document.querySelectorAll('a[href]')].map(a=>a.href)"):
        link.setdefault(h, dove)
def giro(b, w, h, nome, tocco):
    ctx = b.new_context(viewport={"width": w, "height": h}, has_touch=tocco)
    pg = ctx.new_page(); err = []
    pg.on("pageerror", lambda e: err.append(str(e)))
    pg.on("console", lambda m: err.append(m.text) if m.type == "error" and "Failed to load resource" not in m.text and "openstreetmap" not in m.text and "net::" not in m.text and "favicon" not in m.text else None)
    pg.on("response", lambda r: err.append(f"manca {r.url}") if r.status >= 400 and "favicon" not in r.url and "localhost" in r.url else None)
    pg.set_default_timeout(10000)
    pg.goto(U); pg.wait_for_selector("#carica", state="detached", timeout=120000); pg.wait_for_timeout(800)
    pg.evaluate("window.__scorriPC=false")
    def ok(dove):
        pg.wait_for_timeout(250); testo(pg, f"{nome} · {dove}")
        if err: difetti.append(f"{nome} · {dove}: errore {err}"); err.clear()
    n = 0
    # sezioni × temi
    # 27/12/2026: cambiata un'etichetta nella pagina, qui si trovavano zero sezioni e la prova passava senza provare niente
    if pg.locator("#sezioni button[data-k]").count() < 2:
        difetti.append(f"{nome}: la riga delle sezioni non ha i suoi tasti")
    for si in range(pg.locator("#sezioni button[data-k]").count()):
        pg.locator("#sezioni button[data-k]").nth(si).click(); ok(f"sezione {si}")
        for ti in range(pg.locator("#tempo .chip:not(.pesi)").count()):
            pg.locator("#tempo .chip:not(.pesi)").nth(ti).click(); n += 1
            if pg.locator("#pesifoglio:not([hidden])").count(): pg.locator("#pesifoglio .fx").click()
            ok(f"sezione {si} tema {ti}")
            if not pg.locator("#vista .voce").count(): difetti.append(f"{nome}: sezione {si} tema {ti} senza locali")
    # ogni valore di ogni gruppo del pannello Filtri (le prime 12 voci per gruppo)
    pg.locator("#dove .filtrib").click(); pg.wait_for_timeout(300)
    gruppi = pg.evaluate("[...document.querySelectorAll('#filtrifoglio .fgr')].map(g=>g.dataset.g)")
    for g in gruppi:
        if not pg.locator(f'#filtrifoglio .fgr[data-g="{g}"].aperto').count(): pg.locator(f'#filtrifoglio .fapri[data-g="{g}"]').click()
        k = min(12, pg.locator(f'#filtrifoglio .ftile[data-c="{g}"]').count())
        for i in range(k):
            b_ = pg.locator(f'#filtrifoglio .ftile[data-c="{g}"]').nth(i); v = b_.get_attribute("data-v")
            b_.click(); pg.wait_for_timeout(120)
            mostra = pg.inner_text("#filtrifoglio .fvedi")
            if not re.search(r"\d", mostra): difetti.append(f"{nome}: filtro {g}={v}: «{mostra}»")
            pg.locator(f'#filtrifoglio .ftile[data-c="{g}"][data-v="{v}"]').click(); n += 1
    ok("pannello Filtri"); pg.locator("#filtrifoglio [data-chiudi]").first.click(); pg.wait_for_timeout(300)
    # menu del Dove: prime 3 voci di ogni linguetta
    for campo in range(4):
        pg.locator("#dove .menu").nth(campo).click(); pg.wait_for_timeout(300)
        for i in range(3):
            pg.locator("#zonafoglio .mrow").nth(i).click(); pg.wait_for_timeout(100)
        pg.locator("#zonafoglio .fvedi").click(); pg.wait_for_timeout(300); ok(f"menu Dove {campo}"); n += 1
        if not pg.locator("#vista .voce").count(): difetti.append(f"{nome}: menu Dove {campo}: nessun locale")
        if pg.locator("#dove .chip.azz").count(): pg.locator("#dove .chip.azz").click(); pg.wait_for_timeout(300)
    # pesi: ogni cursore al massimo e ritorno; ogni «i»
    pg.locator("#tempo .chip.pesi").click(); pg.wait_for_timeout(300)
    for i in range(pg.locator("#pesifoglio input[type=range]").count()):
        pg.locator("#pesifoglio input[type=range]").nth(i).fill("2"); n += 1
    ok("pesi")
    for i in range(min(4, pg.locator("#pesifoglio .ginfo").count())):
        pg.locator("#pesifoglio .ginfo").nth(i).click(); pg.wait_for_timeout(200)
        if not pg.locator("#guidefoglio .gfc.su").count(): difetti.append(f"{nome}: «i» dei pesi {i} non evidenzia la guida")
        ok("filosofia di una guida"); pg.keyboard.press("Escape")
    pg.locator("#pesifoglio [data-rip]").click(); pg.locator("#pesifoglio .fvedi").click(); pg.wait_for_timeout(300)
    # 40 schede di locali con ‹ › e tutti i loro pulsanti
    pg.locator('nav.basso button[data-v="elenco"]').click(); pg.wait_for_timeout(300)
    pg.evaluate("document.querySelector('.va.scheda').click()"); pg.wait_for_timeout(400)
    for i in range(40):
        ok(f"scheda {i+1}"); n += 1
        if pg.locator("#pagloc .pgr").count() == 0 and "Segnalat" in pg.inner_text("#pagloc .pghero"):
            difetti.append(f"{nome}: scheda {i+1} segnalata senza fonti")
        for sel in (".pgsalva", ".pgmappa", "[data-ginfo]"):
            if not pg.locator(f"#pagloc {sel}").count(): difetti.append(f"{nome}: scheda {i+1} senza {sel}")
        if i in (3, 17):
            pg.locator("#pagloc .pgmappa").click(); pg.wait_for_timeout(1200); ok(f"mappa dalla scheda {i+1}")
            pg.locator("#mtorna").click(); pg.wait_for_timeout(500)
        nx = pg.locator('#pagloc .pgnav button[data-d="1"]')
        if not nx.count() or nx.is_disabled(): break
        nx.click(); pg.wait_for_timeout(150)
    pg.keyboard.press("Escape"); pg.wait_for_timeout(300)
    # Luoghi: ogni livello, scheda area, numeri cliccabili, entra, Scorri
    pg.locator('nav.basso button[data-v="luoghi"]').click(); pg.wait_for_timeout(500)
    for lv in ("4", "3", "2", "1"):
        pg.locator(f'.ltab button[data-lv="{lv}"]').click(); pg.wait_for_timeout(400); ok(f"Luoghi {lv}"); n += 1
        if not pg.locator(".tile").count(): difetti.append(f"{nome}: Luoghi {lv} vuoto")
    pg.locator('.ltab button[data-lv="4"]').click(); pg.wait_for_timeout(300)
    pg.locator(".tile").nth(3).click(); pg.wait_for_timeout(1200); ok("area aperta")
    if not tocco:  # sul PC l'area si apre come «Entra»
        if not pg.locator('.ltab button.on[data-lv="2"]').count(): difetti.append(f"{nome}: sul PC l'area non entra nelle province")
    else:
        for i in range(pg.locator("#schermo .carta.area").first.locator(".ast").count()):
            pg.locator("#schermo .carta.area").first.locator(".ast").nth(i).click(); pg.wait_for_timeout(500); ok(f"numero dell'area {i}"); n += 1
            if not pg.locator("#vista .voce").count(): difetti.append(f"{nome}: numero dell'area {i}: elenco vuoto")
            pg.locator("#dove .chip.azz").click(); pg.wait_for_timeout(300)
            pg.locator('nav.basso button[data-v="luoghi"]').click(); pg.wait_for_timeout(300)
            pg.locator('.ltab button[data-lv="4"]').click(); pg.wait_for_timeout(300)
            pg.locator(".tile").nth(3).click(); pg.wait_for_timeout(1000)
        pg.locator("#schermo .carta.area .aEntra").first.click(); pg.wait_for_timeout(600); ok("entra nell'area")
    pg.locator("#dove .chip.azz").click(); pg.wait_for_timeout(300)
    # mappa: tutti i tondi
    pg.locator('nav.basso button[data-v="mappa"]').click(); pg.wait_for_timeout(1500)
    for t in ("#mpiu", "#mmeno", "#mgrande", "#mgrande"):
        pg.locator(t).click(); pg.wait_for_timeout(300); n += 1
    ok("mappa")
    # cerca
    pg.locator('nav.basso button[data-v="cerca"]').click()
    for q in ("osteria", "bologna", "pizza napoli", "zzzzqqq", "Sant'Agata", "à"):
        pg.locator("#q").fill(q); pg.wait_for_timeout(500); ok(f"cerca «{q}»"); n += 1
    # la mia guida
    pg.locator('nav.basso button[data-v="salvati"]').click(); pg.wait_for_timeout(400); ok("la mia guida")
    # lo scorrimento (solo dove c'è): 15 schede in giù con i bottoni
    if tocco:
        pg.locator('nav.basso button[data-v="elenco"]').click(); pg.wait_for_timeout(300)
        pg.locator("#vista .voce h4").first.click(); pg.wait_for_timeout(800)   # 29/12/2026: #avvia ora è «Chiedi ad Ach»
        for i in range(15):
            ok(f"scorrimento {i+1}"); pg.keyboard.press("ArrowDown"); pg.wait_for_timeout(350); n += 1
        pg.locator("#chiudi").click()
    ctx.close()
    return n
srv = su(); time.sleep(1)
with sync_playwright() as p:
    b = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
    tot = 0
    for nome, w, h, t in (("telefono", 390, 844, True), ("pc", 1366, 800, False)):
        try: tot += giro(b, w, h, nome, t)
        except Exception as e:
            import traceback; tb = traceback.extract_tb(e.__traceback__); riga = [f.lineno for f in tb if f.filename.endswith("verifica.py")][-1]
            difetti.append(f"{nome}: il giro si è fermato alla riga {riga} della verifica: {str(e).splitlines()[0]}")
    b.close()
# i link
interni = [h for h in link if h.startswith(f"http://localhost:{PORTA}")]
esterni = [h for h in link if not h.startswith(f"http://localhost:{PORTA}")]
# pagine fatte da un altro programma: esistono sul sito vero (verificato 3/12), non nella copia locale
FUORI = ("/chi-siamo/", "/privacy/", "/collaborano/", "/locale/", "/citta/")
for h in interni:
    if any(f in h for f in FUORI): continue
    try: urllib.request.urlopen(h.split("#")[0], timeout=5)
    except Exception as e: difetti.append(f"link interno rotto ({link[h]}): {h} — {e}")
HTTP = []
for h in esterni:
    u = urllib.parse.urlparse(h)
    if h.startswith(("mailto:", "tel:", "sms:", "whatsapp:")): continue
    if u.scheme not in ("https", "http") or not u.netloc or " " in h or "undefined" in h or "null" in h.lower().split("?")[0]:
        difetti.append(f"link esterno malformato ({link[h]}): {h}")
    elif u.scheme == "http": HTTP.append(h)
    if "utm_" in h and "google" in h.split("?",1)[-1]: difetti.append(f"link con tracciamento di Google (utm) ({link[h]}): {h}")
if srv: srv.terminate()
print(f"azioni provate: {tot} · link visti: {len(link)} ({len(interni)} interni, {len(esterni)} esterni)")
dom = {}
for h in esterni: dom[urllib.parse.urlparse(h).netloc] = dom.get(urllib.parse.urlparse(h).netloc, 0) + 1
print(f"siti dei locali ancora in http (non sicuro, li dà il locale): {len(HTTP)}")
print("siti esterni più collegati:", ", ".join(f"{d} {c}" for d, c in sorted(dom.items(), key=lambda x: -x[1])[:12]))
if difetti:
    print("DIFETTI:"); [print(" -", d) for d in dict.fromkeys(difetti)]; sys.exit(1)
print("super verifica: nessun difetto")
