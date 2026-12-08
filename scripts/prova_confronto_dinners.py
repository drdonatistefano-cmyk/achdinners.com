#!/usr/bin/env python3
"""Confronto completo fra la guida classica (index.html) e lo Scorri (scorri/index.html), prima di mettere lo Scorri come
pagina principale (Stefano 3/12/2026 21:54: «prima fai un confronto con tutte le metriche, link ristoranti pizzerie tutto,
tra vecchio e nuovo»). Come confronto_vecchio_nuovo.py di Places. Con la memoria del telefono vuota, per Ristoranti e Pizzerie:
  1. numero dei locali e numero dei segnalati;
  2. per ogni tema l'elenco INTERO, locale per locale e nello stesso ordine;
  3. ogni valore di ogni filtro della guida (regioni, province, cucine, tipi di locale, guide, stampa e blog) e i segni
     (solo segnalati, storici, charme, con sito): stesso numero di locali e stessi primi 20;
  4. ogni area di ogni livello (comuni, province, zone, regioni, aree): stessi gruppi, stesso numero di locali e di segnalati;
  5. i link di 400 schede (i primi 200 segnalati e 200 sparsi in tutte le province): siti, fonti, menu e prenotazioni
     indicati dal locale devono essere gli stessi (nello Scorri il sito è senza i codici utm).
uso: python3 scripts/prova_confronto_dinners.py     Esce con 1 se qualcosa non torna."""
import json, os, random, re, subprocess, sys, time, urllib.parse
RADICE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORTA = 8796
B = f"http://localhost:{PORTA}"
difetti, conti = [], {}
FUORI = ("localhost", "google.", "wa.me", "whatsapp", "achdinners.com", "achplaces.com", "achdishes.com", "achevents.com", "openstreetmap", "goatcounter")


def pulisci(u):
    try:
        q = urllib.parse.urlsplit(u)
        qs = [(k, v) for k, v in urllib.parse.parse_qsl(q.query, keep_blank_values=True) if not re.match(r"(utm_|gclid$|fbclid$|gbraid$|wbraid$)", k, re.I)]
        return urllib.parse.urlunsplit((q.scheme, q.netloc.lower(), q.path.rstrip("/") or "/", urllib.parse.urlencode(qs), ""))
    except Exception:
        return u


def primi20_guida(g, f, v):
    """Primi 20 della guida classica. Con una guida scelta (f-ric) lo Scorri v38 (Stefano 5/12/2026 14:45, pubblicato 14:55)
    mette prima i segnalati col grado più alto di quella guida; a parità di grado resta l'ordine della guida classica.
    «Altre guide» non cambia l'ordine. Stessa regola di prova_scorri.py (6/12/2026, Cobra: la prova notturna del 5/12
    dava «Altri premi Gambero Rosso: ordine diverso» perché questa prova non era stata adeguata alla v38)."""
    if f != "f-ric" or v == "Altre guide":
        return g.evaluate("ULT.slice(0,20).map(x=>x.n)")
    return g.evaluate("(()=>{const f=" + json.dumps(v) + ";const gr=x=>Math.max(0,...x.g2.filter(c=>FAMIGLIA(c)===f)"
                      ".map(c=>(LEG[c]||[])[1]||0));const r=ULT.map((x,k)=>[x,k,gr(x)]);"
                      "const c=r.filter(t=>t[0].s>0),u=r.filter(t=>!(t[0].s>0));c.sort((p,q)=>q[2]-p[2]||p[1]-q[1]);"
                      "return c.concat(u).slice(0,20).map(t=>t[0].n)})()")


