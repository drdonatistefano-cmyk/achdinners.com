#!/usr/bin/env python3
"""Prove di scripts/pagine.py (pagine per Google di Ach's Dinners Guide), 29/11/2026, REGOLE 2.9.

Non apre Chrome e non scrive nel sito: prova le regole con cui il programma decide (nessun dato Google, ogni pagina con
titolo, descrizione e contenuto, rimandi delle schede spostate, nomi degli indirizzi, descrizioni corte).
Uso: python3 scripts/prova_pagine.py   (esce con 1 se una prova fallisce; la lancia anche strumenti/prove.py del privato)
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pagine as P  # noqa: E402

FALLITE = []


def prova(nome, cond):
    print(("ok    " if cond else "FALLITA ") + nome)
    if not cond:
        FALLITE.append(nome)


def ferma(pagine):
    """True se controlli() si rifiuta di salvare queste pagine."""
    try:
        P.controlli(pagine)
        return False
    except AssertionError:
        return True


BUONA = '<html><title>Da Mario</title><meta name="description" content="x"><div class="card">Da Mario</div></html>'

prova("una pagina completa si salva", not ferma({"locale/1/index.html": BUONA}))
for vietato in ('"place_id": "x"', "https://lh3.googleusercontent.com/a.jpg", "https://maps.googleapis.com/x",
                '"recensioni": []', '"rating": 4.5'):
    prova(f"dati Google fermano il salvataggio ({vietato[:28]})", ferma({"locale/1/index.html": BUONA + vietato}))
prova("una pagina senza titolo si ferma", ferma({"locale/1/index.html": BUONA.replace("<title>Da Mario</title>", "")}))
prova("una pagina senza descrizione si ferma", ferma({"locale/1/index.html": BUONA.replace('name="description"', "")}))
prova("una pagina vuota (nessuna scheda) si ferma", ferma({"locale/1/index.html": BUONA.replace('class="card"', "")}))

r = P.rimando("vecchio-1", "nuovo-2", "Trattoria <Bella>")
prova("il rimando di una scheda spostata passa i controlli", not ferma({"locale/vecchio-1/index.html": r}))
prova("il rimando porta alla scheda nuova e non si indicizza",
      "/locale/nuovo-2/" in r and 'content="noindex"' in r and "canonical" in r)
prova("il nome nel rimando è protetto (niente HTML dentro)", "<Bella>" not in r and "&lt;Bella&gt;" in r)

prova("indirizzi: accenti e spazi diventano trattini semplici", P.slug("Forlì Cesena – Città") == "forli-cesena-citta")
prova("descrizione lunga tagliata a fine parola, entro 160 caratteri",
      len(P.corto("parola " * 60)) <= 161 and P.corto("parola " * 60).endswith("…"))
prova("descrizione corta lasciata com'è", P.corto("breve") == "breve")
prova("numeri all'italiana", P.n_it(49299) == "49.299")

print(f"\n{len(FALLITE)} prove fallite" if FALLITE else "\nTutte le prove passano")
sys.exit(1 if FALLITE else 0)
