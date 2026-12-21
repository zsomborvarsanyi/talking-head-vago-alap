"""Rácsosodó mozaik-montázs ütemre (2026-11-26, INTV_26_11_10, a felhasználó: „felhangosított videómontázs olyan módszerrel, amivel még
nem lett megcsinálva”). Saját B-roll klipekből (álló, 1080×1920) egy ütemre vágott, néma montázs-klip, amit a vagas.json egy
szegmenseként fűzünk be (`forras` = ez az mp4, `be` 0, `ki` = hossz); a zenét a hang.py `--zene-emel` emeli fel alatta.

Fázisok (2+2+4+8+8+4 ütés): 1 teljes kép → 1 teljes kép → kettéosztott (fent/lent) → 2×2 rács → 3×3 rács (a csempék gyorsan,
spirálban pattannak be) → a középső csempe kinagyobbodik teljes képre. Éjkék fuga + vékony arany keret (INTV), a csempék
rugós beugrással érkeznek, minden váltás pontosan ütésre esik.

Használat:  python mozaik_montazs.py <ki.mp4> --bpm 161 --klipek a.mp4 b.mp4 ... (9 db) [--kezdet 0.5,0,...] [--fazis-utes 2]
A klipek sorrendje: [teljes1, teljes2, fent, lent, 2×2 ×4, ...]; a 3×3 mind a 9-et használja, a záró nagyítás a 9. klip.
"""
import argparse, math, subprocess, sys
import numpy as np, cv2

ap = argparse.ArgumentParser(); ap.add_argument("ki"); ap.add_argument("--klipek", nargs="+", required=True)
ap.add_argument("--bpm", type=float, required=True); ap.add_argument("--fazis-utes", type=int, default=2)
ap.add_argument("--kezdet", default=None, help="klipenkénti kezdőidő (s), vesszővel")
ap.add_argument("--fuga", default="1C150F"); ap.add_argument("--keret", default="2285BB")
# 2026-11-26 (INTV_26_11_10, 2. kör, a felhasználó: „ne legyenek benne duplázások… ugyanaz a videó egymás mellett ne legyen kétszer
# (WC)”; „teljes képernyőnél punch-out felirat, hogy mik ezek a szobák”): klipkiosztás fázisonként (indexek a --klipek listába)
ap.add_argument("--teljes", default="0,1"); ap.add_argument("--ketto", default="2,3"); ap.add_argument("--negy", default="4,5,6,7")
ap.add_argument("--kilenc", default="0,1,2,3,8,5,6,7,4", help="3×3 sorfolytonosan; a KÖZÉPSŐ (5.) a záró nagyítás klipje")
ap.add_argument("--nevek", default=None, help="klipenkénti helyiségnév (vesszővel) a teljes képes részek punch-out feliratához")
ap.add_argument("--csoport", action="append", help="hasonló klipek indexei (pl. 3,6,7 = fürdő, mosókonyha, WC): a rácsban nem lehetnek szomszédok")
a = ap.parse_args()
_ix = lambda x: [int(q) for q in x.split(",")]
TELJES, KETTO, NEGY, KILENC = _ix(a.teljes), _ix(a.ketto), _ix(a.negy), _ix(a.kilenc)
for nev_, l_ in (("negy", NEGY), ("kilenc", KILENC), ("ketto", KETTO)):
    assert len(set(l_)) == len(l_), f"--{nev_}: ugyanaz a klip kétszer egy képen"
NEVEK = a.nevek.split(",") if a.nevek else None
# hasonló helyiségek (pl. fürdő, mosókonyha, WC) nem lehetnek egymás mellett/alatt a rácsban; több --csoport is megadható
for g_ in (a.csoport or []):
    G = set(_ix(g_))
    for nx, l_ in ((2, NEGY), (3, KILENC)):
        for p_, c_ in enumerate(l_):
            for q_ in (p_ + 1, p_ + nx):
                if q_ < len(l_) and (q_ != p_ + 1 or q_ % nx) and c_ in G and l_[q_] in G:
                    sys.exit(f"--csoport {g_}: a(z) {c_}. és {l_[q_]}. klip egymás mellett van a {nx}×{nx}-es rácsban (helyek {p_}, {q_})")
