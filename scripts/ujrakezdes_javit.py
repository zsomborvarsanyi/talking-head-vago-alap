"""Hosszú „szóba” vont rejtett újrakezdés AUTOMATIKUS javítása (2026-11-26, INTV_26_11_11): a whisper a „A ház másik végében
pedig… [letakarás, 3-2-1] A ház másik végében pedig a hálószoba” részt egyetlen 4,18 s-os „a” szóba vonta. A
rejtett_ismetles.py GYANÚS-nak jelölte, de a javítást (darabos újraátírás, a szóidők áttétele az UTOLSÓ felmondásra) kézzel
kellett megcsinálni.

Használat:  python -I ujrakezdes_javit.py <mappa> [--min-hossz 1.5] [--szaraz]
Minden ≥ --min-hossz hosszú szónál, amelynek belsejében ≥ 0,3 s csend után új beszéd-csomó van: a csend utáni részt
(+ a következő 3 szó) prompt nélkül újraírja (large-v3-turbo, szóidőkkel). Ha a következő megtartott szó benne van, a hosszú
szót a csomó SZAVAIRA cseréli (a jó, utolsó felmondás idejével); az eredeti `szavak_ujrakezdes_elott.json`-ba kerül.
Ha a csere előtti szavak ugyanazt mondják (az első felmondás), kihúzási javaslatot ír. Kimenet: ujrakezdes.md (+ konzol).
Kapcsoló az elokeszit.py-ban: markak.json "_alap"."ujrakezdes_javit": true.
"""
import argparse, json, os, re, sys, wave
import numpy as np
sys.stdout.reconfigure(encoding="utf-8"); sys.stderr.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from kozos import ut
ap = argparse.ArgumentParser(); ap.add_argument("mappa"); ap.add_argument("--min-hossz", type=float, default=1.5)
ap.add_argument("--szaraz", action="store_true"); a = ap.parse_args(); M = a.mappa
SZ = os.path.join(M, "szavak.json"); szavak = json.load(open(SZ, encoding="utf-8"))
w_ = wave.open(os.path.join(M, "hang.wav")); sr = w_.getframerate()
hang = np.frombuffer(w_.readframes(w_.getnframes()), np.int16).astype(np.float32) / 32768
n = lambda s: re.sub(r"[^\wáéíóöőúüű]", "", s.lower())
def db(t0, t1):
    s = hang[int(t0 * sr):int(t1 * sr)]
    return 20 * np.log10(np.sqrt((s ** 2).mean()) + 1e-9) if len(s) else -99

def utolso_csomo(w):
    """A szó belsejében az utolsó ≥ 0,3 s csend utáni beszéd kezdete (vagy None)."""
    t = np.arange(w["start"], w["end"], 0.05); e = np.array([db(x, x + 0.05) for x in t])
    if not len(e): return None
    kuszob = max(-45.0, e.max() - 28)
    csend = e < kuszob; utolso = None; i = 0
    while i < len(t):
        if csend[i]:
            j = i
            while j < len(t) and csend[j]: j += 1
            if (j - i) * 0.05 >= 0.3 and j < len(t): utolso = t[j]
            i = j
        else: i += 1
    return utolso if utolso is not None and utolso - w["start"] >= 0.4 else None

modell = None; jav = []; nap = ["# Rejtett újrakezdés – automatikus javítás", ""]
i = 0
while i < len(szavak):
    w = szavak[i]
    if w["end"] - w["start"] < a.min_hossz: i += 1; continue
    ts = utolso_csomo(w)
    if ts is None: i += 1; continue
    kov = szavak[i + 1:i + 4]
    vege = (kov[-1]["end"] if kov else w["end"]) + 0.3
    if modell is None:
        from faster_whisper import WhisperModel
        modell = WhisperModel(os.path.join(ut("whisper_modellek"), "large-v3-turbo"), device="cpu", compute_type="int8", cpu_threads=4)
    seg, _ = modell.transcribe(hang[int((ts - 0.1) * sr):int(vege * sr)], language="hu", word_timestamps=True, condition_on_previous_text=False)
    uj = [{"w": x.word.strip(), "start": round(ts - 0.1 + x.start, 3), "end": round(ts - 0.1 + x.end, 3)} for g in seg for x in g.words]
    hol = next((k for k, x in enumerate(uj) if kov and n(x["w"]) == n(kov[0]["w"])), None)
    if not hol:
        nap.append(f"- **nem javítva** `{w['start']:.2f}–{w['end']:.2f}` „{w['w']}”: az újraátírás ({' '.join(x['w'] for x in uj)}) nem illeszthető"); i += 1; continue
    csere = uj[:hol]
    csere[-1]["end"] = min(csere[-1]["end"], kov[0]["start"])
    for x in csere: x.update({k: v for k, v in w.items() if k not in ("w", "start", "end")}); x["p"] = 0.95
    # az első felmondás: a csere előtti szavak, amelyek ugyanazzal kezdődnek
    elso = [x["w"] for x in csere]; ki_t0 = None
    for j in range(i - 1, max(-1, i - 3 * len(elso) - 3), -1):
        if n(szavak[j]["w"]) == n(elso[0]) and [n(x["w"]) for x in szavak[j:j + len(elso) - 1]] == [n(x) for x in elso[:len(elso) - 1]][:i - j]:
            ki_t0 = szavak[j]["start"]; break
    nap.append(f"- **javítva** `{w['start']:.2f}–{w['end']:.2f}` „{w['w']}” → {' '.join(f'{x['w']}@{x['start']:.2f}' for x in csere)}"
               + (f"; az első felmondás {ki_t0:.2f}-tól: kihúzási javaslat `{{\"t0\": {ki_t0 - 0.05:.2f}, \"t1\": {ts - 0.15:.2f}}}`" if ki_t0 is not None else ""))
    jav.append((i, csere)); i += 1
for i, csere in reversed(jav): szavak[i:i + 1] = csere
if jav and not a.szaraz:
    bk = os.path.join(M, "szavak_ujrakezdes_elott.json")
    if not os.path.exists(bk): os.replace(SZ, bk)
    json.dump(szavak, open(SZ, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
open(os.path.join(M, "ujrakezdes.md"), "w", encoding="utf-8").write("\n".join(nap + (["- nincs hosszú, belső csendes szó"] if len(nap) == 2 else [])) + "\n")
print("\n".join(nap[2:]) or "rejtett újrakezdés (hosszú szó): nincs")
