"""Telepítő és ellenőrző (Windows és macOS): mi kell a talking-head-vago futásához egy új gépen.

Használat (az ügynök futtatja, a felhasználó csak a kulcsablakba ír):
  python telepit.py                          -> csak ellenőriz: ✓ / ✗ lista teendővel, a végén visszamásolható összegzés
  python telepit.py --munkamappa "<út>"      -> beállítja a munkamappát, és létrehozza benne a mapparendszert
  python telepit.py --telepit                -> pótolja, ami automatikusan pótolható: Python-csomagok, modellek,
                                                hangeffektek és zenék (a repó kiadásából), config a mintából
  python telepit.py --kulcs <nev>            -> kulcs mentése a rendszer kulcstárolójába, felugró ablakban
                                                (Windows: Hitelesítőadat-kezelő, Mac: Kulcskarika); fájlba soha
  python telepit.py --utemezes               -> napi frissítés 9:00-kor (Windows: Feladatütemező, Mac: launchd)
A kulcs értékét semmi nem írja ki.
"""
import argparse, importlib, json, os, platform, shutil, subprocess, sys, urllib.request, zipfile
sys.stdout.reconfigure(encoding="utf-8"); sys.stderr.reconfigure(encoding="utf-8")
S = os.path.dirname(os.path.abspath(__file__)); SKILL = os.path.dirname(S); sys.path.insert(0, S)
WIN, MAC = os.name == "nt", sys.platform == "darwin"
REPO = "zsomborvarsanyi/talking-head-vago-alap"; MEDIA_KIADAS = "media-v1"

ap = argparse.ArgumentParser()
ap.add_argument("--telepit", action="store_true"); ap.add_argument("--utemezes", action="store_true")
ap.add_argument("--munkamappa", metavar="UT", help="a munkamappa (ide kerülnek a videók); létrehozza a mapparendszert")
ap.add_argument("--meghivo", metavar="KOD", help="szövegjavító-kulcs kérése a repó gazdájától kapott meghívókóddal")
ap.add_argument("--kulcs", metavar="NEV", help="kulcs mentése felugró ablakban, pl. szovegjavitas_api_key, pixabay_api_key, postora_api_key")
a = ap.parse_args()

# --- saját Python-környezet (Mac/Linux): a Homebrew-Python a pip-et környezet nélkül megtagadja (PEP 668) ---
VENV = os.path.expanduser("~/.local/share/videovagas/venv")
VPY = os.path.join(VENV, "bin", "python")
if not WIN and sys.prefix == sys.base_prefix and (a.telepit or os.path.exists(VPY)):
    if not os.path.exists(VPY):
        alap = shutil.which("python3.12") or sys.executable   # a mediapipe a 3.12-höz ad kész csomagot
        print(f"  … saját Python-környezet: {VENV} ({alap})"); subprocess.run([alap, "-m", "venv", VENV], check=True)
    os.execv(VPY, [VPY, "-I", os.path.abspath(__file__)] + sys.argv[1:])

# --- config: a minta másolata, ha még nincs (minden más lépés erre épül) ---
import kozos
if not os.path.exists(kozos.CONFIG):
    os.makedirs(os.path.dirname(kozos.CONFIG), exist_ok=True)
    shutil.copy(os.path.join(SKILL, "config.pelda.json"), kozos.CONFIG)
    print(f"  + config létrehozva a mintából: {kozos.CONFIG}")
    importlib.reload(kozos)

KULCSOK = {   # név -> (mire kell, honnan)
    "szovegjavitas_api_key": ("a szövegjavító felület (az átirat javítása a böngészőben)", "a repó gazdájától kapott meghívókóddal: python telepit.py --meghivo SZJ-…"),
    "pixabay_api_key": ("illusztráló stock videók (B-roll); nem kötelező", "https://pixabay.com/api/docs/ (ingyenes regisztráció után a lap közepén)"),
    "postora_api_key": ("időzített posztolás a Postorán; nem kötelező, enélkül kézzel posztolsz", "Postora → Beállítások → Public API (references/postora.md)"),
}


