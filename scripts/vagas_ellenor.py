"""Vágásjel-ellenőrzés (2026-11-18, INTV_26_11_01): minden DINAMIKUS (mozgó, vizuális jeles) vágásnál a KÉSZ vágott videó
kockáin megnézi, hogy a jel tényleg benne van-e a vágásban, és kontaktlapot készít róla.

A felhasználó: „nem jó helyen vannak a vágások… csak úgy tűnik, mintha rángatnánk a kamerát”; „legyen rá egy szkriptesített
ellenőrzés, ami végigmegy, mire átadásra kerül egy videó, az összes dinamikus vágásnál”.

Használat:  python vagas_ellenor.py <videomappa>
Kimenet:    <mappa>/_vagasok/vagas_<n>.jpg (10 kocka előtte / 10 utána, piros keret = a vágás két oldala, kockánként élesség,
            arc, fejszög), <mappa>/_vagasok/ellenorzes.json; kilépési kód 1, ha bármelyik vágás HIBÁS.
Szabályok (references/lepesek/2_vagas.md):
  • klip VÉGE, elrántás: az utolsó kocka elmosódott (élesség < 60), és a beszélő már nincs a képen (élesség < 20-nál
    a homályos arc nem számít);
  • klip VÉGE, fejfordítás: az utolsó kockán a fej 35–65°-ban (≈ 45°), vagy profilban elveszett az arc a fordulás után;
  • klip ELEJE, elrántás: az első kocka elmosódott (élesség < 60);
  • klip ELEJE, fejfordítás: az első kockán 35–65° (vagy nincs arc), és 6 kockán belül 45° alá fordul vissza;
  • letakarás: sötét, egyszínű kocka (szórás < 12, fényerő < 140);
  • 2026-11-26: az „elmosódott” RELATÍV (az oldal 80. percentilis élességének 60%-a alatt); rántásnál a csúcs után ≥ 3 álló
    kocka (klip vége) vagy előtte (klip eleje) HIBA; mozgáscsúcsnál a jel_ok / „NINCS JEL” nem kapcsolja ki az ellenőrzést;
    HOLTIDŐ: a hangenergia szerinti első/utolsó szó és a vágás között max. 0,45 / 0,6 s mozdulatlan kép (kivétel csak a
    szegmens "holtido_ok": true, a felhasználó kifejezett kérésére);
  • jel nélküli vágás (szóhatár, „NINCS JEL”, klipváltás): HIBA, amíg a szegmensben nincs "jel_ok": true (csak akkor írd be,
    ha a kontaktlapot a felhasználó vagy te kockánként megnézted, és a vágás így jó).
Statikus (Dóra, STB) és utómunka-ágon nincs dinamikus vágás: kihagyja (0-val lép ki).
"""
import json, os, subprocess, sys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
sys.stdout.reconfigure(encoding="utf-8"); sys.stderr.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kozos

# 2026-12-13 (K1212_12, a felhasználó: „bent maradt egy 0,3 s-nál hosszabb szünet”): a végleges hangban beszéd közben nincs
# 0,3 s-nál hosszabb csend. A vagott.mp4-en automatikusan fut; narrációra: vagas_ellenor.py --csend <hangfájl>.
# Zene a videó elejétől (ha zenés az eleje): vagas_ellenor.py --zene-eleje <zenesáv> <beszédsáv>
def _db_sor(f, lepes=0.01, ablak=0.025):
    a = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", f, "-ac", "1", "-ar", "16000", "-f", "f32le", "-"], capture_output=True).stdout, np.float32)
    h, w = int(lepes * 16000), int(ablak * 16000)
    return np.array([20 * np.log10(np.sqrt(np.mean(a[i:i + w] ** 2)) + 1e-7) for i in range(0, len(a) - w, h)])
def csend_hibak(f, max_s=0.3):
    r = _db_sor(f); beszed = np.where(r >= np.percentile(r, 95) - 22)[0]
    return [f"{a * 0.01:.2f}–{b * 0.01:.2f} s: {(b - a) * 0.01:.2f} s csend beszéd közben (max {max_s} s)" for a, b in
            zip(beszed[:-1] + 1, beszed[1:]) if (b - a) * 0.01 > max_s]
if len(sys.argv) > 2 and sys.argv[1] in ("--csend", "--zene-eleje"):
    if sys.argv[1] == "--csend": h = csend_hibak(sys.argv[2])
    else:
        z, b = _db_sor(sys.argv[2])[:300], _db_sor(sys.argv[3]); kell = np.percentile(b, 95) - 30
        h = [] if len(z) and np.percentile(z, 75) >= kell else [f"a zene az első 3 s-ban nem hallatszik ({np.percentile(z, 75):.0f} dB, kell ≥ {kell:.0f} dB)"]
    print("\n".join("  [!] " + x for x in h) or "HANG-KAPU: rendben"); sys.exit(1 if h else 0)
