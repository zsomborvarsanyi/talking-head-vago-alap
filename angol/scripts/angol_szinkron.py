"""Az angol hang illesztése a száj mozgásához (a kép nem változik): python -I -X utf8 angol_szinkron.py <videómappa> [--csak-terv]
Előtte: szaj_kep.py (szaj_kep.npz), angol_hang.py (angol_hang/<név>.wav). Bemenet: angol.json bekezdesek[].frazisok[] {be, ki, szoveg}.
--csak-terv: csak mér, semmit nem ír felül.
1. a frázison belüli csend kivágva (a hang erejéből), 2. betűidők (wav2vec2-en), 3. dinamikus programozás: minden p/b/m a legközelebbi csukott
szájra, a lehető legkisebb helyi tempóváltással, 4. szakaszos nyújtás (WSOLA, hangmagasság marad), 5. kapu: csend és p/b/m-egyezés.
Kimenet: narracio.wav (48 kHz), szavak_vagott.json, szinkron.json."""
import json, os, re, subprocess, sys
sys.argv += ["--szalak", "6"]   # az igazit.py import közben olvassa
ITT = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [ITT, os.path.join(os.path.dirname(os.path.dirname(ITT)), "scripts")]
from igazit import viterbi
import numpy as np
from csend import csendek
SR, FPS, G = 24000, 30, 0.01                       # G: a DP időrácsa (s)
KOZELI, ZART, ELO = 150, 0.025, 0.033              # arcméret px; ajaknyílás/arc; a száj ennyivel a hang előtt csukódik (mérve)
RMIN, RMAX = 0.72, 1.40                            # helyi tempó a frázis átlagához képest
GYORS = 1.22
LASSU = 0.85                                       # ennél erősebb utólagos lassítás már hallatszik (felhasználói kifogás, 2026-12-07)

