#!/usr/bin/env python3
"""Giro completo del prototipo «Scorri» di Dinners come lo farebbe una persona: tocca tutto e cerca i difetti.
uso: python3 scripts/prova_scorri_giro.py [cartella-foto]     (Playwright e Chrome; server locale sulla porta 8796)

Su telefono (390×844), iPad (820×1180) e PC (1440×900): le due schede, tutti i temi, i pesi, il foglio dei filtri, il bottone
della zona, «Vicino a…» da un comune, l'elenco, lo scorrimento (avanti, salva, invia, mappa, chiudi), la pagina del comune,
le viste Comuni, Mappa (segmenti, la mappa resta ferma), Cerca, La mia guida. Dopo ogni passo:
- nessun errore JavaScript;
- nessuna scritta «undefined», «null», «NaN» o «[object» nella pagina;
- ogni link non vuoto, interno → esiste nel sito, esterno → http/https/tel/mailto;
- la linguetta della scheda scelta dice quanti sono i locali dell'elenco.
Con una cartella, salva le foto delle tre versioni (elenco, scorrimento, comune, mappa). Esce con 1 se trova un difetto."""
import os
import re
import subprocess
import sys
import time

RADICE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# 18/12/2026 (Cobra, indice di efficienza: 221 s, la prova più lenta della notte): i quattro schermi girano due alla volta,
# ognuno in un suo processo con il suo server (porta 8796 + numero dello schermo). SCHERMI_IN_FILA=1 li rimette in fila.
SCHERMI = ((390, 844, "telefono"), (390, 664, "iphone-safari"), (820, 1180, "ipad"), (1440, 900, "pc"))
SOLO = os.environ.get("SOLO_SCHERMO")
PORTA = 8796 + ([n for _, _, n in SCHERMI].index(SOLO) if SOLO in [n for _, _, n in SCHERMI] else 0)
FOTO = sys.argv[1] if len(sys.argv) > 1 else None
difetti = []
ULTIMO = ["inizio"]
NEL_SITO = set(subprocess.run(["git", "ls-tree", "-r", "--name-only", "HEAD"], cwd=RADICE, capture_output=True, text=True).stdout.split())


def esiste(href):
    h = re.sub(r"^http://localhost:\d+/", "", href.split("#")[0].split("?")[0])
    h = h.rstrip("/")
    return h in NEL_SITO or (h + "/index.html") in NEL_SITO or h == "" or os.path.isfile(os.path.join(RADICE, h))


def controlla(pg, dove):
    t = pg.evaluate("document.body.innerText")
    for brutto in ("undefined", "NaN", "null", "[object"):
        m = re.search((r"\b" + re.escape(brutto) + r"\b") if brutto[0].isalpha() else re.escape(brutto), t)
        if m:
            i = m.start()
            difetti.append(f"{dove}: scritta «{brutto}»: …{t[max(0, i - 40):i + 20]!r}")
    # 29/12/2026 (Stefano, foto di Erbavoglio): un numero non arrotondato (3.846032703496157′) in qualunque testo è un difetto
    m = re.search(r"(?<![\d.])\d{1,3}\.\d{6,}(?!\d)", t)
    if m:
        difetti.append(f"{dove}: numero non arrotondato «{m.group(0)}»: …{t[max(0, m.start() - 40):m.start() + 30]!r}")
    for href in pg.evaluate("[...document.querySelectorAll('a:not([hidden])')].map(a=>a.href)"):
        if not href:
            difetti.append(f"{dove}: link vuoto")
        elif href.startswith("http://localhost"):
            if not esiste(href):
                difetti.append(f"{dove}: link interno che non porta a niente: {href}")
        elif not re.match(r"(https?:|mailto:|tel:|blob:)", href):
            difetti.append(f"{dove}: link strano: {href[:80]}")


