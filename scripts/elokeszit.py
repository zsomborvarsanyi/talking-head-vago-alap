"""Közös előkészítés EGY hívásban (2026-11-09, tokentakarékosság): mappa + nyers.mp4 → átirat → képi jelek (mozgó
felvételnél) → rejtett újrakezdések. A részszkriptek teljes kimenete az `elokeszit.log`-ba megy; a konzolra csak egy
tömör összefoglaló kerül (≈ 15 sor), hogy az agentnek ne kelljen nagy JSON-t vagy hosszú listát olvasnia.

Használat:  python elokeszit.py <nyers.mp4 | videomappa> [--nev MZA_26_11_12] [--marka MZA] [--statikus | --mozgo] [--ujra]
  - ha videófájlt kap: <munkamappa>/<nev>/ mappát csinál, oda másolja nyers.mp4-ként (a név alapból a fájlnévből)
  - a márka a név előtagjából (MZA_/MZB_/STA_/STB_/INTV_), --marka felülírja; statikus-e: markak.json → "felvetel"
  - a kész lépéseket kihagyja (szavak.json, jelek.md, rejtett_ismetles.md megvan), --ujra: mindent újra
Utána olvasandó (kicsik): atirat.md, rejtett_ismetles.md (gyanús helyek), mozgónál jelek.md összesítője (itt kiírva).
"""
import argparse, json, os, re, shutil, subprocess, sys, time
sys.stdout.reconfigure(encoding="utf-8"); sys.stderr.reconfigure(encoding="utf-8")
S = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, S)
from kozos import ut

ap = argparse.ArgumentParser(); ap.add_argument("forras", nargs="+"); ap.add_argument("--nev"); ap.add_argument("--marka")
g = ap.add_mutually_exclusive_group(); g.add_argument("--statikus", action="store_true"); g.add_argument("--mozgo", action="store_true")
ap.add_argument("--ujra", action="store_true")
a = ap.parse_args()

# 2026-11-26 (INTV_26_11_11): több fájl (a videó részei) → osszefuz.py: sorrend a fájlnév/creation_time szerint, közös 30 fps,
# a hang a saját képhosszára pótolva, egy nyers.mp4 (+ nyers.json a részhatárokkal)
if len(a.forras) > 1:
    if not a.nev: sys.exit("Több rész összefűzéséhez kell a --nev.")
    M = os.path.join(ut("munkamappa"), a.nev); os.makedirs(M, exist_ok=True)
    if not os.path.exists(os.path.join(M, "nyers.mp4")):
        subprocess.run([sys.executable, "-I", os.path.join(os.path.dirname(os.path.abspath(__file__)), "osszefuz.py"),
                        os.path.join(M, "nyers.mp4"), *a.forras], check=True)
    a.forras = a.forras[0]
elif os.path.isdir(a.forras[0]):
    a.forras = a.forras[0]; M = os.path.abspath(a.forras)
else:
    a.forras = a.forras[0]
    nev = a.nev or os.path.splitext(os.path.basename(a.forras))[0]
    _mk = json.load(open(os.path.join(S, "markak.json"), encoding="utf-8")); _el = nev.split("_")[0].upper()
    if not a.marka and (_el not in _mk or _el.startswith("_") or not isinstance(_mk[_el], dict)):
        sys.exit(f"Ismeretlen márka: {_el!r} (a fájlnév eleje). Vedd fel: references/uj_marka.md, vagy add meg: --marka <KOD>")
    M = os.path.join(ut("munkamappa"), nev); os.makedirs(M, exist_ok=True)
    cel = os.path.join(M, "nyers.mp4")
    if not os.path.exists(cel):
        shutil.copy2(a.forras, cel)
NEV = os.path.basename(M); V = os.path.join(M, "nyers.mp4")
if not os.path.exists(V): sys.exit(f"Nincs nyers.mp4 a mappában: {M}")
markak = json.load(open(os.path.join(S, "markak.json"), encoding="utf-8"))
elotag = NEV.split("_")[0].upper()
MARKA = a.marka or {"STA": "STA"}.get(elotag, elotag)
if MARKA not in markak or not isinstance(markak[MARKA], dict) or str(MARKA).startswith("_"):
    sys.exit(f"Ismeretlen márka: {MARKA!r} (a fájlnév eleje). Vedd fel: references/uj_marka.md, vagy add meg: --marka <KOD>")
statikus = a.statikus or (not a.mozgo and markak.get(MARKA, {}).get("felvetel", "mozgo") == "statikus")
LOG = os.path.join(M, "elokeszit.log")


def futtat(nev, args, kesz_fajl):
    if not a.ujra and os.path.exists(os.path.join(M, kesz_fajl)):
        return f"{nev}: megvolt"
    t0 = time.time()
    with open(LOG, "a", encoding="utf-8") as lg:
        lg.write(f"\n===== {nev} {' '.join(args)}\n"); lg.flush()
        r = subprocess.run([sys.executable, "-I", os.path.join(S, args[0])] + args[1:], stdout=lg, stderr=subprocess.STDOUT,
                           env=dict(os.environ, PYTHONIOENCODING="utf-8"))
    if r.returncode != 0: sys.exit(f"[!] {nev} hibával állt le (exit {r.returncode}); részletek: {LOG} vége")
    return f"{nev}: {time.time() - t0:.0f} s"


