"""Kockánként a száj állása a képből (MediaPipe): ajaknyílás, szájszélesség, arcméret -> szaj_kep.npz
python -I -X utf8 szaj_kep.py <videómappa>   (forrás: vagott_HU.mp4). Az arcot a teljes kockán keresi meg, utána kivágva, 640 px-re nagyítva méri a szájat.
Az arcdoboz UGYANAZ a számítás, mint a felirat.py 1. menetében (követő archáló + arc/haj-szegmentálás tartaléknak): az egyszerűbb, kockánkénti
archáló közeli képen is elvesztett 36 kockát, és emiatt az illesztés megbukott (2026-12-08). Ne egyszerűsítsd."""
import os, subprocess, sys
import cv2, numpy as np, mediapipe as mp
from mediapipe.tasks.python import vision, BaseOptions
m = os.path.abspath(sys.argv[1]); f = os.path.join(m, "vagott_HU.mp4"); MOD = os.path.expanduser(__import__("json").load(open(os.environ.get("VIDEOVAGAS_CONFIG") or os.path.expanduser("~/.config/videovagas/config.json"), encoding="utf-8")).get("modellek", "~/.cache/vagas-modellek").rstrip("/\\") + "/")
opt = lambda n: BaseOptions(model_asset_buffer=open(MOD + n, "rb").read()); kep = lambda a: mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(a))
det = vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(base_options=opt("face_landmarker.task"), running_mode=vision.RunningMode.IMAGE, num_faces=1, min_face_detection_confidence=0.3))
kov = vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(base_options=opt("face_landmarker.task"), running_mode=vision.RunningMode.VIDEO, num_faces=1))
seg = vision.ImageSegmenter.create_from_options(vision.ImageSegmenterOptions(base_options=opt("selfie_multiclass.tflite"), running_mode=vision.RunningMode.VIDEO, output_confidence_masks=True, output_category_mask=False))
W, H = 1080, 1920

def kockak():
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", f, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    while len(b := p.stdout.read(W * H * 3)) == W * H * 3: yield np.frombuffer(b, np.uint8).reshape(H, W, 3)

def arc_doboz(k, ms):
    kicsi = kep(cv2.resize(k, (288, 512), interpolation=cv2.INTER_AREA)); cm = seg.segment_for_video(kicsi, ms).confidence_masks
    arc, haj = (cm[i].numpy_view().squeeze() > .5 for i in (3, 1)); q = kov.detect_for_video(kicsi, ms).face_landmarks
    if q: d = [min(p.x for p in q[0]), min(p.y for p in q[0]), max(p.x for p in q[0]), max(p.y for p in q[0])]
    elif arc.sum() > 20: y, x = np.nonzero(arc); d = [x.min() / 288, y.min() / 512, x.max() / 288, y.max() / 512]
    else: return [-1.] * 4
    a, b = max(0, int(d[0] * 288)), min(288, max(int(d[0] * 288) + 1, int(d[2] * 288))); h = np.nonzero(haj[:int(d[3] * 512), a:b].any(1))[0]
    if len(h): d[1] = min(d[1], h.min() / 512)
    return d

fej = [arc_doboz(k, int(n * 1000 / 30)) for n, k in enumerate(kockak())]; ki = []
for k, (x0, y0, x1, y1) in zip(kockak(), fej):
    sor = [np.nan] * 4
    if x1 > x0:
        c, d, r = (x0 + x1) / 2 * W, (y0 + y1) / 2 * H, max((x1 - x0) * W, (y1 - y0) * H) * 0.95
        v = k[int(max(0, d - r)):int(min(H, d + r)), int(max(0, c - r)):int(min(W, c + r))]
        if v.size:
            s = 640 / max(v.shape[:2]); v = cv2.resize(v, None, fx=s, fy=s, interpolation=cv2.INTER_CUBIC); q = det.detect(kep(v)).face_landmarks
            if q:
                P = np.array([(z.x * v.shape[1], z.y * v.shape[0]) for z in q[0]]) / s; t = lambda i, j: float(np.linalg.norm(P[i] - P[j])); arc = t(10, 152)
                sor = [t(13, 14) / arc, t(61, 291) / arc, arc, t(0, 17) / arc]
    ki.append(sor)
ki = np.array(ki, np.float32); np.savez(os.path.join(m, "szaj_kep.npz"), nyilas=ki[:, 0], szel=ki[:, 1], arc_px=ki[:, 2], kulso=ki[:, 3])
print(len(ki), "kocka, arc megvan:", int(np.isfinite(ki[:, 0]).sum()))