def giro(b, w, h, nome):
    ctx = b.new_context(viewport={"width": w, "height": h}, has_touch=w < 1100)
    pg = ctx.new_page()
    err = []
    pg.on("pageerror", lambda e: err.append(str(e)))
    pg.on("console", lambda m: err.append(m.text) if m.type == "error" and "tile.openstreetmap" not in m.text and "net::" not in m.text and "favicon" not in m.text and "404" not in m.text else None)
    pg.on("response", lambda r: err.append(f"file che manca: {r.url}") if r.status == 404 and "favicon" not in r.url else None)
    pg.set_default_timeout(8000)
    pg.goto(f"http://localhost:{PORTA}/scorri/index.html")
    pg.wait_for_selector("#carica", state="detached", timeout=90000)
    pg.wait_for_timeout(500)
    passo = lambda d: (pg.wait_for_timeout(350), controlla(pg, f"{nome} · {d}"), ULTIMO.__setitem__(0, d))
    foto = lambda n: FOTO and pg.screenshot(path=os.path.join(FOTO, f"{nome}-{n}.png"))
    foto("1-elenco")
    passo("apertura")
    # sul PC un locale apre subito la sua scheda, senza lo scorrimento (v23, Stefano 3/12 18:17)
    if pg.evaluate("SUL_PC_PROVA()"):
        pg.locator("#vista .voce h4").first.click()   # 29/12/2026: #avvia ora è «Chiedi ad Ach»
        pg.wait_for_timeout(500)
        if pg.evaluate("document.getElementById('pagloc').hidden") or not pg.evaluate("document.getElementById('schermo').hidden"):
            difetti.append(f"{nome}: sul PC il locale non apre direttamente la scheda")
        pg.keyboard.press("Escape")
        pg.wait_for_timeout(300)
        pg.evaluate("window.__scorriPC=true")  # da qui il giro prova anche lo scorrimento, che resta nel codice
    # la filosofia delle guide: il tondo «i» nella riga delle guide apre «Come lavorano le guide» (v23)
    pg.locator("#filtri .chip.info").click()
    pg.wait_for_timeout(300)
    if pg.locator("#guidefoglio:not([hidden]) .gfc").count() < 10:
        difetti.append(f"{nome}: il tondo «i» non apre la filosofia delle guide")
    else:
        controlla(pg, f"{nome} · come lavorano le guide")
    pg.locator("#guidefoglio .fx").click()
    pg.wait_for_timeout(200)
    for sez in ("Pizzerie", "Ristoranti"):
        pg.locator("#sezioni button", has_text=sez).click()
        passo(f"scheda {sez}")
        nt = pg.evaluate("P.ULT.length")
        lab = pg.locator("#sezioni button.on small").inner_text().replace(".", "")
        if int(lab) != nt:
            difetti.append(f"{nome} · {sez}: la linguetta dice {lab}, l'elenco ne ha {nt}")
        n = pg.locator("#tempo .chip").count()
        for i in range(1, n - 1):
            pg.locator("#tempo .chip").nth(i).click()
            passo(f"{sez} · tema {i}")
        pg.locator("#tempo .chip").first.click()
        passo(f"{sez} · La mia guida")
    # pesi
    pg.locator("#tempo .chip.pesi").click()
    pg.wait_for_selector("#pesifoglio:not([hidden])")
    pg.evaluate("const r=document.querySelector('#pesifoglio input[type=range]');r.value=1.8;r.dispatchEvent(new Event('input'));r.dispatchEvent(new Event('change'))")
    passo("pesi: un cursore spostato")
    pg.locator("#pesifoglio .pgv").first.click()
    pg.locator("#pesifoglio [data-rip]").click()
    pg.locator("#pesifoglio .fvedi").click()
    passo("pesi chiusi")
    # filtri
    pg.locator(".filtrib").click()
    pg.wait_for_selector("#filtrifoglio:not([hidden])")
    passo("foglio filtri")
    for g in ("segni", "cu", "st", "fo"):
        pg.locator(f'#filtrifoglio .fapri[data-g="{g}"]').click()
    pg.locator('#filtrifoglio .chip[data-c="cu"]').first.click()
    passo("filtri: una cucina")
    pg.locator("#filtrifoglio [data-azz]").click()
    pg.locator("#filtrifoglio .fvedi").click()
    passo("filtri chiusi")
    # i menu del «Dove»: regione, provincia, zona (divise per regione), comune, vicino a
    for campo in ("reg", "prov", "zona", "com"):
        pg.locator("#dove .menu").nth(["reg", "prov", "zona", "com"].index(campo)).click()
        pg.wait_for_selector("#zonafoglio:not([hidden])")
        if campo in ("prov", "zona") and not pg.locator("#zonafoglio .mreg").count():
            difetti.append(f"{nome}: il menu {campo} non è diviso per regione")
        if campo == "com":
            pg.locator("#zonafoglio [data-m]").fill("bolo")
        pg.locator("#zonafoglio .mrow").first.click()
        passo(f"menu {campo}: una voce")
        pg.locator("#zonafoglio .fvedi").click()
        passo(f"menu {campo} chiuso")
        if not pg.locator("#dove .menu.on").count():
            difetti.append(f"{nome}: dopo il menu {campo} la riga Dove non mostra la scelta")
        if campo != "com":
            pg.locator("#dove .menu.on .x").first.click()
            pg.wait_for_timeout(300)
    # testata: etichette regolari, tutte della stessa altezza per riga (v19); contano solo quelle che si vedono (30/12/2026:
    # sul PC «Collaborano con noi» è nella colonna di sinistra e nella fila in testa è nascosto)
    hs = pg.evaluate("['#tempo .chip','#dove .chip','#filtri .chip'].map(q=>[...new Set([...document.querySelectorAll(q)].filter(e=>e.offsetParent).map(e=>Math.round(e.getBoundingClientRect().height)))].length)")
    if any(n > 1 for n in hs):
        difetti.append(f"{nome}: nella testata ci sono etichette di altezze diverse {hs}")
    # pannello Filtri a riquadri con icona (v16, Stefano 3/12 16:06: «più moderno, iconcine stile TikTok, bello ordinato»)
    pg.locator("#dove .filtrib").click()
    pg.wait_for_timeout(300)
    if pg.locator("#filtrifoglio .ftile .fti svg").count() < 3:
        difetti.append(f"{nome}: il pannello Filtri non ha i riquadri con l'icona")
    if pg.locator("#filtrifoglio .fgr h5 .fgi svg").count() < 1:
        difetti.append(f"{nome}: i gruppi del pannello Filtri non hanno l'icona")
    pg.locator("#filtrifoglio .fx").click()
    pg.wait_for_timeout(300)
    pg.locator("#dove .menu").first.click()
    pg.locator("#zonafoglio .mrow").first.click()
    pg.locator("#zonafoglio .fvedi").click()
    pg.locator("#dove .menu.on .x").first.click()
    pg.wait_for_timeout(300)
    if "tolto" not in pg.inner_text("#avvisoA"):
        difetti.append(f"{nome}: togliendo un filtro non compare l'avviso")
    pg.locator("#dove .chip.azz").click()
    pg.wait_for_timeout(300)
    if "Tolti tutti" not in pg.inner_text("#avvisoA") and "azzerato" not in pg.inner_text("#avvisoA"):
        difetti.append(f"{nome}: «Azzera tutto» senza avviso chiaro")
    if pg.evaluate("Object.values(P.stato.f).some(v=>v.length)"):
        difetti.append(f"{nome}: «Azzera tutto» non ha tolto i filtri")
    passo("azzera tutto")
    pg.locator("#dove .menu").nth(4).click()
    pg.locator("#zonafoglio [data-vcom]").fill("Bologna (BO)")
    pg.locator("#zonafoglio [data-vcom]").dispatch_event("change")
    pg.locator('#zonafoglio [data-vkm="25"]').click()
    passo("vicino a Bologna, 25 km")
    pg.locator("#zonafoglio .fvedi").click()
    passo("elenco vicino a Bologna")
    if "Vicino a" not in pg.inner_text("#dove"):
        difetti.append(f"{nome}: la riga Dove non dice «Vicino a…»")
    pg.locator("#dove .chip.azz").click()
    # aggregatore: + fino all'area, − fino a spento; i riquadri aprono le schede delle aree (stile TikTok)
    for lv in range(1, 6):
        pg.locator('#sezioni .agg [data-ag="1"]').click()
        passo(f"aggregatore livello {lv}")
        if not pg.locator(".tile").count():
            difetti.append(f"{nome}: aggregatore livello {lv} senza riquadri")
    for _ in range(3):
        pg.locator('#sezioni .agg [data-ag="-1"]').click()
    passo("aggregatore per provincia")
    pg.locator(".tile").first.click()
    pg.wait_for_selector("#schermo:not([hidden]) .carta.area")
    passo("scheda a tutto schermo di una provincia")
    # i numeri dell'area («9 alta cucina») si toccano (v23)
    if not pg.locator("#schermo .carta.area .astat button.ast[data-f]").count():
        difetti.append(f"{nome}: nella scheda dell'area i numeri (alta cucina, osterie…) non si toccano")
    # la classifica dell'area resta di 6-7 locali (v17, Stefano 3/12 16:21), anche sullo schermo piccolo
    pg.wait_for_timeout(400)
    nt = pg.evaluate("Math.max(0,...[...document.querySelectorAll('#schermo .carta.area')].filter(c=>c.querySelector('.topl')&&c.getBoundingClientRect().top>=-5&&c.getBoundingClientRect().top<50).map(c=>c.querySelectorAll('.topl li').length))")
    if nt and nt < 6:
        difetti.append(f"{nome}: la classifica della scheda dell'area ha solo {nt} locali")
    pg.keyboard.press("ArrowDown")
    pg.wait_for_timeout(500)
    pg.locator("#schermo .carta.area .aVedi").first.click()
    passo("dalla scheda della provincia all'elenco")
    if not pg.locator("#dove .menu.on").count():
        difetti.append(f"{nome}: «Elenco» della provincia non ha messo il filtro")
    pg.locator("#dove .chip.azz").click()
    pg.locator('#sezioni .agg [data-ag="1"]').click()
    pg.locator(".tile").first.click()
    pg.wait_for_selector("#schermo:not([hidden]) .carta.area")
    pg.locator("#schermo .carta.area .aScorri").first.click()
    pg.wait_for_selector("#schermo:not([hidden]) .carta:not(.area)")
    passo("aggregatore: scorri i locali di un comune")
    pg.keyboard.press("Escape")
    pg.locator(".tile").first.click()
    pg.locator("#schermo .carta.area .aEntra").first.click()
    pg.wait_for_selector(".lcopertina")
    passo("aggregatore: entra nel comune")
    pg.locator("#lind").click()
    if pg.locator('#sezioni .agg [data-ag="-1"]').is_enabled():
        pg.locator('#sezioni .agg [data-ag="-1"]').click()
    passo("aggregatore spento")
    # elenco e scorrimento
    # scendendo nell'elenco la testata si ritira e restano schede e «Dove»; risalendo torna
    pg.evaluate("document.querySelector('.pagina').scrollBy(0,400)")
    pg.wait_for_timeout(150)
    pg.evaluate("document.querySelector('.pagina').scrollBy(0,400)")
    pg.wait_for_timeout(500)
    if not pg.evaluate("document.body.classList.contains('compatta')"):
        difetti.append(f"{nome}: scorrendo l'elenco la testata non si ritira")
    # i titoli dei gruppi non coprono le schede (v18, Stefano 3/12 16:30)
    cop = pg.evaluate("""(()=>{const g=[...document.querySelectorAll('#vista .giorno')].map(e=>e.getBoundingClientRect()),v=[...document.querySelectorAll('#vista .voce')].map(e=>e.getBoundingClientRect());
      return g.some(a=>a.height>0&&v.some(b=>a.top<b.bottom-2&&a.bottom>b.top+2&&a.left<b.right&&a.right>b.left))})()""")
    if cop:
        difetti.append(f"{nome}: un titolo dell'elenco copre le schede")
    elif not pg.locator("#dove").is_visible() or not pg.locator("#sezioni").is_visible():
        difetti.append(f"{nome}: testata ritirata senza schede o riga «Dove»")
    foto("1b-elenco-ritirato")
    pg.evaluate("document.querySelector('.pagina').scrollBy(0,-200)")
    pg.wait_for_timeout(500)
    if pg.evaluate("document.body.classList.contains('compatta')"):
        difetti.append(f"{nome}: risalendo la testata non torna")
    pg.evaluate("document.querySelector('.pagina').scrollTo(0,0)")
    pg.wait_for_timeout(300)
    if pg.locator("#altri").count():
        pg.locator("#altri").click()
        passo("mostra altri")
    pg.locator(".voce h4").first.click()
    pg.wait_for_selector("#schermo:not([hidden]) .carta")
    pg.wait_for_timeout(1200)
    foto("2-scorri")
    passo("scorrimento")
    pg.keyboard.press("ArrowDown")
    pg.wait_for_timeout(700)
    # v36 (Stefano 4/12 18:14): la macchina fotografica anche davanti, nell'elenco e nella scheda che scorre, su Google Maps
    fe = pg.evaluate("(function(){const a=document.querySelector('.voce a.vfoto');return a?[a.href,a.target,a.offsetWidth]:null})()")
    if not fe or "google.com/maps/search/" not in fe[0] or fe[1] != "_blank" or not fe[2]:
        difetti.append(f"{nome}: nell'elenco manca il tasto Foto su Google Maps ({fe})")
    if pg.locator(".voce .salva").count():
        difetti.append(f"{nome}: nell'elenco c'è ancora il cuore (Stefano 4/12: si salva solo dentro la scheda)")
    fs = pg.evaluate("(function(){const a=document.querySelector('#schermo .carta a.afoto');return a?[a.href,a.target,a.offsetWidth]:null})()")
    if not fs or "google.com/maps/search/" not in fs[0] or fs[1] != "_blank" or not fs[2]:
        difetti.append(f"{nome}: nella scheda che scorre manca il tasto Foto su Google Maps ({fs})")
    fuori = pg.evaluate("(function(){const c=document.querySelectorAll('#schermo .carta')[1]||document.querySelector('#schermo .carta');return [...c.querySelectorAll('.azioni .az:not([hidden])')].filter(function(a){const r=a.getBoundingClientRect();return r.left<-1||r.right>innerWidth+1}).length})()")
    if fuori:
        difetti.append(f"{nome}: nella scheda che scorre {fuori} tasti escono dallo schermo")
    pg.locator("#schermo .carta .salva").nth(1).click()
    pg.locator("#schermo .carta .invia").nth(1).click()
    pg.wait_for_timeout(400)
    if not pg.locator("#foglio").is_hidden():
        pg.mouse.click(5, 5)
    passo("scorrimento: salva e invia")
    # nessuna scheda sotto i bottoni (Stefano 3/12 15:22, foto dall'iPhone)
    sotto = pg.evaluate("""[...document.querySelectorAll('#schermo .carta.sk')].slice(0,3).filter(c=>c.getBoundingClientRect().top<innerHeight).map(c=>{const t=c.querySelector('.testo'),a=c.querySelector('.azioni');
        const u=[...t.children].filter(e=>e.offsetParent).pop();return u&&a?Math.round(u.getBoundingClientRect().bottom-a.getBoundingClientRect().top):-1})""")
    if any(v > 0 for v in sotto):
        difetti.append(f"{nome}: il contenuto della scheda va sotto i bottoni ({sotto})")
    if pg.locator("#schermo .carta .tasto.pren, .voce .va.link").count():
        difetti.append(f"{nome}: il bottone grande «Prenota» c'è ancora")
    # 29/12/2026 (Stefano: «o vai diretto o non lo metti»): Prenota solo col link del locale, mai una ricerca su Google
    gq = pg.evaluate("[...document.querySelectorAll('#schermo .carta .prenS:not([hidden])')].map(a=>a.href).filter(h=>/google\\.[a-z.]+\\/search/.test(h))")
    if gq:
        difetti.append(f"{nome}: nella scheda a scorrimento «Prenota» porta a una ricerca su Google: {gq[:1]}")
    if pg.evaluate("[...document.querySelectorAll('#schermo .descrS')].some(e=>e.scrollHeight>e.clientHeight+2&&getComputedStyle(e).overflowY!=='hidden')"):
        difetti.append(f"{nome}: le fonti scorrono ancora dentro la scheda")
    if pg.evaluate("P.mg().fav.length") < 1:
        difetti.append(f"{nome}: «Salva» non ha salvato nella mia guida")
    # il tondo con la macchina: indicazioni stradali verso il locale (v17, Stefano 3/12 16:20)
    au = pg.evaluate("(document.querySelector('#schermo .carta .luogoS a.auto')||{}).href||''")
    if "google.com/maps/dir/" not in au or "destination=" not in au:
        difetti.append(f"{nome}: nella scheda manca il tondo con la macchina per le indicazioni")
    # niente più collegamenti alla scheda vecchia della guida (v19, Stefano 3/12 16:57)
    if pg.evaluate("[...document.querySelectorAll('#schermo a[href]')].some(a=>/achdinners\\.com\\/locale\\//.test(a.href))"):
        difetti.append(f"{nome}: la scheda porta ancora alla scheda vecchia della guida")
    if not pg.locator("#schermo .carta .gtutte").count() and pg.locator("#schermo .carta .gpiu").count():
        difetti.append(f"{nome}: manca «Tutte le fonti» che apre la pagina nuova")
    # la pagina del locale (v15, Stefano 3/12: «questa scheda legata va completamente rivista»)
    # 17/12/2026 (Stefano, prototipo A2): la scheda si apre dal bottone grande sotto la medaglia, il comune da un link piccolo
    if pg.evaluate("[...document.querySelectorAll('#schermo .carta.sk')].slice(0,2).some(c=>!c.querySelector('.skScheda.apag')||c.querySelector('.lEntra')||c.querySelector('.azioni .apag'))"):
        difetti.append(f"{nome}: nella scheda che scorre manca il bottone grande «Apri la scheda» o c'è ancora «Entra»")
    pg.evaluate("document.querySelectorAll('#schermo .carta .skScheda.apag')[1].click()")  # il locale che si sta guardando (il secondo)
    pg.wait_for_timeout(500)
    if pg.evaluate("document.getElementById('pagloc').hidden"):
        difetti.append(f"{nome}: «Pagina» non apre la pagina del locale")
    else:
        controlla(pg, f"{nome} · pagina del locale")
        # 29/12/2026 (Stefano, foto di Erbavoglio a Modena: «bruttissimi numeri» 3.846032703496157′): in «Da vedere qui vicino»
        # i minuti sono un numero intero con «min»; si prova su un locale che ha sicuramente luoghi vicini
        mins = pg.evaluate("""()=>{const x=P.L().find(x=>x.n==='Erbavoglio'&&x.c==='Modena');if(!x)return null;P.apriPagina(x,[x]);
            return [...document.querySelectorAll('#pagloc .pgmin')].map(e=>e.textContent)}""")
        pg.wait_for_timeout(300)
        if mins is not None and (not mins or not all(re.fullmatch(r"\d{1,2} min", m) for m in mins)):
            difetti.append(f"{nome}: «Da vedere qui vicino» con minuti sbagliati: {mins[:3]}")
        # 29/12/2026 (Stefano: «tutti quei link portano allo stesso posto … o vai diretto o non lo metti»): nessun pulsante
        # della pagina porta a una ricerca su Google; Erbavoglio non ha prenotazione (niente Prenota) e il suo menu è la prima
        # pagina del sito (niente Menu, c'è Sito); Joia (Milano) ha il suo link di prenotazione
        pg.wait_for_timeout(1500)
        def pulsanti():
            return pg.evaluate("[...document.querySelectorAll('#pagloc .pgaz a')].map(a=>[a.className,a.hidden,a.getAttribute('href')||''])")
        pu = pulsanti()
        gs = [p for p in pu if not p[1] and re.search(r"google\.[a-z.]+/search\?", p[2])]
        if gs:
            difetti.append(f"{nome}: nella pagina del locale pulsanti verso una ricerca su Google: {gs}")
        vis = {p[0].split()[1] for p in pu if not p[1] and len(p[0].split()) > 1}
        fo = [p[2] for p in pu if "pgfoto" in p[0]]
        if mins is not None and (not fo or "Ramazzini" not in fo[0]):
            difetti.append(f"{nome}: Foto di Erbavoglio senza l'indirizzo (Google Maps non va dritto al locale): {fo[:1]}")
        if mins is not None and ("pgpren" in vis or "pgmenu" in vis):
            difetti.append(f"{nome}: Erbavoglio mostra Prenota o Menu senza un link suo: {sorted(vis)}")
        j = pg.evaluate("""()=>{const x=P.L().find(x=>/^joia/i.test(x.n)&&x.c==='Milano');if(!x)return 0;P.apriPagina(x,[x]);return 1}""")
        if j:
            pg.wait_for_timeout(1500)
            pr = [p for p in pulsanti() if "pgpren" in p[0]]
            if not pr or pr[0][1] or "joia.it" not in pr[0][2]:
                difetti.append(f"{nome}: Joia non ha «Prenota» verso joia.it: {pr}")
        pg.evaluate("document.querySelectorAll('#pagloc .pgx').forEach(b=>b.click())"); pg.wait_for_timeout(200)
        pg.evaluate("document.querySelectorAll('#schermo .carta .skScheda.apag')[1].click()"); pg.wait_for_timeout(500)
        # pulsanti della pagina grandi (v21, Stefano 3/12 17:36): almeno 70 px sul telefono. Dal 29/12 sera (Stefano: «più
        # elegante») sono pillole con icona e scritta: si misura tutto il pulsante, largo almeno 70 px e alto almeno 48
        lato = pg.evaluate("(()=>{const r=document.querySelector('#pagloc .pgaz .pb').getBoundingClientRect();return Math.round(r.height>=48?r.width:r.height)})()")
        if lato < 70:
            difetti.append(f"{nome}: i pulsanti della pagina del locale sono piccoli ({lato} px)")
        nomeP = pg.inner_text("#pagloc .pghero h1")
        pg.locator("#pagloc .pgmappa").click()
        pg.wait_for_timeout(1200)
        if not pg.locator("#mtorna").is_visible():
            difetti.append(f"{nome}: dalla mappa della scheda del locale non c'è «Torna alla scheda»")
        else:
            pg.locator("#mtorna").click()
            pg.wait_for_timeout(600)
            if pg.evaluate("document.getElementById('pagloc').hidden") or pg.inner_text("#pagloc .pghero h1") != nomeP:
                difetti.append(f"{nome}: «Torna alla scheda» non riporta alla scheda del locale")
        pg.locator("#pagloc [data-ginfo]").click()
        pg.wait_for_timeout(300)
        if pg.evaluate("document.getElementById('guidefoglio').hidden") or pg.evaluate("(()=>{const r=document.querySelector('#guidefoglio .gfc').getBoundingClientRect();return !document.getElementById('guidefoglio').contains(document.elementFromPoint(r.left+10,r.top+10))})()"):
            difetti.append(f"{nome}: nella scheda il tondo «i» non mostra la filosofia delle guide")
        pg.keyboard.press("Escape")
        pg.wait_for_timeout(200)
        if pg.locator("#pagloc .pgr").count() < 1:
            difetti.append(f"{nome}: la pagina del locale non elenca guide e articoli")
        if pg.evaluate("[...document.querySelectorAll('#pagloc .ga')].some(e=>!e.textContent.trim()&&!e.querySelector('svg'))"):
            difetti.append(f"{nome}: nella pagina del locale c'è un'etichetta dell'anno vuota")
        pg.keyboard.press("Escape")
        pg.wait_for_timeout(300)
        if not pg.evaluate("document.getElementById('pagloc').hidden"):
            difetti.append(f"{nome}: la pagina del locale non si chiude")
    if not pg.locator("#sbarra").count():
        difetti.append(f"{nome}: nello scorrimento manca la barra dei filtri in basso")
    else:
        if "ritirata" not in (pg.get_attribute("#sbarra", "class") or ""):
            difetti.append(f"{nome}: dopo la prima scheda la barra in basso non si ritira")
        else:
            pg.locator('#sbarra [data-s="tog"]').click()
        pg.locator('#sbarra [data-s="t2"]').click()
        pg.wait_for_timeout(600)
        passo("scorrimento: tema cambiato dalla barra in basso")
        pg.locator('#sbarra [data-s="dove"]').click()
        pg.locator("#zonafoglio .mrow").first.click()
        pg.locator("#zonafoglio .fvedi").click()
        pg.wait_for_timeout(600)
        if pg.locator("#schermo").is_hidden():
            difetti.append(f"{nome}: cambiando zona dallo scorrimento lo scorrimento si chiude")
        passo("scorrimento: zona cambiata dalla barra in basso")
        pg.locator('#sbarra [data-s="az"]').click()
        pg.wait_for_timeout(500)
        pg.locator('#sbarra [data-s="tog"]').click()
        pg.locator('#sbarra [data-s="tog"]').click()
        passo("scorrimento: azzera e barra a scomparsa")
        pg.keyboard.press("ArrowDown")
        pg.wait_for_timeout(600)
    pg.locator("#schermo .carta .suMappa").nth(1).click()
    pg.wait_for_timeout(1500)
    passo("dallo scorrimento alla mappa")
    # «Torna alla scheda» ben visibile sulla mappa (v24, Stefano 3/12 18:44)
    if not pg.locator("#mtorna").is_visible():
        difetti.append(f"{nome}: dalla mappa aperta da una scheda non c'è «Torna alla scheda»")
    else:
        pg.locator("#mtorna").click()
        pg.wait_for_timeout(800)
        if pg.evaluate("document.getElementById('schermo').hidden&&document.getElementById('pagloc').hidden"):
            difetti.append(f"{nome}: «Torna alla scheda» non riporta alla scheda")
        pg.keyboard.press("Escape")
        pg.wait_for_timeout(300)
        pg.evaluate("document.getElementById('schermo').hidden||document.getElementById('chiudi').click()")
    pg.locator('nav.basso button[data-v="elenco"]').click()
    # comune
    pg.locator(".voce .vl").first.click()
    pg.wait_for_selector(".lcopertina")
    foto("3-comune")
    passo("pagina del comune")
    pg.locator("#lscorri").click()
    pg.wait_for_selector("#schermo:not([hidden]) .carta")
    pg.keyboard.press("Escape")
    pg.locator("#lind").click()
    passo("uscita dal comune")
    # viste
    # Luoghi: si parte dall'Italia, poi regioni, zone, province, comuni in riquadri; dalla regione alle sue province
    pg.locator('nav.basso button[data-v="luoghi"]').click()
    passo("Luoghi: Italia e regioni")
    # le linguette di Luoghi restano ferme in alto con il bordo nero (v20, Stefano 3/12 17:19)
    if pg.evaluate("getComputedStyle(document.querySelector('.luoghi-pag .ltab')).position") != "sticky":
        difetti.append(f"{nome}: le linguette di Luoghi non restano ferme in alto")
    # Luoghi (v22, Stefano 3/12 17:57): niente blocco né riga «Italia», niente aggregatore in testata, il pulsante Scorri c'è
    if pg.locator('.hero2, .lriga').count():
        difetti.append(f"{nome}: Luoghi ha ancora la testata o la riga «Italia»")
    if pg.locator('header .sezioni .agg').count():
        difetti.append(f"{nome}: in Luoghi c'è ancora l'aggregatore in alto")
    if not pg.locator('.luoghi-pag ~ #avvia, #vista #avvia').count():
        difetti.append(f"{nome}: in Luoghi manca il pulsante «Chiedi ad Ach»")
    if not pg.locator('.ltab button.on[data-lv="4"]').count():
        difetti.append(f"{nome}: Luoghi non parte dalle regioni d'Italia")
    for lv in ("3", "2", "1", "4"):
        pg.locator(f'.ltab button[data-lv="{lv}"]').click()
        passo(f"Luoghi: livello {lv}")
        if not pg.locator(".tile").count():
            difetti.append(f"{nome}: Luoghi livello {lv} senza riquadri")
    # i contorni di regioni, zone, province e comuni sopra i puntini (v29, Stefano 3/12 19:59)
    pg.wait_for_timeout(1500)
    if not pg.locator(".tile .sag .conf").count():
        difetti.append(f"{nome}: nei riquadri di Luoghi mancano i contorni")
    foto("5-luoghi")
    pg.locator(".tile").first.click()
    pg.wait_for_selector("#schermo:not([hidden]) .carta.area")
    foto("6-regione")
    passo("scheda a tutto schermo di una regione")
    pg.locator("#schermo .carta.area .aEntra").first.click()
    passo("dalla regione alle sue province")
    if not pg.locator('.ltab button.on[data-lv="2"]').count():
        difetti.append(f"{nome}: entrando nella regione non si vedono le sue province")
    pg.locator("#dove .chip.azz").click()
    passo("di nuovo tutta l'Italia")
    pg.locator('nav.basso button[data-v="mappa"]').click()
    pg.wait_for_timeout(2500)
    centro = pg.evaluate("P.carta.getCenter().toString()+P.carta.getZoom()")
    # mappa (v22): niente Tutti/Segnalati/Storici; tondi a tutto schermo, +, −, dove sono
    if pg.locator('.mtm').count():
        difetti.append(f"{nome}: nella mappa ci sono ancora Tutti/Segnalati/Storici")
    c0 = pg.evaluate("[P.carta.getCenter().lat,P.carta.getCenter().lng,P.carta.getZoom()]")
    for t in ("#mgrande", "#mpiu", "#mmeno", "#vicino"):
        if not pg.locator(t).count():
            difetti.append(f"{nome}: nella mappa manca il tondo {t}")
    pg.locator("#mgrande").click()
    pg.wait_for_timeout(500)
    if pg.evaluate("document.querySelector('header').offsetHeight") != 0 or pg.evaluate("Math.round(document.getElementById('carta').getBoundingClientRect().top)") > 2:
        difetti.append(f"{nome}: «tutto schermo» non ingrandisce la mappa")
    # v32 (Stefano 3/12 23:06): a tutto schermo una linguetta piccola in fondo fa ricomparire e sparire i menu
    lg = pg.evaluate("(function(){const b=document.getElementById('mmenu');if(!b)return null;const r=b.getBoundingClientRect();return [r.width,r.height,Math.round(innerHeight-r.bottom)]})()")
    if not lg or lg[0] == 0 or lg[1] > 30 or lg[0] > 90 or lg[2] > 60:
        difetti.append(f"{nome}: a tutto schermo manca la linguetta dei menu in fondo, piccola ({lg})")
    else:
        pg.locator("#mmenu").click(); pg.wait_for_timeout(300)
        if pg.evaluate("document.querySelector('header').offsetHeight") == 0 or not pg.evaluate("document.querySelector('nav.basso').offsetWidth"):
            difetti.append(f"{nome}: la linguetta non fa ricomparire i menu")
        if pg.evaluate("Math.round(document.getElementById('carta').getBoundingClientRect().top)") > 2:
            difetti.append(f"{nome}: con i menu la mappa non resta a tutto schermo")
        pg.locator("#mmenu").click(); pg.wait_for_timeout(300)
        if pg.evaluate("document.querySelector('header').offsetHeight") != 0:
            difetti.append(f"{nome}: la linguetta non fa sparire di nuovo i menu")
        pg.locator("#mmenu").click(); pg.wait_for_timeout(200)
    pg.locator("#mgrande").click()
    pg.wait_for_timeout(200)
    if pg.evaluate("document.body.classList.contains('menuvisti')") or pg.locator("#mmenu").is_visible():
        difetti.append(f"{nome}: uscendo dal tutto schermo la linguetta o i menu restano accesi")
    pg.locator("#mgrande").click()
    pg.locator("#mgrande").click()
    pg.wait_for_timeout(500)
    dopo = pg.evaluate("[P.carta.getCenter().lat,P.carta.getCenter().lng,P.carta.getZoom()]")
    if abs(dopo[0] - c0[0]) > 0.02 or abs(dopo[1] - c0[1]) > 0.02 or dopo[2] != c0[2]:
        difetti.append(f"{nome}: la mappa si è spostata ingrandendola ({c0} → {dopo})")
    # cambiando area dalla riga «Dove» la mappa va sull'area scelta (Stefano 3/12 07:37)
    z0 = pg.evaluate("P.carta.getZoom()")
    pg.locator("#dove .menu").nth(1).click()
    pg.locator('#zonafoglio .mrow[data-v="Bologna"]').click()
    pg.locator("#zonafoglio .fvedi").click()
    pg.wait_for_timeout(1500)
    c = pg.evaluate("[P.carta.getCenter().lat,P.carta.getCenter().lng,P.carta.getZoom()]")
    if not (44.0 < c[0] < 44.9 and 10.8 < c[1] < 11.9 and c[2] > z0):
        difetti.append(f"{nome}: scelta la provincia di Bologna, la mappa non ci va (centro {c[0]:.2f},{c[1]:.2f}, zoom {c[2]})")
    passo("mappa sulla provincia di Bologna")
    pg.locator("#dove .chip.azz").click()
    pg.wait_for_timeout(1200)
    foto("4-mappa")
    passo("mappa")
    pg.locator("#mpiu").click()
    pg.locator("#mmeno").click()
    passo("mappa: avvicina e allontana")
    pg.locator('nav.basso button[data-v="luoghi"]').click()
    pg.locator(".tile").first.click()
    pg.wait_for_selector("#schermo:not([hidden]) .carta.area .ast")
    pg.locator("#schermo .carta.area .ast").first.click()
    pg.wait_for_timeout(500)
    if pg.evaluate("P.stato.vista") != "elenco" or not pg.evaluate("(P.stato.f.st||[]).length+(P.stato.f.segni||[]).length"):
        difetti.append(f"{nome}: toccando «alta cucina» nell'area non si apre l'elenco filtrato")
    passo("elenco dell'area per tipo")
    pg.locator("#dove .chip.azz").click()
    pg.locator('nav.basso button[data-v="cerca"]').click()
    pg.locator("#q").fill("osteria")
    passo("cerca")
    pg.locator(".risultato").first.click()
    pg.wait_for_selector("#schermo:not([hidden]) .carta")
    pg.keyboard.press("Escape")
    pg.locator('nav.basso button[data-v="salvati"]').click()
    passo("la mia guida")
    if not pg.locator(".voce").count():
        difetti.append(f"{nome}: La mia guida vuota dopo aver salvato")
    for e in err:
        difetti.append(f"{nome}: errore JavaScript: {e}")
    ctx.close()


