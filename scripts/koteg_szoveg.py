"""Köteg szöveg-állapot a SZERVERRŐL (2026-12-19, K1219, a felhasználó: „elküldtél 4 dolgot, ami szerinted nincs jóváhagyva,
pedig jóvá vannak hagyva”). Ok: az orchestrator a sessionök jelentéséből számolt, és három session háttér-várakozója nem
ébresztette a sessiont, így jelentés sem jött. Szabály: a felhasználó elé vitt szöveg-állapot MINDIG ebből a szkriptből jön.

Használat:  python koteg_szoveg.py <köteg-id> [--letolt]
  minden NEVEK.json-beli mappára: szerver-állapot (new / in_progress / finalized), van-e helyi javitott.json;
  --letolt: a véglegesítettet, aminek nincs javitott.json-ja, letölti (szovegjavito.py letolt).
"""
import json, os, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kozos import ut

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
kid = sys.argv[1]; M = ut("munkamappa"); SJ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "szovegjavito.py")
nevek = json.load(open(os.path.join(M, f"_koteg_{kid}", "NEVEK.json"), encoding="utf-8"))
kesz = 0
for nev, (marka, _, k) in sorted(nevek.items(), key=lambda x: x[1][2]):
    d = os.path.join(M, nev)
    r = subprocess.run([sys.executable, "-I", SJ, "allapot", d], capture_output=True, text=True, encoding="utf-8").stdout.strip().splitlines()
    all_ = r[-1] if r else "?"
    helyi = os.path.exists(os.path.join(d, "javitott.json"))
    if "finalized" in all_ and not helyi and "--letolt" in sys.argv:
        subprocess.run([sys.executable, "-I", SJ, "letolt", d]); helyi = os.path.exists(os.path.join(d, "javitott.json"))
    kesz += "finalized" in all_
    print(f"K{kid}_{k} {nev}: {all_.split('(')[0].replace('Állapot:', '').strip()} | javitott.json: {'van' if helyi else 'NINCS'}")
print(f"véglegesítve: {kesz}/{len(nevek)}")