lepesek = [futtat("átirat", ["atirat.py", V, M], "szavak.json")]
# 2026-11-26 (INTV_26_11_09, a felhasználó: „ez egy több sessionben is folyamatosan előforduló hiba”): kényszerített illesztés
# (igazit.py, wav2vec2-hu) MINDEN márkán, ha a markak.json "igazit" kapcsoló (alap: _alap) be van kapcsolva. A whisper a szünet
# utáni első szót 0,3–0,4 s-mal korábbra, néha későbbre teszi; az illesztés ~10–20 ms pontos (mérve: Két/Egy/13 → +13/+12/0 ms),
# és csak ~0,35× valós időbe kerül. A szavak.json-t frissíti (eredeti: szavak_whisper.json), így a szövegjavító, a vágásterv, a
# felirat és a díszítés is a pontos időt kapja. Ha a modell nincs a gépen: figyelmeztet, a régi működés megy tovább.
_ig = markak.get(MARKA, {}).get("igazit", markak.get("_alap", {}).get("igazit", False))
if _ig:
    if os.path.isdir(os.path.join(ut("modellek"), "wav2vec2-hu")):
        lepesek.append(futtat("szóhatár-illesztés", ["igazit.py", M], "igazit.json"))
    else:
        lepesek.append("szóhatár-illesztés: [!] NINCS MODELL (python -I scripts/telepit.py --telepit) → a whisper pontatlan szóidejével megy tovább")
if not statikus:
    lepesek.append(futtat("képi jelek", ["kepelemzes.py", V, M], "jelek.md"))
lepesek.append(futtat("rejtett újrakezdés", ["rejtett_ismetles.py", M], "rejtett_ismetles.md"))
# 2026-11-26 (INTV_26_11_11): a hosszú, belső csendes szóba vont újrakezdés automatikus javítása (szóidők az utolsó felmondásra)
if markak.get("_alap", {}).get("ujrakezdes_javit"):
    lepesek.append(futtat("újrakezdés-javítás", ["ujrakezdes_javit.py", M], "ujrakezdes.md"))
# 2026-12-05 (MZB_26_12_07, a felhasználó): fejfordítás után gyorsan újrakezdett, 1,0 s-os felmondás kimaradt az átiratból
# (a lefedettség-jelzés csak 1,2 s felett szólt) → a rövid, szó nélküli hangos szakaszokat külön átírjuk és beszúrjuk.
if markak.get("_alap", {}).get("lefedes_potol"):
    lepesek.append(futtat("átirat-pótlás", ["lefedes_potol.py", M], "lefedes.md"))

# ---- tömör összefoglaló ----
szavak = json.load(open(os.path.join(M, "szavak.json"), encoding="utf-8"))
szegm = json.load(open(os.path.join(M, "szegmensek.json"), encoding="utf-8"))
hossz = szavak[-1]["end"] if szavak else 0
ism = sum(1 for s in szegm if s.get("ismetles_ezzel") is not None)
biz = sum(1 for w in szavak if w.get("p", 1) < 0.5)
hosszu = [w for w in szavak if w["end"] - w["start"] > 1.2]
print(f"{NEV} · márka {MARKA} · {'statikus' if statikus else 'mozgó'} · {hossz:.1f} s · {len(szavak)} szó · {len(szegm)} szegmens")
print("  " + " | ".join(lepesek))
print(f"  ismétlés-gyanús szegmens: {ism} · bizonytalan szó: {biz} · 1,2 s-nál hosszabb szó (energiát nézd!): {len(hosszu)}"
      + (" → " + ", ".join(f"{w['w']}@{w['start']:.1f}" for w in hosszu[:6]) if hosszu else ""))