M = sys.argv[1]; FPS = 30; W, H = 270, 480
v = json.load(open(os.path.join(M, "vagas.json"), encoding="utf-8"))
OUT = os.path.join(M, "_vagasok"); os.makedirs(OUT, exist_ok=True)
VAGOTT = os.path.join(M, "vagott.mp4")
javaslat = []
def ment(ok, hibak):
    json.dump({"ok": ok, "vagott_mtime": os.path.getmtime(VAGOTT), "hibak": hibak, "javaslat": javaslat},
              open(os.path.join(OUT, "ellenorzes.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
if v.get("statikus") or v.get("utomunka"):
    print("vágásjel-ellenőrzés: statikus / utómunka, nincs dinamikus vágás"); ment(True, []); sys.exit(0)

t = json.load(open(os.path.join(M, "terkep.json"), encoding="utf-8"))
import mediapipe as mp
from mediapipe.tasks.python import vision, BaseOptions
lm = vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(
    base_options=BaseOptions(model_asset_path=os.path.join(os.path.expanduser(kozos.CFG["modellek"]), "face_landmarker.task")),
    running_mode=vision.RunningMode.IMAGE, num_faces=1, output_facial_transformation_matrixes=True))

def kockak(ns):
    sel = "+".join(f"eq(n\\,{n})" for n in ns)
    b = subprocess.run(["ffmpeg", "-v", "error", "-i", VAGOTT, "-vf", f"select='{sel}',scale={W}:{H}", "-fps_mode", "passthrough",
                        "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    return np.frombuffer(b, np.uint8).reshape(-1, H, W, 3)

def nagy_kockak(ns):
    """Teljes felbontású kockákon, 540×540-es ablakban (fej_yaw.py-szerűen) a yaw kockánként; None, ha sehol nincs arc."""
    sel = "+".join(f"eq(n\\,{n})" for n in ns)
    b = subprocess.run(["ffmpeg", "-v", "error", "-i", VAGOTT, "-vf", f"select='{sel}',scale=1080:1920", "-fps_mode", "passthrough",
                        "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    kk = np.frombuffer(b, np.uint8).reshape(-1, 1920, 1080, 3)
    if not len(kk): return None
    ablakok = [(x0, y0, 540) for y0 in (300, 500, 700, 900, 150) for x0 in (270, 0, 540)]
    # 2026-11-28 (MZA_26_12_02): mezős nagytotálon a fej ~60 px, 540-es ablakban nem találja → 380-as ablakok tartaléknak
    ablakok += [(x0, y0, 380) for y0 in range(300, 1300, 190) for x0 in (0, 175, 350, 525, 700)]
    for x0, y0, a in ablakok:
        ok = [lm.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(k[y0:y0 + a, x0:x0 + a])))
              for k in kk[:: max(1, len(kk) // 5)]]
        if sum(1 for r in ok if r.face_landmarks) >= 2: break
    else: return None
    ki = []
    for k in kk:
        r = lm.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(k[y0:y0 + a, x0:x0 + a])))
        if r.facial_transformation_matrixes:
            R = np.array(r.facial_transformation_matrixes[0])[:3, :3]
            ki.append(abs(float(np.degrees(np.arctan2(-R[2, 0], np.hypot(R[0, 0], R[1, 0]))))))
        else: ki.append(None)
    return ki

def kovetett_yaw(ns):
    """2026-12-08 (MZA_26_11_11_EN): kis arc + mikrofon: a fenti ablak fordulás közben elveszti az arcot. Az arcot követő, 640 px-re nagyított
    kivágáson mér; a küszöbök változatlanok. Ahol így sincs arc: None."""
    b = subprocess.run(["ffmpeg", "-v", "error", "-i", VAGOTT, "-vf", f"select='between(n\\,{ns[0]}\\,{ns[-1]})',scale=1080:1920", "-fps_mode", "passthrough",
                        "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    erz = vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(
        base_options=BaseOptions(model_asset_path=os.path.join(os.path.expanduser(kozos.CFG["modellek"]), "face_landmarker.task")),
        num_faces=1, min_face_detection_confidence=0.3, min_face_presence_confidence=0.3, output_facial_transformation_matrixes=True))
    racs = [(x, y, 420) for y in range(300, 1400, 150) for x in range(210, 1000, 150)]; hely = None; ki = []
    for k in np.frombuffer(b, np.uint8).reshape(-1, 1920, 1080, 3):
        yaw = None
        for cx, cy, a in ([hely] if hely else racs):
            x0, y0 = max(0, min(1080 - a, cx - a // 2)), max(0, min(1920 - a, cy - a // 2))
            r = erz.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(cv2.resize(k[y0:y0 + a, x0:x0 + a], (640, 640), interpolation=cv2.INTER_CUBIC))))
            if r.facial_transformation_matrixes:
                xs, ys = [p.x * a for p in r.face_landmarks[0]], [p.y * a for p in r.face_landmarks[0]]
                hely = (int(x0 + np.mean(xs)), int(y0 + np.mean(ys)), int(min(1080, max(420, 3.5 * (max(ys) - min(ys))))))
                R = np.array(r.facial_transformation_matrixes[0])[:3, :3]
                yaw = abs(float(np.degrees(np.arctan2(-R[2, 0], np.hypot(R[0, 0], R[1, 0]))))); break
        ki.append(yaw)
    return ki

def mer(rgb):
    g = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    r = lm.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(rgb)))
    yaw = None
    if r.facial_transformation_matrixes:
        R = np.array(r.facial_transformation_matrixes[0])[:3, :3]
        yaw = abs(float(np.degrees(np.arctan2(-R[2, 0], np.hypot(R[0, 0], R[1, 0])))))
    return {"elesseg": float(cv2.Laplacian(g, cv2.CV_64F).var()), "fenyero": float(g.mean()), "szoras": float(g.std()),
            "arc": bool(r.face_landmarks), "yaw": yaw}

def tipus(cue):
    c = cue.lower().strip()
    if c.startswith(("klipváltás", "szóhatár", "utolsó szó")) or "nincs jel" in c: return None
    if "letakar" in c: return "letakaras"
    if "rántás" in c: return "rantas"
    if c.startswith("fejfordítás"): return "fej"
    return None
def fok(m): return "nincs arc" if m["yaw"] is None else f"{m['yaw']:.0f}°"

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
_VIL = _vilagos_kapcsolo(M)
# 2026-12-05 (MZA_26_12_10, a felhasználó jóváhagyásával): a közelről, árnyékosan kézzel takart lencse sötét és teljesen életlen,
# de a tenyér fény-árnyék átmenete miatt a szórás 21–28 (a fenti < 18 nem látta). Márkakapcsoló (markak.json <márka>.
# "sotet_kez_letakaras": true, most csak MZA): letakarás az is, ami sötét (fényerő < 100), életlen (élesség < 8) és arc nélküli.
def _kez_kapcsolo(mappa):
    try:
        _mk = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "markak.json"), encoding="utf-8"))
        _el = os.path.basename(os.path.abspath(mappa)).split("_")[0].upper(); _el = "STA" if _el == "STA" else _el
        return bool(_mk.get(_el, {}).get("sotet_kez_letakaras"))
    except Exception: return False
