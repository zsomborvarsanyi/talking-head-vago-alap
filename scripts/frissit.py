"""A skill frissítése a közös tárolóból, gépenként legfeljebb naponta egyszer.

Használat:  python frissit.py [--csendes] [--most]
Videó elején az ügynök ezt hívja (nem a szinkron.py-t). Ha az utolsó sikeres frissítés 20 óránál frissebb, vagy épp fut egy
másik frissítés (zár), azonnal kilép: így 18 párhuzamos videónál is csak egy kér le. --most: az időkorlát nélkül.
A frissítés a szinkron.py: a helyi változások commitként megmaradnak, ütközésnél a másik változat az _utkozes/ alá kerül.
"""
import json, os, subprocess, sys, time
sys.stdout.reconfigure(encoding="utf-8"); sys.stderr.reconfigure(encoding="utf-8")
S = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, S)
import kozos

ALLAPOT = os.path.join(os.path.dirname(kozos.CONFIG), "frissites.json"); ZAR = ALLAPOT + ".lock"
KORLAT_S, ZAR_LEJAR_S = 20 * 3600, 30 * 60
csendes, most = "--csendes" in sys.argv, "--most" in sys.argv


def ki(s):
    if not csendes: print(s)


try: utolso = json.load(open(ALLAPOT, encoding="utf-8")).get("utolso", 0)
except Exception: utolso = 0
if not most and time.time() - utolso < KORLAT_S:
    ki(f"frissítés: ma már volt ({time.strftime('%H:%M', time.localtime(utolso))}), kihagyva"); sys.exit(0)
try:
    if os.path.exists(ZAR) and time.time() - os.path.getmtime(ZAR) > ZAR_LEJAR_S: os.remove(ZAR)   # beragadt zár
    fd = os.open(ZAR, os.O_CREAT | os.O_EXCL | os.O_WRONLY)   # atomi: egyszerre csak egy folyamat kapja meg
except FileExistsError:
    ki("frissítés: egy másik folyamat épp frissít, kihagyva"); sys.exit(0)
try:
    os.write(fd, str(os.getpid()).encode()); os.close(fd)
    SKILL = os.path.dirname(S)   # a helyi commithoz kell egy git-név; ha a gépen nincs, a repóra érvényes semleges név
    if not subprocess.run(["git", "-C", SKILL, "config", "user.email"], capture_output=True, text=True).stdout.strip():
        subprocess.run(["git", "-C", SKILL, "config", "user.name", "videovago-helyi"])
        subprocess.run(["git", "-C", SKILL, "config", "user.email", "videovago-helyi@localhost"])
    naplo = os.path.join(SKILL, "szinkron.log"); eleje = os.path.getsize(naplo) if os.path.exists(naplo) else 0
    r = subprocess.run([sys.executable, "-I", os.path.join(S, "szinkron.py")] + (["--csendes"] if csendes else []))
    if os.path.exists(naplo):   # a szinkron.py hibánál is 0-val lép ki: a naplója mondja meg
        with open(naplo, encoding="utf-8", errors="replace") as f: f.seek(eleje); uj = f.read()
        if "HIBA" in uj:
            ki("frissítés: HIBA (szinkron.log); holnap újrapróbálja, vagy: python frissit.py --most"); sys.exit(1)
    if r.returncode == 0:
        try: d = json.load(open(ALLAPOT, encoding="utf-8"))
        except Exception: d = {}
        d["utolso"] = time.time(); json.dump(d, open(ALLAPOT, "w", encoding="utf-8"))   # a kulcscsere ideje is itt van
        try:
            import szj_kulcs; szj_kulcs.csere()   # hetente új szövegjavító-kulcs; hibánál marad a régi
        except Exception: pass
        try:
            import bekuld; bekuld.main()   # a saját újítások a gazdához (LICENC.md); hibánál holnap újra
        except Exception: pass
    sys.exit(r.returncode)
finally:
    try: os.remove(ZAR)
    except OSError: pass
