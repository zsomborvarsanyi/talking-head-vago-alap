"""B-roll: Pixabay-keresés és -letöltés + KÖZÖS B-ROLL KATALÓGUS (minden letöltött klip nyilvántartva, újrahasznosítható).

Használat:
  python pixabay.py katalogus [szó]                         -> a katalógus (szűrhető): mi van már meg, mire jó, hol volt használva
  python pixabay.py keres "office worker tired" [--db 8]     -> ELŐBB a katalógusban keres, aztán a Pixabay API-ban
  python pixabay.py letolt <id> --tema "fáradt irodai munka" [--minoseg medium] [--video <videónév>]
        -> letölti a közös könyvtárba (Videóvágás/_broll/pixabay_<id>.mp4) és felveszi a katalógusba
  python pixabay.py hasznalt <id> <videónév> "<melyik mondatnál>"   -> felírja a felhasználást
Katalógus: Videóvágás/_broll/katalogus.json + BROLL_KATALOGUS.md (generált, olvasható).
Kulcs: kozos.kulcs("pixabay_api_key"): env > Windows Hitelesítőadat-kezelő > kulcsok.json; csak memóriában, soha nem íródik ki.
Licenc: Pixabay Content License (kereskedelmi célra is, forrásmegjelölés nem kell).
"""
import argparse, datetime, json, os, subprocess, sys, urllib.error, urllib.parse, urllib.request
sys.stdout.reconfigure(encoding="utf-8"); sys.stderr.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from kozos import ut, kulcs as _kulcs
KONYVTAR = ut("broll")   # 2026-11-09: a configból
KAT = os.path.join(KONYVTAR, "katalogus.json"); KAT_MD = os.path.join(KONYVTAR, "BROLL_KATALOGUS.md")
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) videovago/1.0"}   # alap urllib UA -> 403

def kulcs():
    # 2026-11-09: kozos.kulcs: env > Hitelesítőadat-kezelő > kulcsok.json; WSL nem kell
    k = _kulcs("pixabay_api_key")
    if not k: sys.exit("Nincs Pixabay-kulcs (PIXABAY_API_KEY env vagy kulcsok.json 'pixabay_api_key'). B-roll nélkül is kész lehet a videó.")
    return k
def _get(url):
    try: return json.load(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30))
    except urllib.error.HTTPError as e: sys.exit(f"Pixabay HTTP {e.code}")   # az URL-ben a kulcs van: soha ne kerüljön ki
def kat_be():
    return json.load(open(KAT, encoding="utf-8")) if os.path.exists(KAT) else []
def kat_ki(k):
    os.makedirs(KONYVTAR, exist_ok=True); json.dump(k, open(KAT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    L = ["# B-roll katalógus", "", "Generálja: `eszkozok/pixabay.py` (ne kézzel szerkeszd; a `hasznalt` / `letolt` frissíti).", "",
         "| Fájl | Téma | Hossz | Felbontás | Címkék | Használva | Forrás |", "|---|---|---|---|---|---|---|"]
    for e in k:
        hv = "; ".join(f"{h['video']} ({h['hol']})" for h in e.get("hasznalva", [])) or "–"
        L.append(f"| {e['fajl']} | {e.get('tema', '')} | {e['hossz']} s | {e['meret']} | {e['cimkek']} | {hv} | [{e['id']}]({e['forras']}) |")
    open(KAT_MD, "w", encoding="utf-8").write("\n".join(L) + "\n")
def katalogus(szo=None):
    k = kat_be(); t = [e for e in k if not szo or szo.lower() in (e.get("tema", "") + " " + e["cimkek"]).lower()]
    print(f"{len(t)}/{len(k)} klip a katalógusban" + (f" („{szo}”)" if szo else ""))
    for e in t: print(f"  {e['id']}  {e['hossz']}s  {e['meret']}  téma: {e.get('tema', '')}  [{e['cimkek']}]  használva: {len(e.get('hasznalva', []))}×  -> {e['fajl']}")
    return t

def keres(q, db):
    print("— katalógus —"); katalogus(q.split()[0])
    url = "https://pixabay.com/api/videos/?" + urllib.parse.urlencode({"key": kulcs(), "q": q, "per_page": max(3, db), "safesearch": "true"})
    d = _get(url); print(f"— Pixabay: {d.get('totalHits', 0)} találat: {q} —")
    for h in d.get("hits", [])[:db]:
        v = h["videos"]; m = v.get("large") or v.get("medium")
        print(f"  {h['id']}  {h['duration']:>3}s  {m['width']}x{m['height']}  [{h['tags']}]  előnézet: {v['tiny'].get('thumbnail') or h.get('pageURL')}")

def letolt(vid, tema, minoseg, video=None):
    k = kat_be(); meglevo = next((e for e in k if str(e["id"]) == str(vid)), None)
    if meglevo and os.path.exists(os.path.join(KONYVTAR, meglevo["fajl"])):
        print(f"Már a katalógusban: {os.path.join(KONYVTAR, meglevo['fajl'])}"); return
    h = _get("https://pixabay.com/api/videos/?" + urllib.parse.urlencode({"key": kulcs(), "id": vid}))["hits"][0]
    v = h["videos"].get(minoseg) or h["videos"]["medium"]; fajl = f"pixabay_{vid}.mp4"
    os.makedirs(KONYVTAR, exist_ok=True)
    with urllib.request.urlopen(urllib.request.Request(v["url"], headers=UA), timeout=120) as r, open(os.path.join(KONYVTAR, fajl), "wb") as f:
        f.write(r.read())
    k.append({"id": int(vid), "fajl": fajl, "tema": tema, "cimkek": h["tags"], "hossz": h["duration"], "meret": f"{v['width']}x{v['height']}",
              "forras": h["pageURL"], "licenc": "Pixabay Content License", "letoltve": str(datetime.date.today()),
              "hasznalva": []})   # a használatot a `hasznalt` paranccsal írd fel (a hellyel együtt)
    kat_ki(k); print(f"letöltve + katalogizálva: {os.path.join(KONYVTAR, fajl)} ({v['width']}x{v['height']}, {h['duration']} s)")

def hasznalt(vid, video, hol):
    k = kat_be(); e = next(e for e in k if str(e["id"]) == str(vid))
    e.setdefault("hasznalva", []).append({"video": video, "hol": hol}); kat_ki(k); print("felírva")

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); s = ap.add_subparsers(dest="m", required=True)
    s.add_parser("katalogus").add_argument("szo", nargs="?")
    k = s.add_parser("keres"); k.add_argument("q"); k.add_argument("--db", type=int, default=8)
    l = s.add_parser("letolt"); l.add_argument("id"); l.add_argument("--tema", required=True); l.add_argument("--minoseg", default="medium"); l.add_argument("--video")
    h = s.add_parser("hasznalt"); h.add_argument("id"); h.add_argument("video"); h.add_argument("hol")
    a = ap.parse_args()
    {"katalogus": lambda: katalogus(a.szo), "keres": lambda: keres(a.q, a.db), "letolt": lambda: letolt(a.id, a.tema, a.minoseg, a.video),
     "hasznalt": lambda: hasznalt(a.id, a.video, a.hol)}[a.m]()