_KEZ = _kez_kapcsolo(M)
def _plato_kapcsolo(mappa):
    try:
        _mk = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "markak.json"), encoding="utf-8"))
        _el = os.path.basename(os.path.abspath(mappa)).split("_")[0].upper(); _el = "STA" if _el == "STA" else _el
        return bool(_mk.get(_el, {}).get("fej_plato"))
    except Exception: return False
_PLATO = _plato_kapcsolo(M)
def _kez_fedett(k): return k["fenyero"] < 100 and k["elesseg"] < 8 and not k.get("arc")
def sotet(m): return (m["szoras"] < 12 and m["fenyero"] < 140) or (_VIL and _vilagos_fedett(m)) or (_KEZ and _kez_fedett(m))
def elmos(m): return (m["elesseg"] < 60 or m["elesseg"] < 0.6 * m.get("ref", 0)
                      # 2026-12-13 (K1212_01): sötét helyszínen az elrántás kockája zajos-éles marad (1713 a nyugodt 450 mellett),
                      # de a kockaközi elmozdulás a nyugodt rész sokszorosa → az is elmosódott (rántás), ami ≥ 2,5× az oldal mediánja és ≥ 40
                      or m.get("mozg_n", 0) >= max(40.0, 2.5 * m.get("mozg_ref", 1e9)))
# 2026-11-26 (INTV_26_11_09, a felhasználó: „miért kell 3-szor kijavítanom… egy oldalra rántásos vágás”): a kültéri rántás
# élessége soha nem megy 60 alá (itt 238/539, a nyugodt kockák 1100–1300) → az ítélet RELATÍV: az oldal 80. percentilis
# élességéhez (ref) mérve 60% alatt elmosódott. A ref a 10 kockás oldalból jön (lásd jelol()).
def jelol(sor):
    ref = float(np.percentile([m["elesseg"] for m in sor], 80)) if sor else 0
    _mr = float(np.median([m.get("mozg_n", 0) for m in sor])) if sor else 1e9
    for m in sor: m["ref"] = ref; m["mozg_ref"] = _mr
    return sor
def csucs(sor):  # van-e mozgáscsúcs (relatívan elmosódott kocka) az oldalon
    return any(elmos(m) for m in sor)
def allo(m): return not elmos(m) and m["elesseg"] >= 0.8 * m["ref"]

