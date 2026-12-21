"""Zenekönyvtár elemzése a választáshoz: tempó (BPM, onset-autokorreláció), átlagos hangerő, ütősség. Token nélkül fut.

Használat:  python zene_elemzes.py [mappa=config: zene] [--min-hossz 40]
Kiírja: BPM, hangerő, ütősség, hossz, fájlnév — ütősség szerint csökkenőben. Ökölszabály (2026-11-06):
  pörgős talking head: 120–135 BPM, ütősség > 12 (a 117 BPM / 9 „Inspiring Corporate” túl lágy volt; bevált: Quick Cut Hype Loop 129/12,5).
  A zene legyen legalább olyan hosszú, mint a videó (különben hurkolni kell). Openverse CC BY zenénél szerző a leírásba (ZENEK_OPENVERSE.md).
"""
import os, subprocess, sys
import numpy as np
sys.stdout.reconfigure(encoding="utf-8"); sys.stderr.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from kozos import ut, kulcs as _kulcs
D = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else ut("zene")   # 2026-11-09: configból
minh = float(sys.argv[sys.argv.index("--min-hossz") + 1]) if "--min-hossz" in sys.argv else 0

def hossz(f):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f], capture_output=True, text=True)
    try: return float(r.stdout.strip())
    except ValueError: return 0.0
def elemez(f):
    r = subprocess.run(["ffmpeg", "-v", "error", "-ss", "15", "-t", "45", "-i", f, "-ac", "1", "-ar", "11025", "-f", "f32le", "-"], capture_output=True)
    x = np.frombuffer(r.stdout, np.float32)
    if len(x) < 11025 * 10: return None
    h = 256; n = len(x) // h; e = np.sqrt((x[:n * h].reshape(n, h) ** 2).mean(1)); le = np.log(e + 1e-6)
    on = np.maximum(0, np.diff(le)); onc = on - on.mean()
    ac = np.correlate(onc, onc, "full")[len(onc) - 1:]; fps = 11025 / h
    bpm = 60 * fps / np.maximum(np.arange(len(ac)), 1); ok = (bpm > 70) & (bpm < 180)
    return round(float(bpm[ok][np.argmax(ac[ok])])), round(float(20 * np.log10(e.mean() + 1e-9)), 1), round(float(on.mean() * 100), 2)

sorok = []
for f in sorted(os.listdir(D)):
    if not f.lower().endswith((".mp3", ".wav", ".m4a")): continue
    p = os.path.join(D, f); hh = hossz(p)
    if hh < minh: continue
    r = elemez(p)
    if r: sorok.append((r[2], r[0], r[1], hh, f))
for ut, bpm, hv, hh, f in sorted(sorok, reverse=True):
    print(f"ütősség {ut:>5}  {bpm:>4} BPM  {hv:>6} dB  {hh:>5.0f} s  {f}")
