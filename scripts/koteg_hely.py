"""Köteg-szemafor (2026-12-19, K1219): egyszerre legfeljebb N session dolgozik nehéz munkán, a többi TOKEN NÉLKÜL vár
(háttérszkriptként fut, a session a körét befejezi, a szkript kilépése ébreszti).

  python koteg_hely.py var <videomappa> [--n 4]   vár, amíg szabad hely van, aztán lefoglalja (kilép 0)
  python koteg_hely.py kesz <videomappa>          elengedi (jóváhagyásra várás előtt és a végén KÖTELEZŐ)
  python koteg_hely.py lista <köteg-id>
A helyek: <munkamappa>/_koteg_<id>/hely/<mappanév>.flag. 6 óránál régebbi flag beragadtnak számít.
"""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from koteg_foglalas import koteg_info, _Zar
from kozos import ut


def _dir(kid):
    d = os.path.join(ut("munkamappa"), f"_koteg_{kid}", "hely"); os.makedirs(d, exist_ok=True); return d


def _elok(d):
    for f in os.listdir(d):
        if f.endswith(".flag") and time.time() - os.path.getmtime(os.path.join(d, f)) > 6 * 3600: os.remove(os.path.join(d, f))
    return [f[:-5] for f in os.listdir(d) if f.endswith(".flag")]


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    a = sys.argv[1:]; n = int(a[a.index("--n") + 1]) if "--n" in a else 4
    if a[0] == "lista": print(", ".join(_elok(_dir(a[1]))) or "üres"); sys.exit(0)
    nev = os.path.basename(os.path.abspath(a[1])); k = koteg_info(a[1])
    if not k: sys.exit("nem köteg-mappa")
    d = _dir(k[1]); flag = os.path.join(d, nev + ".flag")
    if a[0] == "kesz":
        if os.path.exists(flag): os.remove(flag)
        print("hely elengedve:", nev); sys.exit(0)
    while True:
        with _Zar(os.path.join(d, "hely")):
            akt = _elok(d)
            mx = os.path.join(d, "MAX.txt")  # kézi felülbírálás futás közben (pl. 2, ha a gép kell a felhasználónak)
            nn = int(open(mx).read().strip()) if os.path.exists(mx) else n
            if nev in akt or len(akt) < nn:
                open(flag, "w").write(time.strftime("%H:%M")); print("hely megvan:", nev, "| dolgozik:", ", ".join(_elok(d))); sys.exit(0)
        time.sleep(60)
