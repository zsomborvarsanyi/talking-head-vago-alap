"""Átirat nélküli rövid hangos szakaszok automatikus pótlása (2026-12-05, MZB_26_12_07).

A felhasználó: „az energiatérképből meg a szóillesztésből meg kellett volna tudni mondani, hogy ott van egy újrakezdés”.
Fejfordítás után gyorsan újrakezdett „Én is így voltam vele” (1,0 s) kimaradt a whisper átiratából, a régi lefedettség-jelzés
csak az 1,2 s feletti szakaszt mutatta. Ez a szkript minden ≥ MIN_S hosszú, szó nélküli hangos szakaszt prompt nélkül,
külön átír (large-v3-turbo), a szavakat beszúrja a szavak.json-ba ("potolt": true; eredeti: szavak_lefedes_elott.json),
és lefedes.md-be írja: ez szinte mindig egy újrakezdés UTOLSÓ (jó) felmondása → a kihúzás az ELŐZŐ felmondásra kerüljön.

Használat: python -I lefedes_potol.py <mappa> [--min 0.5] [--proba]   (--proba: csak kiírja, nem ír a szavak.json-ba)
"""
import argparse, json, os, shutil, sys, wave
import numpy as np
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kozos import ut

ap = argparse.ArgumentParser(); ap.add_argument("mappa"); ap.add_argument("--min", type=float, default=0.5)
ap.add_argument("--proba", action="store_true"); a = ap.parse_args()
M = a.mappa; SZ = os.path.join(M, "szavak.json")
szavak = json.load(open(SZ, encoding="utf-8"))
with wave.open(os.path.join(M, "hang.wav")) as wf:
    sr = wf.getframerate(); x = np.frombuffer(wf.readframes(wf.getnframes()), np.int16).astype(np.float32) / 32768


def lefedetlen(szavak, min_s):
    """Ugyanaz a mérés, mint az elokeszit.py lefedettség-jelzése (50 ms RMS, küszöb: p95 − 15 dB, min. −38 dB)."""
    w = int(sr * 0.05); db = 20 * np.log10(np.sqrt((x[:len(x) // w * w].reshape(-1, w) ** 2).mean(1)) + 1e-9)
    fel = db > max(-38.0, float(np.percentile(db, 95)) - 15)
    fed = np.zeros(len(db), bool)
    for s in szavak: fed[int(s["start"] / 0.05):int(s["end"] / 0.05) + 1] = True
    ures, k = [], None
    for i, ki in enumerate(list(fel & ~fed) + [False]):
        if ki and k is None: k = i
        if not ki and k is not None:
            if (i - k) * 0.05 >= 0.2: ures.append([k * 0.05, i * 0.05])
            k = None
    ossz = []
    for a_, b_ in ures:
        if ossz and a_ - ossz[-1][1] < 0.3: ossz[-1][1] = b_
        else: ossz.append([a_, b_])
    return [(a_, b_) for a_, b_ in ossz if b_ - a_ >= min_s]


szak = lefedetlen(szavak, a.min)
sor = ["# Átirat nélküli hangos szakaszok (lefedes_potol.py)", ""]
uj = []
if szak:
    from faster_whisper import WhisperModel
    m = WhisperModel(os.path.join(ut("whisper_modellek"), "large-v3-turbo"), device="cpu", compute_type="int8", cpu_threads=2)
    for t0, t1 in szak:
        k0 = max(0.0, t0 - 0.15); k1 = t1 + 0.15
        seg, _ = m.transcribe(x[int(k0 * sr):int(k1 * sr)], language="hu", word_timestamps=True, beam_size=5,
                              condition_on_previous_text=False)      # prompt nélkül (buktatok/atirat.md 11-23)
        ws = [{"w": w.word.strip(), "start": round(k0 + w.start, 3), "end": round(k0 + w.end, 3), "p": round(w.probability, 3),
               "potolt": True} for s in seg for w in s.words if w.word.strip()]
        # csak ami a lefedetlen szakaszba esik (a szélén a szomszéd, már meglévő szót ne duplázzuk)
        ws = [w for w in ws if (w["start"] + w["end"]) / 2 >= t0 - 0.05 and (w["start"] + w["end"]) / 2 <= t1 + 0.05]
        uj += ws
        sor.append(f"- `{t0:.2f}–{t1:.2f}` ({t1 - t0:.1f} s): " + (" ".join(w["w"] for w in ws) or "(nem érthető szöveg)")
                   + " → valószínű újrakezdés: ha ez az utolsó felmondás, az ELŐZŐT húzd ki")
else:
    sor.append("- nincs")
open(os.path.join(M, "lefedes.md"), "w", encoding="utf-8").write("\n".join(sor) + "\n")
if uj and not a.proba:
    if not os.path.exists(os.path.join(M, "szavak_lefedes_elott.json")): shutil.copy(SZ, os.path.join(M, "szavak_lefedes_elott.json"))
    json.dump(sorted(szavak + uj, key=lambda w: w["start"]), open(SZ, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(f"átirat nélküli hangos szakasz: {len(szak)}, pótolt szó: {len(uj)}" + (" (próba, nem írva)" if a.proba else ""))
for s in sor[2:]: print(s)

# önellenőrzés: pótlás után nem maradhat ugyanilyen lefedetlen szakasz, amihez szót találtunk
if uj and not a.proba:
    maradt = [s for s in lefedetlen(sorted(szavak + uj, key=lambda w: w["start"]), a.min)
              if any(w["start"] < s[1] and w["end"] > s[0] for w in uj)]
    if maradt: print(f"  [!] pótlás után is lefedetlen: {maradt} → nézd meg kézzel")