# 2026-11-26 (INTV_26_11_09): a whisper egy TELJES, hangos felmondást kihagyott (71,7–76,9 s: a jó tolóajtós felvétel), és a
# rosszabb került a videóba. Jelzés: legalább 1,2 s hosszú beszédhangos szakasz (50 ms RMS a csúcs 15 dB-es sávjában), amelyre
# egyetlen szó sem esik → darabos újraátírás kell (faster-whisper a szakaszra), mielőtt kihúzást/vágást tervezel.
try:
    import numpy as _np, wave as _wave
    with _wave.open(os.path.join(M, "hang.wav")) as _wf:
        _sr = _wf.getframerate(); _x = _np.frombuffer(_wf.readframes(_wf.getnframes()), _np.int16).astype(_np.float32) / 32768
    _w = int(_sr * 0.05); _db = 20 * _np.log10(_np.sqrt((_x[:len(_x) // _w * _w].reshape(-1, _w) ** 2).mean(1)) + 1e-9)
    _thr = max(-38.0, float(_np.percentile(_db, 95)) - 15); _fel = _db > _thr
    _fed = _np.zeros(len(_db), bool)
    for _sz in szavak: _fed[int(_sz["start"] / 0.05):int(_sz["end"] / 0.05) + 1] = True
    _ures, _k = [], None
    for _i, (_f, _c) in enumerate(zip(_fel, _fed)):
        _ki = _f and not _c
        if _ki and _k is None: _k = _i
        if not _ki and _k is not None:
            if (_i - _k) * 0.05 >= 0.3: _ures.append([_k * 0.05, _i * 0.05])
            _k = None
    _ossz = []                                   # a beszéd közti rövid szünetek összevonása (0,4 s-on belül)
    for a_, b_ in _ures:
        if _ossz and a_ - _ossz[-1][1] < 0.4: _ossz[-1][1] = b_
        else: _ossz.append([a_, b_])
    _hosszu = [(a_, b_) for a_, b_ in _ossz if b_ - a_ >= (0.5 if markak.get("_alap", {}).get("lefedes_potol") else 1.2)]
    if _hosszu: print("  [!] ÁTIRAT NÉLKÜLI HANGOS SZAKASZ (kihagyott felmondás?): " + ", ".join(f"{a_:.1f}–{b_:.1f} s" for a_, b_ in _hosszu)
                      + " → írd át darabosan (faster-whisper a szakaszra), és nézd meg, nem ez-e az utolsó, jó felmondás")
except Exception as _e: print(f"  (átirat-lefedettség ellenőrzés kihagyva: {_e})")
rj = os.path.join(M, "rejtett_ismetles.md")
if os.path.exists(rj):
    gy = [l for l in open(rj, encoding="utf-8") if "GYANÚS" in l]
    print(f"  rejtett újrakezdés: {len(gy)} gyanús hely" + (" → rejtett_ismetles.md" if gy else ""))
uj = os.path.join(M, "ujrakezdes.md")
if os.path.exists(uj):
    jv = [l.strip() for l in open(uj, encoding="utf-8") if l.startswith("- **javítva**")]
    if jv: print(f"  hosszú szóba vont újrakezdés: {len(jv)} automatikusan javítva (a kihúzási javaslatát vedd fel a dontesek.json-ba) → ujrakezdes.md")
if not statikus and os.path.exists(os.path.join(M, "jelek.md")):
    fej, db = None, {}
    for l in open(os.path.join(M, "jelek.md"), encoding="utf-8"):
        if l.startswith("## "): fej = l[3:].split("(")[0].split(":")[0].strip(); db[fej] = []
        elif fej and l.startswith("- ") and l.strip() != "- nincs": db[fej].append(l[2:].strip())
    for k, v in db.items():
        if k.startswith("Arc"): continue
        print(f"  {k}: {len(v)}" + (" → " + "; ".join(v[:4]) + (" …" if len(v) > 4 else "") if v else ""))
# 2026-12-05 (MZB_26_12_07, a felhasználó): ha az átiratban Promó vagy kalóriaszámlálás szerepel, az Promó-ág automatikusan
# fut (markak.json <márka>.promo_auto; MZA, MZB, STA). A whisper az „Promó”-t „promo”/„a limó” alakban is írhatja.
if markak.get(MARKA, {}).get("promo_auto"):
    _szoveg = " ".join(w["w"] for w in szavak).lower()
    _tal = sorted(set(m.group(0) for m in re.finditer(r"\ba ?lim[oó]\w*|kalóri\w*\W+(?:\w+\W+)?(?:számol|számlál|követ|app)\w*|kalóriaszám\w*", _szoveg)))
    # 2026-12-05: gyengébb jel (az Promó valamelyik témája) → nem automatikus, a felhasználótól kérdezd meg, Promó-e
    _gyanu = sorted(set(m.group(0) for m in re.finditer(r"\b(?:fogy\w*|leadni|súly\w*|kiló\w*|applikáció\w*|alkalmazás\w*|app\w*|videó\w*|lecké\w*|bevásárló\w*|recept\w*|étrend\w*|étkezés\w*|makró\w*|fehérjé\w*|szokás\w*)", _szoveg)))
    if not _tal and _gyanu: print("  [?] PROMO-GYANÚ (" + ", ".join(_gyanu[:6]) + "): KÉRDEZD MEG a felhasználót, Promó-ág legyen-e")
    if _tal: print("  [!] PROMO-ÁG AUTOMATIKUSAN (" + ", ".join(_tal[:5]) + "): olvasd a references/marka/promo.md-t, a végére Promó-promó + záró CTA")
print(f"  következő: olvasd az atirat.md-t ({os.path.getsize(os.path.join(M, 'atirat.md')) // 1024 + 1} KB), írd meg a dontesek.json-t, "
      f"majd javaslat.py → szovegjavito.py feltolt (kulcs nélkül: szovegjavito.py helyi) (lépés: references/lepesek/1_atirat.md)")
