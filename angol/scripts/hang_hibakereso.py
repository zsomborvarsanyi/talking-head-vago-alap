"""Elharapott szó / dadogás / torz hangszakasz felismerő a KÉSZ angol hangon (mér és jelez, nem javít).
python -I -X utf8 hang_hibakereso.py <hang.wav> <angol szöveg | szöveg.txt | angol.json> [--nyers <videómappa>] [--json ki.json]
Kimenet: gyanús helyek listája (idő, ok, érték). Kapu: kilép 1-gyel, ha van ERŐS jelzés.
Mit mér (10 kézzel megítélt videón kalibrálva; a küszöbök új anyagon újramérendők):
 ISMETLES  50 ms-os hangdarab ismétlődése 60-250 ms-en belül (NCC >= .88 erős): a wsola-dadogás jele (05 31,62 s)
 NYUJT_SOR --nyers esetén: 4+ egymás utáni szó, amelynek a nyers/kész hossz-aránya >= 1,5 (összenyomott szakasz; 04, 05)
 SZOVEG_ELTERES a Whisper szöveg eltér a szándékolttól; 4+ hely erős (05)
 ASR_P     szó p < .3 (gyenge)
Mért, de NEM választ szét (csak a kalibrációs fájlban): F0-ugrás/recsegés, ms/szótag, hirtelen szóvég, mel-hasonlóság.
Ismert vakfolt: a nyers klón hibás kérdő záró szava (06 \"down?\" 9,1-9,3 s) NEM jelez: ott fül kell."""
import difflib, json, os, re, subprocess, sys
import numpy as np
ITT = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, ITT)
from szajterkep import szotar
SR = 24000
KUSZOB = dict(ncc=.80, ncc_eros=.88, mel=.97, oktav=1.6, fry=80, vag_db=30, nyujt_gyors=1.5, nyujt_sor=4, szoveg_elteres=4)

def hang(f, sr):
    return np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", f, "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"], capture_output=True, check=True).stdout, np.float32).copy()

def norm(w): return re.sub(r"[^a-z0-9']", "", w.lower().replace("’", "'"))

def asr(f):
    c = f + ".hk_asr.json"
    if os.path.exists(c) and os.path.getmtime(c) >= os.path.getmtime(f): return json.load(open(c, encoding="utf-8"))
    from faster_whisper import WhisperModel
    w = WhisperModel("large-v3-turbo", device="cpu", compute_type="int8", cpu_threads=4)
    segs, _ = w.transcribe(f, language="en", word_timestamps=True, condition_on_previous_text=False, beam_size=5)
    sz = [dict(w=x.word.strip(), s=round(float(x.start), 3), e=round(float(x.end), 3), p=round(float(x.probability), 3)) for s in segs for x in s.words]
    json.dump(sz, open(c, "w", encoding="utf-8"), ensure_ascii=False, indent=0); return sz

def f0_ugrasok(x, sr=SR):
    """Praat F0 (10 ms), oktávugrás: >=1,6x két hangos keret közt, MINDKÉT oldalon legalább 3 stabil keret (+-15%) -> nem 1 keretes mérési tévedés"""
    import parselmouth
    p = parselmouth.Sound(x.astype(np.float64), sr).to_pitch_ac(time_step=.01, pitch_floor=70, pitch_ceiling=400, octave_jump_cost=.5); f = p.selected_array["frequency"]; t = p.xs()
    st = lambda a: len(a) >= 3 and all(v > 0 for v in a) and max(a) / min(a) < 1.15; ug = []
    for i in range(3, len(f) - 3):
        if f[i] and f[i + 1] and max(f[i], f[i + 1]) / min(f[i], f[i + 1]) > KUSZOB["oktav"] and st(f[i - 2:i + 1]) and st(f[i + 1:i + 4]): ug.append((round(float(t[i]), 2), round(float(f[i])), round(float(f[i + 1]))))
    fry = []; i = 0
    while i < len(f):
        if 0 < f[i] < KUSZOB["fry"]:
            j = i
            while j < len(f) and 0 < f[j] < KUSZOB["fry"]: j += 1
            if j - i >= 2: fry.append((round(float(t[i]), 2), round(float(f[i]))))
            i = j
        else: i += 1
    return ug, fry, t, f

