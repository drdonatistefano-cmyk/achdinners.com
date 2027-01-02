#!/usr/bin/env python3
"""Costruisce il prototipo «Scorri» di Ach's Dinners: scorri/index.html.

3/12/2026, Stefano (chat Dinners, 00:18): «Vedi le regole per fare il nuovo prototipo su events e procedi al prototipo».
Regole: ristoranti-archivio/coordinamento/MODELLO-SCORRI.md (punti 2, 3, 4.2, 5).

Il prototipo parte dalla pagina «Scorri» di Events (v14) e usa gli STESSI dati della guida (manifest.json, l'indice, le
coordinate, i nomi, le schede delle province). Le regole della guida (classifica, temi, pesi, pizzerie, famiglie di guide,
icone, zone, fonti) NON si riscrivono: si copiano parola per parola dall'index.html della guida pubblicata, così restano
uguali anche quando la guida cambia (MODELLO-SCORRI 2.7). Basta rilanciare questo programma.

uso: python3 scripts/scorri_dinners.py            (dalla cartella di achdinners.com)
"""
import html, urllib.parse, json
import os
import re
import sys

RADICE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GUIDA = os.path.join(RADICE, "index.html")
MODELLO = os.path.join(RADICE, "scripts", "scorri_modello.html")
USCITA = os.path.join(RADICE, "scorri", "index.html")


# ---- temi di colore (Stefano 3/12 19:38: «Provo il tema Verde oliva») ----
# Il tema si sceglie in scripts/scorri_tema.txt (oro, oliva). Con un tema diverso dall'oro ogni colore dorato o marrone
# (tinta fra 25° e 58°, non grigio) diventa il corrispondente del tema con la stessa luminosità; bianchi, neri, grigi,
# il blu della posizione e i colori di Places, Events e Dishes restano come sono.
import colorsys
BLU_SEMPRE = {(0xd8,0xbb,0x78),(0xb9,0x96,0x5a)}   # il riquadro col numero dell'elenco: tutto blu
ORO_GIOIELLO = {(0xa6,0x7c,0x2a),(0xd9,0xb3,0x5c),(0xc7,0x9a,0x3c),(0xb8,0x89,0x2f)}   # i fondi scuri delle medaglie
TEMI = {"oliva": (76, 0.62), "blunotte": (216, 0.55), "grafite": (36, 0.07), "grafiteblu": (36, 0.07)}
# grafite con il blu (Stefano 3/12 21:14: «grafite con blu, ma anche qualche colore in più, magari le icone, per rendere meno
# monocorde il sito, però nulla di eccessivamente vivo, mantieni il tema»): i dorati scuri e pieni (pulsanti scelti, Prenota,
# numeri, linee dei contorni) diventano blu; tutto il resto grigio come il grafite; le medaglie restano argento.
# Con questo tema la pagina ha la classe «ic-colore»: le icone a linea prendono tinte tenui per tipo (stile nel modello).
BLU = (213, 0.58)
TEMI_ICONE = {"grafiteblu"}   # grafite (Stefano 3/12 19:59: «la modalità grigia»): grigi caldi, quasi senza colore   # tinta di arrivo in gradi, quanto si tiene della saturazione
# Blu notte e oro (Stefano 3/12 19:49): superfici e pulsanti blu notte, ma l'oro resta dove fa da gioiello: medaglie, anni,
# piccoli tocchi chiari (dorati chiari e accesi: luminosità oltre 0,62 e saturazione oltre 0,45)
def _nuovo(r, g, b, t):
    h, l, sa = colorsys.rgb_to_hls(r / 255, g / 255, b / 255)
    if sa < 0.10 or not (25 / 360 <= h <= 58 / 360): return None
    if t == "blunotte" and l > 0.62 and sa > 0.45 and l < 0.93 and (r, g, b) not in BLU_SEMPRE: return None
    if t in ("blunotte", "grafiteblu") and (r, g, b) in ORO_GIOIELLO: return None   # grafiteblu: medaglie d'oro (Stefano 4/12 15:44)
    tinta, fs = TEMI[t]
    if t == "grafiteblu" and l < 0.62 and sa > 0.35 and (r, g, b) not in ORO_GIOIELLO and (r, g, b) != (0xd9, 0xb3, 0x5c):
        tinta, fs = BLU
    h2 = (tinta + (h * 360 - 40) * 0.35) / 360
    l2 = l * 0.82 if t in ("grafite", "grafiteblu") and l < 0.6 and tinta != BLU[0] else l   # nel grigio i pulsanti scelti un po' più scuri, perché si vedano
    r2, g2, b2 = colorsys.hls_to_rgb(h2, l2, sa * fs)
    return round(r2 * 255), round(g2 * 255), round(b2 * 255)
