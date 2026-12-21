"""A vágott videó szövegének ellenőrzése a jóváhagyott szöveggel szemben (2026-11-23, STA_26_11_23, a felhasználó: a kész
videóban „az ülök kétszer szerepel, a javítófelületen csak egyszer volt”, és a „lásd azt, hogy | nem tudod” vágásnál „mintha
kétszer lenne hallható, plusz szünettel”).

Ok: a whisper a gyors újrakezdést („mert itt | mert itt ülök”) egyetlen hosszú szóba vonta, így a javítófelületen egy szó
látszott, a vágásba viszont mindkét felmondás hangja bekerült. Ezt csak a KÉSZ hang újraátírása fogja meg.

Használat:  python szoveg_ellenor.py <mappa> [--video vagott.mp4] [--szunet 0.30]
  A `vag.py` UTÁN, a render ELŐTT. Kimenet: konzol + <mappa>/szoveg_ellenor.md:
  - TÖBBLET: a vágott hangban hallott, a jóváhagyott szövegben nem szereplő szavak (ismétlés, bent maradt újrakezdés);
  - HIÁNY: a jóváhagyott szövegből hiányzó szavak (levágott szó);
  - SZÜNET: a vágott hangban maradt, --szunet-nél hosszabb csendek.
  Kilépési kód 1, ha TÖBBLET vagy HIÁNY van (a whisper apró eltéréseit – rag, egybeírás – nem számolja).
"""
import argparse, difflib, json, os, re, subprocess, sys
import numpy as np
sys.stdout.reconfigure(encoding="utf-8"); sys.stderr.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from kozos import ut

ap = argparse.ArgumentParser(); ap.add_argument("mappa"); ap.add_argument("--video", default="vagott.mp4")
ap.add_argument("--szunet", type=float, default=0.30)
a = ap.parse_args(); M = a.mappa
SR = 16000
b = subprocess.run(["ffmpeg", "-v", "error", "-i", os.path.join(M, a.video), "-vn", "-ac", "1", "-ar", str(SR), "-f", "s16le", "-"],
                   capture_output=True).stdout
H = np.frombuffer(b, np.int16).astype(np.float32) / 32768.0
vart = [w for w in json.load(open(os.path.join(M, "szavak_vagott.json"), encoding="utf-8"))]
norm = lambda s: re.sub(r"[^\wáéíóöőúüű]", "", s.lower())
from faster_whisper import WhisperModel
m = WhisperModel(os.path.join(ut("whisper_modellek"), "large-v3-turbo"), compute_type="int8")
seg, _ = m.transcribe(H, language="hu", word_timestamps=True, vad_filter=False, condition_on_previous_text=False)
hall = [(norm(w.word), w.start, w.end, w.word.strip()) for s in seg for w in s.words if norm(w.word)]
A = [norm(w["w"]) for w in vart]; B = [x[0] for x in hall]
sm = difflib.SequenceMatcher(a=A, b=B, autojunk=False)
ki = ["# Szövegellenőrzés (vágott hang ↔ jóváhagyott szöveg)", ""]; hibak = 0
hasonlo = lambda x, y: difflib.SequenceMatcher(a=x, b=y).ratio() > 0.7
for op, i1, i2, j1, j2 in sm.get_opcodes():
    if op == "equal": continue
    va = A[i1:i2]; hb = B[j1:j2]
    if op == "replace" and len(va) == len(hb) and all(hasonlo(x, y) for x, y in zip(va, hb)): continue   # rag/átírás
    if va and hb and hasonlo("".join(va), "".join(hb)) and abs(len(va) - len(hb)) <= 1: continue   # egybe/külön írás (úgyhogy ↔ úgy, hogy)
    t = hall[j1][1] if j1 < len(hall) else (vart[i1]["start"] if i1 < len(vart) else 0)
    ker = " ".join(x[3] for x in hall[max(0, j1 - 4):j2 + 4])
    if len(hb) > len(va):
        # többlet: ha a hallott többletszó a szomszédos szöveg ismétlése, az biztos hiba
        ism = any(x in A[max(0, i1 - 6):i2 + 6] for x in hb)
        ki.append(f"- **TÖBBLET{' (ISMÉTLÉS)' if ism else ''}** {t:.2f} s: hallott „{' '.join(x[3] for x in hall[j1:j2])}”, "
                  f"várt „{' '.join(vart[k]['w'] for k in range(i1, i2))}” · környezet: {ker}"); hibak += 1
    elif len(va) > len(hb):
        ki.append(f"- **HIÁNY** {t:.2f} s: várt „{' '.join(vart[k]['w'] for k in range(i1, i2))}”, hallott "
                  f"„{' '.join(x[3] for x in hall[j1:j2])}” · környezet: {ker}"); hibak += 1
    else:
        ki.append(f"- eltérés {t:.2f} s: várt „{' '.join(vart[k]['w'] for k in range(i1, i2))}”, hallott „{' '.join(x[3] for x in hall[j1:j2])}”")
# szünetek a vágott hangban (energia, 20 ms)
fr = int(.02 * SR); e = np.array([np.sqrt((H[i:i + fr] ** 2).mean()) for i in range(0, len(H) - fr, fr)])
db = 20 * np.log10(e + 1e-9); ref = np.percentile(db[db > -60], 70); cs = db < ref - 30
i = 0; sz = []
while i < len(cs):
    if cs[i]:
        j = i
        while j < len(cs) and cs[j]: j += 1
        if (j - i) * .02 >= a.szunet and i > 0 and j < len(cs): sz.append((i * .02, j * .02))
        i = j
    i += 1
for x, y in sz: ki.append(f"- SZÜNET {x:.2f}–{y:.2f} s ({y - x:.2f} s)")
ki += ["", f"Hibák (többlet/hiány): {hibak}; szünetek ≥ {a.szunet} s: {len(sz)}"]
open(os.path.join(M, "szoveg_ellenor.md"), "w", encoding="utf-8").write("\n".join(ki))
print("\n".join(ki))
sys.exit(1 if hibak else 0)
