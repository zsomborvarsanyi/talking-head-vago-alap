"""Szakaszhatárok finomítása a HANGBÓL (2026-11-23, STA_26_11_23, a felhasználó: „amikor nagyobb szövegek vannak kivágva,
nagyon sok szünetet hagy benne, benne hagyja, hogy hangosan levegőt veszek, és nem kezdődik rögtön a szöveggel”).

Ok: a whisper a szó kezdetét a belégzésre, a végét a következő csendre teszi, ezért a szóidőkből számolt vágás (−0,10 / +0,12 s)
levegővétellel indul, és a szakaszon belüli 0,25–0,40 s-os csendek is bent maradnak („hogy … lásd … azt, … hogy”).

Használat:  python hatar_finomit.py <mappa> [--forras vagas.json] [--min-szunet 0.25] [--proba]
  A `vagasterv.py --statikus` UTÁN, a `vag.py` ELŐTT. Bemenet a vagas.json (ha nincs: vagas_javaslat.json), kimenet a
  vagas.json (az előző mentése: vagas_hatar_elott.json) + hatar_finomit.md (mit vágott, mit utasított el).
Mit csinál szakaszonként:
  1. eleje: az első ZÖNGÉS (periodikus, 70–400 Hz-es alaphang) kocka elé 50 ms, a közvetlenül előtte álló mássalhangzó
     (sz, h, f: hangos, de nem zöngés) bent marad; a belégzés, csend kimarad.
  2. vége: az utolsó zöngés kocka + a lecsengő mássalhangzó + 60 ms.
  3. belül: minden ≥ --min-szunet hosszú csend vagy levegővétel kivágva (két szakaszra bont).
  MINDEN vágást ellenőriz: a vágás előtti és utáni hangot külön átírja (whisper), és csak akkor fogadja el, ha a szavak
  ugyanazok. Így szót nem vág le (a halk, suttogó újrakezdés is megmarad), csak csendet és levegőt.
"""
import argparse, json, os, re, shutil, sys, wave
import numpy as np
sys.stdout.reconfigure(encoding="utf-8"); sys.stderr.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from kozos import ut

ap = argparse.ArgumentParser(); ap.add_argument("mappa"); ap.add_argument("--forras", default=None)
ap.add_argument("--min-szunet", type=float, default=0.25); ap.add_argument("--proba", action="store_true")
a = ap.parse_args(); M = a.mappa
forras = a.forras or ("vagas.json" if os.path.exists(os.path.join(M, "vagas.json")) else "vagas_javaslat.json")
V = json.load(open(os.path.join(M, forras), encoding="utf-8"))
w_ = wave.open(os.path.join(M, "hang.wav")); SR = w_.getframerate()
H = np.frombuffer(w_.readframes(w_.getnframes()), np.int16).astype(np.float32)
HOP = SR // 100                                                    # 10 ms kockák

# --- kockánkénti jellemzők: teljes sáv dB, 100–900 Hz dB, periodicitás (zöngésség) ---
win = int(.04 * SR); n = (len(H) - win) // HOP
F = np.lib.stride_tricks.sliding_window_view(H, win)[::HOP][:n]; F = F - F.mean(1, keepdims=True)
X = np.fft.rfft(F * np.hanning(win), axis=1); P = np.abs(X) ** 2; fq = np.fft.rfftfreq(win, 1 / SR)
FU = 10 * np.log10(P.sum(1) + 1) - 90; LO = 10 * np.log10(P[:, (fq >= 100) & (fq <= 900)].sum(1) + 1) - 90
AC = np.fft.irfft(np.abs(np.fft.rfft(F, n=2 * win, axis=1)) ** 2, axis=1)[:, :win]
PER = AC[:, int(SR / 400):int(SR / 70) + 1].max(1) / (AC[:, 0] + 1e-6)
# referencia: a beszéd tipikus szintje (a kockák felső fele, ahol zöngés)
REF = float(np.median(FU[(PER > 0.6)])); REF_LO = float(np.median(LO[(PER > 0.6)]))
zonges = (PER > 0.5) & (LO > REF_LO - 25)
hangos = FU > REF - 20                                             # mássalhangzó is (sz, s, h), a halk levegő nem
csend = FU < REF - 30
k = lambda t: int(round(t * 100)); t_ = lambda i: i / 100

from faster_whisper import WhisperModel
MOD = WhisperModel(os.path.join(ut("whisper_modellek"), "large-v3-turbo"), compute_type="int8")
norm = lambda s: [re.sub(r"[^\wáéíóöőúüű]", "", x.lower()) for x in s.split()]
_cache = {}
def szoveg(darabok):
    """darabok: [(t0, t1), …] összefűzve, 0,3 s csenddel körítve → normalizált szólista."""
    kulcs = tuple((round(x, 2), round(y, 2)) for x, y in darabok)
    if kulcs in _cache: return _cache[kulcs]
    z = np.zeros(int(.3 * SR), np.float32)
    jel = np.concatenate([z] + [H[int(x * SR):int(y * SR)] for x, y in darabok] + [z]) / 32768.0
    s, _ = MOD.transcribe(jel, language="hu", vad_filter=False, condition_on_previous_text=False, temperature=0.0)
    r = [w for w in norm(" ".join(g.text for g in s)) if w]; _cache[kulcs] = r; return r

