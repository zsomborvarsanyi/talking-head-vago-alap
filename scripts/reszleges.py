"""Részleges újrarenderelés: CSAK a megadott időszakokat rendereli újra (párhuzamosan), a többit a meglévő képből veszi át,
kockapontosan összefűzve. A felhasználó szabálya: javításnál csak a hibás részt rendereljük újra.

Használat:  python reszleges.py <videomappa> <alap_kep.mp4> <ki_kep.mp4> 7.4-9.7 35.4-37.6 [...]
(utána: python hang.py <mappa> <ki_kep.mp4> <végleges.mp4>)
"""
import os, subprocess, sys, concurrent.futures as cf
sys.stdout.reconfigure(encoding="utf-8"); sys.stderr.reconfigure(encoding="utf-8")
M, alap, ki, *tart = sys.argv[1:]
_ut = lambda p: p if os.path.isabs(p) or os.path.exists(p) else os.path.join(M, p)   # relatív út: a videómappához képest
alap, ki = _ut(alap), (ki if os.path.isabs(ki) else os.path.join(M, os.path.basename(ki)) if not os.path.dirname(ki) else ki)
FPS = 30
FEL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "felirat.py")
n_ossz = int(subprocess.run(["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v", "-show_entries", "stream=nb_read_frames",
                             "-of", "csv=p=0", alap], capture_output=True, text=True).stdout.strip())
rk = sorted((int(round(float(a) * FPS)), int(round(float(b) * FPS))) for a, b in (x.split("-") for x in tart))
reszek = [(k0, min(k1, n_ossz), os.path.join(M, f"_ujra_{i}.mp4")) for i, (k0, k1) in enumerate(rk)]

def fut(r):
    return subprocess.run([sys.executable, "-I", FEL, M, "--elonezet", f"{r[0] / FPS:.4f}-{r[1] / FPS:.4f}", "--szalak", "1",
                           "--resz-ki", r[2]], capture_output=True, text=True, encoding="utf-8", errors="replace")
sys.path.insert(0, os.path.dirname(FEL)); from eroforras import szal as _esz   # 2026-11-26: kapcsoló nélkül len(reszek)
with cf.ThreadPoolExecutor(max(1, min(len(reszek), _esz("render", None, len(reszek), M, ram_alap=0.5)))) as ex:
    for r, p in zip(reszek, ex.map(fut, reszek)):
        if p.returncode: sys.exit(f"Hiba a(z) {r[0] / FPS:.2f}-{r[1] / FPS:.2f} s résznél:\n{p.stderr[-1500:]}")
        print(f"  újrarenderelve: {r[0] / FPS:.2f}–{r[1] / FPS:.2f} s")

# összefűzés: alap[0..k0) + új + alap[k1..k0') + új' + ... (trim kockaszámra -> kockapontos)
be, fc, cimkek, poz = ["-i", alap], [], [], 0
for i, (k0, k1, f) in enumerate(reszek):
    if k0 > poz:
        fc.append(f"[0:v]trim=start_frame={poz}:end_frame={k0},setpts=PTS-STARTPTS[a{i}]"); cimkek.append(f"[a{i}]")
    be += ["-i", f]; fc.append(f"[{i + 1}:v]setpts=PTS-STARTPTS[u{i}]"); cimkek.append(f"[u{i}]"); poz = k1
if poz < n_ossz:
    fc.append(f"[0:v]trim=start_frame={poz},setpts=PTS-STARTPTS[veg]"); cimkek.append("[veg]")
fc.append("".join(cimkek) + f"concat=n={len(cimkek)}:v=1:a=0[v]")
subprocess.run(["ffmpeg", "-v", "error", "-y", *be, "-i", os.path.join(M, "vagott.mp4"), "-filter_complex", ";".join(fc),
                "-map", "[v]", "-map", f"{len(reszek) + 1}:a", "-c:v", "libx264", "-crf", "17", "-preset", "medium", "-pix_fmt", "yuv420p",
                "-c:a", "aac", "-b:a", "192k", "-frames:v", str(n_ossz), ki], check=True)   # NEM -shortest (kockavesztés)
for r in reszek: os.remove(r[2])
n_ki = subprocess.run(["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v", "-show_entries", "stream=nb_read_frames",
                       "-of", "csv=p=0", ki], capture_output=True, text=True).stdout.strip()
print(f"KÉSZ: {ki} ({n_ki}/{n_ossz} kocka)")
