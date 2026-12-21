"""Közös tároló szinkronja (2026-11-09): a skill (kód, katalógusok, rajztémák, assets) + a közös hang- és zenekönyvtár
egy PRIVÁT GitHub-repóban adódik össze több gép között. Naponta 9:00-kor fut (2026-11-14 óta; Windows Feladatütemező, `telepit.py --utemezes`),
vagy kézzel. B-roll NEM megy fel (gépenkénti, nagy).

Menet:
  1. médiatükör KI: a config `hangeffektek` / `zene` mappájából az új/újabb fájlok a repó `media/` mappájába
     (csak ha a config nem eleve a repó media mappájára mutat)
  2. helyi változások commit („szinkron: <gép> <dátum>”)
  3. fetch + merge az origin/main-ből. Ütközés-kezelés (a felhasználó döntése: elemenként összefésülés):
     - a hozzáfűzős katalógusok (.gitattributes: merge=union) soronként összeadódnak, nincs ütközés;
     - JSON-katalógus (katalogus.json, markak.json …): elemenként (id / fajl / kulcs szerint) összefésülve, azonos elemnél
       a frissebb oldal nyer;
     - minden más (pl. .py): soronként; a nem ütköző módosítás mindkét oldalról megmarad, az ÜTKÖZŐ sorokban a
       frissebb commit nyer (2026-11-14 óta; bináris egészben), a vesztes teljes változata `_utkozes/<dátum>/` alá kerül, és bejegyzés a
       `_utkozes/UTKOZESEK.md`-be → a következő agent-futás szól (az `allapot`/`telepit` is jelzi).
  4. push
  5. médiatükör BE: a repó `media/`-jából az itt hiányzó/régebbi fájlok a config mappáiba. Törlés soha nincs.
Használat:  python szinkron.py [--csendes] [--csak-le] [--szaraz]
  --csendes: csak a szinkron.log-ba ír (ütemezett futás);  --csak-le: nem commitol és nem pushol;  --szaraz: csak kiírja
"""
import argparse, datetime, fnmatch, json, os, platform, shutil, subprocess, sys
sys.stdout.reconfigure(encoding="utf-8"); sys.stderr.reconfigure(encoding="utf-8")
S = os.path.dirname(os.path.abspath(__file__)); SKILL = os.path.dirname(S); sys.path.insert(0, S)
import kozos

ap = argparse.ArgumentParser(); ap.add_argument("--csendes", action="store_true"); ap.add_argument("--csak-le", action="store_true")
ap.add_argument("--szaraz", action="store_true"); a = ap.parse_args()
NAPLO = os.path.join(SKILL, "szinkron.log"); MOST = datetime.datetime.now().strftime("%Y-%m-%d_%H%M")
BINARIS = {".wav", ".mp3", ".png", ".jpg", ".jpeg", ".ttf", ".otf", ".mp4", ".npy", ".npz", ".zip"}
KIHAGY = ["*.raw", "*.log", "*.pyc", "__pycache__", "cache", "*.tmp", "allapot.json"]   # a médiamappák gépenkénti szemetje
sorok = []
def ki(s):
    sorok.append(s)
    if not a.csendes: print(s)
def git(*args, ok=True):
    r = subprocess.run(["git", "-C", SKILL] + list(args), capture_output=True, text=True, encoding="utf-8")
    if ok and r.returncode != 0: raise RuntimeError(f"git {' '.join(args)}: {r.stderr.strip()[:300]}")
    return r


def tukor(forras, cel, irany):
    """Új vagy újabb (mtime) fájlok másolása forras → cel; törlés nincs. Visszaadja a másolt fájlok számát."""
    n = 0
    for gy, mappak, fajlok in os.walk(forras):
        mappak[:] = [m for m in mappak if not any(fnmatch.fnmatch(m, k) for k in KIHAGY)]
        for f in fajlok:
            if any(fnmatch.fnmatch(f, k) for k in KIHAGY): continue
            p = os.path.join(gy, f); q = os.path.join(cel, os.path.relpath(p, forras))
            if not os.path.exists(q) or (os.path.getmtime(p) > os.path.getmtime(q) + 2 and os.path.getsize(p) != os.path.getsize(q)):
                n += 1
                if not a.szaraz: os.makedirs(os.path.dirname(q), exist_ok=True); shutil.copy2(p, q)
    if n: ki(f"  média {irany}: {n} fájl ({os.path.basename(forras)} → {os.path.basename(cel)})")
    return n


def media_parok():
    for kulcs_, rel in kozos.CFG.get("kozos_media", {"hangeffektek": "media/hangeffektek", "zene": "media/zene"}).items():
        helyi, repo = kozos.ut(kulcs_), os.path.normpath(os.path.join(SKILL, rel))
        if os.path.normcase(helyi) != os.path.normcase(repo): yield helyi, repo


