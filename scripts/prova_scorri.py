#!/usr/bin/env python3
"""Prova del prototipo «Scorri» di Dinners: numeri e classifiche UGUALI alla guida vera (MODELLO-SCORRI 2.7 e 5.4-5.5).

Apre la guida (index.html) e il prototipo (scorri/index.html) uno accanto all'altro, con la memoria del telefono vuota, e
confronta: i numeri delle schede Ristoranti e Pizzerie; i primi 30 locali di ogni tema (Ristoranti e Pizzerie); il numero dei
locali con alcuni filtri (solo segnalati, storici, una regione, una provincia, una famiglia di guide, una ricerca).
Controlla anche che le regole copiate dalla guida siano ancora uguali parola per parola (se la guida cambia, si rilancia
scripts/scorri_dinners.py) e che ogni link interno porti a un file che esiste.

uso: python3 scripts/prova_scorri.py          (serve Playwright e Chrome; apre un server locale sulla porta 8797)
Esce con 1 se qualcosa non torna."""
import os
import re
import subprocess
import sys
import time

RADICE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORTA = 8797
B = f"http://localhost:{PORTA}"
difetti = []


def num(t):
    m = re.search(r"([\d.]+)", t or "")
    return int(m.group(1).replace(".", "")) if m else None


def nomi_guida(pg, n=30):
    return pg.evaluate(f"ULT.slice(0,{n}).map(x=>x.n)")


def nomi_proto(pg, n=30):
    return pg.evaluate(f"P.ULT.slice(0,{n}).map(x=>x.n)")


