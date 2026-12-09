#!/usr/bin/env python3
"""Scorri diventa la pagina principale di achdinners.com (Stefano 3/12/2026 21:34: «procedi con la sostituzione del vecchio»,
e alla domanda: «Sì, Scorri come pagina principale»). Stesso schema di Places (achplaces/sorgenti/scorri/radice.py).

Non cambia niente nel repository: ogni notte pubblica_sito.sh continua a scrivere index.html (la guida «classica») e
scripts/scorri_dinners.py scrive scorri/index.html. Tutti i programmi che leggono index.html del repository (prove,
controlli delle lettere, vetrina, guardiano) continuano a leggere la guida classica. Questo programma gira SOLO sulla copia
che si pubblica (.github/workflows/pubblica.yml, cartella _site) e scambia le pagine:
  - _site/index.html          ← Scorri, con titolo, descrizione, anteprima, indirizzo canonico e app della guida, indicizzabile;
                                 i suoi indirizzi «../» diventano «./» e i contorni stanno in scorri/contorni/;
  - _site/classica/index.html ← la guida di prima, archiviata (noindex), uguale a com'era: <base href="/"> perché i suoi
                                 file restano alla radice; i suoi link «#…» restano dentro /classica/;
  - _site/scorri/index.html   ← rimanda alla pagina principale (stesso ?… e #…).
Vanno alla guida classica solo i vecchi indirizzi #metodo, #guide, #fonti, #mappa, #mia=…; «#cerca=Nome», «#pizzerie» e
«#ristoranti» li apre Scorri. L'inglese resta nella guida nuova (Stefano 9/12/2026: «deve esserci il tasto in inglese»):
?lang=en, la scelta salvata e i browser senza l'italiano la aprono già tradotta.

Uso: python3 scripts/radice.py _site          Prova: python3 scripts/prova_radice.py
Per tornare indietro basta togliere il passo che lo chiama in .github/workflows/pubblica.yml.
"""
import pathlib
import re
import sys

SEGNO = "<!--ACH-RADICE-SCORRI-->"

# Prima di tutto il resto: vecchi indirizzi della guida → guida classica (stesso ?… e #…).
SMISTA = """<script>/* radice.py: i vecchi #metodo, #guide… vanno alla guida classica; l'inglese resta qui (9/12/2026) */
(function(){try{var h=(location.hash||"").slice(1),qui=h===""||/^(cerca=|pizzerie$|ristoranti$|classifica$|ordina$|lista$)/.test(h);
if(!qui)location.replace("/classica/"+location.search+location.hash)}catch(e){}})();</script>"""

# Nella guida classica: la sua <base href="/"> farebbe uscire i link «#…» verso la pagina principale.
RESTA_QUI = """<script>/* radice.py: con <base href="/"> i link e gli indirizzi «#…» restano in /classica/ */
(function(){var P=location.pathname;function fix(u){return typeof u==="string"&&u.charAt(0)==="#"?P+location.search+u:u}
["pushState","replaceState"].forEach(function(n){var f=history[n];history[n]=function(s,t,u){return f.call(history,s,t,fix(u))}});
document.addEventListener("click",function(e){var a=e.target&&e.target.closest&&e.target.closest("a[href^='#']");
  if(!a||e.defaultPrevented||a.target)return;var h=a.getAttribute("href");e.preventDefault();if(h==="#"){return}
  if(location.hash!==h)location.hash=h.slice(1);else window.dispatchEvent(new HashChangeEvent("hashchange"))},true)})();</script>"""

AVANTI = """<!DOCTYPE html><html lang="it"><head><meta charset="utf-8"><meta name="robots" content="noindex">
<link rel="canonical" href="https://achdinners.com/"><title>Ach's Dinners Guide</title>
<script>location.replace("/"+location.search+location.hash)</script></head>
<body><p><a href="/">Ach's Dinners Guide</a></p></body></html>
"""


def testa_guida(guida):
    """Le righe della testata della guida da riusare: titolo, descrizione, anteprima, indirizzo canonico, icone, app."""
    h = guida[guida.index("<head"):guida.index("</head>")]
    pezzi = []
    for pat in (r"<title>.*?</title>", r'<meta name="description"[^>]*>', r'<meta property="og:[^>]*>',
                r'<meta name="twitter:[^>]*>', r'<link rel="canonical"[^>]*>', r'<link rel="icon"[^>]*>',
                r'<link rel="manifest"[^>]*>', r'<link rel="apple-touch-icon"[^>]*>',
                r'<meta name="apple-mobile-web-app[^>]*>', r'<meta name="mobile-web-app[^>]*>'):
        pezzi += re.findall(pat, h, re.S)
    if not any(p.startswith("<title>") for p in pezzi) or not any('name="description"' in p for p in pezzi):
        raise SystemExit("radice: nella guida non trovo titolo o descrizione")
    return "\n".join(pezzi)