def json_fesul(sajat, masik, sajat_ujabb):
    """Elemenkénti összefésülés: dict → kulcsonként (rekurzívan); lista dictekkel → id/fajl/nev/azonosito szerint."""
    if isinstance(sajat, dict) and isinstance(masik, dict):
        ki_ = dict(masik)
        for k, v in sajat.items():
            ki_[k] = json_fesul(v, masik[k], sajat_ujabb) if k in masik else v
        return ki_
    if isinstance(sajat, list) and isinstance(masik, list) and all(isinstance(x, dict) for x in sajat + masik):
        kk = next((k for k in ("id", "fajl", "nev", "azonosito") if all(k in x for x in sajat + masik)), None)
        if kk:
            sorrend, tar = [], {}
            for x in (masik + sajat if sajat_ujabb else sajat + masik):   # a frissebb oldal később ír → nyer
                if x[kk] not in tar: sorrend.append(x[kk])
                tar[x[kk]] = x
            return [tar[k] for k in sorrend]
    return sajat if sajat_ujabb else masik


def utkozes_felold():
    fajlok = [l for l in git("diff", "--name-only", "--diff-filter=U").stdout.splitlines() if l.strip()]
    for f in fajlok:
        t_s = int(git("log", "-1", "--format=%ct", "HEAD", "--", f).stdout.strip() or 0)
        t_m = int(git("log", "-1", "--format=%ct", "MERGE_HEAD", "--", f).stdout.strip() or 0)
        sajat_ujabb = t_s >= t_m
        s_ver = git("show", f":2:{f}", ok=False).stdout; m_ver = git("show", f":3:{f}", ok=False).stdout
        p = os.path.join(SKILL, f)
        if f.endswith(".json"):
            try:
                ered = json_fesul(json.loads(s_ver), json.loads(m_ver), sajat_ujabb)
                open(p, "w", encoding="utf-8").write(json.dumps(ered, ensure_ascii=False, indent=1) + "\n")
                git("add", f); ki(f"  ütközés: {f} → elemenként összefésülve"); continue
            except Exception: pass
        # 2026-11-14: NEM az egész fájl cserélődik: a git 3 utas összefésülése megtartja mindkét oldal nem ütköző
        # módosításait, és csak az ütköző sorokban dönt a frissebb oldal javára (git merge-file --ours/--theirs).
        # A vesztes oldal teljes változata ugyanúgy félrekerül átnézésre.
        vp = os.path.join(SKILL, "_utkozes", MOST, f); os.makedirs(os.path.dirname(vp), exist_ok=True)
        if os.path.splitext(f)[1].lower() in BINARIS:   # bináris: csak egészben lehet dönteni
            git("checkout", "--ours" if sajat_ujabb else "--theirs", "--", f)
            vb = subprocess.run(["git", "-C", SKILL, "show", f":{3 if sajat_ujabb else 2}:{f}"], capture_output=True).stdout
            open(vp, "wb").write(vb); mod = "egészben"
        else:
            import tempfile
            b_ver = git("show", f":1:{f}", ok=False).stdout   # közös ős (új fájlnál üres)
            with tempfile.TemporaryDirectory() as td:
                ut_ = []
                for n_, v_ in (("sajat", s_ver), ("os", b_ver), ("masik", m_ver)):
                    q = os.path.join(td, n_); open(q, "w", encoding="utf-8", newline="").write(v_); ut_.append(q)
                # 2026-11-26 (INTV_26_11_11): két gép ugyanoda fűzött sort (intv_kartyak.md: a 10-es és a 11-es foglalás) → az ütköző
                # hunkban csak a frissebb oldal maradt, a másik videó foglalása ELVESZETT. Markdownban (nyilvántartás, tanulság)
                # mindkét oldal sorai megmaradnak (--union; a duplikátumot a bejegyzés alapján kézzel takarítod), kódban marad a frissebb.
                _mod = "--union" if f.lower().endswith(".md") else ("--ours" if sajat_ujabb else "--theirs")
                r_ = subprocess.run(["git", "merge-file", "-p", _mod, *ut_], capture_output=True)
            open(p, "wb").write(r_.stdout)
            open(vp, "w", encoding="utf-8", newline="").write(m_ver if sajat_ujabb else s_ver); mod = "soronként"
        git("add", f)
        bej = (f"- {MOST}: `{f}`: {mod} összefésülve, az ütköző soroknál a {'helyi' if sajat_ujabb else 'távoli'} (frissebb) "
               f"változat maradt; a másik oldal teljes fájlja: `_utkozes/{MOST}/{f}`. Nézd át az ütköző részt.\n")
        open(os.path.join(SKILL, "_utkozes", "UTKOZESEK.md"), "a", encoding="utf-8").write(bej)
        ki(f"  ÜTKÖZÉS: {f} → {mod} összefésülve (ütköző sorok: a frissebb), a másik: _utkozes/{MOST}/ (UTKOZESEK.md)")
    git("commit", "--no-edit", "-m", f"szinkron: összefésülés ({platform.node()}, {MOST})")