def vege_ok(cue, sor):        # sor: az előző klip utolsó 10 kockája, az utolsó a vágás előtti
    u = sor[-1]; tp = tipus(cue)
    if tp == "letakaras":
        # 2026-11-26 (INTV_26_11_11): „letakarás csúcsa” (kéz / közeli tárgy): a legjobban kitakart kocka élessége összeomlik
        if "csúcs" in cue and _VIL:
            el = [x["elesseg"] for x in sor[:-1]]; ok = bool(el) and (u["elesseg"] < 0.15 * max(el) or u["elesseg"] < 10) and not u["arc"]
            return ok, "az utolsó kocka nem a takarás csúcsa (még éles vagy látszik az arc)"
        return sotet(u), "az utolsó kocka nincs letakarva"
    if tp == "rantas":
        # nagyon elmosódott kockán (élesség < 20) a felismerő még „lát” arcot, de a nézőnek ez már elmosódás
        if not elmos(u) or (u["arc"] and u["elesseg"] >= 20):
            return False, f"az elrántás nem látszik: az utolsó kocka {'éles' if not elmos(u) else 'elmosódott'}, a beszélő {'még a képen' if u['arc'] else 'nincs a képen'} (élesség {u['elesseg']:.0f})"
        return True, ""
    if tp == "fej":
        if u["yaw"] is None and any((x["yaw"] or 0) >= 30 for x in sor[-5:]): return True, ""
        # 2026-11-26 (INTV_26_11_11): gyors fordulásnál a felismerő 22°-nál már elveszti az arcot (a kontaktlapon 45°): ha az utolsó
        # mért szög ≥ 15° és NŐ (kifelé fordul), utána nincs arc → a fordulás a vágásig tart, jó
        _m = [(j, x["yaw"]) for j, x in enumerate(sor) if x["yaw"] is not None]
        if u["yaw"] is None and _m and _m[-1][1] >= 15 and _m[-1][0] >= len(sor) - 5 and len(_m) >= 3 and _m[-1][1] - _m[-3][1] >= 8: return True, ""
        if u["yaw"] is not None and 15 <= u["yaw"] <= 65: return True, ""
        return False, f"a fejfordítás nem 45°-nál van vágva (utolsó kocka: {fok(u)})"
    return None, f"jel nélküli vágás ({cue})"

def eleje_ok(cue, sor):       # sor: a következő klip első 10 kockája
    e = sor[0]; tp = tipus(cue)
    if tp == "letakaras": return sotet(e), "az első kocka nincs letakarva"
    if tp == "rantas":
        return (elmos(e), "" if elmos(e) else f"a klip nem az elrántás elmosódott kockáján indul (élesség {e['elesseg']:.0f})")
    if tp == "fej":
        vissza = any(x["yaw"] is not None and x["yaw"] < 45 for x in sor[:7])
        if (e["yaw"] is None or 35 <= e["yaw"] <= 65) and vissza: return True, ""
        return False, f"a visszafordulás nem 45°-tól indul (első kocka: {fok(e)})"
    return None, f"jel nélküli vágás ({cue})"

