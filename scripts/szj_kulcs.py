"""Személyes szövegjavító-kulcs: beváltás meghívókóddal és magától cserélődés.

  python -I szj_kulcs.py bevalt SZJ-XXXX      -> kulcsot kér a meghívókóddal, és a rendszer kulcstárolójába menti
  python -I szj_kulcs.py csere [--most]        -> hetente új kulcs (a frissit.py hívja; hibánál csendben marad a régi)
A kulcs soha nem kerül fájlba, képernyőre vagy a chatbe.
"""
import json, os, platform, sys, time, urllib.request, urllib.error
sys.stdout.reconfigure(encoding="utf-8"); sys.stderr.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import kozos

NEV = "szovegjavitas_api_key"
URL = (kozos.kulcs("szovegjavitas_url") or "https://zsomborvarsanyi.com/szovegjavitas").rstrip("/")
ALLAPOT = os.path.join(os.path.dirname(kozos.CONFIG), "frissites.json")
CSERE_S = 7 * 24 * 3600


def hiv(ut, adat, kulcs=None):
    fej = {"Content-Type": "application/json", "User-Agent": "videovago/1.0"}
    if kulcs: fej["Authorization"] = "Bearer " + kulcs
    req = urllib.request.Request(f"{URL}/{ut}", data=json.dumps(adat).encode() if adat is not None else None,
                                 headers=fej, method="POST" if adat is not None else "GET")
    with urllib.request.urlopen(req, timeout=60) as r: return json.load(r)["data"]


def ment(k):
    kozos.kezelo_ir("videovagas", NEV, k)
    return kozos.kezelo_olvas("videovagas", NEV) == k


def allapot(**uj):
    try: d = json.load(open(ALLAPOT, encoding="utf-8"))
    except Exception: d = {}
    if uj: d.update(uj); json.dump(d, open(ALLAPOT, "w", encoding="utf-8"))
    return d


def bevalt(kod):
    try: d = hiv("api/register.php", {"code": kod.strip(), "device": platform.node()[:60]})
    except urllib.error.HTTPError as e:
        sys.exit("A meghívókód nem működött: " + json.loads(e.read() or b"{}").get("error", f"HTTP {e.code}"))
    if not ment(d["key"]): sys.exit("✗ A kulcsot nem sikerült a kulcstárolóba menteni (telepit.py: keyring)")
    allapot(kulcscsere=time.time())
    print(f"✓ Szövegjavító-kulcs elmentve ({d.get('name', '')}). Magától cserélődik, nincs vele teendőd.")


def csere(most=False):
    regi = kozos.kulcs(NEV)
    if not regi or not regi.startswith("szj_"): return   # nincs kulcs, vagy a tulajdonos kulcsa: nem cseréljük
    if not most and time.time() - allapot().get("kulcscsere", 0) < CSERE_S: return
    try:
        uj = hiv("api/rotate.php", {}, regi)["key"]
        if ment(uj):
            hiv("api/list.php", None, uj)   # az új első használata: a régi ekkor szűnik meg (ha a mentés nem sikerült, a régi él tovább)
            allapot(kulcscsere=time.time()); print("kulcscsere: kész")
    except Exception as e:   # a kulcscsere soha nem állíthatja meg a vágást
        print(f"kulcscsere: kihagyva ({type(e).__name__})")


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "bevalt": bevalt(sys.argv[2])
    elif len(sys.argv) >= 2 and sys.argv[1] == "csere": csere("--most" in sys.argv)
    else: sys.exit(__doc__)
