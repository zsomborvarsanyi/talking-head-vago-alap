"""Képkockánkénti jelek a vágáshoz (token nélkül fut, csak az összesítőt kell elolvasni).

Használat:  python kepelemzes.py <video.mp4> <mappa> [--arc-fps 15]

Kimenet a mappában:
  kockak.json   kockánként: t, fenyero (átlag-luma 0-255), szoras (luma-szórás), elesseg (Laplace-variancia),
                mozgas (átl. abs. különbség az előző kockához), arc (0/1), yaw (fok, + = a néző felől jobbra)
  hatter.json   másodpercenként egy kicsinyített színlenyomat (háttér-összevetéshez)
  jelek.md      összesítő: letakarások, elrántások, fejfordítások (45°-os átmenetek), háttérváltások
A küszöbök a fájl elején; ha egy új videón rosszul fognak, itt hangold, és írd be a TANULSAGOK.md-be.
"""
import argparse, json, os, subprocess, sys
import numpy as np, cv2
sys.stdout.reconfigure(encoding="utf-8"); sys.stderr.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from kozos import ut, kulcs as _kulcs; _MOD = ut("modellek")

# --- küszöbök (az első videón kalibrálva, 2026-11-06) ---
LETAKAR_SZORAS = 12.0     # luma-szórás alatt egyszínű a kép (tenyér/sötét)
LETAKAR_FENYERO = 140.0   # és nem kiégett/ég (a kék ég is egyszínű lehet!)
ELRANT_MOZGAS = 25.0      # erős elmozdulás két kocka közt
ELRANT_ELESSEG = 60.0     # elmosódott kép
FORDULAT_FOK = 45.0       # a negyedes (90°) fordulat fele

ap = argparse.ArgumentParser()
ap.add_argument("video"); ap.add_argument("ki")
ap.add_argument("--arc-fps", type=float, default=30)   # 2026-11-18: minden kockán (a 45°-os kocka pontosan kell)
ap.add_argument("--modell", default=os.path.join(_MOD, "face_landmarker.task"))
a = ap.parse_args()
os.makedirs(a.ki, exist_ok=True)

pr = json.loads(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                                "stream=r_frame_rate,avg_frame_rate", "-of", "json", a.video], capture_output=True, text=True).stdout)
num, den = map(int, pr["streams"][0]["r_frame_rate"].split("/")); fps = num / den
# 2026-11-18 (INTV_26_11_01): a „60 fps-es” telefonos fájl valójában 30 fps tartalom, minden 2. kocka ismétlés -> a mozgás
# minden 2. kockán 0 volt, a vágásterv az elrántás-sorozatot az első ismétlésnél lezárta. Az átlagos képkockaszám a mérvadó.
try:
    an, ad = map(int, pr["streams"][0]["avg_frame_rate"].split("/")); fps = min(fps, an / ad) if ad else fps
except (ValueError, KeyError): pass
fps = 60.0 if fps > 45 else 30.0 if fps > 20 else fps   # szabványos rácsra (Telegramos VFR: r_frame_rate=90000/1)
W, H = 270, 480  # az ffmpeg magától forgat (display matrix), álló kép
# 2026-11-18 (INTV_26_11_01): a telefonos VFR-en a t = n / fps 2–4 kockát csúszott a valódi időhöz (pts) képest, ezért a
# vágásjelek korábbra kerültek („a fordulás / elrántás nem látszik”). Az fps-szűrő a valódi időrácsra teszi a kockákat.
proc = subprocess.Popen(["ffmpeg", "-v", "error", "-i", a.video, "-vf", f"fps={fps},scale={W}:{H}", "-f", "rawvideo",
                         "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)

import mediapipe as mp
from mediapipe.tasks.python import vision, BaseOptions
lm = vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(
    base_options=BaseOptions(model_asset_path=a.modell), running_mode=vision.RunningMode.VIDEO,
    num_faces=1, output_facial_transformation_matrixes=True))

def yaw_fok(m):
    R = np.array(m)[:3, :3]
    return float(np.degrees(np.arctan2(-R[2, 0], np.hypot(R[0, 0], R[1, 0]))))

kockak, hatter = [], []
elozo = None; lepes = max(1, round(fps / a.arc_fps)); n = 0
while True:
    buf = proc.stdout.read(W * H * 3)
    if len(buf) < W * H * 3: break
    rgb = np.frombuffer(buf, np.uint8).reshape(H, W, 3)
    g = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    t = n / fps
    k = {"t": round(t, 3), "fenyero": round(float(g.mean()), 1), "szoras": round(float(g.std()), 1),
         "elesseg": round(float(cv2.Laplacian(g, cv2.CV_64F).var()), 1),
         "mozgas": round(float(np.abs(g.astype(np.int16) - elozo).mean()), 1) if elozo is not None else 0.0}
    elozo = g.astype(np.int16)
    if n % lepes == 0:
        r = lm.detect_for_video(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(rgb)), int(t * 1000))
        k["arc"] = int(bool(r.face_landmarks))
        k["yaw"] = round(yaw_fok(r.facial_transformation_matrixes[0]), 1) if r.facial_transformation_matrixes else None
    if n % round(fps) == round(fps) // 2:  # másodpercenként, a mp közepén
        hatter.append({"t": round(t, 2), "lenyomat": cv2.resize(rgb, (8, 14), interpolation=cv2.INTER_AREA).astype(int).flatten().tolist()})
    kockak.append(k); n += 1