def ncc_ismetles(x, sr=16000):
    x = x.astype(np.float64); w = int(.05 * sr); E = np.concatenate([[0], np.cumsum(x * x)]); ts = np.arange(int(.2 * sr), len(x) - int(.3 * sr), int(.025 * sr))
    rms = np.sqrt((E[ts + w] - E[ts]) / w); best = np.zeros(len(ts)); bl = np.zeros(len(ts))
    for lag in range(int(.06 * sr), int(.25 * sr), 16):
        cs = np.concatenate([[0], np.cumsum(x[lag:] * x[:-lag])]); ok = ts - lag >= 0; i = ts[ok]
        num = cs[i - lag + w] - cs[i - lag]; eb = E[i - lag + w] - E[i - lag]; den = np.sqrt((E[i + w] - E[i]) * eb) + 1e-9; c = np.where(eb > w * 1e-4, num / den, 0)   # a visszanézett ablak is hangos legyen
        m = c > best[ok]; b = best[ok]; l = bl[ok]; b[m] = c[m]; l[m] = lag; best[ok] = b; bl[ok] = l
    return [(round(float(t / sr), 2), round(float(b), 2), round(float(l / sr), 3)) for t, b, l, r in zip(ts, best, bl, rms) if r >= .01 and b > KUSZOB["ncc"]]

def mel_ismetles(x, sr=SR):
    y = np.interp(np.arange(0, len(x), 1.5), np.arange(len(x)), x); w = np.hanning(400)
    S = np.abs(np.fft.rfft(np.array([y[i:i + 400] * w for i in range(0, len(y) - 400, 160)]), 512)) ** 2
    M = np.log(S[:, :200] + 1e-8); M -= M.mean(1, keepdims=True); L = 8; W = np.stack([M[i:i + L].ravel() for i in range(len(M) - L)]); nr = np.linalg.norm(W, axis=1)
    hit = {}
    for d in range(3, 40):
        c = (W[:-d] * W[d:]).sum(1) / (nr[:-d] * nr[d:] + 1e-9)
        for i in np.flatnonzero((c > KUSZOB["mel"]) & (nr[:-d] > 1)): hit.setdefault(int(i), (round(float(c[i]), 3), d))
    return [(round(i / 100, 2), c, d / 100) for i, (c, d) in sorted(hit.items())]

def vag_vegek(x, sr=SR):
    h = int(.005 * sr); L = 20 * np.log10(np.array([np.sqrt((x[i:i + h] ** 2).mean()) for i in range(0, len(x) - h, h)]) + 1e-6); csucs = np.percentile(L, 95); r = []
    for i in range(3, len(L) - 4):
        if L[i - 2] >= csucs - 25 and L[i - 2] - L[i + 1:i + 4].min() >= KUSZOB["vag_db"] and L[i - 2] - L[i - 1] < 12: r.append((round(i * .005, 3), round(float(L[i - 2] - L[i + 1:i + 4].min()))))
    return r

def nyers_szavak(m):
    """a videómappa angol.json bekezdései sorrendjében a nyers (generált) hang Whisper-szavai: [(norm szó, s, e)] a nyers saját idejében"""
    c = json.load(open(os.path.join(m, "angol.json"), encoding="utf-8"))["bekezdesek"]; r = []
    for b in c:
        f = os.path.join(m, "angol_hang", b["nev"] + ".wav.whisper.json")
        if os.path.exists(f): r += [(norm(q["w"]), q["s"], q["e"]) for q in json.load(open(f, encoding="utf-8")) if norm(q["w"])]
    return r

