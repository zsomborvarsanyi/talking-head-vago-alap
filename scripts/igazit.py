"""Kényszerített illesztés (forced alignment): pontos szóhatárok a már ismert szöveghez (2026-11-23, STA_26_11_23).

Ok: a whisper szóideje pontatlan: a szó kezdetét a belégzésre, a végét a következő csendre teszi, és a gyors újrakezdést egy
hosszú szóba vonja. Egy magyar, karakterszintű CTC-modell (wav2vec2, `jonatasgrosman/wav2vec2-large-xlsr-53-hungarian`) a
szöveget betűnként ráilleszti a hangra (Viterbi), így a szóhatár ~20 ms pontos, és ahol a szöveg nem illik a hangra (rossz szó,
bent maradt ismétlés), ott az illesztés valószínűsége alacsony → bizonytalan.

Használat:  python igazit.py <mappa> [--forras szavak.json] [--ki szavak.json] [--szalak 2] [--proba]
  Bemenet: szavak.json (whisper) + hang.wav. Kimenet: szavak.json frissített start/end (az eredeti: szavak_whisper.json, csak
  egyszer mentve), igazit.json (szónként: whisper-idő, új idő, illesztési pontszám) és igazit.md (nagy eltolódás, gyenge illesztés).
  --proba: csak jelentés, a szavak.json nem változik.
Modell: <modellek>/wav2vec2-hu (config `modellek`; a `telepit.py --telepit` letölti, ~1,3 GB). CPU-n ~0,3× valós idő 2 szálon.
"""
import os, sys
for _s in (sys.stdout, sys.stderr):   # 2026-11-26: -I módban cp1250 a kimenet; az elosztó „→”-ja elhasalt
    try: _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception: pass
# 2026-11-24: szálkorlát MINDEN numerikus könyvtárra (numpy/MKL/OpenMP/ctranslate2/torch), a nehéz importok ELŐTT — a
# cpu_threads/torch.set_num_threads önmagában kevés volt (párhuzamos rendernél ~4 magot fogott). --szalak N (alap 2).
_SZ = next((sys.argv[i + 1] for i, x in enumerate(sys.argv) if x == "--szalak" and i + 1 < len(sys.argv)), None)
if _SZ is None:   # 2026-11-26: gépenkénti erőforrás-elosztó (kapcsoló nélkül a régi 2)
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from eroforras import szal as _esz
    _SZ = str(_esz("igazit", None, 2)); sys.argv += ["--szalak", _SZ]

for _v in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMEXPR_NUM_THREADS", "CT2_NUM_THREADS"):
    os.environ[_v] = _SZ
import argparse, json, os, re, shutil, sys, wave
import numpy as np
sys.stdout.reconfigure(encoding="utf-8"); sys.stderr.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kozos import ut

MODELL_ID = "jonatasgrosman/wav2vec2-large-xlsr-53-hungarian"
EGY = ["", "egy", "kettő", "három", "négy", "öt", "hat", "hét", "nyolc", "kilenc"]
TIZ = {1: "tizen", 2: "huszon", 3: "harminc", 4: "negyven", 5: "ötven", 6: "hatvan", 7: "hetven", 8: "nyolcvan", 9: "kilencven"}
TIZ0 = {1: "tíz", 2: "húsz"}


