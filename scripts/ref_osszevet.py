"""Referencia-összevető (2026-11-29, a felhasználó: „a referenciával együtt, hogy össze tudjam hasonlítani”).
Bal oldalon a referencia-videó adott szakasza, jobbra a saját render szakasza, azonos magasságban, felcímkézve; a rövidebb
az utolsó kockáján kitart. Hang: a sajátunké. Új elem átadásakor ezt küldd a felhasználónak.

Használat:  python ref_osszevet.py <ref.mp4> <ref_tol-ig> <sajat.mp4> <sajat_tol-ig> <ki.mp4> [--cim "T16 leggel_marker"]
  pl.: ref_osszevet.py "<munkamappa>/_referenciak/tiktok_4/v.mp4" 4.4-5.6 elonezet_10-14.mp4 0-4 T16_osszevetes.mp4
"""
import argparse, os, subprocess, sys, tempfile
from PIL import Image, ImageDraw, ImageFont
sys.stdout.reconfigure(encoding="utf-8"); sys.stderr.reconfigure(encoding="utf-8")
S = os.path.dirname(os.path.abspath(__file__))
ap = argparse.ArgumentParser(); ap.add_argument("ref"); ap.add_argument("ref_tart"); ap.add_argument("sajat"); ap.add_argument("sajat_tart")
ap.add_argument("ki"); ap.add_argument("--cim", default=""); ap.add_argument("--magas", type=int, default=1280)
a = ap.parse_args()
r0, r1 = map(float, a.ref_tart.split("-")); s0, s1 = map(float, a.sajat_tart.split("-"))
Hm = a.magas - a.magas % 2; Wf = Hm * 9 // 16 // 2 * 2; SAV = 70
hossz = max(r1 - r0, s1 - s0)

# címkesáv (a drawtext ezen a gépen összeomlik → PIL-lel rajzolt PNG)
fnt = ImageFont.truetype(os.path.join(S, "betuk", "BebasNeue-Regular.ttf"), 52)
sav = Image.new("RGB", (2 * Wf, SAV), (18, 18, 18)); d = ImageDraw.Draw(sav)
for x0, txt in ((0, f"REFERENCIA  {r0:g}–{r1:g} s"), (Wf, f"SAJÁT  {a.cim}".strip())):
    d.text((x0 + Wf // 2, SAV // 2), txt, font=fnt, fill=(112, 187, 205), anchor="mm")
tmp = tempfile.mkdtemp(); sp = os.path.join(tmp, "sav.png"); sav.save(sp)

def lanc(be, t0, t1, nev):   # vágás, méretezés (letterbox 9:16-ra), a hosszú végéig kitartva
    pad = hossz - (t1 - t0)
    return (f"[{be}:v]trim={t0}:{t1},setpts=PTS-STARTPTS,fps=30,scale={Wf}:{Hm}:force_original_aspect_ratio=decrease,"
            f"pad={Wf}:{Hm}:(ow-iw)/2:(oh-ih)/2,tpad=stop_mode=clone:stop_duration={max(0, pad):.3f}[{nev}]")
van_hang = bool(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=index", "-of", "csv=p=0",
                                a.sajat], capture_output=True, text=True).stdout.strip())
fc = [lanc(0, r0, r1, "r"), lanc(1, s0, s1, "s"), "[r][s]hstack[k]", "[2:v][k]vstack[v]"]
hang = ["-map", "[a]", "-c:a", "aac"] if van_hang else []
if van_hang: fc.append(f"[1:a]atrim={s0}:{s1},asetpts=PTS-STARTPTS,apad=whole_dur={hossz:.3f}[a]")
cmd = ["ffmpeg", "-loglevel", "error", "-y", "-i", a.ref, "-i", a.sajat, "-loop", "1", "-t", f"{hossz:.3f}", "-i", sp,
       "-filter_complex", ";".join(fc), "-map", "[v]", *hang, "-t", f"{hossz:.3f}", "-c:v", "libx264", "-crf", "20",
       "-pix_fmt", "yuv420p", a.ki]
r = subprocess.run(cmd, capture_output=True, text=True)
sys.exit(r.stderr[-800:] if r.returncode else print(f"kész: {a.ki} ({hossz:.2f} s)"))