F = ImageFont.truetype(r"C:\Windows\Fonts\arialbd.ttf", 15) if os.name == "nt" else ImageFont.load_default()
FB = ImageFont.truetype(r"C:\Windows\Fonts\arialbd.ttf", 20) if os.name == "nt" else ImageFont.load_default()
KW, KH = 162, 288
hibak, sorok = [], []
for i in range(1, len(t)):
    a_, b_ = v["szegmensek"][i - 1], v["szegmensek"][i]
    n = round(t[i]["vagott_be"] * FPS)
    ns = list(range(max(0, n - 10), n + 10)); kk = kockak(ns); ms = [mer(x) for x in kk]
    # 2026-12-13 (K1212_01, a felhasználó engedélyével): sötét helyszínen a zaj magasan tartja a Laplace-élességet, így az
    # elrántás kockáját nem látta elmosódottnak. Kiegészítő mérés: kockaközi elmozdulás oldalanként (a vágáson át nem),
    # a fényerőre normalizálva (mozg_n). elmos() ezt is nézi; a világos jeleneteken az élesség-próba dönt, mint eddig.
    _g = [cv2.cvtColor(x, cv2.COLOR_RGB2GRAY).astype(np.float32) for x in kk]; _c = n - ns[0]
    for _lo, _hi in ((0, _c), (_c, len(_g))):
        for _j in range(_lo, _hi):
            _p = _j - 1 if _j - 1 >= _lo else (_j + 1 if _j + 1 < _hi else None)
            _d = float(np.abs(_g[_j] - _g[_p]).mean()) if _p is not None else 0.0
            ms[_j]["mozg_n"] = _d * 128.0 / max(ms[_j]["fenyero"], 20.0)
    if os.environ.get("VAGAS_DEBUG"): print(f"[{i}] mozg_n:", " ".join(f"{m['mozg_n']:.1f}" for m in ms), "| eles:", " ".join(f"{m['elesseg']:.0f}" for m in ms), "| feny:", f"{np.mean([m['fenyero'] for m in ms]):.0f}")
    # 2026-11-26 (INTV_26_11_11): nagytotálon a 270×480-as kockán nincs arc (a fej ~25 px) → fejfordítás-jelnél TELJES felbontású
    # kivágáson mérjük újra (mint a fej_yaw.py --kivag), a kivágást az első olyan 540×540-es ablak adja, ahol arc van
    _fejcue = "fej" in (tipus(a_.get("ki_cue", "")) or "") or "fej" in (tipus(b_.get("be_cue", "")) or "")
    if _fejcue and sum(1 for x in ms if x["arc"]) < 3:
        _nagy = nagy_kockak(ns)
        if _nagy is not None:
            for x, y in zip(ms, _nagy):
                if y is not None: x["arc"], x["yaw"] = True, y
    # 2026-11-28 (MZA_26_12_02): nagytotál | közeli vágásnál a közeli oldal arca miatt a fenti nem fut → az arc nélküli oldalt külön mérjük
    if _fejcue:
        for a0, a1 in ((0, n - ns[0]), (n - ns[0], len(ns))):
            # 2026-12-05 (MZB_26_12_07): a klip végén az utolsó 5 kockán nincs arc (a fordulás közben elveszett), bár előtte 3 van → itt is mérjük újra
            if sum(1 for x in ms[a0:a1] if x["arc"]) < 3 or (a0 == 0 and not any(x["arc"] for x in ms[max(a0, a1 - 5):a1])):
                _k = nagy_kockak(ns[a0:a1])
                for x, y in zip(ms[a0:a1], _k or []):
                    if y is not None: x["arc"], x["yaw"] = True, y
    elo, uto = jelol(ms[:n - ns[0]]), jelol(ms[n - ns[0]:])
    ka, kb = a_.get("ki_cue", ""), b_.get("be_cue", "")
    # 2026-11-26: a jel_ok / „NINCS JEL” NEM kapcsolhatja ki a rántás-ellenőrzést, ha az oldalon mozgáscsúcs van
    # (kivéve a letakarást, ahol a tenyér is elmos). Így a kaput szöveggel nem lehet megkerülni.
    if tipus(ka) is None and "letakar" not in ka.lower() and csucs(elo): ka = "rántás (a kockákban mozgáscsúcs van) " + ka
    if tipus(kb) is None and "letakar" not in kb.lower() and csucs(uto): kb = "rántás (a kockákban mozgáscsúcs van) " + kb
    ok1 = vege_ok(ka, elo)
    _kov = None
    if tipus(ka) == "fej" and ok1[0] is False and elo[-1]["yaw"] is None:
        _kov = kovetett_yaw(list(range(max(0, n - 24), n)))
        for x, y in zip(reversed(elo), reversed(_kov)):
            if y is not None: x["arc"], x["yaw"] = True, y
        ok1 = vege_ok(ka, elo)
    ok2 = eleje_ok(kb, uto)
    # 2026-11-26: a rántás után nem maradhat álló kép (klip vége), és a klip nem indulhat a rántás ELŐTT (klip eleje)
    if tipus(ka) == "rantas" and elo:
        jm = int(np.argmin([m["elesseg"] for m in elo])); ut = sum(allo(m) for m in elo[jm + 1:])
        if ut >= 3: ok1 = (False, f"a rántás után {ut} álló kocka maradt (a megállt kép látszik); a vágás helye a legelmosódottabb kocka: -{(len(elo) - 1 - jm) / FPS:.2f} s")
    if tipus(kb) == "rantas" and uto:
        jm = int(np.argmin([m["elesseg"] for m in uto])); el_ = sum(allo(m) for m in uto[:jm])
        # 2026-12-13 (K1212_01, a felhasználó engedélyével): sötét helyszínen a mozgó kockát állónak méri → csak a felhasználó
        # kifejezett, videóra szóló kivételével: a szegmensben "rantas_eleje_ok": true + "kivetel_forras"
        if el_ >= 3 and not b_.get("rantas_eleje_ok"): ok2 = (False,f"a klip {el_} álló kockával a rántás előtt indul; a jó kezdet +{jm / FPS:.2f} s-mal később")
    # 2026-12-06 (MZA_26_12_08, a felhasználó: „hogyan lehetséges, hogy minden egyes fejfordításos vágásnál ez a hiba előfordul”):
    # a régi próba csak az UTOLSÓ kocka szögét nézte (35–65°), így átment az is, ahol a fej már 0,3 s-mal a vágás előtt elérte a
    # 45°-ot és elfordulva ÁLLT. Márkakapcsoló (markak.json <márka>."fej_plato": true): a vágás előtti 24 kockát teljes
    # felbontáson mérjük; ha a fordulás csúcsát (min(45°, max) − 2°) ≥ 3 kockával a vágás előtt elérte, HIBA + javaslat
    # (ellenorzes.json "javaslat": a helyes nyers ki = a csúcsot elérő kocka + 1 kocka); a vag.py ezt egyszer automatikusan alkalmazza.
    # 2026-12-13 (K1212_02, a felhasználó: „a fej már teljesen elfordult, nem félúton”; minden márkán): a vágás a fordulat
    # KÖZEPÉN, a yaw-sebesség csúcsától legfeljebb 2 kockára lehet. A régi szög-ablak 41°-os fordulásnál az elfordult fejet is átengedte.
    if tipus(ka) == "fej" and ok1[0] is True:
        _y = _kov or kovetett_yaw(list(range(max(0, n - 24), n))) or []
        _d = [(j_, _y[j_] - _y[j_ - 1]) for j_ in range(1, len(_y)) if _y[j_] is not None and _y[j_ - 1] is not None and _y[j_] >= 10]
        if _d and max(d_ for _, d_ in _d) >= 3:
            _utana = len(_y) - 1 - max(_d, key=lambda x: x[1])[0]
            if _utana > 2:
                _uj = round(a_["ki"] - _utana / FPS, 3)
                ok1 = (False, f"a fejfordítás közepe (leggyorsabb kocka) {_utana} kockával a vágás előtt volt, a fej már elfordult → helyes ki (nyers): {_uj}")
                javaslat.append({"szegmens": i - 1, "ki": _uj, "ok": "fejfordítás-közép"})
    if tipus(kb) == "fej" and ok2[0] is True:
        _y = kovetett_yaw(list(range(n, n + 14))) or []
        _d = [(j_, _y[j_ - 1] - _y[j_]) for j_ in range(1, len(_y)) if _y[j_] is not None and _y[j_ - 1] is not None and _y[j_ - 1] >= 10]
        if _d and max(d_ for _, d_ in _d) >= 3:
            _p = max(_d, key=lambda x: x[1])[0]
            if _p > 3: ok2 = (False, f"a visszafordulás közepe csak {_p} kockával a klip eleje után jön: a klip +{(_p - 1) / FPS:.2f} s-mal később induljon")
    # 2026-12-13 (K1212_12): a beszélő elfordulni kezdett, majd a vágás előtt visszafordult, és a fél visszafordulás bent
    # maradt. A jel szövegétől függetlenül HIBA; a vágás a fordulat csúcsára (vagy elé) kerüljön.
    _f = [x["yaw"] for x in elo[-12:] if x["yaw"] is not None]
    if _f and max(_f) >= 15 and max(_f) - _f[-1] >= 6 and ok1[0] is not False and not a_.get("fordulat_ok"):
        ok1 = (False, f"félbehagyott fordulat: a fej {max(_f):.0f}°-ig fordult, a vágáskor már visszafordult ({_f[-1]:.0f}°) → vágj a fordulat csúcsán")
    uz = []
    for (ok, msg), hol, szeg in ((ok1, "vége", a_), (ok2, "eleje", b_)):
        if ok is None and szeg.get("jel_ok"): continue
        if ok is not True: uz.append(f"{i}. vágás, {'előző klip vége' if hol == 'vége' else 'következő klip eleje'}: {msg}")
    hibak += uz
    sorok.append(f"  {i}. vágás ({t[i]['vagott_be']:.2f} s, #{n}): {a_.get('ki_cue', '')} | {b_.get('be_cue', '')} -> " + ("rendben" if not uz else "HIBA"))
    # kontaktlap
    lap = Image.new("RGB", (10 * KW + 20, 2 * (KH + 58) + 70), (20, 20, 20)); d = ImageDraw.Draw(lap)
    d.text((10, 8), f"{i}. vágás · vágott {n}. kocka ({n / FPS:.2f} s) · fent: előző klip utolsó 10 kockája ({a_.get('ki_cue', '')[:45]}) · "
           f"lent: következő klip első 10 ({b_.get('be_cue', '')[:45]})", font=FB, fill=(255, 255, 255))
    for r, (rng, mm) in enumerate(((ns[:n - ns[0]], elo), (ns[n - ns[0]:], uto))):
        for j, (nn, m_) in enumerate(zip(rng, mm)):
            x = 10 + (j + 10 - len(rng) if r == 0 else j) * KW; y = 40 + r * (KH + 58)
            lap.paste(Image.fromarray(kk[ns.index(nn)]).resize((KW, KH)), (x, y))
            szel = (r == 0 and j == len(rng) - 1) or (r == 1 and j == 0)
            if szel: d.rectangle([x, y, x + KW - 1, y + KH - 1], outline=(230, 30, 30), width=5)
            d.text((x + 3, y + KH + 3), f"#{nn} éles {m_['elesseg']:.0f}", font=F, fill=(255, 230, 120))
            d.text((x + 3, y + KH + 21), ("arc " + (f"{m_['yaw']:.0f}°" if m_["yaw"] is not None else "van")) if m_["arc"] else "nincs arc",
                   font=F, fill=(200, 200, 200))
    d.text((10, lap.height - 28), "RENDBEN" if not uz else "HIBA: " + " · ".join(u.split(": ", 1)[1] for u in uz)[:150],
           font=FB, fill=(90, 220, 120) if not uz else (240, 70, 70))
    lap.save(os.path.join(OUT, f"vagas_{i}.jpg"), quality=86)

