#!/usr/bin/env python3
"""Prova dell'aspetto elegante (2/1/2027, Stefano: prototipo 1 «senza la voce alta cucina», schede filtri nello stesso stile).
  - nella pagina scritta i colori del blocco ELEGANZA sono quelli del modello (il tema grigio-blu non li tocca);
  - la voce «Alta cucina» non c'è né fra i temi né fra i filtri, e nessun altro la ripropone; gli altri temi restano;
  - Chi siamo, Partner e Privacy prendono pagine-dinners.css, anche dalla pubblicazione (radice.py)."""
import os, re, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def leggi(*p): return open(os.path.join(R, *p), encoding="utf-8").read()
m, g, err = leggi("scripts", "scorri_modello.html"), leggi("scorri", "index.html"), []
def ok(c, t):
    print(("ok   " if c else "NO   ") + t)
    if not c: err.append(t)
B = re.compile(r"/\*@@ELEGANZA\*/.*?/\*@@FINE-ELEGANZA\*/", re.S)
ok(B.search(m) and B.search(g) and B.search(m).group(0) == B.search(g).group(0), "i colori dello stile arrivano intatti nella guida")
ok('<html lang="it" class="st st1">' in g, "lo stile è acceso per tutti")
ok(g.count("if(temaVia(p))return") == 2 and "temaVia(PP_PROF[PP.prof])" in g, "il tema «Alta cucina» non si mostra e chi l'aveva torna a La mia guida")
ok('if(c==="st"&&v==="Alta cucina")return' in g and "st|Alta cucina" not in g, "«Alta cucina» non è fra i filtri")
ok("Prezzo, Alta cucina" not in g and '"Alta cucina","D\'autore"' not in g, "nessun testo e nemmeno Ach la ripropone")
for n in ("chi-siamo", "collaborano", "privacy"): ok("pagine-dinners.css" in leggi(n, "index.html"), f"{n}: nello stile della guida")
ok("pagine-dinners.css" in leggi("scripts", "radice.py") and os.path.exists(os.path.join(R, "pagine-dinners.css")), "la pubblicazione rimette lo stile se una pagina viene riscritta")
print("PROVA RIUSCITA" if not err else "ERRORI: " + "; ".join(err)); sys.exit(bool(err))
