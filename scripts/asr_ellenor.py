"""Automatikus átirat-ellenőrzés a gyanús helyeken (2026-11-23, STA_26_11_23; a felhasználó: „ha valahol más a szószám, mint
amit a görbe mond, azt írjuk át újra erősebb vagy más modellel, teljesen automatikusan”).

Lépések:
  1. `szotag_ellenor.py` (ha még nincs friss `szotag_ellenor.json`): a leírt szöveg szótagszáma ↔ a hang szótagmagjai.
  2. A jelölt egységeket (hosszú szó belső csenddel, többlet-szótagos ablak) KÜLÖN kivágva, PROMPT ÉS ELŐZMÉNY NÉLKÜL újra
     átírja két modellel: large-v3 (erősebb) és large-v3-turbo; hosszú szónál a belső csenddel elválasztott zöngés
     hangcsomókat egyenként is (a STA_26_11_23 „tudok” = „Mert itt lök” csak így derült ki).
  3. Összevetés a szavak.json szövegével:
     - REJTETT_ISMETLES: a hallott szöveg több szó, és ismétli a környezetét (újrakezdés egy szóba vonva);
     - ELTERES: a két modell vagy a modell és az átirat eltér (más szó / hallucináció);
     - rendben: mindkét modell ugyanazt hallja, mint az átirat.
Kimenet: <mappa>/asr_ellenor.md + <mappa>/asr_ellenor.json:
  {"bizonytalan_ido": [t, …], "esetek": [{"t0", "t1", "tipus", "atirat", "v3", "turbo", "darabok": [...], "javaslat"}]}
  A `javaslat.py` a `markak.json` <márka>.asr_ellenor kapcsolóval a bizonytalan_ido-kat sárgára (uncertain) teszi a felületen;
  a REJTETT_ISMETLES esetet az agent a dontesek.json-ban kezeli (az utolsó felmondás marad, a szóidő arra kerül).
Használat:  python asr_ellenor.py <mappa> [--forras szavak.json] [--szalak 2] [--modell large-v3]
Erőforrás: cpu_threads alapból 2 (párhuzamos rendernél se fogja meg a gépet; egyedül futva --szalak 6); a large-v3 int8 ~2,5 GB RAM.
A large-v3 csak a teljes jelölt egységet írja át (beam 5), a hangcsomókat a turbo mohón (beam 1).
"""
import os, sys
# 2026-11-24: szálkorlát MINDEN numerikus könyvtárra (numpy/MKL/OpenMP/ctranslate2/torch), a nehéz importok ELŐTT — a
# cpu_threads/torch.set_num_threads önmagában kevés volt (párhuzamos rendernél ~4 magot fogott). --szalak N (alap 2).
_SZ = next((sys.argv[i + 1] for i, x in enumerate(sys.argv) if x == "--szalak" and i + 1 < len(sys.argv)), None)
if _SZ is None:   # 2026-11-26: gépenkénti erőforrás-elosztó (kapcsoló nélkül a régi 2)
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from eroforras import szal as _esz
    _SZ = str(_esz("asr_ellenor", None, 2)); sys.argv += ["--szalak", _SZ]

for _v in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMEXPR_NUM_THREADS", "CT2_NUM_THREADS"):
    os.environ[_v] = _SZ
import argparse, json, os, re, subprocess, sys, wave
import numpy as np
sys.stdout.reconfigure(encoding="utf-8"); sys.stderr.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kozos import ut
import szotag_ellenor as SZ

ap = argparse.ArgumentParser(); ap.add_argument("mappa"); ap.add_argument("--forras", default="szavak.json")
ap.add_argument("--szalak", type=int, default=2); ap.add_argument("--modell", default="large-v3")
a = ap.parse_args(); M = a.mappa
szavak = json.load(open(os.path.join(M, a.forras), encoding="utf-8"))
sj = os.path.join(M, "szotag_ellenor.json")
if not (os.path.exists(sj) and json.load(open(sj, encoding="utf-8")).get("forras") == a.forras
        and os.path.getmtime(sj) >= os.path.getmtime(os.path.join(M, a.forras))):
    subprocess.run([sys.executable, "-I", os.path.join(os.path.dirname(os.path.abspath(__file__)), "szotag_ellenor.py"), M,
                    "--forras", a.forras], check=True, stdout=subprocess.DEVNULL)
