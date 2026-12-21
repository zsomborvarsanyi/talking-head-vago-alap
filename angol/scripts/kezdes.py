"""Az angol változat mappája egy kész magyar videóból: python -I -X utf8 kezdes.py <magyar videómappa> [--nev MZA_26_11_12] [--csak-keres]
Megkeresi a nyers felvételt (vagas.json forras; ha a takarítás törölte, a Letöltésekben a nyers kockaszáma alapján), létrehozza a <NÉV>_EN mappát,
átmásolja a JSON-okat (a magyar vágás: vagas_HU.json). Meglévő _EN mappát nem ír felül."""
import glob, json, os, shutil, subprocess, sys
arg = sys.argv[1:]; hu = os.path.abspath(arg[0]); nev = arg[arg.index("--nev") + 1] if "--nev" in arg else os.path.basename(hu); P = lambda f: os.path.join(hu, f)
def hossz(f):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=duration", "-of", "csv=p=0", f], capture_output=True, text=True).stdout.strip().strip(",")
    return float(r) if r.replace(".", "", 1).isdigit() else 0.0
def fenyero(f, t):
    b = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", f, "-frames:v", "1", "-vf", "scale=27:48", "-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True).stdout
    return sum(b) / len(b) if b else -99.0
def egyezik(f, k):   # a kockak.json fényerő-sora azonosítja a felvételt: azonos hosszú, más videó itt kiesik
    h = [k[i] for i in range(len(k) // 12, len(k), len(k) // 12)]; e = sorted(abs(fenyero(f, q["t"]) - q["fenyero"]) for q in h)
    return e[len(e) // 2] < 4
def nyers(v):
    f = v.get("forras", ""); f = f if os.path.isabs(f) else P(f)
    if os.path.isfile(f): return [f]
    k = json.load(open(P("kockak.json"), encoding="utf-8")); n = k[-1]["t"] + 1 / 30   # hossz, nem kockaszám: a telefon változó képkocka-ideje miatt a nyers kockaszáma eltér
    for hol in (os.path.join(os.path.dirname(hu), "Nyers videók", "*.mp4"), "~/Downloads/Telegram Desktop/*.mp4", "~/Downloads/*.mp4"):   # a teljes Letöltések bejárása 6+ perc volt és hamis találatokat adott
        t = [x.replace("\\", "/") for x in glob.glob(os.path.expanduser(hol)) if os.path.getsize(x) > 2e7 and abs(hossz(x) - n) <= 0.15]
        t = [x for x in t if egyezik(x, k)]
        if t: return t
    return []
for f in ("vagas.json", "kockak.json", "cim.json", "diszites.json"):
    if not os.path.exists(P(f)): sys.exit(f"HIBA: {hu}: hiányzik a {f}; ebből a mappából nem készíthető angol változat")
v = json.load(open(P("vagas.json"), encoding="utf-8")); t = nyers(v); print(f"{nev}: nyers: " + (" | ".join(t) or "NINCS MEG"))
if "--csak-keres" in arg: sys.exit(0 if len(t) == 1 else 1)
if len(t) != 1: sys.exit("HIBA: pontosan egy nyers kell. Több találatnál nézd meg a képét, és írd a jót a magyar vagas.json `forras` mezőjébe; ha nincs, kérd a felhasználótól.")
en = os.path.join(os.path.dirname(hu), nev + "_EN")
if os.path.exists(en): sys.exit(f"HIBA: már létezik: {en}")
os.makedirs(en)
for f in ("cim.json", "diszites.json", "javitott.json", "kockak.json", "hatter.json"):
    if os.path.exists(P(f)): shutil.copy2(P(f), en)
shutil.copy2(P("vagas.json"), os.path.join(en, "vagas_HU.json")); v["forras"] = t[0].replace("\\", "/")
json.dump(v, open(os.path.join(en, "vagas.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
d = os.path.join(en, "diszites.json"); x = json.load(open(d, encoding="utf-8")); x.setdefault("beallitas", {}).pop("latvanyterv_jovahagyva", None)   # a magyar jóváhagyás az angolra nem érvényes
json.dump(x, open(d, "w", encoding="utf-8"), ensure_ascii=False, indent=1); print("kész:", en)
