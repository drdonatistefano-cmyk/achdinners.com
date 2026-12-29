#!/usr/bin/env python3
"""Cancello prima della pubblicazione (29/12/2026, Cobra; Stefano: «fai sì che non si verifichino più»).

Fino a oggi le prove delle pagine giravano solo di notte, DOPO che la modifica era online: ogni giorno un allarme nuovo. Ora
girano qui, prima: se una pagina si rompe la modifica non esce e il sito resta com'era. Una prova caduta si rifà una volta da
sola (una macchina lenta non è un guasto). Le stesse prove restano anche nel giro della notte.

uso: python3 scripts/cancello.py            esce con 1 se una prova cade due volte
     PROVE_INSIEME=3                         quante prove insieme (3)
"""
import glob
import os
import signal
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

RAD = Path(__file__).resolve().parents[1]
CARTELLE = ("scripts",)
# non guardano le pagine da pubblicare, o vogliono altri archivi che qui non ci sono: le fa il giro della notte
FUORI = {"prova_apertura_leggera"}   # le velocità dipendono dalla macchina
TEMPO = 420
# il carattere dei dispositivi veri: con quello di riserva della macchina le scritte sono più larghe e sembrano toccarsi
CARATTERI = Path(__file__).resolve().parent / "caratteri.conf"
if sys.platform.startswith("linux") and CARATTERI.exists():
    os.environ.setdefault("FONTCONFIG_FILE", str(CARATTERI))


def una(f):
    t0 = time.time()
    p = subprocess.Popen([sys.executable, f], cwd=RAD, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace",
                         start_new_session=True)
    try:
        u, _ = p.communicate(timeout=TEMPO)
        ok = p.returncode == 0
    except subprocess.TimeoutExpired:
        os.killpg(p.pid, signal.SIGKILL)
        u, _ = p.communicate()
        ok, u = False, (u or "") + f"\noltre {TEMPO} secondi"
    return f, ok, time.time() - t0, [x for x in (u or "").splitlines() if x.strip()][-6:]


def main():
    prove = sorted(f for c in CARTELLE for f in glob.glob(str(RAD / c / "prova_*.py")) if Path(f).stem not in FUORI)
    t0 = time.time()
    with ThreadPoolExecutor(int(os.environ.get("PROVE_INSIEME") or 3)) as ex:
        esiti = list(ex.map(una, prove))
    male = []
    for f in [e[0] for e in esiti if not e[1]]:
        _, ok, _, righe = una(f)
        print(f"{Path(f).stem}: caduta, rifatta da sola: {'passa' if ok else 'CADE'}")
        if not ok:
            male.append(Path(f).stem)
            print("   " + "\n   ".join(righe))
    lente = ", ".join(f"{Path(e[0]).stem} {e[2]:.0f} s" for e in sorted(esiti, key=lambda e: -e[2])[:4])
    print(f"cancello: {len(prove) - len(male)} prove su {len(prove)} riuscite in {time.time() - t0:.0f} secondi (più lente: {lente})")
    if male:
        print(f"::error::prove delle pagine non riuscite: {' '.join(male)}. La modifica NON è online, il sito resta com'era: correggere e ripubblicare")
    return 1 if male else 0


if __name__ == "__main__":
    sys.exit(main())