def kulcs_ablak(nev):
    """Felugró ablak, csillagozott mezővel (Ctrl+V / Cmd+V). Ablak nélküli gépen rejtett terminálos bevitel."""
    ertek = None
    try:
        import tkinter as tk
        ablak = tk.Tk(); ablak.title(f"Kulcs mentése: {nev}"); ablak.attributes("-topmost", True)
        tk.Label(ablak, text=f"Illeszd be a kulcsot ({KULCSOK.get(nev, ('', ''))[0] or nev}), majd Mentés:",
                 wraplength=520, justify="left").pack(padx=16, pady=(16, 6))
        mezo = tk.Entry(ablak, show="*", width=64); mezo.pack(padx=16); mezo.focus_set()
        tar = {}
        def ment(_=None): tar["v"] = mezo.get().strip(); ablak.destroy()
        tk.Button(ablak, text="Mentés", command=ment, width=12).pack(pady=12); ablak.bind("<Return>", ment)
        ablak.mainloop(); ertek = tar.get("v")
    except Exception:
        import getpass
        ertek = getpass.getpass(f"{nev} értéke (gépelés közben nem látszik, Enter): ").strip()
    return ertek


if a.meghivo:
    import szj_kulcs; szj_kulcs.bevalt(a.meghivo); sys.exit(0)

if a.kulcs:
    v = kulcs_ablak(a.kulcs)
    if not v: sys.exit("üres, nem mentettem")
    kozos.kezelo_ir("videovagas", a.kulcs, v)
    ok = kozos.kezelo_olvas("videovagas", a.kulcs) == v
    print(f"{'✓ elmentve' if ok else '✗ NEM sikerült menteni'}: a rendszer kulcstárolójában → videovagas/{a.kulcs}")
    sys.exit(0 if ok else 1)

