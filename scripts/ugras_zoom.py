"""Ugrásvágás-zoom javaslat statikus talking headhez (STA/Dóra, 2026-11-07). Token nélkül fut.

Statikus felvételen a kihúzások helyén a kép ugrik (jump cut). A felhasználó szabálya:
  • vegyesen: ahol a fej a vágás két oldalán szinte ugyanott van (az ugrás hibának hatna), ott váltakozó punch-in;
    ahol a fej már magától sokat mozdult, ott sima ugrásvágás marad;
  • ha zoom van, legyen JELENTŐS, ne hibának tűnjön (a PunchIn 1,3 alatt kamera-ugrálásnak hatott, MZB_26_11_10);
  • a mérték a képkivágástól függ (az arc magassága a képmagasság arányában):
        távoli  (arc < 0,12 H, egész alak)  → 1,60
        félközeli (0,12–0,25 H)             → 1,30
        közeli  (arc ≥ 0,25 H, a STA-referencián ilyen)  → nincs zoom, sima ugrásvágás
A szakaszok felváltva kapják a zoomot (eredeti → közel → eredeti …), így a nagyítás a vágással együtt ugrik.

Használat:  python ugras_zoom.py <mappa> [--beir] [--kuszob 0.04]
Bemenet:  vagott.mp4, terkep.json, szavak_vagott.json
Kimenet:  zoom_javaslat.json (díszítés-elemek "Z.." azonosítóval) + összesítő; --beir: a diszites.json-ba írja
          (a korábbi "Z.." elemeket lecseréli, a többit meghagyja; "beallitas.marka" alapból STA).
"""
import argparse, json, os, sys
import numpy as np, cv2
sys.stdout.reconfigure(encoding="utf-8"); sys.stderr.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from kozos import ut, kulcs as _kulcs; _MOD = ut("modellek")
ap = argparse.ArgumentParser(); ap.add_argument("mappa"); ap.add_argument("--beir", action="store_true")
ap.add_argument("--kuszob", type=float, default=0.04, help="a fejközéppont elmozdulása (képarány), ami alatt az ugrás hibának hat")
a = ap.parse_args(); M = a.mappa
# 2026-11-09 (STB): márkánkénti zoom-sűrűség (markak.json → <márka>.diszites.zoom_tavolsag: két zoom között legalább ennyi
# szakasz; alap 2 = felváltva). A márka a diszites.json-ból, különben a mappanév előtagjából (STA -> STA).
_dp = os.path.join(M, "diszites.json")
MARKA = (json.load(open(_dp, encoding="utf-8")).get("beallitas", {}).get("marka") if os.path.exists(_dp) else None) or         {"STA": "STA"}.get(os.path.basename(os.path.abspath(M)).split("_")[0].upper(), os.path.basename(os.path.abspath(M)).split("_")[0].upper())
_mk = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "markak.json"), encoding="utf-8"))
if MARKA not in _mk: MARKA = "STA"
ZOOM_TAV = int(_mk[MARKA].get("diszites", {}).get("zoom_tavolsag", 2))
MOD = os.path.join(_MOD, "face_landmarker.task")
terkep = json.load(open(os.path.join(M, "terkep.json"), encoding="utf-8"))
szavak = json.load(open(os.path.join(M, "szavak_vagott.json"), encoding="utf-8"))

import mediapipe as mp
from mediapipe.tasks.python import vision, BaseOptions
arcm = vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(
    base_options=BaseOptions(model_asset_path=MOD), running_mode=vision.RunningMode.IMAGE, num_faces=1))
cap = cv2.VideoCapture(os.path.join(M, "vagott.mp4"))
def fej(t):
    """(cx, cy, magasság) normalizálva, vagy None."""
    cap.set(cv2.CAP_PROP_POS_MSEC, max(0.0, t) * 1000); ok, f = cap.read()
    if not ok: return None
    r = arcm.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=cv2.cvtColor(f, cv2.COLOR_BGR2RGB)))
    if not r.face_landmarks: return None
    xs = [p.x for p in r.face_landmarks[0]]; ys = [p.y for p in r.face_landmarks[0]]
    return ((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, max(ys) - min(ys))

def zoom_merteke(h):
    if h is None: return None
    return 1.60 if h < 0.12 else (1.30 if h < 0.25 else None)

def _norm(s): return "".join(c for c in s.lower() if c.isalnum() or c == "-")
def horgony(t):
    """A szakasz első szava (a díszítés szó-horgonya) + hányadik előfordulás + eltolás a vágásig."""
    i = next((i for i, w in enumerate(szavak) if w["end"] > t + 0.02), None)
    if i is None: return None
    w = szavak[i]; n = sum(1 for x in szavak[:i + 1] if _norm(x["w"]) == _norm(w["w"]))
    return w["w"], n, round(t - w["start"], 3)

elemek, sorok, zoomolt_elozo, utolso_zoom = [], [], False, -99
for j, s in enumerate(terkep):
    t0, t1 = s["vagott_be"], s["vagott_ki"]
    eleje, vege_elozo = fej(t0 + 0.05), (fej(terkep[j - 1]["vagott_ki"] - 0.05) if j else None)
    _hk = [x[2] for x in (eleje, fej((t0 + t1) / 2), fej(t1 - 0.05)) if x]
    h = float(np.median(_hk)) if _hk else None
    z = zoom_merteke(h)
    elmozd = (abs(eleje[0] - vege_elozo[0]) + abs(eleje[1] - vege_elozo[1])) if (eleje and vege_elozo) else None
    kozel_zoom = j - utolso_zoom < ZOOM_TAV
    kell = j > 0 and z is not None and not kozel_zoom and (elmozd is None or elmozd < a.kuszob)
    ok = ("első szakasz" if j == 0 else "közeli kép: sima ugrás" if z is None else
          "az előző szakasz zoomolt: most vissza" if zoomolt_elozo else
          f"ritkítás ({MARKA}: két zoom között ≥ {ZOOM_TAV} szakasz)" if kozel_zoom else
          f"a fej elmozdult ({elmozd:.3f}): sima ugrás" if not kell else f"a fej szinte helyben ({elmozd if elmozd is not None else 0:.3f}): zoom")
    if kell:
        hg = horgony(t0)
        if hg:
            szo, n, eltol = hg
            elemek.append({"id": f"Z{j:02d}", "elem": "punch_in", "szo": szo, **({"hanyadik": n} if n > 1 else {}), "eltol": eltol,
                           "hossz": round(t1 - t0, 3), "param": {"zoom": z, "hangok": []}})
    zoomolt_elozo = kell
    if kell: utolso_zoom = j
    sorok.append(f"{j:2d}. {t0:6.2f}–{t1:6.2f}  arc {h if h else 0:.2f} H  → {'ZOOM ' + str(z) if kell else '—'}  ({ok})")

json.dump({"elemek": elemek}, open(os.path.join(M, "zoom_javaslat.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(f"{len(terkep)} szakasz, {len(elemek)} zoom -> zoom_javaslat.json"); print("\n".join(sorok))
if a.beir:
    p = os.path.join(M, "diszites.json")
    d = json.load(open(p, encoding="utf-8")) if os.path.exists(p) else {"beallitas": {"marka": MARKA, "szinkorrekcio": "termeszetes", "szin_erosseg": 0.5}, "elemek": []}
    d["elemek"] = [e for e in d["elemek"] if not str(e.get("id", "")).startswith("Z")] + elemek
    json.dump(d, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1); print(f"beírva: {p}")