def tema(out):
    try: t = open(os.path.join(os.path.dirname(__file__), "scorri_tema.txt")).read().strip() or "oro"
    except OSError: t = "oro"
    if t == "oro": return out
    if t not in TEMI: sys.exit(f"tema sconosciuto: {t}")
    i = out.find(".ic-colore{--")   # la tavolozza delle icone resta com'è: è già pensata per il tema
    protetti = set(re.findall(r"#[0-9a-fA-F]{6}", out[i:out.find("}", i)])) if i >= 0 else set()
    def esa(mo):
        if mo.group(0) in protetti: return mo.group(0)
        x = mo.group(1)
        if len(x) == 3: x = "".join(c * 2 for c in x)
        n = _nuovo(int(x[0:2], 16), int(x[2:4], 16), int(x[4:6], 16), t)
        return mo.group(0) if n is None else "#%02x%02x%02x" % n
    def rgba(mo):
        n = _nuovo(int(mo.group(2)), int(mo.group(3)), int(mo.group(4)), t)
        return mo.group(0) if n is None else f"{mo.group(1)}({n[0]},{n[1]},{n[2]}{mo.group(5)}"
    # il sigillo resta dell'oro delle lettere (Stefano 4/12 15:44: «il sigillo facciamolo oro come quelli che abbiamo mandato via»)
    sigilli = []
    def tieni(mo): sigilli.append(mo.group(0)); return f"\x00SIG{len(sigilli) - 1}\x00"
    out = re.sub(r'<svg class="sig".*?</svg>', tieni, out, flags=re.S)
    out = re.sub(r"/\*@@ELEGANZA\*/.*?/\*@@FINE-ELEGANZA\*/", tieni, out, flags=re.S)   # 2/1/2027: i prototipi dell'aspetto hanno già i loro colori
    out = re.sub(r"#([0-9a-fA-F]{6}|[0-9a-fA-F]{3})(?![0-9a-fA-F])", esa, out)
    out = re.sub(r"(rgba?)\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*([,)])", rgba, out)
    out = re.sub(r"\x00SIG(\d+)\x00", lambda mo: sigilli[int(mo.group(1))], out)
    if t in TEMI_ICONE: out = out.replace("<body", '<body class="ic-colore"', 1)
    print(f"tema di colore: {t}")
    return out

def taglia(testo, inizio, fine=None, *, riga=False):
    """Il pezzo di codice della guida da `inizio` (compreso) a `fine` (escluso), oppure la sola riga di `inizio`."""
    a = testo.find(inizio)
    if a < 0:
        sys.exit(f"Nella guida manca «{inizio}»: la guida è cambiata, il prototipo va aggiornato a mano.")
    if riga:
        b = testo.find("\n", a)
        return testo[a:b if b >= 0 else None].rstrip()
    b = testo.find(fine, a + len(inizio))
    if b < 0:
        sys.exit(f"Nella guida manca «{fine}» dopo «{inizio}».")
    return testo[a:b].rstrip()


def inl(testo):
    a = testo.find("INL=")
    if a < 0:
        sys.exit("Nella guida manca INL.")
    dati, _ = json.JSONDecoder().raw_decode(testo, a + 4)
    tieni = ["legenda", "solo", "pzt", "n_rico", "n_piz", "n_tot", "n_rt", "n_pt", "n_cit"]
    return {k: dati[k] for k in tieni if k in dati}


def inglese(out, g):
    """9/12/2026 (Stefano: «deve esserci il tasto in inglese» nella guida): il motore inglese e le note tradotte sono quelli della
    guida pubblicata (en.<impronta>.js, en.note.<impronta>.json, scritti ogni notte da en_build.py); il dizionario di questa
    pagina sta in scripts/scorri_en.json (tradotto a mano) e si pubblica come en.guida.<impronta>.json accanto al motore;
    il programma della lingua è lingua.js (lo stesso di tutte le pagine del sito), copiato dentro la pagina.
    Prova: scripts/prova_scorri_inglese.py."""
    js = re.search(r's\.src="(en\.[0-9a-f]{10}\.js)"', g)
    nota = re.search(r'"note":"(en\.note\.[0-9a-f]{10}\.json)"', g)
    if not js or not nota:
        sys.exit("Nella guida non trovo il motore inglese (en.<impronta>.js) o le note tradotte.")
    for f in (js.group(1), nota.group(1)):
        if not os.path.exists(os.path.join(RADICE, f)):
            sys.exit(f"Manca {f} accanto alla guida.")
    diz = json.load(open(os.path.join(RADICE, "scripts", "scorri_en.json"), encoding="utf-8"))
    for a, b in diz.get("PAT", []):
        re.compile(a)
    d = {}
    # le descrizioni dei temi hanno già la loro versione inglese nella guida (PP_DESC: [italiano, inglese])
    a = out.find("const PP_DESC={")
    if a >= 0:
        for it, en in re.findall(r'\["((?:[^"\\]|\\.)*)","((?:[^"\\]|\\.)*)"\]', out[a:out.find("};", a)]):
            d[json.loads('"' + it + '"')] = json.loads('"' + en + '"')
    d.update(diz.get("D", {}))
    piu = json.dumps({"D": d, "PAT": diz.get("PAT", [])}, ensure_ascii=False, separators=(",", ":"))
    # un file a parte, accanto al motore: chi legge in italiano non lo scarica
    import glob, hashlib
    nome = "en.guida." + hashlib.sha256(piu.encode()).hexdigest()[:10] + ".json"
    for f in glob.glob(os.path.join(RADICE, "en.guida.*.json")):
        if os.path.basename(f) != nome: os.remove(f)
    open(os.path.join(RADICE, nome), "w", encoding="utf-8").write(piu)
    lingua = open(os.path.join(RADICE, "lingua.js"), encoding="utf-8").read().replace("</", "<\\/")
    for seg, val in (("@@EN_JS@@", js.group(1)), ("@@EN_NOTE@@", nota.group(1)), ("@@EN_PIU@@", nome), ("/*@@LINGUA@@*/", lingua)):
        if seg not in out:
            sys.exit(f"Nel modello manca {seg}.")
        out = out.replace(seg, val)
    return out


