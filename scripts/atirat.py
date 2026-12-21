"""Nyers felvétel -> szószintű átirat (faster-whisper), újrakezdés-jelöléssel.

Használat:
    python atirat.py <video.mp4> <kimeneti_mappa> [--modell large-v3-turbo] [--szal 6]

Kimenet a mappában:
    hang.wav          16 kHz mono (a vágáshoz is ezt használjuk)
    szavak.json       minden szó: start, end, valószínűség, szegmens-index
    szegmensek.json   mondatszerű szegmensek
    atirat.md         olvasható, időbélyeges szöveg; [?] = bizonytalan szó,
                      >> ISMÉTLÉS? = a szegmens hasonlít egy korábbira (újrakezdés gyanú)
A szkript az eredményt szegmensenként azonnal lemezre írja, így megszakadáskor a kész rész megmarad.
"""
import argparse, difflib, json, os, subprocess, sys, time
sys.stdout.reconfigure(encoding="utf-8"); sys.stderr.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from kozos import ut, kulcs as _kulcs

ap = argparse.ArgumentParser()
ap.add_argument("video")
ap.add_argument("ki")
ap.add_argument("--modell", default="large-v3-turbo")
ap.add_argument("--tartalek", default="medium", help="ha a fő modell nem fér a RAM-ba")
ap.add_argument("--szal", type=int, default=None)   # nélküle 6, vagy eroforras=auto
ap.add_argument("--bizonytalan", type=float, default=0.5, help="e valószínűség alatt [?]")
ap.add_argument("--hasonlo", type=float, default=0.6, help="ismétlés-gyanú küszöb")
a = ap.parse_args()
if a.szal is None:   # 2026-11-26: gépenkénti erőforrás-elosztó (kapcsoló nélkül a régi 6)
    from eroforras import szal as _esz; a.szal = _esz("whisper", None, 6)

os.makedirs(a.ki, exist_ok=True)
wav = os.path.join(a.ki, "hang.wav")
if not os.path.exists(wav):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", a.video, "-vn", "-ac", "1", "-ar", "16000", wav], check=True)

from faster_whisper import WhisperModel

# Windows-on a HF-gyorsítótár symlinkje jogosultsági hibát ad (WinError 1314), ezért a modellek sima mappában vannak:
#   snapshot_download('mobiuslabsgmbh/faster-whisper-large-v3-turbo', local_dir=MODELLEK/'large-v3-turbo')
MODELLEK = ut("whisper_modellek")   # 2026-11-09: configból

def betolt(nev):
    helyi = os.path.join(MODELLEK, nev)
    if os.path.isfile(os.path.join(helyi, "model.bin")):
        nev = helyi
    return WhisperModel(nev, device="cpu", compute_type="int8", cpu_threads=a.szal, num_workers=1)

t0 = time.time()
try:
    m = betolt(a.modell); hasznalt = a.modell
except Exception as e:  # MemoryError / RuntimeError a CTranslate2-ből
    print(f"[!] {a.modell} nem töltődött be ({e}); tartalék: {a.tartalek}", file=sys.stderr)
    m = betolt(a.tartalek); hasznalt = a.tartalek

segs, info = m.transcribe(
    wav, language="hu", vad_filter=True, word_timestamps=True, beam_size=5,
    condition_on_previous_text=False,  # újrakezdésnél ne „simítsa el” az ismétlést
    vad_parameters={"min_silence_duration_ms": 400},
)

szavak, szegm = [], []
def ment():
    json.dump(szavak, open(os.path.join(a.ki, "szavak.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    json.dump(szegm, open(os.path.join(a.ki, "szegmensek.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

for i, s in enumerate(segs):
    ws = [{"w": w.word.strip(), "start": round(w.start, 3), "end": round(w.end, 3),
           "p": round(w.probability, 3), "seg": i} for w in (s.words or [])]
    szavak.extend(ws)
    szegm.append({"i": i, "start": round(s.start, 3), "end": round(s.end, 3), "text": s.text.strip()})
    print(f"{s.start:7.2f}-{s.end:7.2f} {s.text.strip()}", flush=True)
    ment()

# újrakezdés-gyanú: a szegmens eleje hasonlít egy előző 3 szegmens valamelyikére
def norm(t):
    return "".join(c.lower() for c in t if c.isalnum() or c == " ").split()
for s in szegm:
    s["ismetles_ezzel"] = None
    a_ = norm(s["text"])
    for e in szegm[max(0, s["i"] - 3):s["i"]]:
        b_ = norm(e["text"])
        n = min(len(a_), len(b_), 6)
        if n >= 2 and difflib.SequenceMatcher(None, a_[:n], b_[:n]).ratio() >= a.hasonlo:
            s["ismetles_ezzel"] = e["i"]
ment()

def ts(x):
    return f"{int(x // 60):02d}:{x % 60:05.2f}"
sorok = [f"# Átirat – {os.path.basename(a.video)}", "",
         f"Modell: {hasznalt} int8 · nyelv: {info.language} · hossz: {info.duration:.1f} s · futás: {time.time() - t0:.0f} s",
         "Jelölés: `[?]` bizonytalan szó (p < %.2f), `>> ISMÉTLÉS? #n` újrakezdés gyanú (az n. szegmens újramondása)." % a.bizonytalan, ""]
for s in szegm:
    ws = [w for w in szavak if w["seg"] == s["i"]]
    szoveg = " ".join(w["w"] + ("[?]" if w["p"] < a.bizonytalan else "") for w in ws) or s["text"]
    jel = f"  >> ISMÉTLÉS? #{s['ismetles_ezzel']}" if s["ismetles_ezzel"] is not None else ""
    sorok.append(f"**#{s['i']}** `{ts(s['start'])}–{ts(s['end'])}` {szoveg}{jel}")
    sorok.append("")
# hosszú szünetek (a vágáshoz hasznos)
for x, y in zip(szavak, szavak[1:]):
    if y["start"] - x["end"] > 1.5:
        sorok.append(f"- szünet {ts(x['end'])}–{ts(y['start'])} ({y['start'] - x['end']:.1f} s)")
open(os.path.join(a.ki, "atirat.md"), "w", encoding="utf-8").write("\n".join(sorok) + "\n")
print(f"KÉSZ: {len(szegm)} szegmens, {len(szavak)} szó, modell={hasznalt}, {time.time() - t0:.0f} s")