def merj(wav, szoveg, nyers=None):
    D = szotar(); W = [dict(q, n=norm(q["w"])) for q in asr(wav)]; W = [q for q in W if q["n"]]
    for q in W: q["szotag"] = D.get(q["n"]) or max(1, len(re.findall(r"[aeiouy]+", q["n"]))); q["ms_szotag"] = round(1000 * (q["e"] - q["s"]) / q["szotag"])
    sm = difflib.SequenceMatcher(None, [norm(w) for w in szoveg.split() if norm(w)], [q["n"] for q in W], autojunk=False); kim = []
    for op, a0, a1, b0, b1 in sm.get_opcodes():
        if op != "equal": kim.append(dict(op=op, szo=" ".join(szoveg.split()[a0:a1]), t=W[min(b0, len(W) - 1)]["s"] if W else 0))
    if nyers:
        R = nyers_szavak(nyers); sm2 = difflib.SequenceMatcher(None, [r[0] for r in R], [q["n"] for q in W], autojunk=False); par = {}
        for blk in sm2.get_matching_blocks():
            for k in range(blk.size): par[blk.b + k] = R[blk.a + k]
        for i, q in enumerate(W):
            j = [par.get(k) for k in (i - 1, i, i + 1)]
            if all(j): q["nyujt"] = round(((j[2][2] - j[0][1]) / max(1e-3, W[i + 1]["e"] - W[i - 1]["s"])), 2)   # >1: a nyers hosszabb volt, tehát GYORSÍTVA; <1: nyújtva
    x = hang(wav, SR); ug, fry, _, _ = f0_ugrasok(x)
    return dict(szavak=W, kimaradt=kim, f0_ugras=ug, fry=fry, ncc=ncc_ismetles(hang(wav, 16000)), mel=mel_ismetles(x), vag=vag_vegek(x), hossz=round(len(x) / SR, 2))

def jelez(m):
    """(t, tipus, ertek, ero); ero 2 = ERŐS (a K1220_EN kalibráción 3 rossz/3, jó 0/7), 1 = gyenge (tájékoztató, a jó videókon is előfordul).
    ERŐS: ISMETLES (NCC >= .88), NYUJT_SOR (4+ egymás utáni szó >= 1,5x gyorsítva), SZOVEG_ELTERES 4+ szó. A többi mért jelölt (F0-ugrás, ms/szótag, p, hirtelen vég) nem választott szét, csak gyenge."""
    e = []; W = m["szavak"]
    for q in W:
        if q["p"] < .3 and q["s"] > .1: e.append((q["s"], "ASR_P", f"{q['w']} p={q['p']}", 1))
    e += [(k["t"], "SZOVEG_ELTERES", f"{k['op']}: {k['szo']}", 1) for k in m["kimaradt"]]
    if len(m["kimaradt"]) >= KUSZOB["szoveg_elteres"]: e.append((m["kimaradt"][0]["t"], "SZOVEG_ELTERES_SOK", f"{len(m['kimaradt'])} helyen eltér", 2))
    for t, c, lag in m["ncc"]:
        e.append((t, "ISMETLES", f"NCC {c}, {lag} s", 2 if c >= KUSZOB["ncc_eros"] else 1))
    fut = 0
    for i, q in enumerate(W):
        fut = fut + 1 if (q.get("nyujt") or 0) >= KUSZOB["nyujt_gyors"] else 0
        if fut == KUSZOB["nyujt_sor"]: e.append((W[i - fut + 1]["s"], "NYUJT_SOR", f"{fut}+ szó egymás után >= {KUSZOB['nyujt_gyors']}x gyorsítva ({W[i-fut+1]['w']} ... {q['w']}), csak --nyers-rel", 2))
    return sorted(e)

if __name__ == "__main__":
    a = sys.argv[1:]; ny = a.pop(a.index("--nyers") + 1) if "--nyers" in a else None
    if ny: a.remove("--nyers")
    js = a.pop(a.index("--json") + 1) if "--json" in a else None
    if js: a.remove("--json")
    s = a[1]
    if s.endswith(".json"): s = " ".join(b["szoveg"] for b in json.load(open(s, encoding="utf-8"))["bekezdesek"])
    elif os.path.exists(s): s = open(s, encoding="utf-8").read()
    m = merj(a[0], s, ny); j = jelez(m)
    if js: json.dump(m, open(js, "w", encoding="utf-8"), ensure_ascii=False)
    for t, k, v, er in j: print(f"{t:7.2f} s  {'ERŐS' if er > 1 else 'gyenge':6s} {k:14s} {v}")
    print(f"{len(j)} jelzés, ebből erős {sum(q[3] > 1 for q in j)} ({m['hossz']} s)"); sys.exit(1 if any(q[3] > 1 for q in j) else 0)