def main():
    g = open(GUIDA, encoding="utf-8").read()
    pezzi = [
        ("servizio: $, esc, norm, pul, fmt, COL, AGG",
         taglia(g, "const $=id=>document.getElementById(id);", "\nconst AGG=") + "\n" + taglia(g, "const AGG=", riga=True)),
        ("distanza e tempi", taglia(g, "const kmd=", riga=True) + "\n" + taglia(g, "const minu=", riga=True)),
        ("famiglie delle guide", taglia(g, "const FAMIGLIA=", "// ---- dati ----")),
        ("pizzerie e ristoranti", taglia(g, "const PIZ=", riga=True)),
        ("schede", taglia(g, "const VISTE=", riga=True)),
        ("ordinamenti", taglia(g, "const ORDS=", "const BASE=")),
        ("temi, pesi e classifica personale", taglia(g, "let PP_GUIDE=[", "function ppRicalcola")),
        ("parole e icone dei temi", taglia(g, "const ppParola=", "function ppDesc")),
        ("gettoni delle guide", taglia(g, "function TK(c){", "function citatoDa")),
        ("fonti e anni", taglia(g, "const ordG=", "function htmlFonti")),
        ("ricerche e indirizzi", "\n".join(taglia(g, k, riga=True) for k in ("const GQ=", "const nomeQ=", "const slugT=", "const slugL="))),
        ("zone e aree", "\n".join(taglia(g, k, riga=True) for k in ("const AGZONE=", "const AGLAB=", "const AGAREA=", "const AGZC="))),
        ("aggregatore: le chiavi dei gruppi", taglia(g, "function agKeys(", "function agDraw")),
        ("come lavorano le guide: la filosofia di ogni guida", taglia(g, "const GF=[", "function guidePag(")),
    ]
    schf = re.search(r"const SCHF='([^']+)'", g)
    blocchi = []
    for nome, codice in pezzi:
        blocchi.append(f"/* ===== dalla guida (index.html), parola per parola: {nome} ===== */\n{codice}")
    blocchi.append("const INL=" + json.dumps(inl(g), ensure_ascii=False, separators=(",", ":")) + ";\nlet LEG=INL.legenda;")
    blocchi.append("const SCHF=" + json.dumps(schf.group(1) if schf else "") + ";")
    # 30/12/2026 (Stefano: «togli quel sigillo, tranne quelli che hanno deciso di mettere il nostro sigillo»): il sigillo
    # Ach's Dinners va solo sui locali di «Collaborano con noi» (quelli a cui l'abbiamo mandato); si leggono dalla pagina
    col = os.path.join(RADICE, "collaborano", "index.html")
    tc = open(col, encoding="utf-8").read() if os.path.exists(col) else ""
    slug = sorted(set(re.findall(r'href="/locale/([a-z0-9-]+)/"', tc)))
    # chi non ha la pagina /locale/ è nella pagina col nome e con «#cerca=Nome Comune» o con l'indirizzo: nome e comune per riconoscerlo
    altri = []
    for b in re.findall(r"<li>(.*?)</li>", tc, re.S):
        if "/locale/" in b: continue
        n = re.search(r'class="nome"[^>]*>([^<]+)<', b)
        if not n: continue
        d = " ".join(filter(None, [urllib.parse.unquote((re.search(r'#cerca=([^"]+)"', b) or [None, ""])[1]),
                                   (re.search(r'class="ind">([^<]*)<', b) or [None, ""])[1]]))
        altri.append([html.unescape(n.group(1)), html.unescape(d)])
    blocchi.append("const COLLAB=new Set(" + json.dumps(slug) + "),COLLABN=" + json.dumps(altri, ensure_ascii=False) + ";")
    m = open(MODELLO, encoding="utf-8").read()
    if "/*@@GUIDA@@*/" not in m:
        sys.exit("Nel modello manca il segnaposto /*@@GUIDA@@*/.")
    out = m.replace("/*@@GUIDA@@*/", "\n".join(blocchi))
    out = inglese(out, g)
    out = tema(out)
    os.makedirs(os.path.dirname(USCITA), exist_ok=True)
    open(USCITA, "w", encoding="utf-8").write(out)
    print(f"scritto {os.path.relpath(USCITA, RADICE)}: {len(out):,} caratteri, {len(pezzi)} pezzi copiati dalla guida")


if __name__ == "__main__":
    main()