def in_parallelo(quanti=2):
    """Rilancia questo programma una volta per schermo, al massimo `quanti` insieme; stampa le uscite in ordine.
    -> codice d'uscita peggiore."""
    argv = [sys.executable, os.path.abspath(__file__)] + sys.argv[1:]
    attesa, corso, uscite, codice = list(SCHERMI), [], {}, 0
    while attesa or corso:
        while attesa and len(corso) < quanti:
            n = attesa.pop(0)[2]
            corso.append((n, subprocess.Popen(argv, env={**os.environ, "SOLO_SCHERMO": n}, stdout=subprocess.PIPE,
                                              stderr=subprocess.STDOUT, text=True)))
        n, pr = corso.pop(0)
        uscite[n] = pr.communicate()[0]
        codice = max(codice, pr.returncode)
    for _, _, n in SCHERMI:
        righe = [r for r in uscite.get(n, "").splitlines() if r.strip() and not r.startswith("giro completo")]
        if righe:
            print("\n".join(righe))
    if codice == 0:
        print("giro completo su telefono, iPad e PC: nessun difetto")
    return codice


def main():
    if not SOLO and not os.environ.get("SCHERMI_IN_FILA"):
        sys.exit(in_parallelo())
    if FOTO:
        os.makedirs(FOTO, exist_ok=True)
    srv = subprocess.Popen([sys.executable, "-m", "http.server", str(PORTA)], cwd=RADICE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    # 7/12/2026 (coordinamento, Stefano «ancora delle prove che si bloccano»): nel giro notturno, con altre prove in corso,
    # un secondo non bastava al server per partire e la prova falliva solo lì; ora si aspetta che risponda (fino a 30 s)
    import urllib.request
    for _ in range(60):
        try:
            urllib.request.urlopen(f"http://localhost:{PORTA}/", timeout=2).close()
            break
        except Exception:
            time.sleep(0.5)
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            exe = "/usr/bin/google-chrome" if os.path.exists("/usr/bin/google-chrome") else None
            b = p.chromium.launch(executable_path=exe, args=["--no-sandbox"])
            for w, h, n in SCHERMI:
                if SOLO and n != SOLO:
                    continue
                try:
                    giro(b, w, h, n)
                except Exception as e:
                    difetti.append(f"{n}: il giro si è fermato dopo «{ULTIMO[0]}»: {str(e).splitlines()[0][:200]}")
            b.close()
    finally:
        srv.terminate()
    if difetti:
        print("DIFETTI:")
        for d in difetti:
            print(" -", d)
        sys.exit(1)
    print("giro completo su telefono, iPad e PC: nessun difetto")


if __name__ == "__main__":
    main()
