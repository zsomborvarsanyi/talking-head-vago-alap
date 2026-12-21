"""Posztolás a Postorán (Postiz-alapú) a nyilvános API-n át: fiókok, szabad időpont, videó időzítése.

Használat:
  python postora.py ellenoriz                          -> a kulcs és a kapcsolat rendben van-e
  python postora.py fiokok                             -> a bekötött közösségi fiókok (id, platform, név)
  python postora.py szabad <fiok_id>                   -> a fiók következő szabad időpontja
  python postora.py utemez --video <mp4> --szoveg "<poszt szövege>" --ido "2026-12-24T18:00:00+01:00" \
        --fiok <id>[,<id>...] [--cim "<cím YouTube/TikTok>"] [--szaraz] [--jovahagyva]
A kulcs: a rendszer kulcstárolójában (telepit.py --kulcs postora_api_key). A szerver címe: config "postora_url".
Időzíteni CSAK --jovahagyva kapcsolóval lehet: az ügynök előbb megmutatja a felhasználónak a szöveget, a fiókokat és az
időpontot (--szaraz kiírja), és csak az igenje után futtatja újra --jovahagyva-val. Enélkül piszkozat sem jön létre.
"""
import argparse, json, mimetypes, os, sys, urllib.error, urllib.request, uuid
sys.stdout.reconfigure(encoding="utf-8"); sys.stderr.reconfigure(encoding="utf-8")
S = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, S)
import kozos

ALAP = (kozos.CFG.get("postora_url") or "https://postora.zsomborvarsanyi.com").rstrip("/") + "/api/public/v1"


def kulcs(kotelezo=True):
    k = kozos.kulcs("postora_api_key")
    if not k and kotelezo: sys.exit("nincs Postora-kulcs → references/postora.md 3. lépés, majd: python telepit.py --kulcs postora_api_key")
    return k


def keres(modszer, ut, adat=None, fejlec=None):
    fej = {"Authorization": kulcs(), **(fejlec or {})}
    if isinstance(adat, (dict, list)): adat = json.dumps(adat).encode(); fej["Content-Type"] = "application/json"
    req = urllib.request.Request(ALAP + ut, data=adat, headers=fej, method=modszer)
    try:
        with urllib.request.urlopen(req, timeout=600) as r: return json.loads(r.read() or b"null")
    except urllib.error.HTTPError as e:
        sys.exit(f"Postora-hiba {e.code} ({ut}): {e.read().decode('utf-8', 'replace')[:500]}")
    except urllib.error.URLError as e:
        sys.exit(f"Postora nem érhető el ({ALAP}): {e.reason}")


def feltolt(f):
    hatar = uuid.uuid4().hex; tipus = mimetypes.guess_type(f)[0] or "video/mp4"
    eleje = (f'--{hatar}\r\nContent-Disposition: form-data; name="file"; filename="{os.path.basename(f)}"\r\n'
             f"Content-Type: {tipus}\r\n\r\n").encode()
    test = eleje + open(f, "rb").read() + f"\r\n--{hatar}--\r\n".encode()   # shortcut: memóriába olvas, 1 GB-os szerverkorlátig jó
    return keres("POST", "/upload", test, {"Content-Type": f"multipart/form-data; boundary={hatar}"})


def beallitas(tipus, cim):
    """Platformonkénti kötelező beállítások, biztonságos alapértékekkel."""
    if tipus == "tiktok":
        return {"__type": "tiktok", "title": (cim or "")[:90], "privacy_level": "PUBLIC_TO_EVERYONE", "duet": False,
                "stitch": False, "comment": True, "autoAddMusic": "no", "brand_content_toggle": False,
                "brand_organic_toggle": False, "content_posting_method": "DIRECT_POST"}
    if tipus in ("instagram", "instagram-standalone"): return {"__type": tipus, "post_type": "post"}
    if tipus == "youtube": return {"__type": "youtube", "title": (cim or "Új videó")[:100], "type": "public"}
    return {"__type": tipus}


ap = argparse.ArgumentParser(); al = ap.add_subparsers(dest="mit", required=True)
al.add_parser("ellenoriz"); al.add_parser("fiokok")
p_sz = al.add_parser("szabad"); p_sz.add_argument("fiok")
p_u = al.add_parser("utemez")
for k in ("--video", "--szoveg", "--ido", "--fiok"): p_u.add_argument(k, required=True)
p_u.add_argument("--cim", default=""); p_u.add_argument("--szaraz", action="store_true"); p_u.add_argument("--jovahagyva", action="store_true")
a = ap.parse_args()

if a.mit == "ellenoriz":
    r = keres("GET", "/is-connected"); print(f"✓ Postora: kapcsolódva ({ALAP}) {r if r not in (None, True) else ''}")
elif a.mit == "fiokok":
    for i in keres("GET", "/integrations"):
        print(f"{i['id']}  {i['identifier']:<22} {i['name']}{'  (KIKAPCSOLVA)' if i.get('disabled') else ''}")
elif a.mit == "szabad":
    print(keres("GET", f"/find-slot/{a.fiok}")["date"])
elif a.mit == "utemez":
    if not os.path.exists(a.video): sys.exit(f"nincs ilyen videó: {a.video}")
    kert = [x.strip() for x in a.fiok.split(",") if x.strip()]
    if a.szaraz and not kulcs(kotelezo=False):   # offline előnézet: kulcs nélkül is mutatja a tervet (fiók-azonosítóval)
        fiokok = {x: {"identifier": "?", "name": x} for x in kert}
    else: fiokok = {i["id"]: i for i in keres("GET", "/integrations")}
    if any(x not in fiokok for x in kert): sys.exit(f"ismeretlen fiók: {[x for x in kert if x not in fiokok]} → python postora.py fiokok")
    terv = {"fiókok": [f"{fiokok[x]['identifier']} · {fiokok[x]['name']}" for x in kert], "időpont": a.ido,
            "szöveg": a.szoveg, "cím": a.cim, "videó": os.path.basename(a.video)}
    print("TERV (ezt mutasd meg a felhasználónak):\n" + json.dumps(terv, ensure_ascii=False, indent=1))
    if a.szaraz or not a.jovahagyva:
        sys.exit(0 if a.szaraz else "nincs --jovahagyva: a felhasználó igenje után futtasd újra --jovahagyva-val")
    m = feltolt(a.video); kep = [{"id": m["id"], "path": m["path"]}]
    test = {"type": "schedule", "date": a.ido, "shortLink": False, "tags": [],
            "posts": [{"integration": {"id": x}, "value": [{"content": a.szoveg, "image": kep}],
                       "settings": beallitas(fiokok[x]["identifier"], a.cim)} for x in kert]}
    r = keres("POST", "/posts", test)
    print("✓ időzítve:", json.dumps(r, ensure_ascii=False)[:400])