SJ = json.load(open(sj, encoding="utf-8"))
jeloltek = [x for x in SJ["ablakok"] if x["jel"]]
# átfedő egységek összevonása (a szó és a mondatablak ugyanott)
jeloltek.sort(key=lambda x: x["t0"]); egys = []
for x in jeloltek:
    if egys and x["t0"] < egys[-1]["t1"]:
        e = egys[-1]; e["t0"] = min(e["t0"], x["t0"]); e["t1"] = max(e["t1"], x["t1"])
        e["szavak"] = sorted(set(e["szavak"]) | set(x["szavak"])); e["jelek"].append(f"{x['tipus']}:{x['jel']}")
        e["belso_csend"] = e["belso_csend"] or x.get("belso_csend", False)
    else:
        egys.append({"t0": x["t0"], "t1": x["t1"], "szavak": list(x["szavak"]), "jelek": [f"{x['tipus']}:{x['jel']}"],
                     "belso_csend": x.get("belso_csend", False)})

w_ = wave.open(os.path.join(M, "hang.wav")); SR = w_.getframerate()
H = np.frombuffer(w_.readframes(w_.getnframes()), np.int16).astype(np.float32)
LO, FU, PER = SZ.jellemzok(H, SR); REF = float(np.median(FU[PER > 0.6]))
from faster_whisper import WhisperModel
WM = ut("whisper_modellek")
modellek = {}
for nev in (a.modell, "large-v3-turbo"):
    p = os.path.join(WM, nev)
    if not os.path.isfile(os.path.join(p, "model.bin")): print(f"  [!] nincs modell: {p} (telepit.py --telepit letölti)"); continue
    try: modellek[nev] = WhisperModel(p, compute_type="int8", cpu_threads=a.szalak)
    except Exception as ex: print(f"  [!] a modell nem tölthető be (félbemaradt letöltés?): {p}: {ex}")
if not modellek: sys.exit("asr_ellenor.py: nincs whisper-modell")
norm = lambda s: [y for y in (re.sub(r"[^\wáéíóöőúüű]", "", x.lower()) for x in s.split()) if y]


def atir(t0, t1, m, beam=5):
    z = np.zeros(int(.4 * SR), np.float32)
    jel = np.concatenate([z, H[int(max(0, t0) * SR):int(t1 * SR)] / 32768.0, z])
    s, _ = m.transcribe(jel, language="hu", vad_filter=False, condition_on_previous_text=False, temperature=0.0,
                        word_timestamps=True, beam_size=beam)
    return [(w.word.strip(), round(t0 - 0.4 + w.start, 2), round(t0 - 0.4 + w.end, 2)) for g in s for w in g.words]


def csomok(t0, t1):
    """A szó belsejében ≥ 0,15 s csenddel elválasztott hangos csomók (az újrakezdés határa)."""
    i0, i1 = int(t0 * 100), int(t1 * 100); hang = FU[i0:i1] > REF - 28; cs = []; j = 0
    while j < len(hang):
        if hang[j]:
            e = j
            while e < len(hang) and (hang[e] or (e + 15 < len(hang) and hang[e:e + 15].any())): e += 1
            if (e - j) >= 8: cs.append((t0 + j / 100 - 0.03, t0 + e / 100 + 0.03))
            j = e
        j += 1
    return cs