# 2026-11-26 (INTV_26_11_09): NYERS-OLDALI rántás-ellenőrzés. A vágott videó kockái nem látják, ha a rántás a klip ELŐTT /
# a megtartott 10 kocka ELŐTT van (a hibás vágásnál pont ez történt), ezért a forrás kockaadataiból (kockak.json) nézzük:
# klip vége: ha a ki előtti 1,0 s-ban mozgáscsúcs van, a ki a csúcs UTOLSÓ elmosódott kockája (max. 2 kocka tűrés);
# klip eleje: ha a be körül (−0,6…+1,0 s) csúcs van, a be a csúcson belül legyen (max. 2 kocka tűrés).
_kj = os.path.join(M, "kockak.json")
if os.path.exists(_kj):
    K = json.load(open(_kj, encoding="utf-8")); KT = np.array([k_["t"] for k_ in K])
    KE = np.array([k_["elesseg"] for k_ in K]); KM = np.array([k_["mozgas"] for k_ in K])
    def _csucs(a, b, r0, r1):
        sel = (KT >= r0) & (KT <= r1); ref = float(np.percentile(KE[sel], 80)) if sel.any() else 0
        m = (KT >= a) & (KT <= b) & (KM >= 25) & (KE < 0.6 * ref); return KT[m]
    for j, sz in enumerate(v["szegmensek"]):
        ki_c, be_c = sz.get("ki_cue", "").lower(), sz.get("be_cue", "").lower()
        # 2026-12-06 (MZA_26_12_08): fejfordításos klipvégnél a jel a fordulás, nem rántás: a ki előtti 1 s gesztus-mozgása (mozgás 27,
        # élesség a nyugodt fele) téves „álló kép a rántás után” hibát adott; ott a fej_plato próba ellenőrzi, hogy a fej a vágásig mozog
        if j < len(v["szegmensek"]) - 1 and "letakar" not in ki_c and not (_PLATO and ki_c.startswith("fejfordítás")):
            tt_ = _csucs(sz["ki"] - 1.0, sz["ki"] + 0.02, sz["ki"] - 2.0, sz["ki"] + 0.5)
            if len(tt_) and sz["ki"] - tt_.max() > 2.5 / FPS:
                hibak.append(f"{j + 1}. klip vége (nyers {sz['ki']:.3f}): a rántás {tt_.min():.2f}–{tt_.max():.2f} s-nál véget ért, utána "
                             f"{sz['ki'] - tt_.max():.2f} s álló kép → helyes ki: {tt_.max():.3f}")
        if j > 0 and "letakar" not in be_c:
            tt_ = _csucs(sz["be"] - 0.6, sz["be"] + 1.0, sz["be"] - 1.5, sz["be"] + 2.0)
            if len(tt_):
                if sz["be"] - tt_.max() > 2.5 / FPS:
                    hibak.append(f"{j + 1}. klip eleje (nyers {sz['be']:.3f}): a berántás ({tt_.min():.2f}–{tt_.max():.2f}) a klip ELŐTT van, "
                                 f"nem látszik → helyes be: a csúcs legelmosódottabb kockája")
                elif tt_.min() - sz["be"] > 2.5 / FPS:
                    hibak.append(f"{j + 1}. klip eleje (nyers {sz['be']:.3f}): {tt_.min() - sz['be']:.2f} s álló kép a berántás előtt → helyes be: {tt_.min():.3f}")

    # 2026-12-13 (K1212_01): ELRÁNTÁS / HÚZÁS NEM VÁGHATÓ LE egyik oldalon sem (a 17,8 s-os vágásnál mindkét oldal le volt vágva, "jel_ok"
    # mellett is átment). Ha a klip széle ÁLLÓ, arcos kockán van, és 0,5 s-on belül a klipen KÍVÜL arc nélküli nagy mozgás van, a mozdulat kimaradt.
    KA = np.array([bool(k_.get("arc")) for k_ in K])
    for j, sz in enumerate(v["szegmensek"]):
        for hol, x, be_ in (("vége", sz["ki"], False), ("eleje", sz["be"], True)):
            if (be_ and j == 0) or (not be_ and j == len(v["szegmensek"]) - 1): continue
            szel = (KT >= x - (0 if be_ else 0.1)) & (KT <= x + (0.1 if be_ else 0.001))
            kint = (KT >= x - 0.5) & (KT < x) if be_ else (KT > x) & (KT <= x + 0.5)
            m = kint & (KM >= 35) & ~KA
            if szel.any() and KA[szel].any() and KM[szel].max() < 20 and m.any():
                hibak.append(f"{j + 1}. klip {hol} (nyers {x:.3f}): az elrántás/húzás LE VAN VÁGVA (a mozdulat {KT[m].min():.2f}–{KT[m].max():.2f} s "
                             f"a klipen kívül van) → vedd be a teljes mozdulatot a klipbe")

