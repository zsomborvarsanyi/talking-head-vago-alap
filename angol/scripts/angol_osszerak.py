"""A szájhoz illesztett angol hang a kép alá: python -I -X utf8 angol_osszerak.py <videómappa> [--nagyit 1.04]
Előtte: vagott_HU.mp4 (szajterkep.py), narracio.wav (angol_szinkron.py, KAPU: rendben). Kimenet: vagott.mp4, utána a vágáskapu.
Első futás: a kép 1,04× kivágással újrakódolva (más kivágás, mint a magyar). Ha a vagott.mp4 már az angol kivágás, csak a hangsáv cserélődik:
a kép bitre ugyanaz, a módosítási idő is marad, így a felirat.py maszk-gyorsítótára (kulcsa az mtime) érvényes, ~8 perc megspórolva.
Új kivágáshoz vagy új vag.py után töröld a vagott.mp4-et."""
import json, os, subprocess, sys
m = os.path.abspath(sys.argv[1]); P = lambda *a: os.path.join(m, *a)
nagyit = float(sys.argv[sys.argv.index("--nagyit") + 1]) if "--nagyit" in sys.argv else 1.04
for f in ("vagott_HU.mp4", "narracio.wav", "terkep.json"):
    if not os.path.exists(P(f)): sys.exit(f"HIBA: hiányzik: {f}")
ff = lambda *a: subprocess.run(["ffmpeg", "-v", "error", *a], check=True, capture_output=True, text=True).stdout
kep_md5 = lambda f: ff("-i", f, "-map", "0:v", "-c", "copy", "-f", "md5", "-")
veg = json.load(open(P("terkep.json"), encoding="utf-8"))[-1]["vagott_ki"]; uj = P("_vagott_uj.mp4")
HANG = ["-map", "1:a", "-af", "aresample=48000,aformat=channel_layouts=stereo,apad", "-c:a", "aac", "-b:a", "192k", "-t", f"{veg:.3f}", uj]
if os.path.exists(P("vagott.mp4")):
    st = os.stat(P("vagott.mp4")); ff("-y", "-i", P("vagott.mp4"), "-i", P("narracio.wav"), "-map", "0:v", "-c:v", "copy", *HANG)
    if kep_md5(uj) != kep_md5(P("vagott.mp4")): os.remove(uj); sys.exit("HIBA: a hangcsere a képet is megváltoztatta; a vagott.mp4 maradt a régi")
    os.utime(uj, ns=(st.st_atime_ns, st.st_mtime_ns)); print("hangcsere: a kép és a maszk-gyorsítótár marad")
else:
    W, H = round(1080 * nagyit / 2) * 2, round(1920 * nagyit / 2) * 2
    ff("-y", "-i", P("vagott_HU.mp4"), "-i", P("narracio.wav"), "-map", "0:v", "-vf", f"scale={W}:{H}:flags=lanczos,crop=1080:1920,setsar=1",
       "-c:v", "libx264", "-crf", "15", "-preset", "medium", "-pix_fmt", "yuv420p", *HANG); print(f"új kép, {nagyit}× kivágás")
os.replace(uj, P("vagott.mp4"))
print(" ".join(f"{x['w']}@{x['start']:.2f}" for x in json.load(open(P("szavak_vagott.json"), encoding="utf-8"))))
VE = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "scripts", "vagas_ellenor.py")
sys.exit(subprocess.run([sys.executable, "-I", "-X", "utf8", VE, m]).returncode)
