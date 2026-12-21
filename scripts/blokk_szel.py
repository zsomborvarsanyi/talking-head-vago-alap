"""Szövegblokk-szélek pontosítása — CSAK a STB márkára (a felhasználó, 2026-11-09: „csak a STB brandre vonatkozik”).
(2026-11-09, STB_26_11_11, a felhasználó szabálya):
„Ahol kezdődik egy összefüggő megtartott szövegblokk, menj vissza 0,1 mp-et és onnan tartsd meg. Amint végetér, rögtön vágd el,
az utolsó szó elhangzása után 0,1 mp-el.”
A whisper szóideje pontatlan (a kezdet gyakran korábbi, a vég későbbi), ezért a blokk első szavának valódi HANGKEZDETÉT és az
utolsó szó valódi HANGVÉGÉT a hangenergiából méri (10 ms-os RMS), és ahhoz képest ad 0,1 s-ot.
Blokkszél = szakaszhatár, ahol a szomszéd szakasz legalább `--res` (alap 0,35 s) távolságra van (a levego.py levegő-vágásai
a blokkon BELÜL vannak, azokhoz nem nyúl). Sosem nyúl bele a szomszéd (áthúzott) szóba.
Használat:  python blokk_szel.py <mappa> [--elotte 0.1] [--utana 0.1] [--proba]
            a vagas.json-t írja át (előtte mentés: vagas_blokk_elott.json); utána vag.py.
"""
import sys, os, json, wave, argparse, shutil
import numpy as np
import cv2
sys.stdout.reconfigure(encoding="utf-8"); sys.stderr.reconfigure(encoding="utf-8")
ap = argparse.ArgumentParser(); ap.add_argument("mappa")
ap.add_argument("--elotte", type=float, default=0.10); ap.add_argument("--utana", type=float, default=0.10)
ap.add_argument("--res", type=float, default=0.35); ap.add_argument("--kuszob", type=float, default=-36.0)
ap.add_argument("--proba", action="store_true")
ap.add_argument("--mozgas", type=float, default=4.5, help="képkülönbség-küszöb a ráhagyásban (0 = ki)")
a = ap.parse_args(); M = a.mappa
v = json.load(open(os.path.join(M, "vagas.json"), encoding="utf-8")); sz = v["szegmensek"]
jv = json.load(open(os.path.join(M, "javitott.json"), encoding="utf-8"))
jv = jv.get("data", jv); W = jv["corrected_words"]
w_ = wave.open(os.path.join(M, "hang.wav")); SR = w_.getframerate()
x = np.frombuffer(w_.readframes(w_.getnframes()), np.int16).astype(np.float32) / 32768
HOP = int(SR * 0.01)
db = 20 * np.log10(np.sqrt(np.convolve(x ** 2, np.ones(HOP * 2) / (HOP * 2), "same")[::HOP]) + 1e-9)   # 10 ms-onként
hangos = db > a.kuszob
# 2026-11-09 (STB_26_11_11, 2. javítókör, a felhasználó: „ahol a kamerához/mikrofonhoz nyúl, ott még nincs szöveg”): Bence a mondat
# előtt a szájához emeli a mikrofont; a megfogás zöreje -23…-36 dB, a whisper az első szó kezdetét 0,4–0,5 s-mal KORÁBBRA, erre a
# zörejre tette. Ezért a határ NEM az első „nem csendes” kocka, hanem a BESZÉD HANGOS MAGJA (> -20 dB, ≥ 60 ms), onnan legfeljebb
# 0,15 s-ot lépünk vissza a halk kezdőhangig (> -32 dB). Ablak: whisper-kezdet −0,3 … +0,8 s. Ugyanez fordítva a blokk végén.
MAG, HALK, MAG_N, VISSZA = -20.0, -32.0, 6, 15
def kezdet(t, also):
    i0, i1 = int(max(also, t - 0.30) * 100), int((t + 0.80) * 100)
    for i in range(i0, i1):
        if all(db[i:i + MAG_N] > MAG):
            j = i
            while j > i0 and i - j < VISSZA and db[j - 1] > HALK: j -= 1
            return j / 100
    return None
# A blokk VÉGE marad csendhez kötve (≥ 120 ms, -36 dB): a hangos-mag módszer a halk szóvéget levágta („magad|dal”, „egésze|t”).
hangos = db > a.kuszob
def veg(t, felso):
    i0, i1 = int((t - 0.20) * 100), int(min(felso, t + 0.50) * 100)
    fut = 0
    for i in range(i0, i1):
        if not hangos[i]:
            fut += 1
            if fut >= 12 and i - fut >= i0 and hangos[i - fut]: return (i - fut + 1) / 100
        else: fut = 0
    return None