# 2026-11-26 (INTV_26_11_09, a felhasználó: „ha látod a hangerejét… 100-ad másodpercre pontosan, hogy honnantól van a szöveg”):
# HOLTIDŐ-kapu. Minden klip elején/végén a HANGENERGIA szerinti első/utolsó szó (nem a gépi átirat ideje, ami 0,3 s-mal korábbi
# lehet) és a vágás között legfeljebb 0,45 s (eleje) / 0,6 s (vége) mozdulatlan kép; a rántás mozgása beleszámít a megengedettbe.
_x = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", VAGOTT, "-vn", "-ac", "1", "-ar", "16000", "-f", "f32le", "-"],
                                  capture_output=True).stdout, np.float32); _w = 800
_db = np.array([20 * np.log10(np.sqrt((_x[k:k + _w] ** 2).mean()) + 1e-9) for k in range(0, len(_x) - _w, _w)])
for j, s_ in enumerate(t):
    a0, a1 = s_["vagott_be"], s_["vagott_ki"]; sz = v["szegmensek"][j]
    if sz.get("holtido_ok"): continue
    d = _db[int(a0 / 0.05):int(a1 / 0.05)]
    if len(d) < 4: continue
    thr = max(-38.0, float(np.percentile(d, 95)) - 15)   # a zajszűrt háttér -25…-30 dB is lehet: a beszéd a csúcs 15 dB-es sávja
    fel = d > thr; beszed = np.where(fel[:-1] & fel[1:])[0]
    if not len(beszed): continue
    elso, utso = a0 + beszed[0] * 0.05, a0 + (beszed[-1] + 2) * 0.05
    n0, n1 = round(a0 * FPS), round(a1 * FPS)
    if j > 0:
        e_ = jelol([mer(x) for x in kockak(list(range(n0, min(n1, n0 + 15))))])
        mv = max([k for k, m in enumerate(e_) if elmos(m)], default=-1)
        holt = elso - (a0 + (mv + 1) / FPS)
        if holt > 0.45: hibak.append(f"{j + 1}. klip eleje: {holt:.2f} s holtidő a szöveg előtt (beszéd a hang szerint {elso:.2f} s-tól, vágott idő) → a be-t told később")
    if j < len(t) - 1:
        e_ = jelol([mer(x) for x in kockak(list(range(max(n0, n1 - 15), n1)))])
        mv = min([k for k, m in enumerate(e_) if elmos(m)], default=len(e_))
        holt = (a1 - (len(e_) - mv) / FPS) - utso
        if holt > 0.6: hibak.append(f"{j + 1}. klip vége: {holt:.2f} s holtidő a szöveg után (utolsó szó a hang szerint {utso:.2f} s-ig, vágott idő) → a ki-t told korábbra")

