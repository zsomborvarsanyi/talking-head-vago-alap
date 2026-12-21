"""Szövegjavító felület (zsomborvarsanyi.com/szovegjavitas) kezelése: feltöltés, állapot, a véglegesített szöveg letöltése.

Használat:
  python szovegjavito.py feltolt <videomappa>          -> a feltoltes.json-t feltölti, kiírja az edit-URL-t, elmenti az id-t (szovegjavito.json)
  python szovegjavito.py allapot <videomappa>          -> new | in_progress | finalized
  python szovegjavito.py letolt <videomappa>           -> ha finalized: javitott.json (corrected_words); különben kiírja az állapotot
                                                          termékes vég esetén (dontesek.json "veg") a javított vég: veg_javitott.json
  python szovegjavito.py helyi <videomappa>            -> szerver nélkül: a felhasználó a chatben hagyta jóvá az elonezet.md
                                                          megtartott szövegét (javításai "csere"-ként a dontesek.json-ban,
                                                          utána javaslat.py) -> javitott.json; ugyanaz a kapu, mint a feltöltésnél
Kulcs: SZOVEGJAVITAS_API_KEY környezeti változó, vagy ~/.config/videovagas/kulcsok.json (szovegjavitas_api_key, szovegjavitas_url).
A kulcsot soha ne írd ki, ne tedd a skillbe vagy a projektbe.
"""
import json, os, sys, urllib.error, urllib.request
sys.stdout.reconfigure(encoding="utf-8"); sys.stderr.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from kozos import ut, kulcs as _kulcs
# 2026-11-09: a kulcs a Windows Hitelesítőadat-kezelőből jön (kozos.kulcs: env > kezelő > kulcsok.json)
KULCS = _kulcs("szovegjavitas_api_key")
URL = (_kulcs("szovegjavitas_url") or "https://zsomborvarsanyi.com/szovegjavitas").rstrip("/")
if len(sys.argv) < 3 or sys.argv[1] not in ("feltolt", "allapot", "letolt", "helyi"): sys.exit(__doc__)
if not KULCS and sys.argv[1] != "helyi": sys.exit("Nincs szövegjavító-kulcs: python -I telepit.py --kulcs szovegjavitas_api_key (kérd el a skill gazdájától).")

def hiv(ut, adat=None, nyers=None):
    test = nyers if nyers is not None else (json.dumps(adat, ensure_ascii=False).encode() if adat is not None else None)
    req = urllib.request.Request(f"{URL}/{ut}", data=test,
                                 headers={"Authorization": f"Bearer {KULCS}", "User-Agent": "videovago/1.0",
                                          "Content-Type": "audio/mp4" if nyers is not None else "application/json; charset=utf-8"},
                                 method="POST" if test is not None else "GET")
    # 2026-11-13: a Hostinger CDN időnként „Checking your browser” 403-at ad a PHP előtt (a kulcs ezen nem segít); pár perc múlva elmúlik
    for proba in range(6):
        try: return json.load(urllib.request.urlopen(req, timeout=60))
        except urllib.error.HTTPError as e:
            test = e.read()
            if e.code == 403 and b"Checking your browser" in test and proba < 5:
                print(f"  CDN-ellenőrzés (403), újrapróba 60 s múlva ({proba + 1}/5)…", flush=True); import time; time.sleep(60); continue
            sys.exit(f"Szövegjavító HTTP {e.code}: {test[:300]!r}")

