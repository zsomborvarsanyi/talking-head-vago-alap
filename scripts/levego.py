"""Levegővételek kivágása és szájhangok (nyammogás, cuppanás, kattanás) némítása — STB-nél alapból (2026-11-09, a felhasználó:
„hogy tudjuk kivágni a levegővételeket is? meg a nyammogást?”; döntése: levegővétel = KIVÁGÁS képből is, szájhang = csak a
szavak KÖZÖTT némítva, csak STB-nél alapból).

Két mód:
  python levego.py <mappa> vagasterv [--proba]   a vagasterv.py UTÁN, a vag.py ELŐTT: a vagas_javaslat.json szakaszait a
        szavak közti levegővételeknél kettévágja (új ugrásvágás), és a szakaszok elejéről/végéről lecsípi a levegőt.
        --proba: csak kiírja, mit tenne.
  python levego.py <mappa> szajhang              a vag.py UTÁN: a szavak közti rövid szájhangokat (és maradék levegőt)
        megkeresi a vagott.mp4 hangjában -> nemit.json (vágott időben); a hang.py ezeken a helyeken némítja a beszédsávot.
Mérés: 20 ms-os RMS (dBFS-ben, a nyers hang.wav-on / a vágott hangon). Levegő: legalább 80 ms összefüggő zaj -32 dB fölött egy
≥ 0,15 s-os szóközben. Szájhang: rövid (< 80 ms) kiugrás egy ≥ 0,08 s-os szóközben.
"""
import argparse, json, os, subprocess, sys, wave
import numpy as np
sys.stdout.reconfigure(encoding="utf-8"); sys.stderr.reconfigure(encoding="utf-8")
ap = argparse.ArgumentParser(); ap.add_argument("mappa"); ap.add_argument("mod", choices=["vagasterv", "szajhang"])
ap.add_argument("--proba", action="store_true"); ap.add_argument("--kuszob", type=float, default=-32.0)
a = ap.parse_args(); M = a.mappa; P = lambda f: os.path.join(M, f); FPS = 30
ABL = 0.02

def betolt(f):
    w = wave.open(f); sr = w.getframerate(); x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32)
    if w.getnchannels() > 1: x = x.reshape(-1, w.getnchannels()).mean(1)
    return x, sr
def profil(x, sr, t0, t1):
    """20 ms-os RMS dB-ben a [t0, t1) szakaszra."""
    n = int(ABL * sr); s = x[int(max(0, t0) * sr):int(t1 * sr)]
    k = len(s) // n
    if k == 0: return np.array([])
    s = s[:k * n].reshape(k, n); return 20 * np.log10(np.sqrt((s ** 2).mean(1)) + 1) - 90