if a.munkamappa:   # a config munkamappa-sora + a mapparendszer
    mm = os.path.abspath(os.path.expanduser(a.munkamappa)).replace("\\", "/")
    c = json.load(open(kozos.CONFIG, encoding="utf-8")); c["munkamappa"] = mm
    json.dump(c, open(kozos.CONFIG, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    importlib.reload(kozos)
    for al in ("", "Nyers videók", "Kész videók", "_broll", "_media"):
        os.makedirs(os.path.join(mm, al), exist_ok=True)
    print(f"  ✓ munkamappa: {mm}\n    benne: Nyers videók (ide tedd a felvételt), Kész videók, _broll, _media")

CSOMAGOK = [("numpy", "numpy"), ("cv2", "opencv-python-headless"), ("PIL", "Pillow"), ("mediapipe", "mediapipe"),
            ("onnxruntime", "onnxruntime"), ("faster_whisper", "faster-whisper"), ("huggingface_hub", "huggingface_hub"),
            ("keyring", "keyring")]
MODELLEK = {   # fájlnév -> hivatalos letöltési cím
    "face_landmarker.task": "https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/1/face_landmarker.task",
    "selfie_multiclass.tflite": "https://storage.googleapis.com/mediapipe-models/image_segmenter/selfie_multiclass_256x256/float32/latest/selfie_multiclass_256x256.tflite",
    "rvm_mobilenetv3_fp32.onnx": "https://github.com/PeterL1n/RobustVideoMatting/releases/download/v1.0.0/rvm_mobilenetv3_fp32.onnx",
}
WHISPER = ("large-v3-turbo", "mobiuslabsgmbh/faster-whisper-large-v3-turbo")
BETUK = ["Anton-Regular.ttf", "BebasNeue-Regular.ttf", "Caveat-VF.ttf", "JosefinSans-VF.ttf", "Montserrat-VF.ttf",
         "PlayfairDisplay-Italic-VF.ttf"]
TIPP = {   # program -> telepítési parancs gépenként
    "ffmpeg": ("winget install Gyan.FFmpeg", "brew install ffmpeg"),
    "git": ("winget install Git.Git", "brew install git"),
}
hiany = []


def jel(ok, szoveg, teendo=""):
    print(f"  {'✓' if ok else '✗'} {szoveg}" + ("" if ok or not teendo else f"  → {teendo}"))
    if not ok: hiany.append(f"{szoveg} → {teendo}")


def letolt(url, cel):
    os.makedirs(os.path.dirname(cel), exist_ok=True); part = cel + ".part"
    urllib.request.urlretrieve(url, part); os.replace(part, cel)


print(f"talking-head-vago telepítés-ellenőrzés · {platform.system()} {platform.machine()} · skill: {SKILL}")
jel(os.path.exists(kozos.CONFIG), f"config: {kozos.CONFIG}")
# --- programok ---
jel((3, 10) <= sys.version_info[:2] <= (3, 12), f"Python {sys.version.split()[0]} (3.10–3.12; a mediapipe miatt)",
    "winget install Python.Python.3.12" if WIN else "brew install python@3.12 python-tk@3.12")
if not WIN: print(f"  · a szkripteket ezzel a Pythonnal futtasd: {sys.executable}")
for p in ("ffmpeg", "ffprobe", "git"):
    t = TIPP.get(p, TIPP["ffmpeg"]); jel(bool(shutil.which(p)), p, t[0] if WIN else t[1])
try:
    import tkinter; tk_ok = True
except Exception: tk_ok = False
jel(tk_ok, "tkinter (a kulcsablakhoz)", "Windows: a python.org-os Python része" if WIN else "brew install python-tk@3.12")
# --- Python-csomagok ---
hianyzo_cs = []
for mod, pip in CSOMAGOK:
    try: importlib.import_module(mod); ok = True
    except Exception: ok = False; hianyzo_cs.append(pip)
    if not ok and not a.telepit: jel(False, f"Python-csomag: {pip}", "python telepit.py --telepit")
if hianyzo_cs and a.telepit:
    subprocess.run([sys.executable, "-m", "pip", "install", "-r", os.path.join(SKILL, "requirements.txt")])
    importlib.invalidate_caches()
    for mod, pip in CSOMAGOK:
        try: importlib.import_module(mod); ok = True
        except Exception: ok = False
        jel(ok, f"Python-csomag: {pip}", "nézd meg a pip hibaüzenetét fent")
elif not hianyzo_cs: jel(True, f"Python-csomagok ({len(CSOMAGOK)})")
try:   # az av 19 eltöri a faster-whisper fájlbeolvasását (TypeError: metadata_errors), 2026-12-21
    import av; _av = int(av.__version__.split(".")[0])
except Exception: _av = 0
if _av >= 19 and a.telepit: subprocess.run([sys.executable, "-m", "pip", "install", "-q", "av<19"]); _av = 18
if _av >= 19: jel(False, f"av {_av} (a hangfelismerő ezzel elszáll)", 'python -m pip install "av<19"')
# --- modellek ---
md = kozos.ut("modellek")
for f, url in MODELLEK.items():
    p = os.path.join(md, f)
    if not os.path.exists(p) and a.telepit: print(f"  … letöltés: {f}"); letolt(url, p)
    jel(os.path.exists(p), f"modell: {f}", "python telepit.py --telepit")
wp = os.path.join(kozos.ut("whisper_modellek"), WHISPER[0])
if not os.path.isfile(os.path.join(wp, "model.bin")) and a.telepit:
    print(f"  … letöltés: whisper {WHISPER[0]} (~1,6 GB)")
    from huggingface_hub import snapshot_download   # sima mappába: Windows-on a symlink WinError 1314-et ad
    snapshot_download(WHISPER[1], local_dir=wp)
jel(os.path.isfile(os.path.join(wp, "model.bin")), f"whisper-modell: {WHISPER[0]}", "python telepit.py --telepit")
# --- DeepFilterNet: csak ha valamelyik márka előírja ("hang_klipenkent"."zajszures": "deepfilter") ---
_mk = json.load(open(os.path.join(S, "markak.json"), encoding="utf-8"))
if any(isinstance(v, dict) and v.get("hang_klipenkent", {}).get("zajszures") == "deepfilter" and not v.get("minta") for v in _mk.values()):
    cel = {("nt", "AMD64"): "x86_64-pc-windows-msvc.exe", ("darwin", "arm64"): "aarch64-apple-darwin",
           ("darwin", "x86_64"): "x86_64-apple-darwin"}.get((sys.platform if MAC else os.name, platform.machine()),
                                                            "x86_64-unknown-linux-musl")
    _dfp = os.path.join(md, "deepfilter", "deep-filter.exe" if WIN else "deep-filter")
    if not os.path.exists(_dfp) and a.telepit:
        print("  … letöltés: DeepFilterNet 0.5.6 (hivatalos GitHub-kiadás)")
        letolt(f"https://github.com/Rikorose/DeepFilterNet/releases/download/v0.5.6/deep-filter-0.5.6-{cel}", _dfp)
        if not WIN: os.chmod(_dfp, 0o755)
    jel(os.path.exists(_dfp), "DeepFilterNet (zaj- és visszhangszűrés)", "python telepit.py --telepit")
# --- márkafüggő modellek: "igazit" (a _alap-ban mindenhol be van kapcsolva) → torch + wav2vec2-hu; "asr_ellenor" → large-v3 ---
_IGZ = any(isinstance(v, dict) and v.get("igazit") and not v.get("minta") for v in _mk.values())
_ASR = any(isinstance(v, dict) and v.get("asr_ellenor") and not v.get("minta") for v in _mk.values())
if _IGZ or _ASR:
    for mod, pip in (("torch", "torch"), ("transformers", "transformers>=4.40")):
        try: importlib.import_module(mod); ok = True
        except Exception: ok = False
        if not ok and a.telepit:
            extra = ["--index-url", "https://download.pytorch.org/whl/cpu"] if (mod == "torch" and not MAC) else []   # CPU-s torch
            print(f"  … telepítés: {pip}"); subprocess.run([sys.executable, "-m", "pip", "install", pip, *extra])
            importlib.invalidate_caches()
            try: importlib.import_module(mod); ok = True
            except Exception: ok = False
        jel(ok, f"Python-csomag (igazítás/ellenőrzés): {pip}", "python telepit.py --telepit")

    def _hf_letolt(repo, fajlok, cel):
        """Sima HTTPS-letöltés folytatással, .part fájlba, kész után átnevezve (a félbemaradt modell nem látszik késznek)."""
        os.makedirs(cel, exist_ok=True)
        for f in fajlok:
            vegso = os.path.join(cel, f)
            if os.path.exists(vegso): continue
            part = vegso + ".part"; kezd = os.path.getsize(part) if os.path.exists(part) else 0
            req = urllib.request.Request(f"https://huggingface.co/{repo}/resolve/main/{f}", headers={"Range": f"bytes={kezd}-"} if kezd else {})
            with urllib.request.urlopen(req) as r, open(part, "ab" if kezd and r.status == 206 else "wb") as ki:
                while True:
                    b = r.read(1 << 20)
                    if not b: break
                    ki.write(b)
            os.replace(part, vegso)
    for cel, repo, meret, fajlok, kell in [
            (os.path.join(kozos.ut("modellek"), "wav2vec2-hu"), "jonatasgrosman/wav2vec2-large-xlsr-53-hungarian", "~1,3 GB",
             ["config.json", "preprocessor_config.json", "special_tokens_map.json", "vocab.json", "pytorch_model.bin"], True),
            (os.path.join(kozos.ut("whisper_modellek"), "large-v3"), "Systran/faster-whisper-large-v3", "~3 GB",
             ["config.json", "preprocessor_config.json", "tokenizer.json", "vocabulary.json", "model.bin"], _ASR)]:
        if not kell: continue
        kesz = all(os.path.isfile(os.path.join(cel, f)) for f in fajlok)
        if not kesz and a.telepit:
            print(f"  … letöltés: {repo} ({meret})"); _hf_letolt(repo, fajlok, cel)
            kesz = all(os.path.isfile(os.path.join(cel, f)) for f in fajlok)
        jel(kesz, f"modell: {os.path.basename(cel)}", "python telepit.py --telepit")
else:
    print("  · igazítás/ellenőrző modellek: még nincs saját márka; a márka felvétele után futtasd újra: telepit.py --telepit")
# --- betűk ---
jel(all(os.path.exists(os.path.join(S, "betuk", b)) for b in BETUK), "betűk (scripts/betuk)", "git pull a repóban")
# --- hangeffektek és zenék: a repó kiadásából (CC0 / CC BY, forrás és szerző a katalógusokban) ---
for k, zipnev, katalogus in (("hangeffektek", "hangeffektek.zip", "KATALOGUS.md"), ("zene", "zene.zip", "ZENEK_OPENVERSE.md")):
    p = kozos.ut(k)
    if not os.path.exists(os.path.join(p, katalogus)) and a.telepit:
        z = os.path.join(kozos.ut("munkamappa"), "_media", zipnev); print(f"  … letöltés: {zipnev}")
        try: letolt(f"https://github.com/{REPO}/releases/download/{MEDIA_KIADAS}/{zipnev}", z)
        except Exception:   # privát repónál (amíg nem nyilvános) a GitHub CLI bejelentkezésével
            subprocess.run(["gh", "release", "download", MEDIA_KIADAS, "-R", REPO, "-p", zipnev, "-D", os.path.dirname(z), "--clobber"])
        if os.path.exists(z):
            zipfile.ZipFile(z).extractall(p); os.remove(z)
            if k == "hangeffektek":
                import bekuld; bekuld.alaplista_ment()   # az induló csomag hangjait soha nem küldjük vissza
    jel(os.path.exists(os.path.join(p, katalogus)), f"{k}: {p}", "python telepit.py --telepit")
# --- mappák ---
mm = kozos.ut("munkamappa")
jel(os.path.isdir(mm) and os.path.isdir(os.path.join(mm, "Nyers videók")), f"munkamappa: {mm}",
    'python telepit.py --munkamappa "<a választott mappa>"')
# --- kulcsok (csak megvan-e; az értéket soha nem írjuk ki) ---
for nev, (mire, honnan) in KULCSOK.items():
    ok = bool(kozos.kulcs(nev))
    if nev in ("pixabay_api_key", "postora_api_key") and not ok: print(f"  · {nev}: nincs ({mire}) → {honnan}, majd python telepit.py --kulcs {nev}")
    else: jel(ok, f"kulcs: {nev} ({mire})", honnan if nev == "szovegjavitas_api_key" else f"{honnan}, majd python telepit.py --kulcs {nev}")
# --- frissítés ---
jel(os.path.isdir(os.path.join(SKILL, ".git")), "a skill git-klón (frissíthető)", f"git clone https://github.com/{REPO}.git <skill-mappa>")

if a.utemezes:
    fr = os.path.join(S, "frissit.py")
    if WIN:
        r = subprocess.run(["schtasks", "/Create", "/F", "/SC", "DAILY", "/ST", "09:00", "/TN", "talking-head-vago frissites",
                            "/TR", f'"{sys.executable}" -I "{fr}" --csendes'], capture_output=True, text=True)
        if r.returncode == 0:   # ha a gép 9-kor ki volt kapcsolva, a következő bekapcsoláskor pótolja
            subprocess.run(["powershell", "-NoProfile", "-Command", "$s = New-ScheduledTaskSettingsSet -StartWhenAvailable "
                            "-AllowStartIfOnBatteries -DontStopIfGoingOnBatteries; Set-ScheduledTask -TaskName 'talking-head-vago frissites' -Settings $s | Out-Null"])
        jel(r.returncode == 0, "napi frissítés 9:00 (Feladatütemező: talking-head-vago frissites)", r.stderr.strip()[:200])
    elif MAC:
        pl = os.path.expanduser("~/Library/LaunchAgents/com.videovagas.frissites.plist")
        os.makedirs(os.path.dirname(pl), exist_ok=True)
        open(pl, "w", encoding="utf-8").write(f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
 <key>Label</key><string>com.videovagas.frissites</string>
 <key>ProgramArguments</key><array><string>{sys.executable}</string><string>-I</string><string>{fr}</string><string>--csendes</string></array>
 <key>StartCalendarInterval</key><dict><key>Hour</key><integer>9</integer><key>Minute</key><integer>0</integer></dict>
</dict></plist>
""")
        subprocess.run(["launchctl", "unload", pl], capture_output=True)
        r = subprocess.run(["launchctl", "load", pl], capture_output=True, text=True)
        jel(r.returncode == 0, "napi frissítés 9:00 (launchd: com.videovagas.frissites)", r.stderr.strip()[:200])
    else:
        print(f"  · ütemezés: ezen a rendszeren kézzel (cron): 0 9 * * * {sys.executable} -I {fr} --csendes")

print("KÉSZ, minden megvan." if not hiany else f"HIÁNYZIK: {len(hiany)} tétel (fent ✗).")
sys.exit(1 if hiany else 0)   # gépből is észlelhető
print("\n---- ÜGYNÖKNEK (ezt a blokkot másold vissza a chatbe) ----")
print(f"rendszer: {platform.system()} {platform.release()} {platform.machine()} · Python {sys.version.split()[0]} ({sys.executable}) · skill: {SKILL}")
print("hiányzik: " + ("semmi" if not hiany else " | ".join(hiany)))
print("---- vége ----")
