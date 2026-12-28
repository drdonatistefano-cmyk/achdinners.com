#!/usr/bin/env python3
"""Prova di Scorri v40, più veloce (Stefano 8/12/2026 11:12 «velocizza il sito»).
Monta in una cartella temporanea la pagina principale come la pubblica pubblica.yml (radice.py) e controlla che:
  1. il manifest sia dentro la pagina e indice e coordinate partano col preload, una volta sola, senza chiedere manifest.json;
  1b. il primo disegno non aspetti le coordinate (aux), che arrivano subito dopo (v41, «snellisci»);
  2. con un manifest vecchio nella pagina (file non più in linea) Scorri torni al manifest fresco e mostri l'elenco;
  3. l'ordine dei locali (citati e non citati, Ristoranti e Pizzerie) sia uguale al sort di prima;
  4. Leaflet non sia nell'apertura e la mappa si apra lo stesso, con i punti;
  5. le colonne dei numeri arrivino dal lavoratore già pronte, e nessun errore in console.
uso: python3 scripts/prova_scorri_veloce.py     (Playwright e Chrome). Esce con 1 se qualcosa non torna."""
import http.server
import os
import re
import shutil
import socketserver
import subprocess
import sys
import tempfile
import threading
from functools import partial

RADICE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
difetti = []


class Zitto(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


class Server(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True


def monta(dest):
    subprocess.run([sys.executable, os.path.join(RADICE, "scripts", "scorri_dinners.py")], check=True, stdout=subprocess.DEVNULL)
    for f in os.listdir(RADICE):
        if f in ("README.md", ".git") or (f.startswith(".") and f != ".nojekyll"):
            continue
        s = os.path.join(RADICE, f)
        (shutil.copytree if os.path.isdir(s) else shutil.copy2)(s, os.path.join(dest, f))
    subprocess.run([sys.executable, os.path.join(RADICE, "scripts", "radice.py"), dest], check=True, stdout=subprocess.DEVNULL)


def apri(b, url, rich, errori):
    ctx = b.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
    pg = ctx.new_page()
    pg.on("request", lambda r: rich.append(r.url.split("/")[-1].split("?")[0]))
    pg.on("pageerror", lambda e: errori.append(str(e)))
    pg.goto(url)
    pg.wait_for_function("window.P&&P.ULT&&P.ULT.length>0&&document.querySelectorAll('#vista .carta,#vista article,#vista li').length>0", timeout=60000)
    return ctx, pg


def main():
    from playwright.sync_api import sync_playwright
    tmp = tempfile.mkdtemp(prefix="scorri-veloce-")
    try:
        monta(tmp)
        h = open(os.path.join(tmp, "index.html"), encoding="utf-8").read()
        m = re.search(r'window\.__MAN=(\{.*?\})</script>', h)
        if not m or 'rel="preload"' not in h:
            difetti.append("radice.py: nella pagina principale mancano il manifest o il preload")
        if re.search(r'<script src="[^"]*leaflet', h):
            difetti.append("Leaflet è ancora nell'apertura della pagina")
        vecchia = os.path.join(tmp, "vecchia.html")
        open(vecchia, "w", encoding="utf-8").write(re.sub(r'(ix1|aux)\.[0-9a-f]{10}\.json', r'\1.0000000000.json', h))
        srv = Server(("127.0.0.1", 0), partial(Zitto, directory=tmp))
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        base = f"http://127.0.0.1:{srv.server_address[1]}/"
        with sync_playwright() as p:
            b = p.chromium.launch()
            # 1, 3, 4, 5
            rich, err = [], []
            ctx, pg = apri(b, base, rich, err)
            n = sum(1 for r in rich if r.startswith("ix1."))
            if n != 1:
                difetti.append(f"ix1: chiesto {n} volte (deve essere 1, dal preload)")
            primo = next((k for k, r in enumerate(rich) if r.startswith("ix1.")), None)
            if primo is None or "manifest.json" in rich[:primo]:
                difetti.append("manifest.json chiesto prima dei dati: il manifest nella pagina non è usato")
            if primo is not None and any("leaflet" in r for r in rich[:primo + 2]):
                difetti.append("Leaflet scaricato prima dei dati")
            # v41 (Stefano 8/12 11:37 «snellisci»): per il primo disegno solo l'indice; le coordinate arrivano dopo
            if 'rel="preload" href="./aux.' in h:
                difetti.append("aux è ancora nel preload: deve arrivare dopo il primo disegno")
            prima_aux = pg.evaluate("P.AUXOK")
            try:
                pg.wait_for_function("P.AUXOK", timeout=30000)
            except Exception:
                difetti.append("le coordinate (aux) non arrivano dopo il primo disegno")
            if sum(1 for r in rich if r.startswith("aux.")) != 1:
                difetti.append("aux: deve essere chiesto una volta sola")
            if pg.evaluate("P.L().filter(x=>x.la!=null).length") < 40000:
                difetti.append("dopo aux mancano le coordinate dei locali")
            print("elenco disegnato prima delle coordinate:", "sì" if not prima_aux else "no (arrivate insieme)")
            tipi = pg.evaluate("(()=>{const x=P.L();return x.length})()")
            if tipi < 40000:
                difetti.append(f"locali caricati: {tipi}")
            # ordine dei non citati: confronto col sort di prima (stessa regola, RN dalla guida; dal 27/12 i «Segnalati da Ach» vengono prima, come in ordinatiSez)
            diff = pg.evaluate("""(()=>{const r=[];for(const s of ['rico','piz']){const a=P.ordinatiSez(s),c=a.filter(x=>x.s>0),u=a.filter(x=>!(x.s>0));
              const rn=P.RN();const gr=x=>x.ach?0:(x.nf>0||x.h)?1:2;const v=u.slice().sort((p,q)=>gr(p)-gr(q)||rn[p.i]-rn[q.i]);
              let d=0;for(let k=0;k<u.length;k++)if(u[k]!==v[k])d++;r.push(s+":"+d+"/"+u.length)}return r})()""")
            if any(not x.split(":")[1].startswith("0/") for x in diff):
                difetti.append(f"ordine dei non citati diverso dal sort di prima: {diff}")
            if not pg.evaluate("P.RN()&&P.colonne()==='Int32Array'"):
                difetti.append("le colonne dei numeri non arrivano dal lavoratore (Int32Array)")
            pg.locator('nav.basso button[data-v="mappa"]').click()
            pg.wait_for_function("window.L&&window.L.map&&P.carta", timeout=30000)
            pg.wait_for_timeout(1500)
            if not pg.evaluate("document.querySelectorAll('#carta .leaflet-pane, #carta canvas').length>0"):
                difetti.append("la mappa non si è aperta")
            if err:
                difetti.append(f"errori in console: {err[:3]}")
            ctx.close()
            # 2
            rich2, err2 = [], []
            ctx, pg = apri(b, base + "vecchia.html", rich2, err2)
            if "manifest.json" not in rich2:
                difetti.append("manifest vecchio nella pagina: Scorri non è tornato al manifest fresco")
            if err2:
                difetti.append(f"manifest vecchio: errori in console {err2[:3]}")
            ctx.close()
            b.close()
        print(f"ordine dei non citati: {', '.join(diff)}")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    for d in difetti:
        print("DIFETTO:", d)
    print("prova_scorri_veloce:", "TUTTO OK" if not difetti else f"{len(difetti)} difetti")
    sys.exit(1 if difetti else 0)


if __name__ == "__main__":
    main()