def egyezik(eredeti, uj):
    return szoveg(eredeti) == szoveg(uj)

naplo = ["# Szakaszhatár-finomítás", "", f"forrás: {forras}, referencia {REF:.1f} dB, min. szünet {a.min_szunet} s", ""]
uj_sz = []; ossz_ki = 0.0
for si, s in enumerate(V["szegmensek"]):
    be, ki = s["be"], s["ki"]
    if s.get("hang_elotte") or s.get("hang_utana") or s.get("jel_ok") is False:
        uj_sz.append(s); continue
    # 1. eleje
    i = k(be); vege = min(k(ki), i + 150)
    on = next((j for j in range(i, vege) if zonges[j:j + 4].all()), None)
    if on is not None and t_(on) - be > 0.12:
        j = on
        while j > i and (hangos[j - 1] or hangos[max(i, j - 2)]) and on - j < 25: j -= 1   # mássalhangzó a zönge előtt
        jel = max(be, t_(j) - 0.05)
        veg = min(ki, jel + 2.5)
        if jel - be > 0.08:
            if egyezik([(be, veg)], [(jel, veg)]):
                naplo.append(f"- #{si} eleje {be:.2f} → {jel:.2f} (−{jel - be:.2f} s)"); ossz_ki += jel - be; be = jel
            else:
                naplo.append(f"- #{si} eleje {be:.2f} → {jel:.2f} ELUTASÍTVA (más szöveg)")
    # 2. vége
    i0 = max(k(be), k(ki) - 150); off = next((j for j in range(k(ki) - 1, i0, -1) if zonges[j - 3:j + 1].all()), None)
    if off is not None:
        j = off
        while j < k(ki) - 1 and hangos[j + 1] and j - off < 20: j += 1
        jki = min(ki, t_(j) + 0.06)
        if ki - jki > 0.08:
            eleje = max(be, jki - 2.5)
            if egyezik([(eleje, ki)], [(eleje, jki)]):
                naplo.append(f"- #{si} vége {ki:.2f} → {jki:.2f} (−{ki - jki:.2f} s)"); ossz_ki += ki - jki; ki = jki
            else:
                naplo.append(f"- #{si} vége {ki:.2f} → {jki:.2f} ELUTASÍTVA (más szöveg)")
    # 3. belső szünetek / levegővétel
    darabok = [[be, ki]]
    nem_beszed = csend | (~zonges & ~hangos)
    j = k(be) + 5
    while j < k(ki) - 5:
        if nem_beszed[j]:
            e = j
            while e < k(ki) - 5 and nem_beszed[e]: e += 1
            if t_(e - j) >= a.min_szunet:
                c0, c1 = t_(j) + 0.05, t_(e) - 0.04
                kor0, kor1 = max(be, c0 - 1.5), min(ki, c1 + 1.5)
                if egyezik([(kor0, kor1)], [(kor0, c0), (c1, kor1)]):
                    d = darabok[-1]; darabok[-1] = [d[0], c0]; darabok.append([c1, d[1]])
                    naplo.append(f"- #{si} belső szünet {c0:.2f}–{c1:.2f} kivágva ({c1 - c0:.2f} s)"); ossz_ki += c1 - c0
                else:
                    naplo.append(f"- #{si} belső szünet {c0:.2f}–{c1:.2f} ELUTASÍTVA (más szöveg)")
            j = e
        j += 1
    for d0, d1 in darabok:
        if d1 - d0 < 0.15: continue
        u = dict(s); u["be"], u["ki"] = round(d0, 3), round(d1, 3)
        if len(darabok) > 1: u["be_cue"] = u.get("be_cue", "") + " (hatar_finomit)"
        uj_sz.append(u)

naplo += ["", f"Összesen kivágva: {ossz_ki:.2f} s; szakaszok: {len(V['szegmensek'])} → {len(uj_sz)}"]
open(os.path.join(M, "hatar_finomit.md"), "w", encoding="utf-8").write("\n".join(naplo))
print("\n".join(naplo[-40:]))
if not a.proba:
    ki_ut = os.path.join(M, "vagas.json")
    if os.path.exists(ki_ut): shutil.copy(ki_ut, os.path.join(M, "vagas_hatar_elott.json"))
    V["szegmensek"] = uj_sz; V["hatar_finomit"] = True
    json.dump(V, open(ki_ut, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("-> vagas.json")