def szam_szoval(n):
    """Egész szám magyarul (0–999 999 999), az illesztéshez (pl. 24 → huszonnégy, 18000 → tizennyolcezer)."""
    if n == 0: return "nulla"
    def tol(n):          # 1..999
        s = ""
        if n >= 100: s += ("" if n // 100 == 1 else EGY[n // 100]) + "száz"; n %= 100
        if n >= 10:
            t, e = divmod(n, 10)
            s += (TIZ0.get(t, TIZ[t]) if e == 0 else TIZ[t]) + EGY[e]
        else: s += EGY[n]
        return s
    s = ""
    if n >= 1_000_000: s += tol(n // 1_000_000) + "millió"; n %= 1_000_000
    if n >= 1000: s += ("" if n // 1000 == 1 else tol(n // 1000)) + "ezer"; n %= 1000
    s = s + (tol(n) if n else "")
    return s.replace("kettőszáz", "kétszáz").replace("kettőezer", "kétezer").replace("kettőmillió", "kétmillió")


def normal(w, vocab):
    """A szó a modell ábécéjére (a jonatasgrosman-modell NAGYBETŰS: A–Z + ÁÉÍÓÖŐÚÜŰ), a számok betűvel."""
    s = w.lower().replace("-", " ")
    s = re.sub(r"\d[\d ]*\d|\d", lambda m: szam_szoval(int(m.group(0).replace(" ", ""))), s)
    nagy = any(c.isupper() for c in vocab)
    s = s.upper() if nagy else s
    return "".join(c for c in s if c in vocab)


def viterbi(lp, tok, blank):
    """CTC kényszerített illesztés. lp: T×V log-valószínűség, tok: célindexek. Vissza: tokenenként (első kocka, utolsó kocka, átl. p)."""
    T, L = lp.shape[0], len(tok)
    S = 2 * L + 1; ext = np.full(S, blank); ext[1::2] = tok
    NEG = -1e30; D = np.full((T, S), NEG); B = np.zeros((T, S), np.int8)
    D[0, 0] = lp[0, blank]
    if S > 1: D[0, 1] = lp[0, ext[1]]
    for t in range(1, T):
        a0 = D[t - 1]
        a1 = np.concatenate([[NEG], a0[:-1]])
        a2 = np.concatenate([[NEG, NEG], a0[:-2]])
        ok2 = np.zeros(S, bool); ok2[2:] = (ext[2:] != blank) & (ext[2:] != ext[:-2])
        a2 = np.where(ok2, a2, NEG)
        st = np.stack([a0, a1, a2]); b = st.argmax(0)
        D[t] = st.max(0) + lp[t, ext]; B[t] = b
    s = S - 1 if S == 1 or D[-1, S - 1] >= D[-1, S - 2] else S - 2
    ut_ = np.zeros(T, int)
    for t in range(T - 1, -1, -1):
        ut_[t] = s; s -= int(B[t, s])
    res = []
    for j in range(L):
        fr = np.where(ut_ == 2 * j + 1)[0]
        if len(fr): res.append((int(fr[0]), int(fr[-1]), float(np.exp(lp[fr, tok[j]]).mean())))
        else: res.append(None)
    return res


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("mappa"); ap.add_argument("--forras", default="szavak.json")
    ap.add_argument("--ki", default="szavak.json"); ap.add_argument("--szalak", type=int, default=2)
    ap.add_argument("--proba", action="store_true")
    a = ap.parse_args(); M = a.mappa
    import torch
    torch.set_num_threads(a.szalak)
    try: torch.set_num_interop_threads(1)
    except RuntimeError: pass
    from transformers import Wav2Vec2ForCTC, Wav2Vec2Processor
    mut = os.path.join(os.path.expanduser(ut("modellek")), "wav2vec2-hu")
    if not os.path.isdir(mut): sys.exit(f"igazit.py: nincs modell: {mut} (python -I scripts/telepit.py --telepit)")
    proc = Wav2Vec2Processor.from_pretrained(mut); model = Wav2Vec2ForCTC.from_pretrained(mut).eval()
    vocab = proc.tokenizer.get_vocab(); blank = vocab.get("<pad>", 0); sep = vocab.get("|")
    betuk = {c for c in vocab if len(c) == 1 and c != "|"}

    szavak = json.load(open(os.path.join(M, a.forras), encoding="utf-8"))
    w_ = wave.open(os.path.join(M, "hang.wav")); SR = w_.getframerate()
    H = np.frombuffer(w_.readframes(w_.getnframes()), np.int16).astype(np.float32) / 32768.0
    if SR != 16000: sys.exit("igazit.py: a hang.wav 16 kHz kell legyen")
    # darabok: a szavak 0,6 s-nál hosszabb szünetnél / max. 25 s-onként
    darabok = []; i = 0
    while i < len(szavak):
        j = i
        while j + 1 < len(szavak) and szavak[j + 1]["start"] - szavak[j]["end"] < 0.6 and szavak[j + 1]["end"] - szavak[i]["start"] < 25: j += 1
        darabok.append((i, j)); i = j + 1
    eredm = [None] * len(szavak)
    for i0, i1 in darabok:
        t0 = max(0.0, szavak[i0]["start"] - 0.5); t1 = min(len(H) / SR, szavak[i1]["end"] + 0.5)
        x = H[int(t0 * SR):int(t1 * SR)]
        with torch.inference_mode():
            inp = proc(x, sampling_rate=SR, return_tensors="pt", padding=False)
            lp = torch.log_softmax(model(inp.input_values).logits[0], -1).numpy()
        fd = (t1 - t0) / lp.shape[0]
        tok, tulaj = [], []          # tulaj: melyik szóhoz tartozik a token (-1 = szóhatár)
        for k in range(i0, i1 + 1):
            s = normal(szavak[k]["w"], betuk)
            if not s: continue
            if tok and sep is not None: tok.append(sep); tulaj.append(-1)
            for c in s.replace(" ", ""): tok.append(vocab[c]); tulaj.append(k)
        if not tok or len(tok) > lp.shape[0]: continue
        res = viterbi(lp, np.array(tok), blank)
        for k in range(i0, i1 + 1):
            r = [res[j] for j in range(len(tok)) if tulaj[j] == k and res[j]]
            if not r: continue
            eredm[k] = {"start": round(t0 + r[0][0] * fd, 3), "end": round(t0 + (r[-1][1] + 1) * fd, 3),
                        "pont": round(float(np.mean([z[2] for z in r])), 3)}
    # a CTC „tüskés”: a szó vége az utolsó betű rövid csúcsára esik (a valódi lecsengés előtt) → +120 ms, legfeljebb a következő
    # illesztett szó elejéig (különben a vágás a szóvéget levágná). A kezdetet nem toljuk (a vagasterv −0,10 s ráhagyást ad).
    ill = [k for k in range(len(szavak)) if eredm[k]]
    for n_, k in enumerate(ill):
        kov = eredm[ill[n_ + 1]]["start"] if n_ + 1 < len(ill) else eredm[k]["end"] + 0.12
        eredm[k]["end"] = round(min(eredm[k]["end"] + 0.12, max(eredm[k]["end"], kov)), 3)
    # jelentés + új szavak.json
    uj, napl, gyenge, eltol = [], [], [], []
    for k, w in enumerate(szavak):
        e = eredm[k]; u = dict(w)
        if e and e["end"] > e["start"]:
            u["start_whisper"], u["end_whisper"] = w["start"], w["end"]
            u["start"], u["end"], u["illesztes"] = e["start"], e["end"], e["pont"]
            d = max(abs(e["start"] - w["start"]), abs(e["end"] - w["end"]))
            if e["pont"] < 0.35: gyenge.append((k, w, e))
            if d > 0.3: eltol.append((k, w, e, d))
        uj.append(u); napl.append({"i": k, "w": w["w"], "whisper": [w["start"], w["end"]], "igazitott": [e["start"], e["end"]] if e else None,
                                   "pont": e["pont"] if e else None})
    ki = ["# Kényszerített illesztés (wav2vec2-hu)", "", f"szó: {len(szavak)}, illesztve: {sum(1 for e in eredm if e)}", "",
          "## Gyenge illesztés (pont < 0,35): a szöveg nem illik a hangra (félrehallás, bent maradt ismétlés?)"]
    ki += [f"- `{w['start']:.2f}` „{w['w']}” pont {e['pont']:.2f}" for k, w, e in gyenge]
    ki += ["", "## Nagy eltolódás (> 0,3 s) a whisperhez képest"]
    ki += [f"- „{w['w']}” whisper {w['start']:.2f}–{w['end']:.2f} → {e['start']:.2f}–{e['end']:.2f} ({d:.2f} s)" for k, w, e, d in eltol]
    open(os.path.join(M, "igazit.md"), "w", encoding="utf-8").write("\n".join(ki))
    json.dump({"forras": a.forras, "szavak": napl, "bizonytalan_ido": [round(w["start"] + 0.01, 2) for k, w, e in gyenge]},
              open(os.path.join(M, "igazit.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    print("\n".join(ki[:6] + [f"gyenge: {len(gyenge)}, nagy eltolódás: {len(eltol)}"]))
    if not a.proba:
        bk = os.path.join(M, "szavak_whisper.json")
        if not os.path.exists(bk): shutil.copy(os.path.join(M, a.forras), bk)
        json.dump(uj, open(os.path.join(M, a.ki), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(f"-> {a.ki} (eredeti: szavak_whisper.json)")


if __name__ == "__main__":
    main()