proc.wait()
json.dump(kockak, open(os.path.join(a.ki, "kockak.json"), "w"), separators=(",", ":"))
json.dump(hatter, open(os.path.join(a.ki, "hatter.json"), "w"), separators=(",", ":"))

# --- események ---
def szakaszok(feltetel, min_hossz=1):
    ki, kezd = [], None
    for i, k in enumerate(kockak):
        if feltetel(k):
            kezd = i if kezd is None else kezd
        elif kezd is not None:
            if i - kezd >= min_hossz: ki.append((kezd, i - 1))
            kezd = None
    if kezd is not None: ki.append((kezd, len(kockak) - 1))
    return ki


# 2026-11-26 (INTV_26_11_11, a felhasználó: „az első letakarásos vágásnál nem a letakart állapotban van elvágva… hogy soha többet ne
# kelljen szólnom”): a közelről/fényben letakart kamera VILÁGOSSZÜRKE (fényerő 113–121, szórás 13–15), a régi feltétel (szórás < 12,
# fényerő < 140) nem látta, így a vágás a korábbi elrántásra került. Márkakapcsoló (markak.json <márka>."vilagos_letakaras": true,
# a mozgó márkáknál: INTV, MZA, MZB): letakarás az is, ami egyszínű (szórás < 18), teljesen életlen (élesség < 8), nem kiégett
# (fényerő < 160) és — ha van mozgásadat — mozdulatlan (mozgás < 3). Kapcsoló nélkül a régi működés.
def _vilagos_kapcsolo(mappa):
    try:
        _mk = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "markak.json"), encoding="utf-8"))
        _el = os.path.basename(os.path.abspath(mappa)).split("_")[0].upper(); _el = "STA" if _el == "STA" else _el
        return bool(_mk.get(_el, {}).get("vilagos_letakaras"))
    except Exception: return False
def _vilagos_fedett(k):
    return k["szoras"] < 18 and k["elesseg"] < 8 and k["fenyero"] < 160 and k.get("mozgas", 0) < 3
_VIL = _vilagos_kapcsolo(a.ki)
letakar = szakaszok(lambda k: (k["szoras"] < LETAKAR_SZORAS and k["fenyero"] < LETAKAR_FENYERO) or (_VIL and _vilagos_fedett(k)), 2)
elrant = szakaszok(lambda k: k["mozgas"] > ELRANT_MOZGAS and k["elesseg"] < ELRANT_ELESSEG, 2)
yk = [(k["t"], k["yaw"]) for k in kockak if k.get("yaw") is not None]
fordul = [(t0, y0, t1, y1) for (t0, y0), (t1, y1) in zip(yk, yk[1:])
          if t1 - t0 < 0.5 and (abs(y0) - FORDULAT_FOK) * (abs(y1) - FORDULAT_FOK) < 0]
def tav(a_, b_): return float(np.abs(np.array(a_) - np.array(b_)).mean())
hv = [(h0["t"], h1["t"], tav(h0["lenyomat"], h1["lenyomat"])) for h0, h1 in zip(hatter, hatter[1:])]

L = [f"# Képi jelek – {os.path.basename(a.video)}", f"{len(kockak)} kocka, {fps:.2f} fps", "",
     "## Letakarás (egyszínű, nem világos kép)"]
L += [f"- {kockak[s]['t']:.2f}–{kockak[e]['t']:.2f} s (legsötétebb: {min(kockak[i]['fenyero'] for i in range(s, e + 1)):.0f})" for s, e in letakar] or ["- nincs"]
L += ["", "## Elrántás (erős mozgás + elmosódás)"]
L += [f"- {kockak[s]['t']:.2f}–{kockak[e]['t']:.2f} s (arc a szakaszban: {'van' if any(kockak[i].get('arc') for i in range(s, e + 1)) else 'nincs'})" for s, e in elrant] or ["- nincs"]
L += ["", f"## Fejfordítás: |yaw| átlépi a {FORDULAT_FOK:.0f}°-ot"]
L += [f"- {t0:.2f}→{t1:.2f} s: {y0:+.0f}° → {y1:+.0f}°" for t0, y0, t1, y1 in fordul] or ["- nincs"]
L += ["", "## Arc jelenléte (szakaszok)"]
L += [f"- {kockak[s]['t']:.1f}–{kockak[e]['t']:.1f} s" for s, e in szakaszok(lambda k: k.get("arc") == 1, 1)]
L += ["", "## Háttér-ugrások (másodperces lenyomat, legnagyobb 10)"]
L += [f"- {t0:.1f}→{t1:.1f} s: {d:.0f}" for t0, t1, d in sorted(hv, key=lambda x: -x[2])[:10]]
open(os.path.join(a.ki, "jelek.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
print("\n".join(L))
