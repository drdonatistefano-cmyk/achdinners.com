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
import json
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
TEMI = {"oliva": (76, 0.62)}   # tinta di arrivo in gradi, quanto si tiene della saturazione
def _nuovo(r, g, b, t):
    h, l, sa = colorsys.rgb_to_hls(r / 255, g / 255, b / 255)
    if sa < 0.10 or not (25 / 360 <= h <= 58 / 360): return None
    tinta, fs = TEMI[t]
    h2 = (tinta + (h * 360 - 40) * 0.35) / 360
    r2, g2, b2 = colorsys.hls_to_rgb(h2, l, sa * fs)
    return round(r2 * 255), round(g2 * 255), round(b2 * 255)
def tema(out):
    try: t = open(os.path.join(os.path.dirname(__file__), "scorri_tema.txt")).read().strip() or "oro"
    except OSError: t = "oro"
    if t == "oro": return out
    if t not in TEMI: sys.exit(f"tema sconosciuto: {t}")
    def esa(mo):
        x = mo.group(1)
        if len(x) == 3: x = "".join(c * 2 for c in x)
        n = _nuovo(int(x[0:2], 16), int(x[2:4], 16), int(x[4:6], 16), t)
        return mo.group(0) if n is None else "#%02x%02x%02x" % n
    def rgba(mo):
        n = _nuovo(int(mo.group(2)), int(mo.group(3)), int(mo.group(4)), t)
        return mo.group(0) if n is None else f"{mo.group(1)}({n[0]},{n[1]},{n[2]}{mo.group(5)}"
    out = re.sub(r"#([0-9a-fA-F]{6}|[0-9a-fA-F]{3})(?![0-9a-fA-F])", esa, out)
    out = re.sub(r"(rgba?)\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*([,)])", rgba, out)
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
    m = open(MODELLO, encoding="utf-8").read()
    if "/*@@GUIDA@@*/" not in m:
        sys.exit("Nel modello manca il segnaposto /*@@GUIDA@@*/.")
    out = m.replace("/*@@GUIDA@@*/", "\n".join(blocchi))
    out = tema(out)
    os.makedirs(os.path.dirname(USCITA), exist_ok=True)
    open(USCITA, "w", encoding="utf-8").write(out)
    print(f"scritto {os.path.relpath(USCITA, RADICE)}: {len(out):,} caratteri, {len(pezzi)} pezzi copiati dalla guida")


if __name__ == "__main__":
    main()
