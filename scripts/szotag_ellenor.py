"""Szótagszám-ellenőrzés: a leírt szöveg szótagjai ↔ a hangban hallható szótagmagok (2026-11-23, STA_26_11_23).

Ok: a whisper a gyors, suttogó újrakezdést („Mert itt | mert itt ülök”) egyetlen hosszú szóba vonta („tudok”, 1,44 s), így a
javítófelületen egy szó látszott, a vágásba viszont két felmondás került. A magyarban a szótagszám = a magánhangzók száma,
ezért a szövegből pontosan tudjuk, hány szótagmag (zöngés energiacsúcs) kell legyen a hangban; ahol jóval több van, ott
rejtett ismétlés/újrakezdés lehet, ahol jóval kevesebb, ott a whisper olyat írt, ami nem hangzott el.

Használat:  python szotag_ellenor.py <mappa> [--forras szavak.json] [--json]
Kimenet: <mappa>/szotag_ellenor.md (emberi) + <mappa>/szotag_ellenor.json (gépi; az `asr_ellenor.py` ezt olvassa):
  {"ablakok": [{"t0", "t1", "szoveg", "vart", "mert", "jel": "TOBB"|"KEVESEBB", "szavak": [i, …]}], "parameterek": {…}}
Ellenőrzött egységek: (1) a hosszú szavak (> 0,8 s, vagy a belsejükben ≥ 0,15 s csend), (2) mondatnyi (2–4 s-os) ablakok.
Csak jelez, semmit nem módosít.
"""
import os, sys
# 2026-11-24: szálkorlát MINDEN numerikus könyvtárra (numpy/MKL/OpenMP/ctranslate2/torch), a nehéz importok ELŐTT — a
# cpu_threads/torch.set_num_threads önmagában kevés volt (párhuzamos rendernél ~4 magot fogott). --szalak N (alap 2).
_SZ = next((sys.argv[i + 1] for i, x in enumerate(sys.argv) if x == "--szalak" and i + 1 < len(sys.argv)), None)
if _SZ is None:   # 2026-11-26: gépenkénti erőforrás-elosztó (kapcsoló nélkül a régi 2)
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from eroforras import szal as _esz
    _SZ = str(_esz("igazit", None, 2)); sys.argv += ["--szalak", _SZ]

for _v in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMEXPR_NUM_THREADS", "CT2_NUM_THREADS"):
    os.environ[_v] = _SZ
import argparse, json, os, re, sys, wave
import numpy as np
sys.stdout.reconfigure(encoding="utf-8"); sys.stderr.reconfigure(encoding="utf-8")

MGH = set("aáeéiíoóöőuúüű")
SZAM = {"0": 2, "1": 2, "2": 2, "3": 3, "4": 1, "5": 1, "6": 1, "7": 2, "8": 3, "9": 3}   # nulla, egy, kettő, három, négy, öt, hat, hét, nyolc, kilenc


def szotag(w):
    """Várt szótagszám egy szóra (magyar: magánhangzók; számjegyeknél közelítés)."""
    s = w.lower()
    n = sum(1 for c in s if c in MGH)
    jegyek = re.findall(r"\d+", s)
    for j in jegyek:
        # közelítés: helyiértékenként ~2 szótag (pl. 18 = tizennyolc 4, 24 = huszonnégy 3, 100 000 = százezer 3)
        n += max(1, min(6, 2 * len(j) - (1 if len(j) > 1 else 0))) if len(j) > 1 else SZAM[j]
    return n


