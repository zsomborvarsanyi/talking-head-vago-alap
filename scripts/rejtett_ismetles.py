"""Rejtett újrakezdések keresése (2026-11-09, STB_proba): a whisper a gyors újrakezdést („Hagyd, hogy az apró problémák |
Hagyd, hogy az apró problémák apró problémák…”) egyetlen 2,3 s-os „problémák” szóba vonta, és az egész szegmens újraátírása
SEM találta meg. Csak a gyanús szó SZŰK környékének külön átírása hozza elő.

Használat:  python rejtett_ismetles.py <videomappa> [--min-hossz 0.9] [--forras szavak.json]
Minden szó, ami hosszabb, mint --min-hossz (alap 0,9 s), vagy a belsejében ≥ 0,08 s csend van: a szó eleje-1,0 s .. vége+0,3 s
külön átírva; ha a kivágásban több szó van, mint amennyi a szavak.json-ban ugyanott, vagy ugyanaz a szósor kétszer: GYANÚS.
Kimenet: a konzolra + <mappa>/rejtett_ismetles.md. A gyanús helyeket a kihúzási javaslatba (dontesek.json) kell felvenni,
a megtartott szavak idejét a jó (utolsó) felmondásra téve.
"""
import argparse, json, os, re, subprocess, sys, wave
import numpy as np
sys.stdout.reconfigure(encoding="utf-8"); sys.stderr.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from kozos import ut, kulcs as _kulcs
ap = argparse.ArgumentParser(); ap.add_argument("mappa"); ap.add_argument("--min-hossz", type=float, default=0.9)
ap.add_argument("--forras", default="szavak.json")
a = ap.parse_args(); M = a.mappa
szavak = json.load(open(os.path.join(M, a.forras), encoding="utf-8"))
w_ = wave.open(os.path.join(M, "hang.wav")); sr = w_.getframerate()
hang = np.frombuffer(w_.readframes(w_.getnframes()), np.int16).astype(np.float32)
def db(t0, t1):
    s = hang[int(t0 * sr):int(t1 * sr)]
    return 20 * np.log10(np.sqrt((s ** 2).mean()) + 1) - 90 if len(s) else -99
def belso_csend(w):
    t = w["start"] + 0.05
    while t < w["end"] - 0.1:
        if db(t, t + 0.08) < -28: return True
        t += 0.04
    return False
n = lambda s: re.sub(r"[^\wáéíóöőúüű]", "", s.lower())
from faster_whisper import WhisperModel
m = WhisperModel(os.path.join(ut("whisper_modellek"), "large-v3-turbo"), compute_type="int8")
tmp = os.path.join(M, "_rejtett.wav"); ki = ["# Rejtett újrakezdések", ""]; gyanus = 0
for i, w in enumerate(szavak):
    hossz = w["end"] - w["start"]
    if hossz < a.min_hossz and not (hossz > 0.5 and belso_csend(w)): continue
    t0, t1 = max(0, w["start"] - 1.0), w["end"] + 0.3
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t0:.3f}", "-t", f"{t1 - t0:.3f}", "-i", os.path.join(M, "hang.wav"), tmp])
    s, _ = m.transcribe(tmp, language="hu", word_timestamps=True, vad_filter=False)
    uj = [(x.word.strip(), t0 + x.start) for seg in s for x in seg.words]
    regi = [x["w"] for x in szavak if t0 <= (x["start"] + x["end"]) / 2 < t1]
    un = [n(x) for x, _ in uj]
    dupla = any(un[k:k + 2] == un[j:j + 2] and un[k] for k in range(len(un)) for j in range(k + 2, len(un)))
    jel = "GYANÚS" if len(uj) > len(regi) or dupla else "rendben"
    if jel == "GYANÚS": gyanus += 1
    sor = (f"- **{jel}** `{w['start']:.2f}–{w['end']:.2f}` „{w['w']}” ({hossz:.2f} s): szavak.json: {' '.join(regi)}  \n"
           f"  külön átírva: {' '.join(f'{x}@{t:.2f}' for x, t in uj)}")
    print(sor); ki.append(sor)
if os.path.exists(tmp): os.remove(tmp)
ki += ["", f"Gyanús: {gyanus}"]; open(os.path.join(M, "rejtett_ismetles.md"), "w", encoding="utf-8").write("\n".join(ki))
print(f"\nGyanús hely: {gyanus} -> {os.path.join(M, 'rejtett_ismetles.md')}")