mod, M = sys.argv[1], sys.argv[2]
allapotf = os.path.join(M, "szovegjavito.json")
def kapu(M):
    """2026-11-14 (MZB_26_11_16, a felhasználó: „nem javítottál ki semmit… ne legyél lusta”, másodszor egymás után): a feltöltés
    csak akkor megy, ha az agent a megtartott szöveget végigolvasta és minden gyanús szóról döntött. Nincs kikerülő kapcsoló."""
    fp, dp = os.path.join(M, "feltoltes.json"), os.path.join(M, "dontesek.json")
    d = json.load(open(dp, encoding="utf-8"))
    hiba = []
    if os.path.getmtime(fp) < os.path.getmtime(dp): hiba.append("a feltoltes.json régebbi a dontesek.json-nál: futtasd újra a javaslat.py-t")
    if d.get("atolvasva") is not True:
        hiba.append('a dontesek.json-ban nincs "atolvasva": true. Olvasd végig az elonezet.md MEGTARTOTT szövegét mondatonként '
                    "magyar nyelvtanra és értelemre (rag, egyeztetés, értelmetlen szó, félrehallás: lásd references/buktatok/atirat.md), "
                    'minden hibát javíts "csere"-vel, CSAK UTÁNA írd be')
    rendben = d.get("rendben", [])
    kept = [w for w in json.load(open(fp, encoding="utf-8"))["words"] if not w["struck"]]
    gyanus = [w for w in kept if w.get("p", 1) < 0.8 and not any(abs(w["start"] - t) < 0.06 for t in rendben)]
    if gyanus:
        hiba.append('gyanús (p < 0,8) megtartott szavak: mindegyiket javítsd "csere"-vel, vagy ha hallgatás után is helyes, '
                    'tedd a kezdőidejét a "rendben" listába:\n' + "\n".join(f"    {w['start']:.2f}  {w['w']}  (p={w['p']:.2f})" for w in gyanus))
    if hiba: sys.exit(("VÉGLEGESÍTÉS MEGTAGADVA:" if mod == "helyi" else "FELTÖLTÉS MEGTAGADVA:") + "\n  - " + "\n  - ".join(hiba))

if mod == "helyi":
    kapu(M)
    f = json.load(open(os.path.join(M, "feltoltes.json"), encoding="utf-8"))["words"]
    w = [{"i": x["i"], "orig": x["w"], "w": x["w"], "start": x["start"], "end": x["end"], "struck": x["struck"], "merged_into": None} for x in f]
    json.dump({"data": {"status": "finalized", "forras": "helyi (chatben jóváhagyva)", "corrected_words": w}},
              open(os.path.join(M, "javitott.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    print(f"Helyi véglegesítés: javitott.json ({len(w)} szó, {sum(x['struck'] for x in w)} áthúzva)"); sys.exit(0)
if mod == "feltolt":
    kapu(M)
    d = hiv("api/upload.php", json.load(open(os.path.join(M, "feltoltes.json"), encoding="utf-8")))["data"]
    json.dump({"id": d["id"], "title": d["title"], "edit_url": d.get("edit_url")}, open(allapotf, "w", encoding="utf-8"), ensure_ascii=False)
    # 2026-11-13: visszahallgatáshoz a hang is felmegy (a szóidők a nyers felvétel idejében vannak, ahogy a hang.wav);
    # véglegesítéskor a szerver törli. Hiba esetén a javítás hang nélkül is megy.
    wav = os.path.join(M, "hang.wav")
    if os.path.exists(wav):
        import subprocess, tempfile
        m4a = os.path.join(tempfile.gettempdir(), f"szovegjavito_{d['id']}.m4a")
        try:
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", wav, "-ac", "1", "-c:a", "aac", "-b:a", "40k",
                            "-movflags", "+faststart", m4a], check=True)
            a = hiv(f"api/audio.php?id={d['id']}", nyers=open(m4a, "rb").read())["data"]
            print(f"Hang feltöltve ({a['audio_bytes'] // 1024} KB) a visszahallgatáshoz")
        except (subprocess.CalledProcessError, SystemExit, OSError) as e:
            print(f"  Figyelem: a hang nem ment fel ({e}); a felület lejátszás nélkül működik.")
        finally:
            if os.path.exists(m4a): os.remove(m4a)
    print(f"Feltöltve: id={d['id']}, {d.get('word_count')} szó\nJavítófelület: {d.get('edit_url') or URL + '/edit.php?id=' + str(d['id'])}")
else:
    _all = json.load(open(allapotf, encoding="utf-8")); jid = _all["id"]; _eurl = _all.get("edit_url") or f"{URL}/edit.php?id={jid}"
    d = hiv(f"api/status.php?id={jid}")["data"]
    if mod == "allapot" or d["status"] != "finalized":
        print(f"Állapot: {d['status']} (id={jid}) {_eurl}"); sys.exit(0 if mod == "allapot" else 2)
    json.dump({"data": d}, open(os.path.join(M, "javitott.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    w = d["corrected_words"]; print(f"Letöltve: javitott.json ({len(w)} szó, {sum(x['struck'] for x in w)} áthúzva)")
    if d.get("veg"):  # 2026-12-19: a felhasználó által javított vég-narráció és termék, ez megy a gyártásba
        json.dump(d["veg"], open(os.path.join(M, "veg_javitott.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(f"Letöltve: veg_javitott.json (termék: {d['veg'].get('termek')})")
