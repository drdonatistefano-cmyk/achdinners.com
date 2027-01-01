#!/usr/bin/env python3
"""Prova di «In auto» (1/1/2027, chat Dinners; Stefano «Sì» alla vista per il telefono al posto di una app CarPlay).
Sulla pagina montata come si pubblica (radice.py), con la posizione finta di Bologna:
  - sul telefono c'è la voce «In auto», sul PC no; «#auto» la apre;
  - i locali sono segnalati, entro 50 km, dal più vicino; ristoranti e pizzerie si separano; «Altri locali» ne aggiunge;
  - su iPhone ci sono Mappe e Google Maps, su Android solo Google Maps; i link portano al locale, in auto, con la via quando c'è;
  - pulsanti alti almeno 48 px, niente esce di lato (320, 390, 430, orizzontale); i filtri della guida non cambiano;
  - ogni locale dice tipo e chi lo segnala; «Leggi la scheda» apre descrizione, fatti e fonti con l'anno, e torna all'elenco allo stesso punto;
  - «Mappa»: un sigillo per locale e la lista accanto; una riga o un sigillo toccati mostrano quel locale;
  - posizione negata: si scrive il comune; lontano dall'Italia lo dice; inglese in inglese; nessun errore nella pagina.
Uso: python3 scripts/prova_in_auto.py [cartella per le foto]"""
import functools, http.server, os, shutil, socketserver, subprocess, sys, tempfile, threading, urllib.parse
from playwright.sync_api import sync_playwright
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FOTO = sys.argv[1] if len(sys.argv) > 1 else None
errori = []
def ok(c, cosa):
    print(("ok   " if c else "NO   ") + cosa)
    if not c: errori.append(cosa)
d = tempfile.mkdtemp()
for f in os.listdir(R):
    if f in ("locale", "sorgenti", ".git", "README.md"): continue
    s = os.path.join(R, f)
    (shutil.copytree if os.path.isdir(s) else shutil.copy)(s, os.path.join(d, f))
