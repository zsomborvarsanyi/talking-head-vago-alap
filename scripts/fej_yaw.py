"""Fejfordítás mérése TELJES felbontású kivágáson (nagytotálhoz: a kepelemzes.py 270×480-ban ott nem lát arcot).

Használat:  python fej_yaw.py <video> <t0> <t1> [--kivag x,y,w,h]   (pixelben a forgatott, álló képen; alap: középső 540×540 a .22H-tól)
Kiírja kockánként a yaw-t (fok; „-” = nincs arc, pl. profilban). A vágás a KIFELÉ forduló 45°-nál, a következő klip a VISSZA
forduló 45°-nál (2026-11-06: nagytotál 23,47 s, közeli 26,62 s).
"""
import os, subprocess, sys
import numpy as np, mediapipe as mp
from mediapipe.tasks.python import vision, BaseOptions
sys.stdout.reconfigure(encoding="utf-8"); sys.stderr.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from kozos import ut, kulcs as _kulcs; _MOD = ut("modellek")
v, t0, t1 = sys.argv[1], float(sys.argv[2]), float(sys.argv[3])
x, y, w, h = map(int, sys.argv[sys.argv.index("--kivag") + 1].split(",")) if "--kivag" in sys.argv else (270, 420, 540, 540)
lm = vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(base_options=BaseOptions(
    model_asset_path=os.path.join(_MOD, "face_landmarker.task")), running_mode=vision.RunningMode.VIDEO,
    num_faces=1, output_facial_transformation_matrixes=True))
p = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", str(t0), "-i", v, "-t", str(t1 - t0), "-vf", f"fps=30,crop={w}:{h}:{x}:{y}",  # 2026-12-06 (MZA_26_12_08): fps=30 nélkül a 60-as r_frame_rate-ű telefonos VFR-en 60 kocka/s jött ki, a n/30-as idő a t0-tól KÉTSZERES tempóban futott (a 45° 0,3 s-mal később)
                     
                      "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
n = 0
while True:
    b = p.stdout.read(w * h * 3)
    if len(b) < w * h * 3: break
    f = np.frombuffer(b, np.uint8).reshape(h, w, 3)
    r = lm.detect_for_video(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(f)), int(n * 1000 / 30))
    if r.facial_transformation_matrixes:
        R = np.array(r.facial_transformation_matrixes[0])[:3, :3]
        print(f"{t0 + n / 30:.2f} {np.degrees(np.arctan2(-R[2, 0], np.hypot(R[0, 0], R[1, 0]))):+.0f}")
    else:
        print(f"{t0 + n / 30:.2f} -")
    n += 1
