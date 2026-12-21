"""Zene ütemre illesztése a vágáshoz (2026-11-26, INTV_26_11_10, a felhasználó: „a ritmushoz alkalmazkodó zenei aláfestés”).
A zene kezdőpontját (hang.py --zene-kezdet) úgy választja meg, hogy a vágások, a hook-cím ütős része és a montázs-betét
fázisváltásai a zene erős hangindításaira (onset) essenek. A zene saját onset-görbéjén (spektrális fluxus, 10 ms) végigtol
minden kezdőpontot (0,01 s lépés), és a pontok körüli ±20 ms legnagyobb értékét összegzi.

Használat:  python -I zene_illeszt.py <mappa> <zene.mp3 | fájlnév a zenemappában> [--bpm-montazs 161]
Kimenet: a legjobb 3 kezdőpont + átlag; `<mappa>/_zene_illesztes.json` {"zene_kezdet", "montazs": [a, b] | null}
→ `hang.py … --zene-kezdet <érték> [--zene-emel a-b:18]`.
"""
import argparse, json, os, subprocess, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from kozos import ut
sys.stdout.reconfigure(encoding="utf-8"); sys.stderr.reconfigure(encoding="utf-8")
ap = argparse.ArgumentParser(); ap.add_argument("mappa"); ap.add_argument("zene"); ap.add_argument("--bpm-montazs", type=float, default=None)
a = ap.parse_args(); M = a.mappa
zene = a.zene if os.path.exists(a.zene) else os.path.join(ut("zene"), a.zene)
T = json.load(open(os.path.join(M, "terkep.json"), encoding="utf-8"))
pont = [s["vagott_be"] for s in T[1:]]
mont = next(((s["vagott_be"], s["vagott_ki"]) for s in T if "montazs" in os.path.basename(s.get("forras", ""))), None)
if mont and a.bpm_montazs:   # mozaik_montazs.py fázisai: 2+2+4+8+8+4 ütés
    pont += [mont[0] + x for x in np.cumsum([0, 2, 2, 4, 8, 8]) * 60 / a.bpm_montazs]
try:   # a hook-cím ütős része (elott_szo) is ütésre
    c = json.load(open(os.path.join(M, "cim.json"), encoding="utf-8"))["kepernyok"][0]["elott_szo"].lower().strip(",.?!")
    w = json.load(open(os.path.join(M, "szavak_vagott.json"), encoding="utf-8"))
    pont.append(next(x["start"] for x in w if x["w"].lower().strip(",.?!") == c))
except Exception: pass
sr = 22050
x = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", zene, "-ac", "1", "-ar", str(sr), "-f", "s16le", "-"], capture_output=True).stdout, np.int16) / 32768
hop = 220; n = len(x) // hop
X = np.abs(np.fft.rfft(np.lib.stride_tricks.sliding_window_view(x, 1024)[::hop][:n] * np.hanning(1024), axis=1))
fl = np.r_[0, np.maximum(0, np.diff(np.log1p(X * 10), axis=0)).sum(1)]; fl = (fl - fl.mean()) / fl.std()
L = T[-1]["vagott_ki"]; dur = len(x) / sr
if dur < L: sys.exit(f"a zene ({dur:.1f} s) rövidebb a videónál ({L:.1f} s): a hang.py ismétli, illesztés nélkül használd")
ered = sorted(((sum(fl[max(0, int(round((k0 + t) * 100)) - 2):int(round((k0 + t) * 100)) + 3].max() for t in pont), k0)
               for k0 in np.arange(0, dur - L, 0.01)), reverse=True)
print(f"{len(pont)} illesztési pont; legjobb kezdetek: " + ", ".join(f"{k:.2f} s ({s:.1f})" for s, k in ered[:3]) +
      f"; átlag {np.mean([e[0] for e in ered]):.1f}")
json.dump({"zene_kezdet": round(float(ered[0][1]), 2), "montazs": [round(mont[0], 3), round(mont[1], 3)] if mont else None},
          open(os.path.join(M, "_zene_illesztes.json"), "w"))
print(f"-> hang.py … --zene-kezdet {ered[0][1]:.2f}" + (f" --zene-emel {mont[0]:.2f}-{mont[1]:.2f}:18" if mont else ""))