def dedup_szoveg(t):
    """Egész-fájl duplázás visszabontása: szakaszok (# / ##) a cím ';' előtti része szerint, a leghosszabb változat marad,
    a többi változat egyedi sorai a szakasz végére kerülnek (semmi nem vész el)."""
    szakaszok, cur = [], None
    for l in t.replace("\r\n", "\n").split("\n"):
        if l.startswith("# ") or l.startswith("## ") or cur is None: cur = [l]; szakaszok.append(cur)
        else: cur.append(l)
    sorrend, valt = [], {}
    for s in szakaszok:
        k = s[0].split(";")[0].strip()
        if k not in valt: sorrend.append(k); valt[k] = []
        valt[k].append(s)
    ki_ = []
    for k in sorrend:
        vs = valt[k]; test = list(max(vs, key=len)); van = {x.strip() for x in test}
        for v in vs:
            for x in v[1:]:
                if x.strip() and x.strip() not in van:
                    i = len(test)
                    while i > 1 and not test[i - 1].strip(): i -= 1
                    test.insert(i, x); van.add(x.strip())
        ki_ += test
    return "\n".join(ki_)


def union_duplazas_javit():
    """A merge=union fájlok közül amelyikben az első címsor többször szerepel (egész-fájl duplázás), azt visszabontja."""
    minták = [l.split()[0] for l in open(os.path.join(SKILL, ".gitattributes"), encoding="utf-8") if "merge=union" in l]
    javitott = 0
    for m in minták:
        import glob
        for f in glob.glob(os.path.join(SKILL, m)):
            t = open(f, encoding="utf-8").read(); sorok_ = [l.rstrip("\r") for l in t.split("\n")]
            elso = next((l for l in sorok_ if l.strip()), "")
            if elso.startswith("#") and sorok_.count(elso) > 1:
                open(f, "w", encoding="utf-8", newline="\n").write(dedup_szoveg(t)); javitott += 1
                ki(f"  DUPLÁZÁS javítva: {os.path.relpath(f, SKILL)} (régi állapotsorok maradhattak, nézd át)")
    return javitott


assert dedup_szoveg("# A\nx\n## B\ny\n# A\nx\nz\n## B\ny") == "# A\nx\nz\n## B\ny"


try:
    if not os.path.isdir(os.path.join(SKILL, ".git")):
        sys.exit("A skill nem git-klón → előbb: TELEPITES.md, 4. lépés (git clone <repo> a skill helyére).")
    ki(f"szinkron {MOST} · {platform.node()}")
    if not a.csak_le:
        for helyi, repo in media_parok():
            if os.path.isdir(helyi): tukor(helyi, repo, "KI")
        if not a.szaraz:
            git("add", "-A")
            if git("status", "--porcelain").stdout.strip():
                git("commit", "-m", f"szinkron: {platform.node()} {MOST}"); ki("  helyi változások commitolva")
    if not a.szaraz:
        elott = git("rev-parse", "HEAD").stdout.strip()   # 2026-11-21: a lehozott commitok számához (a HEAD@{1} a saját commitot is számolta)
        git("fetch", "origin")
        # 2026-11-29: CRLF/LF eltérésnél a merge=union a teljes .md-t megduplázta → renormalize + utólagos duplázás-őr
        r = git("merge", "--no-edit", "-X", "renormalize", "origin/main", ok=False)
        if r.returncode != 0:
            if "CONFLICT" in r.stdout + r.stderr: utkozes_felold()
            elif "unrelated histories" not in r.stderr and "not something we can merge" not in r.stderr:
                raise RuntimeError(r.stderr.strip()[:300])
        if union_duplazas_javit():
            git("add", "-A"); git("commit", "-m", f"szinkron: duplázott katalógus javítva ({platform.node()}, {MOST})")
        uj = git("log", "--oneline", "--no-merges", f"{elott}..HEAD", ok=False).stdout.strip().splitlines()
        ki(f"  lehozva: {len(uj)} commit" if uj else "  lehozva: nincs új")
        if not a.csak_le and kozos.CFG.get("kozos_push", True): git("push", "origin", "HEAD:main"); ki("  feltöltve (push)")
    for helyi, repo in media_parok():
        if os.path.isdir(repo): tukor(repo, helyi, "BE")
    if os.path.exists(os.path.join(SKILL, "_utkozes", "UTKOZESEK.md")):
        ki("  FIGYELEM: van feldolgozatlan ütközés → _utkozes/UTKOZESEK.md (az agent nézze át, utána törölje a bejegyzést)")
    # 2026-11-14: a heti ütemezés napira vált a többi gépen is (az első lehozott szinkron után magától)
    if os.name == "nt" and not a.szaraz:
        xb = subprocess.run(["schtasks", "/Query", "/TN", "talking-head-vago szinkron", "/XML"], capture_output=True).stdout or b""
        if b"ScheduleByWeek" in xb or "ScheduleByWeek".encode("utf-16-le") in xb:   # a schtasks UTF-16-ot vagy kódlapot ad
            r_ = subprocess.run([sys.executable, "-I", os.path.join(S, "telepit.py"), "--utemezes"], capture_output=True, text=True)
            ki("  ütemezés: hetiről napira állítva" if "napi feladat" in r_.stdout else "  ütemezés: napira állítás NEM sikerült")
    ki("  kész")
except Exception as e:
    ki(f"  HIBA: {e}")
finally:
    if not a.szaraz:
        open(NAPLO, "a", encoding="utf-8").write("\n".join(sorok) + "\n")
