#!/usr/bin/env python3
"""L'elenco dei comuni che la guida sa aprire: comuni.json (13/12/2026, coordinamento; Stefano 18:47: «i collegamenti
tra Events, Places, Dinners… devono funzionare al meglio, soprattutto con le province nuove; impostato in modo che poi siano
perfetti»).

Le altre guide (Events, Places, Dishes) costruiscono i loro link «Dove mangiare» SOLO verso i comuni di questo elenco, con
l'indirizzo della guida nuova https://achdinners.com/#<comune>-<pv> (lo apre daIndirizzo, «Sei dentro a» quel comune).
Un comune è nell'elenco se nella guida c'è almeno un locale: stessi nomi di slugC() della pagina (minuscole, senza accenti,
trattini). Formato: {"quando": "AAAA-MM-GG", "comuni": ["abano-terme-pd", …]}.

Uso: python3 scripts/comuni_guida.py .   (lo chiama «Pagine per Google», .github/workflows/pagine.yml, e lo salva nel repository)   Prova: python3 scripts/prova_comuni_guida.py"""
import json, os, re, sys, time, unicodedata


def slug_t(s):
    s = unicodedata.normalize("NFD", str(s or "").lower())
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def comuni(site):
    m = json.load(open(os.path.join(site, "manifest.json"), encoding="utf-8"))
    ix = json.load(open(os.path.join(site, m["idx"]), encoding="utf-8"))
    dc, dp = ix["dz"]["c"], ix["dz"]["p"]
    out = set()
    for c, p in zip(ix["col"]["c"], ix["col"]["p"]):
        if dc[c] and dp[p]:
            out.add(slug_t(dc[c]) + "-" + str(dp[p]).lower())
    return sorted(out)


def scrivi(site):
    try:
        l = comuni(site)
    except (OSError, ValueError, KeyError) as e:   # la pubblicazione non si ferma: le altre guide tengono l'elenco di prima
        print(f"comuni_guida: indice non leggibile ({e}), non scrivo comuni.json")
        return 1
    if len(l) < 1000:   # meglio nessun elenco nuovo che un elenco corto: le altre guide perderebbero i link
        print(f"comuni_guida: solo {len(l)} comuni, non scrivo comuni.json")
        return 1
    json.dump({"quando": time.strftime("%Y-%m-%d"), "comuni": l}, open(os.path.join(site, "comuni.json"), "w", encoding="utf-8"),
              ensure_ascii=False, separators=(",", ":"))
    print(f"comuni_guida: {len(l)} comuni in {site}/comuni.json")
    return 0


if __name__ == "__main__":
    sys.exit(scrivi(sys.argv[1] if len(sys.argv) > 1 else "_site"))