if not v.get("csend_ok"):   # csak a felhasználó kifejezett kérésére
    # 2026-12-13 (K1212_01, a felhasználó döntése): szünetenkénti kivétel, csak a felhasználó szavaival:
    # vagas.json "csend_kivetel": [[kezdet_s, vege_s], ...] + "csend_kivetel_forras"; ±0,05 s tűréssel egyeztet
    _kv = v.get("csend_kivetel", []) if v.get("csend_kivetel_forras") else []
    def _kiv(x):
        a, b = (float(t.replace(",", ".")) for t in x.split(" s:")[0].split("–"))
        return any(abs(a - k0) <= 0.05 and abs(b - k1) <= 0.05 for k0, k1 in _kv)
    hibak += ["beszédszünet " + x for x in csend_hibak(VAGOTT) if not _kiv(x)]
print("vágásjel-ellenőrzés (vagott.mp4, kontaktlapok: _vagasok\\):"); print("\n".join(sorok))
for h in hibak: print("  [!] " + h)
ment(not hibak, hibak)
if hibak:
    print("VÁGÁSJEL: HIBA. Javítsd a vagas.json be/ki pontját (a vagasterv.py-t futtasd újra, vagy kockánként állítsd), majd vag.py újra. "
          "Jel nélküli vágásnál a kontaktlap kockánkénti megnézése után a szegmensbe \"jel_ok\": true.")
    sys.exit(1)
print("VÁGÁSJEL: rendben")