W, H, FPS = 1080, 1920, 30
UT = 60.0 / a.bpm; P = UT * a.fazis_utes
# fázis, ütésszám: a két teljes kép gyors (2-2 ütés), a rácsok egy-egy ütemet (4 ütés) kapnak, hogy legyen idő nézni
FAZ = [("teljes", 2), ("teljes", 2), ("ketto", 4), ("negy", 8), ("kilenc", 8), ("zoom", 4)]
KEZD = np.cumsum([0] + [u * UT for _, u in FAZ]); HOSSZ = KEZD[-1]; N = int(round(HOSSZ * FPS))
hx = lambda s: tuple(int(s[i:i + 2], 16) for i in (4, 2, 0))   # BGR
FUGA, KERET = hx(a.fuga), hx(a.keret)
kezd = [float(x) for x in a.kezdet.split(",")] if a.kezdet else [0.0] * len(a.klipek)
assert len(set(KILENC)) == 9, "a 3×3-hoz 9 különböző klip kell"
from PIL import Image, ImageDraw, ImageFont
BETU = ImageFont.truetype(__import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)), "betuk", "Anton-Regular.ttf"), 150)
def punch(c, nev, tf):
    """Punch-out helyiségnév: krém Anton éjkék körvonallal, rugós kiugrás (1,35 → 1), alatta balról kifutó arany vonal."""
    if not nev or tf < 0.05: return
    sk = 1 + 0.35 * math.exp(-7 * (tf - 0.05)) * math.cos(10 * (tf - 0.05)); al = min(1, (tf - 0.05) / 0.08)
    r = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(r)
    f = BETU.font_variant(size=int(150 * sk)); y = int(0.15 * H)
    d.text((W // 2, y), nev, font=f, fill=(226, 242, 246, int(255 * al)), stroke_width=9, stroke_fill=(28, 21, 15, int(255 * al)), anchor="mm")
    sz = d.textlength(nev, font=BETU); pv = min(1, max(0, (tf - 0.15) / 0.25))
    if pv > 0: d.rectangle([W // 2 - sz / 2, y + 92, W // 2 - sz / 2 + sz * pv, y + 106], fill=KERET[::-1] + (255,))
    k = np.array(r); m = k[..., 3:4] / 255.0
    c[:] = (c * (1 - m) + k[..., 2::-1] * m).astype(np.uint8)


class Olvaso:   # klipenként egy ffmpeg-cső, sorban olvas; a klip végén újraindul (hurok)
    def __init__(s, f, t0): s.f, s.t0, s.p, s.n = f, t0, None, 0; s.kocka = None
    def _nyit(s):
        if s.p: s.p.kill()
        s.p = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", str(s.t0), "-i", s.f, "-vf", f"fps={FPS},scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H}",
                                "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], stdout=subprocess.PIPE)
    def kov(s):
        if s.p is None: s._nyit()
        b = s.p.stdout.read(W * H * 3)
        if len(b) < W * H * 3: s.t0 = 0.0; s._nyit(); b = s.p.stdout.read(W * H * 3)
        s.kocka = np.frombuffer(b, np.uint8).reshape(H, W, 3); return s.kocka


O = [Olvaso(f, kezd[i]) for i, f in enumerate(a.klipek)]
def fed(img, w, h):   # „cover” kivágás a csempe arányára
    ih, iw = img.shape[:2]; s = max(w / iw, h / ih); r = cv2.resize(img, (max(w, int(iw * s + 0.5)), max(h, int(ih * s + 0.5))), interpolation=cv2.INTER_AREA)
    y0, x0 = (r.shape[0] - h) // 2, (r.shape[1] - w) // 2; return r[y0:y0 + h, x0:x0 + w]
def rugo(x): x = min(1, max(0, x)); return 1 - math.exp(-6 * x) * math.cos(9 * x)   # rugós beugrás
def csempe(c, kep, x, y, w, h, sk=1.0):
    if sk <= 0.02: return
    ww, hh = max(4, int(w * sk)), max(4, int(h * sk)); cx, cy = x + w / 2, y + h / 2
    x0, y0 = int(cx - ww / 2), int(cy - hh / 2); t = fed(kep, ww, hh)
    xa, ya, xb, yb = max(0, x0), max(0, y0), min(W, x0 + ww), min(H, y0 + hh)
    c[ya:yb, xa:xb] = t[ya - y0:yb - y0, xa - x0:xb - x0]
    cv2.rectangle(c, (xa, ya), (xb - 1, yb - 1), KERET, 3)
def racs(nx, ny, g=12):
    w, h = (W - g * (nx + 1)) / nx, (H - g * (ny + 1)) / ny
    return [(g + i * (w + g), g + j * (h + g), w, h) for j in range(ny) for i in range(nx)]

SPIR = [4, 1, 5, 7, 3, 0, 2, 8, 6]   # 3×3 beugrási sorrend: közép, majd körbe
ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                       "-f", "lavfi", "-i", f"anullsrc=r=48000:cl=stereo", "-t", f"{N / FPS:.4f}", "-c:v", "libx264", "-crf", "15", "-preset", "medium",
                       "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest", a.ki], stdin=subprocess.PIPE)
for n in range(N):
    t = n / FPS; fi = min(len(FAZ) - 1, int(np.searchsorted(KEZD, t, side="right")) - 1); tf = t - KEZD[fi]; nev, _ = FAZ[fi]
    c = np.empty((H, W, 3), np.uint8); c[:] = FUGA
    if nev == "teljes":
        c[:] = O[TELJES[fi]].kov(); punch(c, NEVEK and NEVEK[TELJES[fi]], tf)
    elif nev == "ketto":
        for k_, (x, y, w, h) in enumerate(racs(1, 2)):
            csempe(c, O[KETTO[k_]].kov(), x, y, w, h, rugo((tf - 0.06 * k_) / 0.35))
    elif nev == "negy":
        t4 = tf; P = UT * 2   # 2×2: két ütésenként újabb csempe
        for k_, (x, y, w, h) in enumerate(racs(2, 2)):
            csempe(c, O[NEGY[k_]].kov(), x, y, w, h, rugo((t4 - P / 4 * k_) / 0.35))
    elif nev == "kilenc":
        t9 = tf; r9 = racs(3, 3)
        for rang, k_ in enumerate(SPIR):
            x, y, w, h = r9[k_]; csempe(c, O[KILENC[k_]].kov(), x, y, w, h, rugo((t9 - 0.07 * rang) / 0.3))   # a középső klip nagyobbodik ki a végén
    else:   # zoom: a 9. klip csempéje (a 3×3 középső helye) kinagyobbodik teljes képre
        x, y, w, h = racs(3, 3)[4]; e = 1 - (1 - min(1, tf / 0.45)) ** 3
        xx, yy, ww, hh = x * (1 - e), y * (1 - e), w + (W - w) * e, h + (H - h) * e
        csempe(c, O[KILENC[4]].kov(), xx, yy, ww, hh)
        if e >= 1: punch(c, NEVEK and NEVEK[KILENC[4]], tf - 0.45)
    ff.stdin.write(c.tobytes())
ff.stdin.close(); ff.wait()
for o in O:
    if o.p: o.p.kill()
print(f"KÉSZ: {a.ki} ({N / FPS:.2f} s, {a.bpm} BPM); fázisváltások: " + ", ".join(f"{x:.3f}" for x in KEZD[1:-1]))