def zonges(x, sr, t0, t1):
    """Van-e zöngés (periodikus, 80–370 Hz) beszéd a szakaszban: 40 ms-os ablakok normalizált autokorrelációja > 0,55.
    2026-11-09: a szóközök hangos (-8…-11 dB) „zajai” valójában a whisper által rosszul határolt szóvégek voltak -> nem
    szabad némítani/kivágni; a levegő és a szájhang zöngétlen zaj."""
    n = int(0.04 * sr); s = x[int(max(0, t0) * sr):int(t1 * sr)]
    for i in range(0, max(0, len(s) - n), n // 2):
        w = s[i:i + n] - s[i:i + n].mean(); e = (w ** 2).sum()
        if e < 1e-3 or 20 * np.log10(np.sqrt(e / n) + 1) - 90 < a.kuszob: continue
        ac = np.correlate(w, w, "full")[n - 1:] / e
        lo, hi = int(sr / 370), int(sr / 80)
        if ac[lo:hi].max() > 0.55: return True
    return False
def leghosszabb_zaj(p):
    m = 0; c = 0
    for v in p:
        c = c + 1 if v > a.kuszob else 0; m = max(m, c)
    return m * ABL

if a.mod == "vagasterv":
    x, sr = betolt(P("hang.wav"))
    jav = [w for w in json.load(open(P("javitott.json"), encoding="utf-8"))["data"]["corrected_words"] if not w["struck"]]
    vj = json.load(open(P("vagas_javaslat.json"), encoding="utf-8")); uj = []; vagas_db = csip_db = 0; naplo = []
    for s in vj["szegmensek"]:
        szo = sorted([w for w in jav if s["be"] - 0.05 <= (w["start"] + w["end"]) / 2 <= s["ki"] + 0.05], key=lambda w: w["start"])
        if not szo: uj.append(s); continue
        darab = [[szo[0]]]
        for p_, q_ in zip(szo, szo[1:]):
            g = q_["start"] - p_["end"]
            if g >= 0.15 and leghosszabb_zaj(profil(x, sr, p_["end"] + 0.03, q_["start"] - 0.03)) >= 0.08                     and not zonges(x, sr, p_["end"] + 0.03, q_["start"] - 0.03):
                darab.append([q_]); vagas_db += 1; naplo.append(f"  levegő a szavak között {p_['end']:.2f}–{q_['start']:.2f} s ({p_['w']} | {q_['w']}) -> kivágva")
            else: darab[-1].append(q_)
        for i, d in enumerate(darab):
            r = dict(s); ws, we = d[0]["start"], d[-1]["end"]
            r["be"] = s["be"] if i == 0 else round(ws - 0.03, 3)
            r["ki"] = s["ki"] if i == len(darab) - 1 else round(we + 0.05, 3)
            # a szakasz elején/végén lévő ráhagyásban levegő -> lecsípve (eleje: szó −0,03 s, vége: szó +0,05 s)
            if r["be"] < ws - 0.04 and leghosszabb_zaj(profil(x, sr, r["be"], ws - 0.02)) >= 0.06 and not zonges(x, sr, r["be"], ws - 0.02):
                naplo.append(f"  levegő a szakasz elején {r['be']:.2f}–{ws:.2f} s -> lecsípve"); r["be"] = round(ws - 0.03, 3); csip_db += 1
            if r["ki"] > we + 0.06 and leghosszabb_zaj(profil(x, sr, we + 0.02, r["ki"])) >= 0.06 and not zonges(x, sr, we + 0.02, r["ki"]):
                naplo.append(f"  levegő a szakasz végén {we:.2f}–{r['ki']:.2f} s -> lecsípve"); r["ki"] = round(we + 0.05, 3); csip_db += 1
            if i > 0: r["be_cue"] = "levegő kivágva"
            if i < len(darab) - 1: r["ki_cue"] = "levegő kivágva"
            r["hang_elotte"] = r.get("hang_elotte", 0.0) if i == 0 else 0.0; r["hang_utana"] = r.get("hang_utana", 0.0) if i == len(darab) - 1 else 0.0
            uj.append(r)
    print("\n".join(naplo)); print(f"levegő: {vagas_db} új vágás, {csip_db} lecsípett ráhagyás; szakasz {len(vj['szegmensek'])} -> {len(uj)}")
    if not a.proba:
        vj["szegmensek"] = uj; json.dump(vj, open(P("vagas_javaslat.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print("-> vagas_javaslat.json (ellenőrzés után mentsd vagas.json néven)")
else:
    tmp = P("_szajhang.wav")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", P("vagott.mp4"), "-vn", "-ac", "1", "-ar", "16000", tmp], check=True)
    x, sr = betolt(tmp); os.remove(tmp)
    sz = json.load(open(P("szavak_vagott.json"), encoding="utf-8")); nemit = []
    for p_, q_ in zip(sz, sz[1:]):
        t0, t1 = p_["end"] + 0.03, q_["start"] - 0.02
        if t1 - t0 < 0.06: continue
        pr = profil(x, sr, t0, t1)
        if len(pr) and pr.max() > a.kuszob:
            if zonges(x, sr, t0, t1):
                print(f"  zöngés hang a szavak között {t0:.2f}–{t1:.2f} s ({p_['w']} | {q_['w']}): beszéd, NEM némítva"); continue
            nemit.append([round(t0, 3), round(t1, 3)])
            print(f"  zaj a szavak között {t0:.2f}–{t1:.2f} s ({p_['w']} | {q_['w']}; csúcs {pr.max():.0f} dB, {leghosszabb_zaj(pr):.2f} s) -> némítva")
    json.dump(nemit, open(P("nemit.json"), "w", encoding="utf-8"), indent=1)
    print(f"szájhang/zaj: {len(nemit)} hely némítva -> nemit.json (a hang.py alkalmazza)")
