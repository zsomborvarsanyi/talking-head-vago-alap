"""Feliratozott kockalap adott időpontokból (egy képpel sok pillanat ellenőrizhető, kevés tokenből).

Használat:  python kockalap.py <video.mp4> <ki.jpg> [--oszlop 10] [--szel 200] t1 t2 ...
            (t lehet tartomány is: 30.5-32.5:0.25 = 30,5-től 32,5-ig 0,25 s-onként)
Megj.: az ffmpeg drawtext Windows-on fontfile nélkül összeomlik, ezért itt OpenCV ír a képre.
"""
import argparse, subprocess, sys
import numpy as np, cv2

ap = argparse.ArgumentParser()
ap.add_argument("video"); ap.add_argument("ki"); ap.add_argument("idok", nargs="+")
ap.add_argument("--oszlop", type=int, default=10); ap.add_argument("--szel", type=int, default=200)
a = ap.parse_args()

idok = []
for x in a.idok:
    if "-" in x[1:]:
        tart, _, lep = x.partition(":"); t0, t1 = map(float, tart.split("-")); lep = float(lep or 0.5)
        idok += list(np.round(np.arange(t0, t1 + 1e-6, lep), 2))
    else:
        idok.append(float(x))

kepek = []
for t in idok:
    r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t}", "-i", a.video, "-frames:v", "1",
                        "-vf", f"scale={a.szel}:-2", "-f", "image2pipe", "-vcodec", "png", "-"], capture_output=True)
    k = cv2.imdecode(np.frombuffer(r.stdout, np.uint8), cv2.IMREAD_COLOR) if r.stdout else None
    if k is None:
        continue
    cv2.rectangle(k, (0, 0), (78, 26), (0, 0, 0), -1)
    cv2.putText(k, f"{t:.2f}", (3, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)
    kepek.append(k)
h, w = kepek[0].shape[:2]
while len(kepek) % a.oszlop:
    kepek.append(np.zeros((h, w, 3), np.uint8))
sorok = [np.hstack(kepek[i:i + a.oszlop]) for i in range(0, len(kepek), a.oszlop)]
open(a.ki, "wb").write(cv2.imencode(".jpg", np.vstack(sorok), [cv2.IMWRITE_JPEG_QUALITY, 80])[1].tobytes())   # 2026-11-09: ékezetes út
print(a.ki, len(idok), "kocka")