def main():
    # 8/12/2026 (Cobra): se la porta risponde già, è un server rimasto da un'altra prova: si dice subito
    # invece di provare il sito sbagliato
    try:
        import urllib.request as _ur
        _ur.urlopen(f"http://localhost:{PORTA}/", timeout=1).close()
        raise SystemExit(f"ERRORE: la porta {PORTA} è già occupata da un altro server (rimasto da un'altra prova?)")
    except SystemExit:
        raise
    except Exception:
        pass
    srv = subprocess.Popen([sys.executable, "-m", "http.server", str(PORTA)], cwd=RADICE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    # 8/12/2026 (Cobra, REGOLE 12.20): nel giro notturno, con il carico, un secondo fisso non bastava al server per partire
    # (prova_scorri di Dinners, 6/12): si aspetta che risponda, fino a 30 s; se il server si ferma (porta occupata) lo si dice
    import urllib.request as _ur
    for _ in range(60):
        if srv.poll() is not None:
            raise SystemExit(f"ERRORE: il server locale sulla porta {PORTA} non è partito (porta già occupata da un'altra prova?)")
        try:
            _ur.urlopen(f"http://localhost:{PORTA}/", timeout=2).close()
            break
        except Exception:
            time.sleep(0.5)
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            b = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
            g = b.new_context(viewport={"width": 1280, "height": 900}).new_page()
            s = b.new_context(viewport={"width": 390, "height": 844}).new_page()
            err = []
            g.on("pageerror", lambda e: err.append(f"guida: {e}"))
            s.on("pageerror", lambda e: err.append(f"Scorri: {e}"))
            g.goto(B + "/index.html#ristoranti")
            g.wait_for_function("typeof NOMIOK!=='undefined'&&NOMIOK&&!!RN&&L.length>40000", timeout=120000)
            s.goto(B + "/scorri/index.html")
            s.wait_for_selector("#carica", state="detached", timeout=120000)
            s.wait_for_timeout(1500)
            PULISCI_G = "for(const k in SEL)SEL[k].clear();['c-cit','c-inf','c-cha','c-sto','c-sito'].forEach(i=>$(i).checked=false);S.q='';cascata()"
            CHIAVE = "x=>x.n+'|'+x.c+'|'+x.p+'|'+(x.s>0?1:0)"
            for sez, hash_ in (("rico", "#ristoranti"), ("piz", "#pizzerie")):
                g.evaluate(f"location.hash='{hash_}'")
                g.wait_for_timeout(1500)
                g.evaluate(PULISCI_G + ";draw()")
                s.evaluate(f"P.stato.sez='{sez}';P.stato.f={{}};P.stato.q='';P.stato.vic=null;P.usaSez();P.tutto()")
                # 1-2. ogni tema, elenco intero. Il tema principale si confronta com'è all'apertura: la guida, cambiando tema,
                # ordina i pari merito partendo dall'ordine di prima (Lerchner's e Baccicin du Caru, 88,1 tutti e due, si
                # scambiano); aperta da zero è uguale allo Scorri.
                if sez == "rico":
                    a, c = g.evaluate(f"ULT.map({CHIAVE})"), s.evaluate(f"P.ULT.map({CHIAVE})")
                    conti["rico: elenco all'apertura (tema principale) confrontato uno per uno"] = len(a)
                    if a != c:
                        k = next((j for j in range(min(len(a), len(c))) if a[j] != c[j]), min(len(a), len(c)))
                        difetti.append(f"rico all'apertura: elenco diverso dal posto {k + 1} (guida {a[k:k + 1]}, Scorri {c[k:k + 1]})")
                temi = s.evaluate("P.PP_PROF.map(p=>p[0])")
                for i, t in enumerate(temi):
                    g.evaluate(f"PP.prof={i};PP.W={{...PP_PROF[{i}][1]}};ppRicalcola();draw()")
                    s.evaluate(f"P.scegliTema({i});P.tutto()")
                    a = g.evaluate(f"ULT.map({CHIAVE})")
                    c = s.evaluate(f"P.ULT.map({CHIAVE})")
                    conti[f"{sez} · tema «{t}»: locali confrontati uno per uno"] = len(a)
                    if sez == "rico" and i == 0:
                        pass   # il tema principale dei ristoranti è confrontato all'apertura (sopra)
                    elif a != c:
                        k = next((j for j in range(min(len(a), len(c))) if a[j] != c[j]), min(len(a), len(c)))
                        difetti.append(f"{sez} · {t}: elenco diverso dal posto {k + 1} su {len(a)}/{len(c)} (guida {a[k:k + 1]}, Scorri {c[k:k + 1]})")
                g.evaluate("PP.prof=0;PP.W={...PP_PROF[0][1]};ppRicalcola();draw()")
                s.evaluate("P.scegliTema(0);P.tutto()")
                conti[f"{sez}: locali"] = g.evaluate("ULT.length")
                conti[f"{sez}: segnalati"] = g.evaluate("ULT.filter(x=>x.s>0).length")
                # 3. ogni valore di ogni filtro
                provn = g.evaluate("D.provn")
                faccette = g.evaluate("""(()=>{const o={};for(const f of ['f-reg','f-prov','f-cuc','f-sti','f-ric','f-fon']){const v=new Set();
                    for(const x of ULT){const y=FACCE[f](x);(Array.isArray(y)?y:[y]).forEach(z=>{if(z)v.add(z)})}o[f]=[...v]}return o})()""")
                campo = {"f-reg": "reg", "f-prov": "prov", "f-cuc": "cu", "f-sti": "st", "f-ric": "fam", "f-fon": "fo"}
                nprove = 0
                for f, valori in faccette.items():
                    for v in valori:
                        vs = provn.get(v, v) if f == "f-prov" else v
                        g.evaluate(f"{PULISCI_G};SEL['{f}'].add({json.dumps(v)});cascata();draw()")
                        s.evaluate(f"P.stato.f={{{campo[f]}:[{json.dumps(vs)}]}};P.stato.q='';P.tutto()")
                        ng, ns = g.evaluate("ULT.length"), s.evaluate("P.ULT.length")
                        nprove += 1
                        if ng != ns:
                            difetti.append(f"{sez} · filtro {f}={v}: guida {ng}, Scorri {ns}")
                        elif primi20_guida(g, f, v) != s.evaluate("P.ULT.slice(0,20).map(x=>x.n)"):
                            difetti.append(f"{sez} · filtro {f}={v}: stessi numeri ({ng}) ma ordine diverso")
                for nome, jg, js in (("solo segnalati", "c-cit", "🏅 Solo segnalati"), ("storici", "c-sto", "🏛️ Storici"),
                                     ("con charme", "c-cha", "✨ Con charme"), ("con sito", "c-sito", "🔗 Con sito")):
                    g.evaluate(f"{PULISCI_G};$('{jg}').checked=true;draw()")
                    s.evaluate(f"P.stato.f={{segni:[{json.dumps(js)}]}};P.stato.q='';P.tutto()")
                    ng, ns = g.evaluate("ULT.length"), s.evaluate("P.ULT.length")
                    nprove += 1
                    if ng != ns:
                        difetti.append(f"{sez} · segno {nome}: guida {ng}, Scorri {ns}")
                conti[f"{sez}: valori dei filtri confrontati"] = nprove
                g.evaluate(PULISCI_G + ";draw()")
                s.evaluate("P.stato.f={};P.stato.q='';P.tutto()")
                # 4. ogni area di ogni livello
                for lv in range(1, 6):
                    a = g.evaluate(f"""(()=>{{const m={{}};for(const x of ULT)for(const k of agKeys(x,{lv})){{if(!k[0])continue;const o=m[k[0]]||(m[k[0]]=[0,0]);o[0]++;if(x.s>0)o[1]++}}return m}})()""")
                    c = s.evaluate(f"(()=>{{const m={{}};P.gruppiLv({lv},P.ULT).forEach(o=>m[o.k]=[o.n,o.s]);return m}})()")
                    conti[f"{sez}: aree di livello {lv}"] = len(a)
                    if a != c:
                        diff = [k for k in set(a) | set(c) if a.get(k) != c.get(k)]
                        difetti.append(f"{sez} · aree di livello {lv}: {len(diff)} diverse su {len(a)} (es. {diff[:3]}: guida {[a.get(k) for k in diff[:3]]}, Scorri {[c.get(k) for k in diff[:3]]})")
                # 5. i link di 200 schede per sezione
                n = g.evaluate("ULT.length")
                seg = g.evaluate("ULT.filter(x=>x.s>0).slice(0,100).map(x=>ULT.indexOf(x))")
                random.seed(7)
                sparsi = random.sample(range(n), min(100, n))
                diversi = 0
                for i in seg + sparsi:
                    chi = g.evaluate(f"ULT[{i}].n+' ('+ULT[{i}].c+')'")
                    g.evaluate(f"apri(ULT[{i}])")
                    g.wait_for_function(f"document.querySelector('#sheet')&&document.querySelector('#sheet').textContent.length>50", timeout=20000)
                    g.wait_for_timeout(700)
                    lg = g.evaluate("[...document.querySelectorAll('#sheet a[href]')].map(a=>a.href)")
                    g.evaluate("try{$('dlg').close()}catch(e){}")
                    s.evaluate(f"P.apriPagina(P.ULT[{i}],P.ULT)")
                    s.wait_for_timeout(700)
                    ls = s.evaluate("[...document.querySelectorAll('#pagloc a[href]')].map(a=>a.href)")
                    s.keyboard.press("Escape")
                    A = {pulisci(u) for u in lg if u.startswith("http") and not any(f in u for f in FUORI)}
                    C = {pulisci(u) for u in ls if u.startswith("http") and not any(f in u for f in FUORI)}
                    if A != C:
                        diversi += 1
                        if diversi <= 8:
                            difetti.append(f"{sez} · link della scheda di {chi}: solo nella guida {sorted(A - C)[:3]}, solo nello Scorri {sorted(C - A)[:3]}")
                conti[f"{sez}: schede di cui si sono confrontati i link"] = len(seg) + len(sparsi)
                if diversi > 8:
                    difetti.append(f"{sez}: in tutto {diversi} schede con link diversi")
            difetti.extend(err)
            b.close()
    finally:
        srv.terminate()
    for k, v in conti.items():
        print(f"  {k}: {v:,}".replace(",", "."))
    if difetti:
        print("DIFETTI:")
        for d in difetti:
            print(" -", d)
        sys.exit(1)
    print("confronto completo: tutto uguale fra la guida e lo Scorri")


if __name__ == "__main__":
    main()
