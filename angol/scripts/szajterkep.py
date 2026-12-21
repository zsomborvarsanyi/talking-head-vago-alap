"""Térkép az angol szöveg írásához: python -I -X utf8 szajterkep.py <videómappa>
vag.py után az első futás elteszi a magyar változatot (vagott_HU.mp4, szavak_vagott_HU.json) és leméri a szájat (szaj_kep.npz).
angol.json nélkül: snittenként a magyar szavak ideje, a csukott száj szakaszai, a szünetek és a snittbe férő szótagszám.
angol.json-nal: frázisonként ugyanez + a leírt angol szöveg szótagszáma és tempója (CMUdict), a generálás előtti gyors ellenőrzéshez."""
import json, os, re, subprocess, sys
import numpy as np
ITT = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, ITT)
from csend import csendek
FPS, ZART, MIN, MAX = 30, .025, 6.0, 7.5      # szótag/s (CMUdict), a jóváhagyott MZA_26_11_12_EN szerint: alatta lassítani kell, fölötte hadar
def szakaszok(v):
    d = np.flatnonzero(np.diff(np.r_[False, v, False].astype(int))); return [(a / FPS, b / FPS) for a, b in zip(d[::2], d[1::2])]
def szotar():
    sz = {}
    for l in open(os.path.expanduser(__import__("json").load(open(os.environ.get("VIDEOVAGAS_CONFIG") or os.path.expanduser("~/.config/videovagas/config.json"), encoding="utf-8")).get("modellek", "~/.cache/vagas-modellek").rstrip("/\\") + "/cmudict/cmudict.dict"), encoding="utf-8"):
        w, *h = l.split("#")[0].split(); sz.setdefault(w, sum(x[-1].isdigit() for x in h))
    return sz
def szotag(t, D):
    n = 0
    for w in re.findall(r"[a-z']+", t.lower().replace("’", "'")): n += D.get(w) or max(1, len(re.findall(r"[aeiouy]+", w)))
    return n
assert szakaszok(np.array([0, 1, 1, 0, 1])) == [(1 / 30, 3 / 30), (4 / 30, 5 / 30)] and szotag("People trapped", {"people": 2, "trapped": 1}) == 3
def main():
    m = os.path.abspath(sys.argv[1]); P = lambda f: os.path.join(m, f); J = lambda f: json.load(open(P(f), encoding="utf-8"))
    if not os.path.exists(P("vagott_HU.mp4")):
        os.replace(P("vagott.mp4"), P("vagott_HU.mp4")); os.replace(P("szavak_vagott.json"), P("szavak_vagott_HU.json"))
    if not os.path.exists(P("szaj_kep.npz")): subprocess.run([sys.executable, "-I", "-X", "utf8", os.path.join(ITT, "szaj_kep.py"), m], check=True)
    z = np.load(P("szaj_kep.npz")); zart, arc = szakaszok(z["nyilas"] < ZART), z["arc_px"]; hu = J("szavak_vagott_HU.json"); cs, _ = csendek(P("vagott_HU.mp4"))
    if os.path.exists(P("angol.json")): R = [(b["nev"], f["be"], f["ki"], f["szoveg"]) for b in J("angol.json")["bekezdesek"] for f in b["frazisok"]]; D = szotar()
    else: R = [(f"snitt {i + 1}", t["vagott_be"], t["vagott_ki"], None) for i, t in enumerate(J("terkep.json"))]
    for nev, a, b, t in R:
        r = arc[int(a * FPS):int(b * FPS)]; r = float(np.nanmean(r)) if np.isfinite(r).any() else 0
        print(f"\n{nev} {a:.2f}-{b:.2f} s ({b - a:.2f} s) | arc {r:.0f} px: " + ("KÖZELI, a száj számít" if r > 150 else "távolabbi, a száj alig látszik") + f" | hely: {MIN * (b - a):.0f}-{MAX * (b - a):.0f} szótag")
        print("  csukva: " + " ".join(f"{p:.2f}-{q:.2f}" for p, q in zart if q > a and p < b)); s = [f"{p:.2f}-{q:.2f}" for p, q in cs if q > a and p < b]
        if s: print("  magyar szünet: " + " ".join(s))
        print("  magyar: " + " ".join(f"{w['w']}@{w['start']:.2f}" for w in hu if a - .02 <= w["start"] < b - .01))
        if t: n = szotag(t, D); q = n / (b - a); print(f"  angol: {t}\n  {n} szótag, {q:.1f}/s" + (" <- KEVÉS, lassú lesz" if q < MIN else " <- SOK, hadarni fog" if q > MAX else ""))
if __name__ == "__main__": main()
