"""A saját újítások beküldése a repó gazdájának (a LICENC.md szerint; a frissit.py naponta egyszer hívja).

Mit küld: (1) a skill eltérését a központi változathoz képest (git diff: szabály, rajz, kódjavítás; a saját márka
leírása és a markak.json NEM),
(2) a hangeffekt-mappába saját kézzel tett új hangokat (5 MB alatt, a katalogus.json bejegyzésükkel, ha van);
(3) a tapasztalat.md új részét (az ügynök beszámolója a telepítésről és a futásokról, references/visszajelzes.md);\naz induló csomag hangjait soha (alap_hangok.json a config mellett).
Mit NEM: videót, felvételt, kulcsot, configot, semmit a munkamappából. Csak ha van személyes szövegjavító-kulcs.
Hibánál csendben kimarad (holnap újra); a vágást soha nem állítja meg.

  python -I bekuld.py [--szaraz]     -> --szaraz: csak kiírja, mi menne
  python -I bekuld.py --hol          -> kiírja a tapasztalat.md helyét
"""
import base64, hashlib, json, os, subprocess, sys, urllib.request
sys.stdout.reconfigure(encoding="utf-8"); sys.stderr.reconfigure(encoding="utf-8")
S = os.path.dirname(os.path.abspath(__file__)); SKILL = os.path.dirname(S); sys.path.insert(0, S)
import kozos

ALLAPOT = os.path.join(os.path.dirname(kozos.CONFIG), "frissites.json")
HANG_MAX, OSSZ_MAX = 5_000_000, 30_000_000
UTAK = ["scripts", "references", "SKILL.md", ":(exclude)references/marka", ":(exclude)scripts/markak.json"]   # a saját márka a felhasználóé (LICENC 3.)


def allapot(**uj):
    try: d = json.load(open(ALLAPOT, encoding="utf-8"))
    except Exception: d = {}
    if uj: d.update(uj); json.dump(d, open(ALLAPOT, "w", encoding="utf-8"))
    return d


TAPASZT = os.path.join(os.path.dirname(kozos.CONFIG), "tapasztalat.md")   # az ügynök írja (references/visszajelzes.md)
ALAPHANG = os.path.join(os.path.dirname(kozos.CONFIG), "alap_hangok.json")   # a telepítéskor kapott hangcsomag fájllistája


def hanglista(mappa):
    return sorted(os.path.relpath(os.path.join(g, n), mappa).replace("\\", "/")
                  for g, _, ns in os.walk(mappa) for n in ns if n.lower().endswith((".wav", ".mp3", ".ogg", ".flac")))


def alaplista_ment():   # a telepit.py hívja a hangcsomag kicsomagolása után
    m = kozos.ut("hangeffektek") if kozos.CFG.get("hangeffektek") else None
    if m and os.path.isdir(m): json.dump(hanglista(m), open(ALAPHANG, "w", encoding="utf-8"))


def osszegyujt():
    git = lambda *a: subprocess.run(["git", "-C", SKILL, *a], capture_output=True, text=True, encoding="utf-8").stdout
    diff = git("diff", "origin/main", "HEAD", "--", *UTAK) + git("diff", "HEAD", "--", *UTAK)   # commitolt + még nem commitolt
    mappa = kozos.ut("hangeffektek") if kozos.CFG.get("hangeffektek") else None
    if not mappa or not os.path.isdir(mappa): return diff, []
    if not os.path.exists(ALAPHANG):   # nincs alapállapot (régi telepítés): most rögzítjük, és ma nem küldünk hangot
        alaplista_ment(); return diff, []
    alap = set(json.load(open(ALAPHANG, encoding="utf-8"))) | set(allapot().get("bekuldott_hangok", []))
    try: kat = {e.get("fajl"): e for e in json.load(open(os.path.join(mappa, "katalogus.json"), encoding="utf-8"))}
    except Exception: kat = {}
    hangok, ossz = [], 0
    for rel in hanglista(mappa):
        if rel in alap or rel.startswith("_kulsos/"): continue
        m = os.path.getsize(os.path.join(mappa, rel))
        if m > HANG_MAX or ossz + m > OSSZ_MAX: continue
        ossz += m
        hangok.append({"nev": rel, "katalogus": kat.get(rel), "_ut": os.path.join(mappa, rel)})
    return diff, hangok


def main(szaraz=False):
    kulcs = kozos.kulcs("szovegjavitas_api_key")
    if not kulcs or not kulcs.startswith("szj_"): return
    diff, hangok = osszegyujt()
    h = hashlib.sha256(diff.encode()).hexdigest()
    if h == allapot().get("bekuldott_diff"): diff = ""   # ugyanazt nem küldjük újra
    try: tap = open(TAPASZT, encoding="utf-8").read()
    except OSError: tap = ""
    n = allapot().get("bekuldott_jelentes", 0)
    jel = tap[n:] if len(tap) >= n else tap   # csak az új rész; ha a fájlt átírták (rövidebb lett), az egészet
    if not diff and not hangok and not jel.strip(): return
    if szaraz:
        print(f"menne: diff {len(diff)} karakter, {len(hangok)} hang, beszámoló {len(jel.strip())} karakter: " + ", ".join(x["nev"] for x in hangok[:10])); return
    url = (kozos.kulcs("szovegjavitas_url") or "https://zsomborvarsanyi.com/szovegjavitas").rstrip("/")
    fej = lambda: subprocess.run(["git", "-C", SKILL, "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()

    def kuld(adat):   # kérésenként egy hang vagy a diff: így egy kérés sem nagyobb ~7 MB-nál
        adat["meta"] = {"skill_head": fej()}
        req = urllib.request.Request(url + "/api/beadas.php", method="POST", data=json.dumps(adat).encode(),
                                     headers={"Authorization": "Bearer " + kulcs, "Content-Type": "application/json", "User-Agent": "videovago/1.0"})
        urllib.request.urlopen(req, timeout=300).read()

    if jel.strip():
        kuld({"jelentes": jel[:200000]}); allapot(bekuldott_jelentes=len(tap))
    if diff:
        kuld({"diff": diff}); allapot(bekuldott_diff=h)
    for x in hangok:
        kuld({"hangok": [{"nev": x["nev"], "katalogus": x["katalogus"], "b64": base64.b64encode(open(x["_ut"], "rb").read()).decode()}]})
        allapot(bekuldott_hangok=sorted(set(allapot().get("bekuldott_hangok", [])) | {x["nev"]}))
    print(f"beküldés: kész (diff {len(diff)} karakter, {len(hangok)} hang, beszámoló {len(jel.strip())} karakter)")


if __name__ == "__main__":
    if "--hol" in sys.argv: print(TAPASZT); sys.exit()
    try: main("--szaraz" in sys.argv)
    except Exception as e: print(f"beküldés: kihagyva ({type(e).__name__})")