subprocess.run([sys.executable, os.path.join(R, "scripts", "radice.py"), d], check=True, capture_output=True)
class Muto(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass   # muto: le righe di ogni file servito non servono alla prova
class Srv(socketserver.ThreadingTCPServer): daemon_threads = True
srv = Srv(("127.0.0.1", 0), functools.partial(Muto, directory=d)); threading.Thread(target=srv.serve_forever, daemon=True).start()
base = f"http://127.0.0.1:{srv.server_address[1]}/"
IPH = "Mozilla/5.0 (iPhone; CPU iPhone OS 18_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.5 Mobile/15E148 Safari/604.1"
AND = "Mozilla/5.0 (Linux; Android 15; Pixel 9) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Mobile Safari/537.36"
BO = {"latitude": 44.4949, "longitude": 11.3426}
FUORI = """()=>[...document.querySelectorAll('#inauto *')].filter(e=>{const r=e.getBoundingClientRect();return !e.closest('#auM')&&r.width&&(r.right>innerWidth+1||r.left<-1)}).length"""
BASSI = """()=>[...document.querySelectorAll('#inauto button,#inauto .auB a')].filter(e=>{const r=e.getBoundingClientRect();return r.width&&r.height<48&&!e.closest('.leaflet-control')}).length"""
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
    def apri(w, h, ua=IPH, geo=BO, coda="?lang=it", scuro=False):
        c = b.new_context(viewport={"width": w, "height": h}, user_agent=ua, has_touch=w < 1000, device_scale_factor=2,
                          geolocation=geo, permissions=["geolocation"] if geo else [], color_scheme="dark" if scuro else "light")
        p = c.new_page(); p.err = []; p.on("pageerror", lambda e: p.err.append(str(e)))
        p.goto(base + coda); p.wait_for_selector("#carica", state="detached", timeout=120000); return p
    def foto(p, nome):
        if FOTO: p.screenshot(path=os.path.join(FOTO, nome + ".png"))
    p = apri(390, 844); p.wait_for_timeout(1500); foto(p, "testata")
    v = p.locator("#filtri .chip.inautob"); g = v.bounding_box()
    ok(g and g["x"] + g["width"] <= 390, "la voce «In auto» si vede nella prima schermata del telefono")
    prima = p.evaluate("JSON.stringify([P.stato.f,P.stato.vic,P.stato.sez,P.ULT.length])")
    v.click(); p.wait_for_selector("#inauto .auL", timeout=60000); p.wait_for_timeout(2500); foto(p, "iphone")
    r = p.evaluate("""()=>{const R=x=>x*Math.PI/180,km=x=>{const a=Math.sin(R(x.la-44.4949)/2)**2+Math.cos(R(44.4949))*Math.cos(R(x.la))*Math.sin(R(x.lo-11.3426)/2)**2;return 12742*Math.asin(Math.sqrt(a))};
      const att=P.L().filter(x=>x.s>0&&x.n&&x.la!=null).map(km).sort((a,b)=>a-b).slice(0,6);
      return {att,kk:[...document.querySelectorAll('#inauto .auL .km')].map(e=>parseFloat(e.textContent.replace(',','.')))}}""")
    ok(len(r["kk"]) == 6 and all(abs(a - k) < .12 for a, k in zip(r["att"], r["kk"])), f"i sei segnalati più vicini, in ordine: {r['kk']}")
    lk = p.evaluate("[...document.querySelectorAll('#inauto .auL')].map(e=>[e.querySelector('.nom').textContent,(e.querySelector('[data-m=apple]')||{}).href,e.querySelector('[data-m=google]').href])")
    for n, a, go in lk:
        qa, qg = urllib.parse.parse_qs(urllib.parse.urlsplit(a or "").query), urllib.parse.parse_qs(urllib.parse.urlsplit(go).query)
        ok((a or "").startswith("https://maps.apple.com/?") and qa.get("daddr", [""])[0] and qa.get("dirflg") == ["d"], f"Mappe: {n} → {qa.get('daddr')}")
        ok(qg.get("destination", [""])[0].startswith(n) and qg.get("travelmode") == ["driving"], f"Google Maps: {n}")
    q = p.locator("#inauto .auL .auQ").all_inner_texts(); ok(len(q) == 6 and all("guid" in x or "articol" in x or "blog" in x for x in q), f"chi li segnala: {q[0]}")
    p.evaluate("document.getElementById('auC').scrollTop=500"); p.locator("#inauto .auH").nth(2).click(); p.wait_for_function("[...document.querySelectorAll('.auK li span')].some(e=>/20\\d\\d/.test(e.textContent))", timeout=30000); p.wait_for_timeout(300); foto(p, "scheda")
    k = p.inner_text(".auK"); ok(lk[2][0] in k and "Segnalat" in k and "Chi lo segnala" in k and "classifica" not in k and p.locator(".auK .auTi").count() == 1, "la scheda ha tipo, descrizione e fonti con l'anno")
    bb = p.locator(".auK .auB a").first.bounding_box(); ok(bb["y"] + bb["height"] <= 844, "nella scheda le iconcine della strada sono nella prima schermata")
    ok(p.evaluate(FUORI) == 0 and p.evaluate(BASSI) == 0, "scheda: niente fuori, pulsanti grandi")
    p.evaluate("document.getElementById('auC').scrollTop=99999"); p.wait_for_timeout(200); foto(p, "scheda_fondo"); p.evaluate("document.getElementById('auC').scrollTop=0")
    p.click(".auK .auI"); ok(p.locator("#inauto .auL").count() == 6 and abs(p.evaluate("document.getElementById('auC').scrollTop") - 500) < 200, "si torna all'elenco allo stesso punto")
    p.click("#inauto [data-piu]"); ok(p.locator("#inauto .auL").count() == 12, "«Altri locali» ne aggiunge sei")
    for z, pz in (("piz", True), ("rico", False)):
        p.click(f"#inauto [data-z={z}]"); p.wait_for_timeout(300)
        t = p.locator("#inauto .auL .auP").all_inner_texts()
        ok(t and all(x.startswith("Pizzeria") == pz for x in t), f"solo {'pizzerie' if pz else 'ristoranti'}")
    ok(p.evaluate("JSON.stringify([P.stato.f,P.stato.vic,P.stato.sez,P.ULT.length])") == prima, "i filtri della guida non cambiano")
    # la mappa: un sigillo per riga, tocco sulla riga e sul sigillo
    p.click("#inauto [data-z=tutti]"); p.click("#inauto .auO"); p.wait_for_selector("#auM .auSg", timeout=30000); p.wait_for_timeout(900); foto(p, "mappa")
    ok(p.locator("#auM .auSg").count() == 12 == p.locator("#inauto .auL").count() and p.locator("#auM .auCar").count() == 1, "mappa: 12 sigilli, 12 righe, l'auto")
    DENTRO = """i=>{const m=document.querySelectorAll('#auM .auSg')[i].getBoundingClientRect(),q=document.getElementById('auM').getBoundingClientRect();return m.left>=q.left&&m.right<=q.right&&m.top>=q.top&&m.bottom<=q.bottom}"""
    ok(all(p.evaluate(DENTRO, i) for i in range(12)), "mappa: tutti i sigilli in vista")
    for i in (1, 4, 9):
        p.locator("#inauto .auH").nth(i).click(); p.wait_for_timeout(900)
        ok(p.evaluate("[...document.querySelectorAll('#auM .auSg')].findIndex(e=>e.classList.contains('on'))") == i and p.evaluate(DENTRO, i) and p.locator("#auM .auPo [data-m=google]").is_visible() and p.locator("#inauto .auL.on").count() == 1, f"riga {i + 1}: il suo sigillo in evidenza, la nuvoletta con la strada")
    foto(p, "mappa_scelta")
    p.evaluate("document.querySelectorAll('#auM .auSg')[2].click()"); p.wait_for_timeout(900)
    g = p.evaluate("(()=>{const e=document.querySelector('.auL.on'),c=document.getElementById('auC').getBoundingClientRect(),r=e.getBoundingClientRect();return [e.dataset.i,r.top>=c.top-1&&r.top<c.bottom]})()")
    ok(g == ["2", True], f"sigillo 3: la sua riga si apre ed è in vista {g}")
    p.locator("#inauto .auH").nth(2).click(); p.wait_for_selector(".auK"); p.click(".auK .auI"); p.wait_for_timeout(500)
    ok(p.locator("#auM .auSg.on").count() == 1 and p.locator(".auL.on").get_attribute("data-i") == "2", "dalla scheda si torna alla mappa col locale ancora scelto")
    p.evaluate("document.querySelectorAll('#inauto .auCe')[0].click()"); p.wait_for_timeout(700)
    # dal vivo: l'auto si muove, gira, le distanze cambiano; dopo 300 m si rifà l'ordine
    CAR = "(()=>{const r=document.querySelector('#auM .auCar').getBoundingClientRect();return [r.left,r.top]})()"
    c0, k0 = p.evaluate(CAR), p.locator("#inauto .auL .km").all_inner_texts(); p.context.set_geolocation({"latitude": 44.4949, "longitude": 11.3450}); p.wait_for_timeout(2200)
    c1 = p.evaluate(CAR); gr = p.evaluate("P.AUT.gradi"); ok(c1[0] > c0[0] + 3 and 80 < gr < 100, f"l'auto si sposta verso est e gira ({gr:.0f}°)")
    p.context.set_geolocation({"latitude": 44.5075, "longitude": 11.3510}); p.wait_for_timeout(2500); foto(p, "mappa_auto")
    ok(p.evaluate("""()=>{const q=document.getElementById('auM').getBoundingClientRect(),r=document.querySelector('#auM .auCar').getBoundingClientRect();return r.left>q.left&&r.right<q.right&&r.top>q.top&&r.bottom<q.bottom}"""), "la mappa segue l'auto")
    kk = [float(x.split(" km")[0].replace(",", ".")) for x in p.locator("#inauto .auL .km").all_inner_texts()]
    ok(kk == sorted(kk) and p.locator("#inauto .auL .km").all_inner_texts() != k0, "la lista si riordina dal punto nuovo")
    # spostata a mano: la lista è quella della zona in vista
    b0 = p.locator("#auM").bounding_box(); n0 = p.locator("#inauto .nom").all_inner_texts()
    p.mouse.move(b0["x"] + 60, b0["y"] + 250); p.mouse.down(); p.mouse.move(b0["x"] + 330, b0["y"] + 120, steps=8); p.mouse.up(); p.wait_for_timeout(1200)
    ok("zona della mappa" in p.inner_text("#auC .auN") and p.locator("#inauto .nom").all_inner_texts() != n0 and p.get_attribute("#auM .auCe", "aria-pressed") == "false", "mappa spostata col dito: lista della zona")
    p.click("#auM .auCe"); p.wait_for_timeout(800); ok("I più vicini" in p.inner_text("#auC .auN") and p.get_attribute("#auM .auCe", "aria-pressed") == "true", "il mirino riporta sull'auto")
    p.locator("#auM .leaflet-control-zoom-out").click(); p.wait_for_timeout(1000); ok("zona della mappa" in p.inner_text("#auC .auN"), "allargata col meno: lista della zona")
    p.locator("#inauto .auH").nth(3).click(); p.wait_for_timeout(900); p.click("#auM .auPo .mp"); ok(p.is_visible(".auK"), "dalla nuvoletta si apre la scheda"); p.click(".auK .auI"); p.wait_for_timeout(300)
    p.click("#inauto .auO"); ok(p.locator("#auM .auSg").count() == 0 and p.locator("#inauto .auL").count() == 6, "si torna all'elenco")
    p.click("#inauto .auX"); ok(p.evaluate("P.AUT.veglia") is None, "chiusa la vista, la posizione non si legge più"); ok(not p.is_visible("#inauto") and not p.evaluate("document.body.classList.contains('autoOn')"), "si chiude")
    ok(not p.err, f"nessun errore nella pagina {p.err}"); p.context.close()
    for w, h in ((320, 568), (430, 932), (844, 390), (1366, 800)):
        p = apri(w, h, coda="?lang=it#auto"); p.wait_for_selector("#inauto .auL", timeout=60000); p.wait_for_timeout(1500); foto(p, f"{w}x{h}")
        ok(p.evaluate(FUORI) == 0 and p.evaluate(BASSI) == 0, f"{w}×{h}: «#auto» apre, niente fuori, pulsanti grandi")
        p.locator("#inauto .auH").first.click(); p.wait_for_timeout(1200); foto(p, f"scheda_{w}"); ok(p.evaluate(FUORI) == 0 and p.evaluate(BASSI) == 0, f"{w}×{h}: scheda")
        p.click(".auK .auI"); p.click("#inauto .auO"); p.wait_for_selector("#auM .auSg"); p.wait_for_timeout(700); p.locator("#inauto .auH").nth(1).click(); p.wait_for_timeout(900); foto(p, f"mappa_{w}")
        ok(p.evaluate("""()=>{const q=document.getElementById('auM').getBoundingClientRect(),r=document.querySelector('.auM .leaflet-popup-content-wrapper').getBoundingClientRect();return r.top>=q.top-1&&r.left>=q.left-1&&r.right<=q.right+1&&getComputedStyle(document.querySelector('.auPo .mp')).backgroundColor==='rgba(0, 0, 0, 0)'}"""), f"{w}×{h}: nuvoletta intera")
        ok(p.evaluate(FUORI) == 0 and p.evaluate(BASSI) == 0 and p.evaluate("document.getElementById('auM').getBoundingClientRect().height>100&&document.getElementById('auC').getBoundingClientRect().height>100"), f"{w}×{h}: mappa e lista"); p.context.close()
    p = apri(390, 844, ua=AND, coda="?lang=en#auto", scuro=True); p.wait_for_selector("#inauto .auL", timeout=60000); p.wait_for_timeout(1500); foto(p, "android_en_scuro")
    t = p.inner_text("#inauto")
    ok(p.locator("#inauto [data-m=apple]").count() == 0 and p.locator("#inauto [data-m=google]").count() == 6, "Android: solo Google Maps")
    ok("In the car" in t and "More places" in t and "Scegli" not in t and "Altri" not in t, "inglese")
    p.locator("#inauto .auH").first.click(); p.wait_for_timeout(2500); foto(p, "scheda_en"); k = p.inner_text(".auK")
    ok("Who recommends it" in k and "Recommended by" in k and not any(w in k for w in ("Segnalat", "Cucina", "fra cui", "guide,")), "la scheda in inglese"); p.context.close()
    p = apri(390, 844, geo=None, coda="?lang=it#auto"); p.wait_for_selector("#inauto form", timeout=60000)
    p.fill("#inauto input", "xyzq"); p.click("#inauto form button"); p.wait_for_function("document.getElementById('auE').textContent.length>5", timeout=30000)
    p.fill("#inauto input", "Cesenatico"); foto(p, "senza_posizione"); p.click("#inauto form button"); p.wait_for_selector("#inauto .auL", timeout=60000)
    ok("Cesenatico" in p.inner_text("#auC .auN") and "Cesenatico" in p.locator("#inauto .auL .auP").first.inner_text(), "posizione negata: si parte dal comune scritto")
    ok(not p.err, f"nessun errore {p.err}"); p.context.close()
    p = apri(390, 844, geo={"latitude": 51.5, "longitude": -.12}, coda="?lang=it#auto"); p.wait_for_function("(document.getElementById('auC')||{}).textContent?.includes('Nessun locale')", timeout=60000)
    ok(p.locator("#inauto .auL").count() == 0, "fuori dall'Italia lo dice"); p.context.close()
    p = apri(1366, 800); p.wait_for_timeout(800); ok(not p.locator("#filtri .chip.inautob").is_visible(), "sul PC la voce non c'è"); foto(p, "pc"); p.context.close()
    b.close()
shutil.rmtree(d, ignore_errors=True)
print("PROVA RIUSCITA" if not errori else "ERRORI: " + "; ".join(errori)); sys.exit(bool(errori))
