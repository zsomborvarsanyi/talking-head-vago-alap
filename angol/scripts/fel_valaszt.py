"""Egy bekezdés két felvételéből a jobbik felek: a wav kivágása két szó közti legcsendesebb pontig/ponttól.
fel_valaszt.py <be.wav> <whisper.json> <szó, ami UTÁN vág> elso|masodik <ki.wav>"""
import json, re, subprocess, sys
import numpy as np
f, j, szo, fel, ki = sys.argv[1:]; SR = 24000
x = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", f, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout, np.float32)
w = json.load(open(j, encoding="utf-8")); n = lambda s: re.sub(r"[^a-z]", "", s.lower()); t = [i for i, q in enumerate(w) if n(q["w"]) == n(szo)]; assert len(t) == 1, (szo, t)
i = t[0]; a, b = w[i]["e"] - .12, w[i + 1]["s"] + .12; h = int(.02 * SR); r = range(int(a * SR), int(b * SR), h // 4)
k = min(r, key=lambda o: float((x[o:o + h] ** 2).mean())) + h // 2; db = 20 * np.log10(np.sqrt((x[k - h // 2:k + h // 2] ** 2).mean()) + 1e-6)
print(f"vágás {k / SR:.3f} s, szint {db:.0f} dB"); assert db < -38, "nincs valódi csend a két szó között"
y = x[:k] if fel == "elso" else x[k:]
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-", "-c:a", "pcm_s16le", ki], input=y.tobytes(), check=True)