# 2026-11-09 (STB_26_11_11, 2. kör): a mikrofon/kamera felé nyúló kéz a hang előtti utolsó 0,1 s-ban is mozog (107,30 s) →
# ha a ráhagyásban a képkülönbség > --mozgas (a nyúlás 5–6, a beszéd közbeni gesztus 3–4,5), a snitt a mozgás UTÁN indul,
# legkésőbb 0,02 s-mal a hangkezdet előtt.
_forras = v.get("forras") or os.path.join(M, "nyers.mp4"); _cap = cv2.VideoCapture(_forras); _fps = _cap.get(cv2.CAP_PROP_FPS) or 30
def mozgas_vege(t0, t1):
    _cap.set(cv2.CAP_PROP_POS_MSEC, max(0, t0 - 1 / _fps) * 1000); prev = None; utolso = None
    while True:
        t = _cap.get(cv2.CAP_PROP_POS_MSEC) / 1000; ok, f = _cap.read()
        if not ok or t > t1: break
        g = cv2.resize(cv2.cvtColor(f, cv2.COLOR_BGR2GRAY), (96, 170)).astype(np.float32)
        if prev is not None and t >= t0 and np.abs(g - prev).mean() > a.mozgas: utolso = t
        prev = g
    return utolso
# 2026-11-10 (STB_26_11_11, 3. kör): a kamerához/mikrofonhoz nyúlás a blokk VÉGÉN is előfordul („…láttak téged.” után azonnal
# elveszi a mikrofont, nyers 67,72 s) → az utóhagyásban is mérünk: az első mozgó kocka ELŐTT vágunk, legkorábban hangvég + 0,02 s.
def mozgas_kezdete(t0, t1):
    _cap.set(cv2.CAP_PROP_POS_MSEC, max(0, t0 - 1 / _fps) * 1000); prev = None
    while True:
        t = _cap.get(cv2.CAP_PROP_POS_MSEC) / 1000; ok, f = _cap.read()
        if not ok or t > t1: return None
        g = cv2.resize(cv2.cvtColor(f, cv2.COLOR_BGR2GRAY), (96, 170)).astype(np.float32)
        if prev is not None and t >= t0 and np.abs(g - prev).mean() > a.mozgas: return t
        prev = g
mid = lambda w: (w["start"] + w["end"]) / 2
for k, s in enumerate(sz):
    bent = [w for w in W if not w.get("struck") and s["be"] - 0.05 <= mid(w) <= s["ki"] + 0.05]
    if not bent: continue
    elotte_ki = sz[k - 1]["ki"] if k else 0.0; utana_be = sz[k + 1]["be"] if k + 1 < len(sz) else 1e9
    regi = (s["be"], s["ki"])
    if s["be"] - elotte_ki >= a.res:   # blokk eleje
        szomsz = max([w["end"] for w in W if w["end"] <= bent[0]["start"] + 0.01] or [0.0])
        on = kezdet(bent[0]["start"], szomsz)
        # a kezdet nem kerülhet a régi (levegő-lecsípett) pontnál korábbra (STB_26_11_11: 110,6 s)
        if on is not None:
            s["be"] = round(max(szomsz, elotte_ki, regi[0] - 0.02, on - a.elotte), 3)
            mv = mozgas_vege(s["be"], on) if a.mozgas > 0 else None
            if mv is not None:
                s["be"] = round(min(on - 0.02, mv + 1 / _fps), 3); print(f"  mozgás a ráhagyásban ({on:.2f} előtt) -> kezdet {s['be']:.2f}")
    if utana_be - s["ki"] >= a.res:    # blokk vége
        szomsz = min([w["start"] for w in W if w["start"] >= bent[-1]["end"] - 0.01] or [1e9])
        off = veg(bent[-1]["end"], szomsz)
        if off is not None:
            s["ki"] = round(min(szomsz, utana_be, off + a.utana), 3)
            mk = mozgas_kezdete(off, s["ki"]) if a.mozgas > 0 else None
            if mk is not None:
                s["ki"] = round(max(off + 0.02, mk - 1 / _fps), 3); print(f"  mozgás az utóhagyásban ({off:.2f} után) -> vég {s['ki']:.2f}")
    s["hang_elotte"] = s["hang_utana"] = 0.0
    if (s["be"], s["ki"]) != regi:
        print(f"  {regi[0]:7.2f}–{regi[1]:7.2f} -> {s['be']:7.2f}–{s['ki']:7.2f}  „{bent[0]['w']} … {bent[-1]['w']}”")
print(f"összesen: {sum(s['ki'] - s['be'] for s in sz):.2f} s, {len(sz)} szakasz")
if not a.proba:
    shutil.copy(os.path.join(M, "vagas.json"), os.path.join(M, "vagas_blokk_elott.json"))
    json.dump(v, open(os.path.join(M, "vagas.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("-> vagas.json (mentés: vagas_blokk_elott.json); utána: vag.py")