esetek = []; biz = []
for e in egys:
    t0, t1 = e["t0"] - 0.25, e["t1"] + 0.25
    atirat = [szavak[i]["w"] for i in e["szavak"]]
    hallott = {n: atir(t0, t1, m) for n, m in modellek.items()}
    darabok = []
    if e["belso_csend"] or e["t1"] - e["t0"] < 2.0:
        for c0, c1 in csomok(e["t0"], e["t1"]):
            # a csomókat csak a gyors modell írja át, mohó dekódolással (STA_26_11_23: mindkét modellel, beam 5-tel 23 perc volt)
            gy = "large-v3-turbo" if "large-v3-turbo" in modellek else next(iter(modellek))
            darabok.append({"t0": round(c0, 2), "t1": round(c1, 2), gy: " ".join(w for w, *_ in atir(c0, c1, modellek[gy], beam=1))})
    # a várt szöveg: minden szó, amelynek a közepe a (ráhagyásos) kivágásba esik — különben a szomszéd szó „többlet”
    A = norm(" ".join(w["w"] for w in szavak if t0 <= (w["start"] + w["end"]) / 2 < t1))
    V = {n: norm(" ".join(w for w, *_ in h)) for n, h in hallott.items()}
    D = [norm(" ".join(d.get(n, "") for d in darabok)) for n in modellek if any(n in d for d in darabok)] if darabok else []
    # környezet (±4 szó) – ismétlés-ellenőrzéshez
    i0, i1 = min(e["szavak"]), max(e["szavak"])
    kor = norm(" ".join(w["w"] for w in szavak[max(0, i0 - 4):i1 + 5]))
    import difflib
    hason = lambda x, y: difflib.SequenceMatcher(a=x, b=y).ratio() >= 0.6
    hosszabb = max([len(v) for v in V.values()] + [len(d) for d in D] + [0])
    # ismétlés: a hallott szövegben ≥ 1 szóval több van, és a többlet a környezet egy szavának (közel) ismétlése
    def tobb_ismetel(v):
        if len(v) <= len(A): return False
        sm = difflib.SequenceMatcher(a=A, b=v, autojunk=False); extra = []
        for op, i1, i2, j1, j2 in sm.get_opcodes():
            if op in ("insert", "replace") and (j2 - j1) > (i2 - i1): extra += v[j1:j2]
        return any(any(hason(x, y) for y in kor) for x in extra)
    ismetel = any(tobb_ismetel(v) for v in list(V.values()) + D)
    egyezik = all(len(v) == len(A) and all(hason(x, y) for x, y in zip(v, A)) for v in V.values())
    if ismetel:
        tipus = "REJTETT_ISMETLES"
    elif not egyezik:
        tipus = "ELTERES"
    else:
        tipus = "rendben"
    jav = ""
    if tipus == "REJTETT_ISMETLES":
        jav = ("A szakaszban több felmondás van, mint amennyi szó az átiratban: az utolsó felmondás maradjon; a megtartott szavak "
               "idejét tedd az utolsó csomóra (darabok), az előtte lévő felmondást húzd ki.")
    elif tipus == "ELTERES":
        jav = "A modellek mást hallanak: hallgasd vissza; ha az erősebb modell (large-v3) szövege a jó, `csere`."
    if tipus != "rendben":
        biz += sorted({round(szavak[i]["start"] + 0.01, 2) for i in e["szavak"]})
    esetek.append({"t0": round(t0, 2), "t1": round(t1, 2), "jelek": e["jelek"], "tipus": tipus, "atirat": " ".join(atirat),
                   **{n: " ".join(w for w, *_ in h) for n, h in hallott.items()}, "darabok": darabok, "javaslat": jav})

ki = ["# ASR-ellenőrzés (szótagszám → célzott újraátírás)", "",
      f"modellek: {', '.join(modellek)}; jelölt egység: {len(egys)}", ""]
for x in esetek:
    ki.append(f"- **{x['tipus']}** `{x['t0']:.2f}–{x['t1']:.2f}` ({', '.join(x['jelek'])})  ")
    ki.append(f"  átirat: „{x['atirat']}”  ")
    for n in modellek: ki.append(f"  {n}: „{x.get(n, '')}”  ")
    for d in x["darabok"]:
        ki.append(f"  csomó {d['t0']:.2f}–{d['t1']:.2f}: " + " · ".join(f"{n}: „{d[n]}”" for n in modellek if n in d) + "  ")
    if x["javaslat"]: ki.append(f"  → {x['javaslat']}")
n_r = sum(x["tipus"] == "REJTETT_ISMETLES" for x in esetek); n_e = sum(x["tipus"] == "ELTERES" for x in esetek)
ki += ["", f"Rejtett ismétlés: {n_r}, eltérés: {n_e}, rendben: {len(esetek) - n_r - n_e}; bizonytalanra jelölt szó: {len(biz)}"]
open(os.path.join(M, "asr_ellenor.md"), "w", encoding="utf-8").write("\n".join(ki))
json.dump({"forras": a.forras, "bizonytalan_ido": sorted(set(biz)), "esetek": esetek},
          open(os.path.join(M, "asr_ellenor.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("\n".join(ki))