def wsola(x, be_t, ki_t, sr=SR):
    """x nyújtása úgy, hogy a be_t[i] bemeneti idő a ki_t[i] kimeneti időre essen (a kimenet 0-tól ki_t[-1]-ig)."""
    n, h, k = int(.032 * sr) // 2 * 2, int(.016 * sr), int(.008 * sr); N = int(ki_t[-1] * sr); w = np.hanning(n + 1)[:n]
    X = np.pad(x, (n + k, 2 * n + 2 * k)); y = np.zeros(N + 2 * n); s = np.zeros(N + 2 * n); elozo = None
    for o in range(0, N + h, h):
        c = int(np.interp(o / sr, ki_t, be_t) * sr) + k + n // 2      # a keret eleje X-ben (közép = o)
        c = min(max(c, k), len(X) - n - k - 1)
        if elozo is not None and elozo + h + n < len(X):
            ref = X[elozo + h:elozo + h + n]; kor = np.correlate(X[c - k:c + k + n], ref, "valid")
            e = np.sqrt(np.convolve(X[c - k:c + k + n] ** 2, np.ones(n), "valid") + 1e-6); c += int((kor / e).argmax()) - k
        y[o:o + n] += X[c:c + n] * w; s[o:o + n] += w; elozo = c
    return (y / np.maximum(s, 1e-3))[n // 2:n // 2 + N].astype(np.float32)

def levegot_ki(R, x):
    """A szavak KÖZTI levegővétel és zaj ki (a gépi hang ~0,3 s-os, -30 dB-es levegőt tesz a mondat elé; a csendmérő átengedi, de a képen
    ilyenkor beszél). A sziszegő/fúvó hang ráhagyása nagyobb, hogy a szó eleje és vége ne sérüljön."""
    H = "SFHCTXZ"; szavak = sorted({r[1] for r in R}); h = [[r for r in R if r[1] == k] for k in szavak]; L = [(0.0, h[0][0][2] - (.09 if h[0][0][0] in H else .05))]
    for u, v in zip(h, h[1:]): L.append((u[-1][3] + (.09 if u[-1][0] in H + "E" else .06), v[0][2] - (.08 if v[0][0] in H else .05)))
    L.append((h[-1][-1][3] + .16, len(x) / SR)); e = lambda a, b: 20 * np.log10(np.sqrt((x[int(a * SR):int(b * SR)] ** 2).mean()) + 1e-6)
    teljes = np.percentile([e(t, t + .02) for t in np.arange(0, len(x) / SR - .02, .02)], 90)
    for a, b in reversed([q for q in L if q[1] - q[0] > .03]):
        if a > 0 and e(a, b) > teljes - 10: continue      # hangos: ez beszéd, nem levegő
        ia, ib = int(a * SR), int(b * SR); v = min(240, ia, len(x) - ib)
        if v: r = np.linspace(0, 1, v, dtype=np.float32); x[ia - v:ia] = x[ia - v:ia] * (1 - r) + x[ib - v:ib] * r
        x = np.concatenate([x[:ia], x[ib:]]); R = [(r[0], r[1], r[2] - (b - a), r[3] - (b - a), r[4]) if r[2] >= b - .001 else r for r in R]
    return R, x

def terv(e, w, T0, T1, S0, S1, zart, BUNT=10):
    """e: a p/b/m ideje a forrásban, w: súlya, S0-S1 forrás → T0-T1 cél. Vissza: a p/b/m célidői."""
    r0 = (S1 - S0) / (T1 - T0); g = np.arange(T0, T1 + 1e-9, G)
    def hiba(t): return min([max(0, a - t - .01, t - b - .01) for a, b in zart] or [9.0])
    ko = np.full(len(g), 1e9); ko[0] = 0; vissza = []; es = [S0] + list(e) + [S1]; ws = [0] + list(w) + [0]
    for i in range(1, len(es)):
        d = es[i] - es[i - 1]; dt = g[None, :] - g[:, None]
        with np.errstate(divide="ignore", invalid="ignore"): q = d / dt / r0
        c = np.where((dt > 0) & (q >= RMIN) & (q <= RMAX), 6.0 * np.log(np.where(dt > 0, q, 1)) ** 2 * max(d, .08), 1e6 if d > .03 else 0.0)
        with np.errstate(divide="ignore", invalid="ignore"): q = np.where(dt > 0, q * r0, 1)   # tényleges tempó: a hallható lassítás/hadarás drága
        c = c + BUNT * max(d, .08) * (np.maximum(0, LASSU + .02 - q) + np.maximum(0, np.minimum(q, 3) - GYORS + .02)); c = np.where(dt < 0, 1e9, c)
        M = ko[:, None] + c; vissza.append(M.argmin(0)); ko = M.min(0)
        if ws[i]: ko = ko + ws[i] * np.array([min(1.0, hiba(t - ELO) / .08) for t in g])
    j = len(g) - 1; ki = []
    for v in reversed(vissza): ki.append(g[j]); j = v[j]
    return ki[::-1][:-1]

def legjobb_terv(e, w, T0, T1, S0, S1, zart):
    """Több tempóbüntetéssel próbálja; előbb a legtöbb csukott szájra eső p/b/m, azonos egyezésnél a legkevesebb hallható lassítás/hadarás."""
    def pont(cel):
        talal = sum(v for t, v in zip(cel, w) if any(a - .04 <= t - ELO <= b + .04 for a, b in zart)); b_, k_ = [S0, *e, S1], [T0, *cel, T1]
        rossz = sum((k_[i + 1] - k_[i]) * (max(0, LASSU - q) + max(0, q - GYORS)) for i in range(len(b_) - 1) if k_[i + 1] - k_[i] > .04 for q in [(b_[i + 1] - b_[i]) / (k_[i + 1] - k_[i])])
        return (round(talal, 2), -rossz)
    return max((terv(e, w, T0, T1, S0, S1, zart, b) for b in (0, 5, 10, 15, 20, 30, 40)), key=pont)

def onteszt():
    t = np.arange(SR) / SR; x = np.sin(2 * np.pi * 200 * t).astype(np.float32); y = wsola(x, [0, .5, 1], [0, .7, 1.1])
    f = np.abs(np.fft.rfft(y * np.hanning(len(y)))).argmax() * SR / len(y); assert abs(len(y) / SR - 1.1) < .001 and abs(f - 200) < 3, f
    z = np.zeros(SR, np.float32); z[12000:12100] = 1; assert abs(np.abs(wsola(z, [0, .5, 1], [0, .7, 1.1])).argmax() / SR - .7) < .02
    k = terv([.5], [1], 0, 1, 0, 1, [(.55, .6)]); assert .53 <= k[0] - ELO <= .62
onteszt()

def main():
    import torch; from transformers import Wav2Vec2ForCTC, Wav2Vec2Processor
    m = os.path.abspath(sys.argv[1]); P = lambda *a: os.path.join(m, *a); cfg = json.load(open(P("angol.json"), encoding="utf-8"))["bekezdesek"]
    mut = os.path.expanduser(__import__("json").load(open(os.environ.get("VIDEOVAGAS_CONFIG") or os.path.expanduser("~/.config/videovagas/config.json"), encoding="utf-8")).get("modellek", "~/.cache/vagas-modellek").rstrip("/\\") + "/wav2vec2-en"); proc = Wav2Vec2Processor.from_pretrained(mut); mod = Wav2Vec2ForCTC.from_pretrained(mut).eval(); V = proc.tokenizer.get_vocab()
    z = np.load(P("szaj_kep.npz")); ny, arc = z["nyilas"], z["arc_px"]; terkep = json.load(open(P("terkep.json"), encoding="utf-8")); veg = terkep[-1]["vagott_ki"]
    zart = [(i / FPS, (i + 1) / FPS) for i in range(len(ny)) if ny[i] < ZART]
    def meret(t): a = arc[max(0, int(t * FPS) - 5):int(t * FPS) + 6]; a = a[np.isfinite(a)]; return float(a.mean()) if len(a) else 0.0
    takart = json.load(open(P("takart.json"))) if os.path.exists(P("takart.json")) else []   # [[be, ki], ...]: teljes képes B-roll, ott a száj nem látszik
    ki = np.zeros(int(veg * SR) + SR, np.float32); szavak, jel, lassu = [], [], []
    for b in cfg:
        f = P("angol_hang", b["nev"] + ".wav"); x = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", f, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout, np.float32).copy()
        cs, _ = csendek(f, 26, .08); cs = [(max(0, a), min(len(x) / SR, e)) for a, e in cs]
        for a, e in reversed(cs):   # a belső csend 40 ms-ra; a széleken semmi
            szel = a < .02 or e > len(x) / SR - .03; ia, ie = int((a + (0 if szel and a < .02 else .02)) * SR), int((e - (0 if szel and a >= .02 else .02)) * SR)
            if ie > ia:
                v = min(240, ia, len(x) - ie); r = np.linspace(0, 1, v, dtype=np.float32)
                if v: x[ia - v:ia] = x[ia - v:ia] * (1 - r) + x[ie - v:ie] * r
                x = np.concatenate([x[:ia], x[ie:]])
        x16 = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-", "-ar", "16000", "-f", "f32le", "-"], input=x.tobytes(), capture_output=True, check=True).stdout, np.float32)
        with torch.inference_mode(): lp = torch.log_softmax(mod(proc(x16, sampling_rate=16000, return_tensors="pt").input_values).logits[0], -1).numpy()
        sz = [(w, fi) for fi, fr in enumerate(b["frazisok"]) for w in fr["szoveg"].split()]; tok, tul = [], []
        for k, (w, _) in enumerate(sz):
            if tok: tok.append(V["|"]); tul.append(None)
            for c in re.sub(r"[^A-Z']", "", w.upper()): tok.append(V[c]); tul.append((c, k))
        fd = len(x) / SR / len(lp); R = [(c[0], c[1], r[0] * fd, (r[1] + 1) * fd, r[2]) for c, r in zip(tul, viterbi(lp, np.array(tok), V["<pad>"])) if c and r]
        R, x = levegot_ki(R, x)
        szo = {k: (min(r[2] for r in R if r[1] == k), max(r[3] for r in R if r[1] == k)) for k in {r[1] for r in R}}
        pont = float(np.mean([r[4] for r in R])); elozo_veg = 0.0
        for fi, fr in enumerate(b["frazisok"]):
            idx = [k for k, (_, q) in enumerate(sz) if q == fi]; utolso = fi == len(b["frazisok"]) - 1
            S0 = elozo_veg; S1 = len(x) / SR if utolso else (szo[idx[-1]][1] + szo[idx[-1] + 1][0]) / 2 ; elozo_veg = S1
            T0, T1 = fr["be"], fr["ki"]; e = []
            for j, r in enumerate(R):
                if r[0] in "PBM" and r[1] in idx and not (e and r[0] == R[j - 1][0] and r[1] == R[j - 1][1]): e.append((r[0], r[1], (r[2] + r[3]) / 2))
            r0 = (S1 - S0) / (T1 - T0)
            suly = []
            for q in e:
                t = T0 + (q[2] - S0) / r0; s = meret(t); suly.append(0.0 if any(a <= t <= c for a, c in takart) else 1.0 if s > KOZELI else .4 if s > 80 else 0.0)
            cel = legjobb_terv([q[2] for q in e], suly, T0, T1, S0, S1, zart)
            be_t, ki_t = [S0], [T0]
            for q, t in zip(e, cel):
                if q[2] > be_t[-1] + .02 and t > ki_t[-1] + .01: be_t.append(q[2]); ki_t.append(t)
            if be_t[-1] >= S1 - .02 and len(be_t) > 1: be_t.pop(); ki_t.pop()
            be_t.append(S1); ki_t.append(T1); y = wsola(x[int(S0 * SR):int(S1 * SR)], np.array(be_t) - S0, np.array(ki_t) - T0)
            v = 120; y[:v] *= np.linspace(0, 1, v); y[-v:] *= np.linspace(1, 0, v); i0 = int(T0 * SR); ki[i0:i0 + len(y)] += y
            at = lambda t: float(np.interp(t, be_t, ki_t))
            for k in idx: s, g = at(szo[k][0]), at(szo[k][1]); szavak.append(dict(w=sz[k][0], start=round(s, 3), end=round(g, 3), seg=next((n for n, q in enumerate(terkep) if s < q["vagott_ki"]), len(terkep) - 1)))
            temp = [(be_t[i + 1] - be_t[i]) / (ki_t[i + 1] - ki_t[i]) for i in range(len(be_t) - 1)]
            lassu += [(round(t, 2), round(ki_t[i], 2), round(ki_t[i + 1], 2), " ".join(sz[k][0] for k in idx if szo[k][1] > be_t[i] + .02 and szo[k][0] < be_t[i + 1] - .02)) for i, t in enumerate(temp) if t < LASSU and ki_t[i + 1] - ki_t[i] > .12]
            for i, t in enumerate(temp):
                if t > GYORS and ki_t[i + 1] - ki_t[i] > .12: print(f"  GYORS {t:.2f} | {ki_t[i]:.2f}-{ki_t[i + 1]:.2f} s | " + " ".join(sz[k][0] for k in idx if szo[k][1] > be_t[i] + .02 and szo[k][0] < be_t[i + 1] - .02))
            for q, s in zip(e, suly):
                t = at(q[2]) - ELO; a = ny[max(0, int((t - .04) * FPS)):int((t + .04) * FPS) + 2]; a = a[np.isfinite(a)]
                jel.append(dict(t=round(t, 2), h=q[0], szo=sz[q[1]][0], suly=s, nyilas=round(float(a.min()), 3) if len(a) else None))
            print(f"{b['nev']}.{fi} {T0:.2f}-{T1:.2f}: tempó {r0:.2f} (helyben {min(temp):.2f}-{max(temp):.2f}), illesztés {pont:.2f} | " + " ".join(f"{q['h']}:{q['szo']}@{q['t']}{'' if q['suly'] == 0 else '+' if q['nyilas'] is not None and q['nyilas'] < ZART else '-'}" for q in jel[-len(e):] if e))
    for i in range(len(szavak) - 1): szavak[i]["end"] = round(min(max(szavak[i]["end"], szavak[i]["start"] + .05), szavak[i + 1]["start"]), 3) if szavak[i + 1]["start"] - szavak[i]["end"] > .25 else szavak[i + 1]["start"]
    if "--csak-terv" not in sys.argv: json.dump(szavak, open(P("szavak_vagott.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    ki = ki[:int(veg * SR)]; NAR = P("_narracio_terv.wav" if "--csak-terv" in sys.argv else "narracio.wav"); subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-", "-ar", "48000", "-c:a", "pcm_s16le", NAR], input=np.clip(ki, -1, 1).tobytes(), check=True)
    k = [q for q in jel if q["suly"] == 1 and q["nyilas"] is not None]; jo = sum(q["nyilas"] < ZART for q in k); cs, _ = csendek(NAR, 22, .12)
    if "--csak-terv" not in sys.argv: json.dump(dict(hangok=jel, csendek=cs), open(P("szinkron.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    from csend import burok
    en = burok(NAR, .02); kz = np.percentile(en, 90) - 12; halk = np.convolve(np.r_[False, en < kz, False], [1], "same").astype(int); d = np.flatnonzero(np.diff(halk)); lev = [(round(float(a) * .02, 2), round(float(b) * .02, 2)) for a, b in zip(d[::2], d[1::2]) if b - a >= 11]
    print(f"levegő / halk szakasz > 0,2 s (12 dB-lel a beszéd alatt): {lev}")
    hosszu = [(round(float(a), 2), round(float(b), 2)) for a, b in lev if b - a > .30] + [c for c in cs if c[1] - c[0] > .30 and c[1] < veg - .02]
    print(f"KÖZELI p/b/m csukott szájon: {jo}/{len(k)} ({jo / max(1, len(k)):.0%}) | csend összesen {sum(b - a for a, b in cs):.2f} s: " + " ".join(f"{a:.2f}-{b:.2f}" for a, b in cs))
    for q in sorted(lassu): print(f"  LASSÚ {q[0]:.2f} | {q[1]:.2f}-{q[2]:.2f} s | {q[3]}")
    if "--csak-terv" in sys.argv: os.remove(NAR)
    ok = jo >= .8 * len(k) and not hosszu and not lassu
    print("KAPU: " + ("rendben" if ok else f"BUKOTT (cél: 80%, csend max 0,30 s; hosszú csend: {hosszu}; {LASSU} alatti tempó: {len(lassu)} hely)"))
    sys.exit(0 if ok else 1)
if __name__ == "__main__": main()