def main():
    # 1) le regole copiate sono ancora uguali alla guida?
    prima = open(os.path.join(RADICE, "scorri", "index.html"), encoding="utf-8").read()
    subprocess.run([sys.executable, os.path.join(RADICE, "scripts", "scorri_dinners.py")], check=True, stdout=subprocess.DEVNULL)
    dopo = open(os.path.join(RADICE, "scorri", "index.html"), encoding="utf-8").read()
    if prima != dopo:
        difetti.append("scorri/index.html non era aggiornato alla guida: rifatto adesso, ricontrolla e rifai il commit")
    # il sigillo è dell'oro delle lettere (#8a6d1f su #f6efe3) con ogni tema; con grafite e blu, tocchi d'oro protetti (Stefano 4/12 15:44)
    import re as _re
    sig = _re.findall(r'<svg class="sig".*?</svg>', dopo, flags=_re.S)
    # quello della mappa è più brillante apposta (Stefano 2/1/2027): si riconosce dal suo disegno a sé e si controlla che ci sia
    mappa = [x for x in sig if 'class="sig" xmlns' in x]
    sig = [x for x in sig if x not in mappa]
    if len(mappa) != 1 or "#dda922" not in mappa[0]:
        difetti.append("il sigillo d'oro brillante della mappa manca o ha cambiato colore")
    if not sig or any('fill="#8a6d1f"' not in x or '#f6efe3' not in x for x in sig):
        difetti.append("il sigillo non è più dell'oro delle lettere (#8a6d1f su #f6efe3)")
    if 'class="ic-colore"' in dopo and "--oro:#8a6d1f;--oro-ch:#c9a54a;--oro-lt:#ead7a0;--oro-vivo:#d9ad45" not in dopo:
        difetti.append("i tocchi d'oro del tema sono stati ricolorati dal tema")
    if 'P.querySelector(".pgfoto").href=mz[2]' in dopo or 'bott(fotoMaps(x)' not in dopo or 'google.com/maps/search/?api=1&query=' not in dopo:
        difetti.append("il tasto Foto non porta più alle foto su Google Maps (Stefano 4/12: niente pagina foto del sito del locale)")
    if 'class="ic-colore"' in dopo and (".ic-colore .vm{color:var(--oro);font-weight:700}" not in dopo or ".ic-colore .tile .sag .conf{stroke:var(--oro)" not in dopo):
        difetti.append("la riga del tipo di cucina o i contorni non sono più d'oro")
    srv = subprocess.Popen([sys.executable, "-m", "http.server", str(PORTA)], cwd=RADICE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    # 7/12/2026 (coordinamento, Stefano «ancora delle prove che si bloccano»): nel giro notturno, con altre prove in corso,
    # un secondo non bastava al server per partire e la prova falliva solo lì; ora si aspetta che risponda (fino a 30 s)
    import urllib.request
    for _ in range(60):
        try:
            urllib.request.urlopen(f"http://localhost:{PORTA}/", timeout=2).close()
            break
        except Exception:
            time.sleep(0.5)
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            exe = "/usr/bin/google-chrome" if os.path.exists("/usr/bin/google-chrome") else None
            b = p.chromium.launch(executable_path=exe, args=["--no-sandbox"])
            cg, cp = b.new_context(viewport={"width": 1280, "height": 900}), b.new_context(viewport={"width": 390, "height": 844})
            g, s = cg.new_page(), cp.new_page()
            err = []
            for pg, nome in ((g, "guida"), (s, "prototipo")):
                pg.on("pageerror", lambda e, nome=nome: err.append(f"{nome}: {e}"))
            g.goto(B + "/index.html#ristoranti")
            g.wait_for_function("typeof NOMIOK!=='undefined'&&NOMIOK&&!!RN&&L.length>40000", timeout=90000)
            s.goto(B + "/scorri/index.html")
            s.wait_for_selector("#carica", state="detached", timeout=90000)
            # 2) numeri delle schede
            for sez, idg in (("rico", "n-rico"), ("piz", "n-piz")):
                ng = num(g.inner_text("#" + idg))
                np_ = s.evaluate(f"P.ordinatiSez('{sez}').length")
                if ng != np_:
                    difetti.append(f"{sez}: guida {ng}, prototipo {np_}")
            # 3) i primi 30 di ogni tema, Ristoranti e Pizzerie
            for sez, hash_ in (("rico", "#ristoranti"), ("piz", "#pizzerie")):
                g.evaluate(f"location.hash='{hash_}'")
                g.wait_for_timeout(1200)
                s.evaluate(f"P.stato.sez='{sez}';P.stato.f={{}};P.usaSez();P.tutto()")
                temi = s.evaluate("P.PP_PROF.map(p=>p[0])")
                for i, t in enumerate(temi):
                    g.evaluate(f"PP.prof={i};PP.W={{...PP_PROF[{i}][1]}};ppRicalcola();draw()")
                    s.evaluate(f"P.scegliTema({i});P.tutto()")
                    a, c = nomi_guida(g), nomi_proto(s)
                    if a != c:
                        k = next((j for j in range(min(len(a), len(c))) if a[j] != c[j]), min(len(a), len(c)))
                        difetti.append(f"{sez} · {t}: classifica diversa dal posto {k + 1} (guida {a[k:k + 2]}, prototipo {c[k:k + 2]})")
                    ng, np_ = g.evaluate("ULT.length"), s.evaluate("P.ULT.length")
                    if ng != np_:
                        difetti.append(f"{sez} · {t}: {ng} locali nella guida, {np_} nel prototipo")
                g.evaluate("PP.prof=0;PP.W={...PP_PROF[0][1]};ppRicalcola();draw()")
                s.evaluate("P.scegliTema(0);P.tutto()")
            # 4) filtri: stessi numeri
            g.evaluate("location.hash='#ristoranti'")
            g.wait_for_timeout(1000)
            s.evaluate("P.stato.sez='rico';P.usaSez();P.tutto()")
            prove = [
                ("solo segnalati", "$('c-cit').checked=true", "stato.f.segni=['🏅 Solo segnalati']"),
                ("storici", "$('c-sto').checked=true", "stato.f.segni=['🏛️ Storici']"),
                ("con charme e sito", "$('c-cha').checked=true;$('c-sito').checked=true", "stato.f.segni=['✨ Con charme','🔗 Con sito']"),
                ("Emilia-Romagna", "SEL['f-reg'].add('Emilia-Romagna');cascata()", "stato.f.reg=['Emilia-Romagna']"),
                ("provincia di Bologna", "SEL['f-prov'].add('BO');cascata()", "stato.f.prov=['Bologna']"),
                ("Stelle Michelin", "SEL['f-ric'].add('Stelle Michelin')", "stato.f.fam=['Stelle Michelin']"),
                ("cucina Pesce in Sicilia", "SEL['f-cuc'].add('Pesce');SEL['f-reg'].add('Sicilia');cascata()", "stato.f.cu=['Pesce'];stato.f.reg=['Sicilia']"),
                ("ricerca «trattoria bologna»", "S.q='trattoria bologna'", "stato.q='trattoria bologna'"),
            ]
            for nome, jg, js in prove:
                g.evaluate("for(const k in SEL)SEL[k].clear();['c-cit','c-inf','c-cha','c-sto','c-sito'].forEach(i=>$(i).checked=false);S.q='';cascata()")
                g.evaluate(jg + ";draw()")
                s.evaluate("P.stato.f={};P.stato.q='';" + js.replace("stato.", "P.stato.") + ";P.tutto()")
                ng, np_ = g.evaluate("ULT.length"), s.evaluate("P.ULT.length")
                if nome == "solo segnalati":
                    # 30/12/2026 (Stefano: «quando mai abbiamo scelto dei locali?»): i Segnalati da Ach non ci sono più,
                    # «Solo segnalati» sono solo quelli citati dalle guide, come nella guida classica
                    nach = s.evaluate("P.ULT.filter(x=>x.ach||!(x.s>0)).length")
                    if nach:
                        difetti.append(f"filtro solo segnalati: ci sono {nach} locali senza guide")
                if ng != np_:
                    difetti.append(f"filtro {nome}: guida {ng}, prototipo {np_}")
                else:
                    a, c = nomi_guida(g, 20), nomi_proto(s, 20)
                    if js.startswith("stato.f.fam="):
                        # v38 (Stefano 5/12/2026 14:45): con una guida scelta lo Scorri mette prima i gradi più alti di
                        # quella guida; a parità di grado l'ordine resta quello della guida classica
                        fam = js.split("'")[1]
                        a = g.evaluate("(()=>{const f=" + repr(fam) + ";const gr=x=>Math.max(0,...x.g2.filter(c=>FAMIGLIA(c)===f)"
                                       ".map(c=>(LEG[c]||[])[1]||0));const r=ULT.map((x,k)=>[x,k,gr(x)]);"
                                       "const c=r.filter(t=>t[0].s>0),u=r.filter(t=>!(t[0].s>0));c.sort((p,q)=>q[2]-p[2]||p[1]-q[1]);"
                                       "return c.concat(u).slice(0,20).map(t=>t[0].n)})()")
                    # 29/12/2026 sera (Stefano): i locali di Ach's Dinners non hanno più un gruppo loro nell'elenco; la guida classica
                    # li mette ancora prima degli altri non citati, quindi il suo ordine si confronta dopo averli rimessi fra gli altri
                    # (prima chi ha fonti o storia, poi gli altri, nell'ordine dei nomi della guida, come ordinatiSez)
                    if "stato.q=" not in js:
                        tutti = g.evaluate("ULT.map(x=>[x.i,x.n,x.s>0?1:0])")
                        if js.startswith("stato.f.fam="):
                            ord_a = {nm: k for k, nm in enumerate(a)}
                        cc = [t for t in tutti if t[2]]; uu = [t for t in tutti if not t[2]]
                        if js.startswith("stato.f.fam="):
                            cc.sort(key=lambda t: ord_a.get(t[1], 10**6))
                        rn = s.evaluate("(()=>{const r=P.RN();return r?Array.from(r):null})()")
                        gr = s.evaluate("(()=>{const o={};P.L().forEach(x=>{if(!(x.s>0))o[x.i]=(x.nf>0||x.h)?1:2});return o})()")
                        uu.sort(key=lambda t: (gr.get(str(t[0]), 2), rn[t[0]] if rn else 0))
                        a = [t[1] for t in cc + uu][:20]
                    if a != c:
                        if os.environ.get("PROVA_DETTAGLI"): print(nome, "\n guida:", a, "\n proto:", c)
                        difetti.append(f"filtro {nome}: stessi numeri ({ng}) ma ordine diverso")
            # aggregatore: stessi gruppi della guida, livello per livello
            g.evaluate("for(const k in SEL)SEL[k].clear();['c-cit','c-inf','c-cha','c-sto','c-sito'].forEach(i=>$(i).checked=false);S.q='';cascata();draw()")
            s.evaluate("P.stato.f={};P.stato.q='';P.tutto()")
            for lv in range(1, 6):
                ng = g.evaluate(f"AGLV={lv};draw();agDraw();parseInt(document.querySelector('#count b').textContent.replace(/\\./g,''))")
                np_ = s.evaluate(f"P.stato.ag={lv};P.tutto();P.gruppi().length")
                if ng != np_:
                    difetti.append(f"aggregatore livello {lv}: guida {ng} gruppi, prototipo {np_}")
            g.evaluate("AGLV=0;draw();agDraw()")
            s.evaluate("P.stato.ag=0;P.tutto()")
            print(f"confrontati: 2 schede, {len(temi)} temi, {len(prove)} filtri, 5 livelli dell'aggregatore")
            # v39 (Stefano 6/12/2026 23:40 «imposta che se si tocca una guida l'altra si spegne»): una guida alla volta
            s.evaluate("P.stato.f={};P.stato.q='';P.tutto()")
            gu = s.evaluate("[...document.querySelectorAll('#filtri .chip')].filter(b=>!/info|clas|collab/.test(b.className)&&!/Tutte le guide/.test(b.textContent)).slice(0,2).map(b=>b.title)")
            for t in gu:
                s.evaluate("(t=>[...document.querySelectorAll('#filtri .chip')].find(b=>b.title===t).click())(" + repr(t) + ")")
                s.wait_for_timeout(300)
            accese = s.evaluate("(P.stato.f.fam||[]).length")
            if len(gu) < 2 or accese != 1:
                difetti.append(f"guide una alla volta: dopo due tocchi le guide accese sono {accese} (devono essere 1)")
            s.evaluate("(t=>[...document.querySelectorAll('#filtri .chip')].find(b=>b.title===t).click())(" + repr(gu[-1] if gu else "") + ")")
            s.wait_for_timeout(300)
            if s.evaluate("(P.stato.f.fam||[]).length") != 0:
                difetti.append("guide una alla volta: toccando di nuovo la guida accesa non si spegne")
            # v39 (Stefano 6/12/2026 23:40 «togli l'indirizzo della prima guida»): Invia e WhatsApp danno l'indirizzo dello Scorri
            mod = open(os.path.join(RADICE, "scripts", "scorri_modello.html"), encoding="utf-8").read()
            for pezzo in ['cp||"https://achdinners.com/"', 'schedaVera(x)||"https://achdinners.com/"', "url=sv||"]:
                if pezzo in mod:
                    difetti.append(f"Invia: c'è ancora un indirizzo della guida di prima ({pezzo})")
            s.evaluate("P.stato.f={};P.stato.q='';P.tutto()")
            # 5) link interni del prototipo
            # (si guarda l'elenco dei file del sito in git: la copia leggera non ha tutte le cartelle)
            nel_sito = set(subprocess.run(["git", "ls-tree", "-r", "--name-only", "HEAD"], cwd=RADICE, capture_output=True, text=True).stdout.split())
            s.evaluate("P.stato.f={};P.stato.q='';P.tutto()")
            for h in s.evaluate("[...document.querySelectorAll('a')].map(a=>a.getAttribute('href'))"):
                if not h:
                    difetti.append("link vuoto nel prototipo")
                elif not re.match(r"(https?:|mailto:|tel:|#)", h):
                    pth = os.path.relpath(os.path.normpath(os.path.join(RADICE, "scorri", h.split("#")[0])), RADICE).replace(os.sep, "/")
                    if pth == ".":
                        pth = "index.html"
                    if pth not in nel_sito and pth.rstrip("/") + "/index.html" not in nel_sito:
                        difetti.append(f"link interno che non porta a niente: {h}")
            difetti.extend(err)
            b.close()
    finally:
        srv.terminate()
    if difetti:
        print("DIFETTI:")
        for d in difetti:
            print(" -", d)
        sys.exit(1)
    print("tutto uguale alla guida")


if __name__ == "__main__":
    main()
