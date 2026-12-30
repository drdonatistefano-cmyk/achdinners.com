#!/usr/bin/env python3
"""«Collaborano con noi» in vista all'inizio della guida (Stefano 9/12/2026 17:36: «i sostenitori lavorano con noi, mettiamolo
un po' più in vista all'inizio»). Sulla copia come si pubblica (radice.py), su telefono e PC: nella fila in testa c'è il bottone
«Collaborano con noi», subito dopo «Come funziona», visibile nella prima schermata senza scorrere; porta a /collaborano/, che
risponde; in inglese si legge «Our partners».
30/12/2026 (Stefano: «in basso a sinistra, sotto il cuore della mia guida, incolonnato come tutti gli altri»): sul PC il
bottone sta nella colonna di sinistra, sotto «La mia guida», allineato a sinistra con le altre voci; la fila in testa non lo ripete. Uso: python3 scripts/prova_collaborano_in_vista.py"""
import os, shutil, subprocess, sys, tempfile, time, urllib.request
from playwright.sync_api import sync_playwright
RADICE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RADICE, "scripts")); import radice
PORTA = 8796
difetti = []
t = tempfile.mkdtemp(); site = os.path.join(t, "_site")
shutil.copytree(RADICE, site, ignore=shutil.ignore_patterns(".git", ".github", "README.md", "_site"))
radice.scambia(site)
srv = subprocess.Popen([sys.executable, "-m", "http.server", str(PORTA)], cwd=site, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
# 11/12/2026 (prove_server_pronto del privato): si chiede al server se è pronto, non un tempo fisso
import urllib.request as _ur
for _ in range(60):
    try:
        _ur.urlopen(f"http://localhost:{PORTA}/", timeout=2).close()
        break
    except Exception:
        time.sleep(0.5)
U = f"http://localhost:{PORTA}/"
try:
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
        for nome, w, h, tocco in (("telefono", 390, 844, True), ("pc", 1366, 800, False)):
            for lingua, atteso in (("it", "Collaborano con noi"), ("en", "Our partners")):
                pg = b.new_page(viewport={"width": w, "height": h}, has_touch=tocco)
                pg.goto(U + f"?lang={lingua}"); pg.wait_for_selector("#carica", state="detached", timeout=120000); pg.wait_for_timeout(1500)
                if nome == "pc":
                    c = pg.locator("nav.basso a.collab-lato")
                    if not c.count() or not c.is_visible(): difetti.append(f"{nome} {lingua}: manca il bottone nella colonna di sinistra"); pg.close(); continue
                    g = pg.evaluate("""()=>{const a=document.querySelector('nav.basso a.collab-lato').getBoundingClientRect(),
                      s=document.querySelector('nav.basso button[data-v=salvati]').getBoundingClientRect(),
                      sv=[document.querySelector('nav.basso a.collab-lato svg'),document.querySelector('nav.basso button[data-v=salvati] svg')].map(e=>e.getBoundingClientRect().left);
                      const f=document.querySelector('#filtri a.collab');return {riga:a.height<=s.height+2,sotto:a.top>=s.bottom-1&&a.top-s.bottom<20,x:Math.abs(a.left-s.left),ic:Math.abs(sv[0]-sv[1]),testa:!!(f&&f.offsetParent)}}""")
                    if not g["sotto"]: difetti.append(f"{nome} {lingua}: il bottone non è subito sotto «La mia guida»")
                    if g["x"] > 1 or g["ic"] > 1: difetti.append(f"{nome} {lingua}: il bottone non è incolonnato con le altre voci ({g})")
                    if not g["riga"]: difetti.append(f"{nome} {lingua}: la voce va a capo, non sta su una riga come le altre")
                    if g["testa"]: difetti.append(f"{nome} {lingua}: la fila in testa ripete il bottone")
                else:   # 30/12/2026 15:18 (Stefano): sul telefono «Partner» è in basso a destra, accanto al cuoricino di La mia guida
                    c = pg.locator("nav.basso a.collab-lato")
                    if not c.count() or not c.is_visible(): difetti.append(f"{nome} {lingua}: manca «Partner» nella barra in basso"); pg.close(); continue
                    g = pg.evaluate("""()=>{const a=document.querySelector('nav.basso a.collab-lato').getBoundingClientRect(),
                      s=document.querySelector('nav.basso button[data-v=salvati]').getBoundingClientRect(),f=document.querySelector('#filtri a.collab');
                      return {dx:a.left>=s.right-1&&a.right<=innerWidth+1,riga:Math.abs(a.top-s.top)<3&&Math.abs(a.height-s.height)<3,testa:!!(f&&f.offsetParent)}}""")
                    if not g["dx"]: difetti.append(f"{nome} {lingua}: «Partner» non è a destra di La mia guida")
                    if not g["riga"]: difetti.append(f"{nome} {lingua}: «Partner» non è nella stessa riga e misura delle altre voci")
                    if g["testa"]: difetti.append(f"{nome} {lingua}: la fila in testa ripete il bottone")
                    atteso = "Partners" if lingua == "en" else "Partner"
                box = c.bounding_box()
                if not box or box["y"] + box["height"] > h or box["x"] + box["width"] > w: difetti.append(f"{nome} {lingua}: il bottone non si vede nella prima schermata ({box})")
                atteso = "Partners" if lingua == "en" else "Partner"   # 30/12/2026 (Stefano): «una scritta più sintetica», anche sul telefono
                if atteso not in c.inner_text(): difetti.append(f"{nome} {lingua}: scritta «{c.inner_text()}» invece di «{atteso}»")
                href = c.get_attribute("href")
                if href != "./collaborano/": difetti.append(f"{nome} {lingua}: porta a {href}")
                elif urllib.request.urlopen(U + "collaborano/").status != 200: difetti.append("/collaborano/ non risponde")
                pg.close()
        b.close()
finally:
    srv.terminate(); shutil.rmtree(t, ignore_errors=True)
print("\n".join(difetti) if difetti else "prova_collaborano_in_vista: TUTTO OK")
sys.exit(1 if difetti else 0)
