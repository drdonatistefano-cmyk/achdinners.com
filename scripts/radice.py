#!/usr/bin/env python3
"""La guida nuova è la pagina principale di achdinners.com (Stefano 3/12/2026 21:34: «procedi con la sostituzione del
vecchio»). Dal 9/12/2026 la guida classica non si pubblica più (Stefano 15:50: «togli la classica dopo aver controllato tutto»).

Non cambia niente nel repository: ogni notte pubblica_sito.sh continua a scrivere index.html (la guida classica, da cui
scripts/scorri_dinners.py copia le regole della classifica) e mappa.html; tutti i programmi che leggono index.html del
repository (prove, controlli delle lettere, vetrina, guardiano) continuano a leggerlo. Questo programma gira SOLO sulla
copia che si pubblica (.github/workflows/pubblica.yml, cartella _site):
  - _site/index.html          ← la guida nuova, con titolo, descrizione, anteprima, indirizzo canonico e app della guida;
                                 i suoi indirizzi «../» diventano «./» e i contorni stanno in scorri/contorni/;
  - _site/classica/index.html ← rimanda alla pagina principale (stesso ?… e #…): i vecchi link non si rompono;
  - _site/mappa.html          ← rimanda alla mappa della guida (/#mappa);
  - _site/scorri/index.html   ← rimanda alla pagina principale (stesso ?… e #…);
  - citta/, provincia/, locale/ (le vecchie pagine per Google, 10/12/2026) ← rimandano alla guida (comune: #<comune>-<pv>;
                                 provincia e locale: #cerca=…), noindex; sitemap.xml porta solo a sitemap-guida.xml;
  - tutte le altre pagine     ← <script src="/lingua.js"> (pulsante IT/EN, 9/12/2026) e _site/en.json coi nomi dei file inglesi.
I vecchi indirizzi (#metodo, #guide, #fonti, #mappa, #mia=…, #cerca=…) li apre la guida nuova (daIndirizzo nel modello).
L'inglese è nella guida nuova (9/12/2026): ?lang=en, la scelta salvata e i browser senza l'italiano la aprono tradotta.

Uso: python3 scripts/radice.py _site          Prova: python3 scripts/prova_radice.py
"""
import pathlib
import re
import urllib.parse
import sys

SEGNO = "<!--ACH-RADICE-SCORRI-->"

def avanti(percorso="/", hash_fisso=None):
    """Una pagina che rimanda alla guida (noindex) con lo stesso ?…; il #… resta lo stesso, oppure è hash_fisso."""
    h = f'"#{hash_fisso}"' if hash_fisso else "location.hash"
    return ('<!DOCTYPE html><html lang="it"><head><meta charset="utf-8"><meta name="robots" content="noindex">\n'
            '<link rel="canonical" href="https://achdinners.com/"><title>Ach\'s Dinners Guide</title>\n'
            f'<script>location.replace("{percorso}"+location.search+{h})</script></head>\n'
            '<body><p><a href="/">Ach\'s Dinners Guide</a></p></body></html>\n')


AVANTI = avanti()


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