def jellemzok(H, SR):
    """10 ms-os kockák: 100–900 Hz sáv (dB), teljes sáv (dB), periodicitás (zöngésség 0..1)."""
    HOP = SR // 100; win = int(.04 * SR); n = (len(H) - win) // HOP
    F = np.lib.stride_tricks.sliding_window_view(H, win)[::HOP][:n]; F = F - F.mean(1, keepdims=True)
    P = np.abs(np.fft.rfft(F * np.hanning(win), axis=1)) ** 2; fq = np.fft.rfftfreq(win, 1 / SR)
    LO = 10 * np.log10(P[:, (fq >= 100) & (fq <= 900)].sum(1) + 1) - 90
    FU = 10 * np.log10(P.sum(1) + 1) - 90
    AC = np.fft.irfft(np.abs(np.fft.rfft(F, n=2 * win, axis=1)) ** 2, axis=1)[:, :win]
    PER = AC[:, int(SR / 400):int(SR / 70) + 1].max(1) / (AC[:, 0] + 1e-6)
    return LO, FU, PER


def szotagmagok(LO, PER, ref_lo, prom=4.0, min_tav=8, zonge=0.45, also=22.0):
    """Szótagmagok: a zöngés (PER > zonge) és elég hangos (LO > ref − also) kockák simított 100–900 Hz-es burkolójának
    csúcsai, legalább `prom` dB kiemelkedéssel a két oldali völgyhöz képest, egymástól ≥ min_tav kockára (80 ms)."""
    e = np.convolve(LO, np.ones(5) / 5, "same")
    ok = (PER > zonge) & (e > ref_lo - also)
    e2 = np.where(ok, e, ref_lo - 60)
    cs = []
    for i in range(2, len(e2) - 2):
        if not ok[i] or e2[i] < e2[i - 1] or e2[i] < e2[i + 1]: continue
        # kiemelkedés: a csúcstól balra/jobbra a következő magasabb pontig vett minimum
        l = i
        while l > 0 and e2[l - 1] <= e2[i] and i - l < 40: l -= 1
        r = i
        while r < len(e2) - 1 and e2[r + 1] <= e2[i] and r - i < 40: r += 1
        p = e2[i] - max(e2[l:i + 1].min(), e2[i:r + 1].min())
        if p < prom: continue
        if cs and i - cs[-1] < min_tav:
            if e2[i] > e2[cs[-1]]: cs[-1] = i
            continue
        cs.append(i)
    return np.array(cs, int)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("mappa"); ap.add_argument("--forras", default="szavak.json")
    ap.add_argument("--tobb", type=float, default=1.6, help="mért/várt arány, ami fölött TÖBB (rejtett ismétlés)")
    ap.add_argument("--tobb-min", type=int, default=3, help="legalább ennyi szótag többlet kell a TÖBB jelzéshez")
    ap.add_argument("--kevesebb", type=float, default=0.40, help="mért/várt arány, ami alatt KEVESEBB (hallucináció)")
    ap.add_argument("--szalak", type=int, default=None)   # 2026-12-20: az eroforras-ág hozzáfűzi a sys.argv-hoz
    a = ap.parse_args(); M = a.mappa
    szavak = json.load(open(os.path.join(M, a.forras), encoding="utf-8"))
    w_ = wave.open(os.path.join(M, "hang.wav")); SR = w_.getframerate()
    H = np.frombuffer(w_.readframes(w_.getnframes()), np.int16).astype(np.float32)
    LO, FU, PER = jellemzok(H, SR)
    ref_lo = float(np.median(LO[PER > 0.6]))
    magok = szotagmagok(LO, PER, ref_lo)
    mt = magok / 100.0
    meres = lambda t0, t1: int(((mt >= t0) & (mt < t1)).sum())
    ablakok = []

    # (1) hosszú szavak
    for i, w in enumerate(szavak):
        d = w["end"] - w["start"]
        bel = False
        if d > 0.5:
            seg = FU[int(w["start"] * 100) + 3:int(w["end"] * 100) - 3]
            ref = float(np.median(FU[PER > 0.6]))
            run = 0
            for x in seg:
                run = run + 1 if x < ref - 28 else 0
                if run >= 15: bel = True; break
        if d <= 0.8 and not bel: continue
        v = max(1, szotag(w["w"])); m = meres(w["start"], w["end"])
        jel = None
        ablakok.append({"tipus": "szo", "t0": round(w["start"], 2), "t1": round(w["end"], 2), "szoveg": w["w"], "vart": v,
                        "mert": m, "belso_csend": bel, "jel": jel, "szavak": [i]})

    # (2) mondatnyi ablakok: írásjelig vagy 0,45 s-nál hosszabb szünetig, 1,5–4 s
    i = 0
    while i < len(szavak):
        j = i; t0 = szavak[i]["start"]
        while j + 1 < len(szavak):
            veg = szavak[j]["w"].endswith((".", "?", "!", ",")) and szavak[j]["end"] - t0 >= 1.5
            szun = szavak[j + 1]["start"] - szavak[j]["end"] > 0.45
            if veg or szun or szavak[j + 1]["end"] - t0 > 4.0: break
            j += 1
        t1 = szavak[j]["end"]
        v = sum(max(1, szotag(w["w"])) for w in szavak[i:j + 1]); m = meres(t0, t1)
        jel = None
        ablakok.append({"tipus": "ablak", "t0": round(t0, 2), "t1": round(t1, 2),
                        "szoveg": " ".join(w["w"] for w in szavak[i:j + 1]), "vart": v, "mert": m, "jel": jel,
                        "szavak": list(range(i, j + 1))})
        i = j + 1

    # összesítés + jelölés: a detektor gyors beszédnél összevon szótagokat (STA_26_11_23: ×0,81), ezért a várt értéket a
    # felvétel globális arányával (k) normáljuk, és ehhez képest jelölünk
    ossz_v = sum(x["vart"] for x in ablakok if x["tipus"] == "ablak"); ossz_m = sum(x["mert"] for x in ablakok if x["tipus"] == "ablak")
    k = min(1.2, max(0.6, ossz_m / max(1, ossz_v)))
    for x in ablakok:
        vk = max(1.0, x["vart"] * k); x["vart_k"] = round(vk, 1); x["arany"] = round(x["mert"] / vk, 2)
        if x["tipus"] == "szo":
            if x["mert"] - vk >= a.tobb_min - 1 and x["mert"] / vk >= a.tobb: x["jel"] = "TOBB"
        else:
            if x["mert"] - vk >= a.tobb_min and x["mert"] / vk >= a.tobb: x["jel"] = "TOBB"
            elif x["vart"] >= 5 and x["mert"] / vk <= a.kevesebb: x["jel"] = "KEVESEBB"
    jelolt = [x for x in ablakok if x["jel"]]
    ki = ["# Szótagszám-ellenőrzés", "", f"forrás: {a.forras}; szótagmag: {len(magok)}, várt szótag (ablakokban): {ossz_v}, "
          f"mért: {ossz_m} (arány k = {k:.2f}, ehhez normálva); küszöb: TÖBB ≥ ×{a.tobb} és +{a.tobb_min}, KEVESEBB ≤ ×{a.kevesebb}", ""]
    for x in jelolt:
        ki.append(f"- **{x['jel']}** ({x['tipus']}) `{x['t0']:.2f}–{x['t1']:.2f}` várt {x['vart']} (×k {x['vart_k']}), mért {x['mert']}"
                  f"{' · belső csend' if x.get('belso_csend') else ''}: „{x['szoveg']}”")
    ki += ["", f"Jelölt: {len(jelolt)} / {len(ablakok)} egység"]
    open(os.path.join(M, "szotag_ellenor.md"), "w", encoding="utf-8").write("\n".join(ki))
    json.dump({"forras": a.forras, "ablakok": ablakok, "parameterek": {"tobb": a.tobb, "tobb_min": a.tobb_min,
               "kevesebb": a.kevesebb, "ref_lo": ref_lo, "k": k}}, open(os.path.join(M, "szotag_ellenor.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print("\n".join(ki))


if __name__ == "__main__":
    main()