def alla_radice(sc):
    """Scorri scritto per /scorri/ → per la radice: «../x» diventa «./x», i contorni stanno in scorri/contorni/."""
    sc = re.sub(r'(["\'(])\.\./', r"\1./", sc)
    sc = sc.replace('fetch("contorni/', 'fetch("scorri/contorni/')
    if '"../' in sc or "('../" in sc or "(../" in sc:
        raise SystemExit("radice: in Scorri è rimasto un indirizzo «../»")
    return sc


def scambia(site):
    site = pathlib.Path(site)
    radice, scorri = site / "index.html", site / "scorri" / "index.html"
    guida = radice.read_text(encoding="utf-8")
    if SEGNO in guida:
        raise SystemExit("radice: la pagina principale è già Scorri (programma lanciato due volte?)")
    if "function waDin(" not in guida or 'id="grid"' not in guida:
        raise SystemExit("radice: index.html non sembra la guida di Dinners")
    nuovo = scorri.read_text(encoding="utf-8")
    if "window.P=" not in nuovo or "Scorri" not in nuovo:
        raise SystemExit("radice: scorri/index.html non sembra Scorri")
    testa = testa_guida(guida)

    # 1. la guida classica, archiviata
    cl = guida.replace("<head>", '<head>\n<base href="/">\n<meta name="robots" content="noindex">\n' + RESTA_QUI, 1)
    if cl == guida:
        raise SystemExit("radice: nella guida non trovo <head>")
    # i dati che la guida scarica in sottofondo: l'indirizzo partiva da location.href (che ora è /classica/), non dalla base
    cl = cl.replace("new URL(nome,location.href)", "new URL(nome,document.baseURI)")
    (site / "classica").mkdir(exist_ok=True)
    (site / "classica" / "index.html").write_text(cl, encoding="utf-8")

    # 2. Scorri alla radice: testata della guida al posto di quella del prototipo
    n = alla_radice(nuovo)
    n = re.sub(r'<meta name="robots" content="noindex[^"]*">\n?', "", n, count=1)
    n = re.sub(r"<title>.*?</title>", "", n, count=1, flags=re.S)
    n = n.replace('<meta charset="utf-8">', '<meta charset="utf-8">\n' + SEGNO + "\n" + SMISTA + "\n" + testa, 1)
    if SEGNO not in n:
        raise SystemExit("radice: in Scorri non trovo <meta charset>")
    if 'name="robots"' in n[:n.index("</head>")]:
        raise SystemExit("radice: è rimasto un noindex nella nuova pagina principale")
    # v40 (Stefano 8/12/2026 11:12 «velocizza il sito»): il manifest della copia che si pubblica entra nella pagina e indice e
    # coordinate partono subito (preload), senza aspettare manifest.json. Scorri torna al manifest fresco se non li trova.
    mf = site / "manifest.json"
    if mf.exists():
        import json as _json
        man = _json.loads(mf.read_text(encoding="utf-8"))
        if man.get("idx") and man.get("aux") and all((site / man[k]).exists() for k in ("idx", "aux")):
            pre = f'<link rel="preload" href="./{man["idx"]}" as="fetch" crossorigin>'   # v41: solo l'indice, aux dopo il primo disegno
            dati = _json.dumps(man, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
            n = n.replace(SEGNO + "\n", SEGNO + "\n" + pre + "\n<script>window.__MAN=" + dati + "</script>\n", 1)
    # inglese (9/12/2026): il motore e le note tradotte cambiano nome quando la guida si ricostruisce di notte; la pagina
    # principale prende sempre quelli della guida di questa pubblicazione (così non punta mai a un file tolto)
    js = re.search(r's\.src="(en\.[0-9a-f]{10}\.js)"', guida)
    nota = re.search(r'"note":"(en\.note\.[0-9a-f]{10}\.json)"', guida)
    if js and nota:
        n = re.sub(r'"\./en\.[0-9a-f]{10}\.js"', '"./' + js.group(1) + '"', n)
        n = re.sub(r'"\./en\.note\.[0-9a-f]{10}\.json"', '"./' + nota.group(1) + '"', n)
    radice.write_text(n, encoding="utf-8")

    # 3. /scorri/ rimanda alla pagina principale
    scorri.write_text(AVANTI, encoding="utf-8")
    return n, cl


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print(__doc__)
        sys.exit(2)
    scambia(sys.argv[1])
    print("radice: Scorri è la pagina principale di achdinners.com; la guida di prima è in /classica/")