def vecchie(site):
    import html as _h
    n = 0
    for f in list((site / "citta").glob("*/index.html")):
        f.write_text(avanti("/", f.parent.name), encoding="utf-8"); n += 1
    for f in list((site / "provincia").glob("*/index.html")) + list((site / "locale").glob("*/index.html")):
        t = f.read_text(encoding="utf-8")
        if "provincia" in f.parts:
            m = re.search(r"<title>[^<]*? in provincia di ([^:<]+):", t)
        else:
            m = re.search(r"<h1>([^<]+)</h1>", t)
        cosa = _h.unescape(m.group(1)).strip() if m else ""
        f.write_text(avanti("/", "cerca=" + urllib.parse.quote(cosa)) if cosa else avanti(), encoding="utf-8"); n += 1
    if (site / "sitemap.xml").exists():
        (site / "sitemap-guida.xml").write_text(
            '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
            + "".join(f"<url><loc>https://achdinners.com/{p}</loc></url>\n" for p in ("", "chi-siamo/", "collaborano/", "privacy/"))
            + "</urlset>\n", encoding="utf-8")
        (site / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                                          '<sitemap><loc>https://achdinners.com/sitemap-guida.xml</loc></sitemap>\n</sitemapindex>\n', encoding="utf-8")
    return n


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

    # 1. la guida classica non si pubblica più: chi ha un vecchio link arriva alla guida (9/12/2026)
    (site / "classica").mkdir(exist_ok=True)
    (site / "classica" / "index.html").write_text(avanti(), encoding="utf-8")
    if (site / "mappa.html").exists():
        (site / "mappa.html").write_text(avanti("/", "mappa"), encoding="utf-8")

    # 2. Scorri alla radice: testata della guida al posto di quella del prototipo
    n = alla_radice(nuovo)
    n = re.sub(r'<meta name="robots" content="noindex[^"]*">\n?', "", n, count=1)
    n = re.sub(r"<title>.*?</title>", "", n, count=1, flags=re.S)
    n = n.replace('<meta charset="utf-8">', '<meta charset="utf-8">\n' + SEGNO + "\n" + testa, 1)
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

    # 5. le vecchie pagine per Google (fatte da scripts/pagine.py con l'aspetto della guida classica) non si mostrano più
    # (Stefano 10/12/2026 11:27: «da dove esce questa videata del vecchio sito? Devono sparire»): ognuna rimanda alla guida
    # (comune → «Sei dentro a» quel comune; provincia e locale → la ricerca), noindex; la mappa del sito porta solo alla guida
    vecchie(site)

    # 4. inglese in tutte le altre pagine (Stefano 9/12/2026 15:50: «sì inglese»): /en.json dice i nomi dei file inglesi di
    # questa pubblicazione e ogni pagina riceve lingua.js (pulsante IT/EN e traduzione); le pagine di rimando no
    gu = re.search(r'"\./(en\.guida\.[0-9a-f]{10}\.json)"', n)
    if js and nota and gu and (site / "lingua.js").exists():
        import json as _json
        (site / "en.json").write_text(_json.dumps({"js": js.group(1), "note": nota.group(1), "guida": gu.group(1)}), encoding="utf-8")
        for f in site.rglob("*.html"):
            if f in (radice, site / "classica" / "index.html", site / "scorri" / "index.html", site / "mappa.html"):
                continue
            t = f.read_text(encoding="utf-8")
            if "/lingua.js" in t or "<head" not in t or 'location.replace("/"' in t:   # le pagine di rimando no
                continue
            t2 = re.sub(r"(<meta charset=[\"']?utf-8[\"']?\s*/?>)", r'\1<script src="/lingua.js"></script>', t, count=1, flags=re.I)
            if t2 == t:
                t2 = re.sub(r"(<head[^>]*>)", r'\1<script src="/lingua.js"></script>', t, count=1, flags=re.I)
            f.write_text(t2, encoding="utf-8")

    # 2/1/2027 (Stefano: «maggiore eleganza»): Chi siamo, Partner e Privacy prendono lo stile della guida
    if (site / "pagine-dinners.css").exists():
        for nome in ("chi-siamo", "collaborano", "privacy"):
            f = site / nome / "index.html"
            if f.exists():
                t = f.read_text(encoding="utf-8")
                if "pagine-dinners.css" not in t:
                    f.write_text(t.replace("</head>", '<link rel="stylesheet" href="../pagine-dinners.css"></head>', 1), encoding="utf-8")

    # 3. /scorri/ rimanda alla pagina principale
    scorri.write_text(AVANTI, encoding="utf-8")
    return n


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print(__doc__)
        sys.exit(2)
    scambia(sys.argv[1])
    print("radice: la guida nuova è la pagina principale di achdinners.com; /classica/ e mappa.html rimandano alla guida")
