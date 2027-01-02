#!/usr/bin/env python3
"""Prova di «Chiedi ad Ach» (29/12/2026, chat Dinners; Stefano: assistente in basso a destra al posto di Sfoglia).
Sulla pagina montata come si pubblica (radice.py in una cartella temporanea), nel browser del telefono:
  - in basso a destra c'è «Chiedi ad Ach» e non più «Sfoglia»;
  - percorso a pulsanti: ristorante → comune Bologna → tradizione → qualsiasi cucina → fatto: tre consigli col «Perché»,
    la guida resta impostata (ristoranti, Bologna, tema Tradizione) e «Apri» apre la scheda;
  - una frase scritta («pesce a Cesenatico per una serata speciale») è capita: ristorante, Cesenatico, Pesce, Storici e con charme (la voce «Alta cucina» è tolta dal 2/1/2027);
  - pizzeria in tutta Italia: consiglia solo pizzerie;
  - in inglese Ach parla inglese.
Senza Playwright controlla solo il modello."""
import os, shutil, subprocess, sys, tempfile, threading, functools, http.server, socketserver
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
errori = []
def ok(c, cosa):
    print(("ok   " if c else "NO   ") + cosa)
    if not c: errori.append(cosa)
m = open(os.path.join(R, "scripts", "scorri_modello.html"), encoding="utf-8").read()
ok("function achApri" in m and m.count("ACH_BOTT") >= 4 and 'id="avvia"><svg viewBox="0 0 24 24"><path d="M8 5v14l11-7z"/></svg>Sfoglia' not in m, "il modello ha Ach al posto del pulsante Sfoglia")
try:
    from playwright.sync_api import sync_playwright
except ImportError:
    sync_playwright = None
def chip(p, testo):
    p.locator("#achRiga button.chip", has_text=testo).first.click(); p.wait_for_timeout(400)
