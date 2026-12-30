#!/usr/bin/env python3
"""Ogni link interno di achdinners.com porta a un file che esiste (29/12/2026, Stefano: «fai una verifica puntuale di ogni
link, vogliamo le cose fatte davvero bene»).

Legge TUTTE le pagine .html del sito (guida, pagine per Google di città, province e locali, Collaborano, Chi siamo,
Privacy, Rassegna…), prende ogni href e src che resta su achdinners.com (relativo, assoluto da «/» o con il dominio) e
controlla che il file ci sia (una cartella vale se ha index.html). Niente rete: si guarda il sito com'è sul disco, prima
di pubblicare. I link verso altri siti li controlla Cobra nell'officina (missione dinners-cura, elenco con --dal-sito).
Uso: python3 scripts/prova_link_interni.py [CARTELLA]   (esce con 1 se un link porta a niente)"""
import os, re, sys, html
from urllib.parse import urlparse, unquote
R = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SALTA = {"scripts", "lib", "d", ".git", "sorgenti", "font"}
ATTR = re.compile(r"""\b(?:href|src)\s*=\s*["']([^"'<>]+)["']""", re.I)
def esiste(percorso):
    p = os.path.join(R, percorso.lstrip("/"))
    return os.path.isfile(p) or os.path.isfile(os.path.join(p, "index.html"))
pagine, link, rotti = 0, 0, []
for radice, cartelle, file in os.walk(R):
    rel = os.path.relpath(radice, R)
    if rel.split(os.sep)[0] in SALTA:
        cartelle[:] = []; continue
    for f in file:
        if not f.endswith(".html"):
            continue
        pagine += 1
        pag = os.path.join(radice, f)
        testo = open(pag, encoding="utf-8", errors="replace").read()
        testo = re.sub(r"<script\b[^>]*>.*?</script>", "", testo, flags=re.S | re.I)   # nel codice i link sono pezzi di testo, li prova il giro
        for h in ATTR.findall(testo):
            h = html.unescape(h).strip()
            u = urlparse(h)
            if u.scheme in ("mailto", "tel", "data", "javascript", "blob", "sms", "whatsapp") or h.startswith("#"):
                continue
            if u.scheme in ("http", "https") and (u.hostname or "").replace("www.", "") != "achdinners.com":
                continue
            percorso = unquote(u.path)
            if not percorso:
                continue
            if not percorso.startswith("/"):
                percorso = os.path.normpath(os.path.join("/" + os.path.relpath(radice, R), percorso)).replace(os.sep, "/")
            link += 1
            if not esiste(percorso):
                rotti.append((os.path.relpath(pag, R), h))
print(f"pagine lette: {pagine}; link interni: {link}; che portano a niente: {len(rotti)}")
for p, h in rotti[:40]:
    print(f"  {p} → {h}")
sys.exit(1 if rotti else 0)
