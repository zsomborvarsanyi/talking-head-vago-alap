"""Hosszú hangeffektből a releváns rész kijelölése (2026-12-19, K1219, a felhasználó: „ha 30 s-os vagy 30 perces a fájl, csak a
releváns rész kerüljön be, és csak addig szóljon, amíg kell”).

Használat:  python effekt_resz.py <fájl a hangeffekt-könyvtárban vagy teljes út> <hossz_s> [--n 3]
Kiírja a fájl hosszát, és a `hossz` hosszú ablakok közül a legjellegzetesebbeket (hangos + változatos, csend nélkül), kezdetükkel.
A választottat a diszites.json-ba: elem `hangok`: [["<fájl>", eltolás, dB, {"kezd": K, "hossz": H}]], vagy `extra_hangok`
eseménybe "kezd"/"hossz" mezővel. Ha a cél egy hangesemény (pl. lehúzás), a csúcs (`csúcs @`) legyen az ablakban, az elején.
"""
import argparse, os, subprocess, sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kozos import ut

ap = argparse.ArgumentParser(); ap.add_argument("fajl"); ap.add_argument("hossz", type=float); ap.add_argument("--n", type=int, default=3)
a = ap.parse_args()
f = a.fajl if os.path.exists(a.fajl) else os.path.join(ut("hangeffektek"), a.fajl)
SR = 8000
x = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", f, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                                 capture_output=True, check=True).stdout, np.float32)
teljes = len(x) / SR
r = 20 * np.log10(np.sqrt((x[: len(x) // 800 * 800].reshape(-1, 800) ** 2).mean(1)) + 1e-9)   # 100 ms-os RMS
w = max(1, int(round(a.hossz * 10)))
print(f"fájl: {os.path.basename(f)}  hossz: {teljes:.1f} s  kért rész: {a.hossz:.1f} s")
if teljes <= a.hossz + 0.2:
    print("  a fájl nem hosszabb a kértnél: kezd 0, hossz", round(min(teljes, a.hossz), 2)); sys.exit(0)
pont = []
for i in range(0, len(r) - w + 1):
    s = r[i:i + w]
    csend = (s < r.max() - 40).mean()                      # csendes kockák aránya
    pont.append((np.percentile(s, 75) + 0.5 * s.std() - 30 * csend, i))
pont.sort(reverse=True); volt = []
for p, i in pont:
    if any(abs(i - j) < w for j in volt): continue
    volt.append(i)
    cs = i + int(np.argmax(r[i:i + w]))
    print(f"  kezd {i / 10:6.1f} s  hossz {a.hossz:.1f}  pont {p:5.1f}  csúcs @{cs / 10:.1f} s")
    if len(volt) >= a.n: break