if sync_playwright:
    d = tempfile.mkdtemp()
    for f in os.listdir(R):
        if f in ("locale", "sorgenti", ".git", "README.md"): continue
        s = os.path.join(R, f)
        (shutil.copytree if os.path.isdir(s) else shutil.copy)(s, os.path.join(d, f))
    subprocess.run([sys.executable, os.path.join(R, "scripts", "radice.py"), d], check=True, capture_output=True)
    class Muto(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):   # muto: le righe di ogni file servito non servono alla prova
            pass
    srv = socketserver.TCPServer(("127.0.0.1", 0), functools.partial(Muto, directory=d)); threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}/"
    chrome = next((p for p in ("/usr/bin/google-chrome", "/usr/bin/chromium") if os.path.exists(p)), None)
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path=chrome, args=["--no-sandbox"]) if chrome else pw.chromium.launch()
        p = b.new_page(viewport={"width": 390, "height": 844}); p.goto(base + "?lang=it", wait_until="load"); p.wait_for_timeout(9000)
        t = p.evaluate("document.getElementById('avvia')?document.getElementById('avvia').innerText:''")
        ok("Chiedi ad Ach" in t, f"in basso a destra: «{t.strip()}»")
        # 1) percorso a pulsanti
        p.click("#avvia"); p.wait_for_timeout(500)
        ok(p.is_visible("#achAss") and "sono Ach" in p.inner_text("#achCorpo"), "si apre Ach e si presenta")
        chip(p, "Un ristorante"); chip(p, "Scrivo un comune")
        p.fill("#achRiga input", "Bologna (BO)"); p.click("#achRiga button[type=submit]"); p.wait_for_timeout(600)
        chip(p, "La cucina della tradizione"); chip(p, "Va bene tutto")
        p.locator("#achRiga [data-vai]").click(); p.wait_for_timeout(4000)
        n_loc = p.locator("#achCorpo .achLoc").count()
        perche = p.locator("#achCorpo .achLoc p").count()
        st = p.evaluate("()=>({sez:P.stato.sez,vic:P.stato.vic&&P.stato.vic.nome,km:P.stato.vic&&P.stato.vic.km,n:P.ULT.length,tema:document.body.innerText.indexOf('Tradizione')>=0,"
                        "d:P.ULT.slice(0,3).map(x=>x._d)})")
        ok(n_loc == 3 and perche >= 2, f"tre consigli ({n_loc}), con il perché ({perche})")
        ok(st["sez"] == "rico" and "Bologna" in (st["vic"] or "") and st["n"] >= 3 and all(x is not None and x <= st["km"] for x in st["d"]),
           f"la guida resta impostata: {st['sez']}, {st['vic']} entro {st['km']} km, {st['n']} locali")
        p.locator("#achCorpo [data-apri='0']").click(); p.wait_for_timeout(1200)
        ok(not p.evaluate("document.getElementById('schermo').hidden") and p.evaluate("document.getElementById('achAss').hidden"), "«Apri» chiude Ach e apre la scheda")
        p.goto(base + "?lang=it", wait_until="load"); p.wait_for_timeout(9000)
        # 2) frase scritta
        p.click("#avvia"); p.wait_for_timeout(500)
        p.fill("#achRiga input", "pesce a Cesenatico per una serata speciale"); p.click("#achRiga button[type=submit]"); p.wait_for_timeout(2500)
        S = p.evaluate("()=>P.ACHS")
        ok(S["sez"] == "rico" and "Cesenatico" in ((S.get("dove") or {}).get("nome") or "") and S["cu"] == "Pesce" and S["tema"] == "Storici e con charme",
           f"capita la frase: {S.get('sez')}, {(S.get('dove') or {}).get('nome')}, {S.get('cu')}, {S.get('tema')}")
        frasi = p.evaluate("""()=>[P.achCapisci('una pizzeria bella e economica'),P.achCapisci('sushi a Milano'),P.achCapisci('osteria storica a Firenze')]""")
        ok(not frasi[0].get("dove") and frasi[0].get("sez") == "piz" and frasi[1].get("cu") == "Giapponese" and "Milano" in frasi[1]["dove"]["nome"]
           and "Firenze" in frasi[2]["dove"]["nome"] and frasi[2].get("tema") == "storia",
           "altre frasi: «bella» non diventa il comune di Bella, sushi a Milano, osteria storica a Firenze")
        p.locator("#achRiga [data-vai]").click(); p.wait_for_timeout(4000)
        cu = p.evaluate("()=>P.ULT.slice(0,20).every(x=>P.valori(x,'cu').indexOf('Pesce')>=0)")
        ok(p.locator("#achCorpo .achLoc").count() >= 1 and cu, "consigli di pesce vicino a Cesenatico")
        p.goto(base + "?lang=it", wait_until="load"); p.wait_for_timeout(9000)
        # 3) pizzeria in tutta Italia
        p.click("#avvia"); p.wait_for_timeout(500)
        chip(p, "Una pizzeria"); chip(p, "In tutta Italia"); chip(p, "Scegli tu, Ach")
        p.locator("#achRiga [data-vai]").click(); p.wait_for_timeout(3000)
        pz = p.evaluate("()=>[P.stato.sez,P.ULT.length,P.ULT.slice(0,3).every(x=>x.pz)]")
        ok(pz[0] == "piz" and pz[1] > 100 and pz[2] and p.locator("#achCorpo .achLoc").count() == 3, f"pizzerie in tutta Italia: {pz}")
        p.close()
        # 4) inglese
        p = b.new_page(viewport={"width": 390, "height": 844}); p.goto(base + "?lang=en", wait_until="load"); p.wait_for_timeout(9000)
        p.click("#avvia"); p.wait_for_timeout(500)
        ok("I'm Ach" in p.inner_text("#achCorpo") and "A restaurant" in p.inner_text("#achRiga"), "in inglese Ach parla inglese")
        p.close(); b.close()
    srv.shutdown(); shutil.rmtree(d, ignore_errors=True)
print("prova_chiedi_ach: " + ("TUTTO OK" if not errori else "%d ERRORI" % len(errori)))
sys.exit(1 if errori else 0)
