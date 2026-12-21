"""FORDULÓ zenei mód (2026-12-05, a felhasználó elnevezése; első: MZA_26_12_02, kézzel): a videó eleje (fájdalompont, borús rész)
alatt lassú, szomorú zene, a fordulóponttól (a lelkesítő rész első szava) gyors, lelkesítő zene. Egy fájlba keveri a kettőt:
- mindkét rész a saját mért hangossága szerint azonos szintre (a szomorú 1,5 dB-lel halkabb),
- a gyors szám egy erős hangindítása (spektrális fluxus) PONTOSAN a fordulópont szavának kezdetére esik, 0,25 s-os beúszással,
  és úgy, hogy a szám vége a videó végén csengjen le (a vége felé keres),
- a szomorú 0,75 s alatt kiúszik.
Utána: `hang.py <mappa> <kep> <ki> --zene <mappa>\\_zene\\zene_fordulo.wav --zene-kezdet 0 …` (zene_illeszt.py itt nem kell).

Használat: python -I zene_fordulo.py <mappa> <szomorú> <gyors> (--szo "De ne" | --valtas <vágott s>) [--szomoru-kezdet 1.0]
A zenék: fájlút vagy fájlnév a zenemappában. A <mappa>-ban kell: terkep.json (+ --szo esetén szavak_vagott.json).
"""
import argparse, json, os, subprocess, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from kozos import ut
sys.stdout.reconfigure(encoding="utf-8"); sys.stderr.reconfigure(encoding="utf-8")
ap = argparse.ArgumentParser(); ap.add_argument("mappa"); ap.add_argument("szomoru"); ap.add_argument("gyors")
ap.add_argument("--szo", help="a fordulópont első szava(i), a szavak_vagott.json-ban keresve")
ap.add_argument("--valtas", type=float, help="a fordulópont vágott ideje (s), a --szo helyett")
ap.add_argument("--szomoru-kezdet", type=float, default=0.0); ap.add_argument("--szomoru-db", type=float, default=-1.5)
a = ap.parse_args(); M = a.mappa
f = lambda z: z if os.path.exists(z) else os.path.join(ut("zene"), z)
SZ, GY = f(a.szomoru), f(a.gyors)
L = json.load(open(os.path.join(M, "terkep.json"), encoding="utf-8"))[-1]["vagott_ki"]

if a.valtas is None:   # a szósor első szavának kezdete (az igazit.py-s, hangenergia szerinti idő)
    w = json.load(open(os.path.join(M, "szavak_vagott.json"), encoding="utf-8"))
    tisz = lambda s: s.lower().strip(",.?!:;…\"„”")
    cel = [tisz(x) for x in a.szo.split()]
    talal = [i for i in range(len(w) - len(cel) + 1) if [tisz(w[i + k]["w"]) for k in range(len(cel))] == cel]
    if not talal: sys.exit(f"nincs ilyen szósor a szavak_vagott.json-ban: {a.szo}")
    if len(talal) > 1: print(f"[!] {len(talal)} találat, az elsőt veszem; pontosabban: --valtas")
    a.valtas = w[talal[0]]["start"]
V, BE, KI = a.valtas, 0.25, 0.75
rest = L - V

def hossz(p):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p], capture_output=True, text=True).stdout)
def lufs(p, t0, d):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-ss", str(t0), "-t", str(d), "-i", p, "-af", "ebur128=framelog=quiet", "-f", "null", "-"], capture_output=True, text=True)
    return float([l for l in r.stderr.splitlines() if l.strip().startswith("I:")][-1].split()[1])

if hossz(SZ) - a.szomoru_kezdet < V + KI: sys.exit(f"a szomorú zene rövidebb a fordulópontnál ({V:.1f} s + {KI} s)")
sr = 22050   # onset-görbe: ugyanaz a spektrális fluxus, mint a zene_illeszt.py-ban
x = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", GY, "-ac", "1", "-ar", str(sr), "-f", "s16le", "-"], capture_output=True).stdout, np.int16) / 32768
hop = 220; n = len(x) // hop; dur = len(x) / sr
X = np.abs(np.fft.rfft(np.lib.stride_tricks.sliding_window_view(x, 1024)[::hop][:n] * np.hanning(1024), axis=1))
fl = np.r_[0, np.maximum(0, np.diff(np.log1p(X * 10), axis=0)).sum(1)]
hi = dur - rest   # a legkésőbbi indítás, amikor a szám még kitart a videó végéig
if hi < BE: sys.exit(f"a gyors zene ({dur:.1f} s) rövidebb a fordulópont utáni résznél ({rest:.1f} s): válassz hosszabbat")
lo = max(BE, hi - 8)   # a vége felé: így a szám természetes vége a videó végén cseng le
i0, i1 = int(lo * 100), int(hi * 100) + 1
ON = (i0 + int(np.argmax(fl[i0:i1]))) / 100

g1 = -20 - lufs(SZ, a.szomoru_kezdet, V + KI) + a.szomoru_db
g2 = -20 - lufs(GY, ON - BE, rest + BE)
os.makedirs(os.path.join(M, "_zene"), exist_ok=True); ki = os.path.join(M, "_zene", "zene_fordulo.wav")
fc = (f"[0:a]atrim={a.szomoru_kezdet}:{a.szomoru_kezdet + V + KI},asetpts=PTS-STARTPTS,aresample=48000,volume={g1:.2f}dB,"
      f"afade=t=in:d=1,afade=t=out:st={V:.3f}:d={KI}[a];"
      f"[1:a]atrim={ON - BE:.3f}:{ON + rest:.3f},asetpts=PTS-STARTPTS,aresample=48000,volume={g2:.2f}dB,afade=t=in:d={BE},"
      f"adelay={int(round((V - BE) * 1000))}:all=1[b];[a][b]amix=inputs=2:duration=longest:normalize=0,atrim=0:{L:.3f}[o]")
subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", SZ, "-i", GY, "-filter_complex", fc, "-map", "[o]", "-ac", "2", ki], check=True)
assert abs(hossz(ki) - L) < 0.1, f"a kevert zene hossza ({hossz(ki):.2f}) nem a videóé ({L:.2f})"
json.dump({"mod": "FORDULÓ", "szomoru": os.path.basename(SZ), "szomoru_kezdet": a.szomoru_kezdet, "gyors": os.path.basename(GY),
           "valtas_vagott_ido": round(V, 3), "gyors_hanginditas": ON, "erosites_db": [round(g1, 1), round(g2, 1)]},
          open(os.path.join(M, "_zene", "fordulo.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(f"FORDULÓ: váltás {V:.2f} s-nál, a gyors szám {ON:.2f} s-os hangindítása oda (erősség {fl[int(ON*100)]:.1f}, "
      f"sáv-max {fl[i0:i1].max():.1f}); erősítés {g1:+.1f} / {g2:+.1f} dB\n-> hang.py … --zene \"{ki}\" --zene-kezdet 0")
