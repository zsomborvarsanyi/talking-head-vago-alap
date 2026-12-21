"""Nagy-effekt kapu (2026-11-26, INTV_26_11_09; a szabály 2026-11-20 óta él az 5_hang_zene.md-ben, de csak kézzel volt
ellenőrizve, és a 09-ben két nagy effekt (whoosh_rovid_02/03) ugyanaz volt, mint az INTV_08-ban).

Szabály (a felhasználó): a NAGY effekt (whoosh, boom, impact, riser, braam, reverse cymbal, downlifter, suspense, csillogás,
számláló-kattogás, pénztárgép, papírgyűrés) egy videóban csak EGYSZER szólhat, és nem lehet ugyanaz a FÁJL, mint a márka
előző 2 videójában. Kis UI-hang (pop, kattanás, swipe, ceruza, tap) ismétlődhet.
Kivétel: a felhasználó által mindenhová kért reveal-hang (dobpergés_tadaa_*), lásd 5_hang_zene.md.

Használat:  python effekt_ellenor.py <videomappa>      (a hang.py magától hívja; kilépési kód 1 = HIBA)
Kapcsoló:   markak.json _alap.nagy_effekt_kapu (márkánként "nagy_effekt_kapu": false kikapcsolja).
"""
import json, os, re, sys

NAGY = re.compile(r"whoosh|boom|impact|riser|braam|reverse_cymbal|downlifter|suspense|csillogas|szamlalo_kattogas|penztargep|papir_gyures|papir_zorges")
KIVETEL = re.compile(r"dobpergés_tadaa")


def esemenyek(mappa):
    p = os.path.join(mappa, "hang_esemenyek.json")
    if not os.path.exists(p): return None
    e = json.load(open(p, encoding="utf-8"))
    return e if isinstance(e, list) else e.get("esemenyek", [])


def nagyok(esem):
    return [x["fajl"] for x in esem if NAGY.search(x["fajl"]) and not KIVETEL.search(x["fajl"])]


def dupla_es_hosszu(mappa, esem):
    """2026-12-13 (K1212_10, a felhasználó): az „ÉRDEKEL” begépelése kétszer jött (chat_sav + komment_mezo), és a billentyűhang
    tovább szólt, mint az animáció."""
    p = os.path.join(mappa, "diszites.json")
    el = json.load(open(p, encoding="utf-8")).get("elemek", []) if os.path.exists(p) else []
    hibak, volt = [], {}
    for e in el:
        par = e.get("param") or {}
        if e["elem"].startswith("komment") or e["elem"] == "chat_sav":
            kulcsok = [("beírt szöveg", str(par.get("szoveg", "ÉRDEKEL")).upper())]
        else: kulcsok = []
        kulcsok.append(("elem+szó", f"{e['elem']} / {e.get('szo')} #{e.get('hanyadik', 1)}"))
        for k in kulcsok:
            if k in volt: hibak.append(f"{volt[k]} és {e.get('id')}: ugyanaz a {k[0]} kétszer ({k[1]})")
            volt.setdefault(k, e.get("id"))
    for x in esem:
        if "gepeles" in x["fajl"] and not 0 < x.get("hossz", 0) <= 1.2:
            hibak.append(f"{x.get('elem')} @{x['t']:.1f}: a gépelés-hang hosszabb az animációnál (nincs `hossz` <= 1,2 s)")
    return hibak


def _hossz(f, _c={}):
    if f not in _c:
        import subprocess
        r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f], capture_output=True, text=True)
        _c[f] = float(r.stdout.strip() or 0)
    return _c[f]


def tullogo(esem):
    """2026-12-19 (K1219, a felhasználó: „a húsleves-főzés, a WC-lehúzás túllógott a szekción”): minden hangeffekt csak addig
    szólhat, amíg az elem / a jelenet tart. A diszitok alaposztálya a `hossz`-t az elem végére állítja; ami ennél hosszabb
    fájl és nincs `hossz`-a (kézi hangok, cím), az HIBA. Hosszú fájlból a releváns részt `kezd` + `hossz` adja (effekt_resz.py)."""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from kozos import ut
    h = []
    if not any("elem_vege" in x for x in esem): return h   # régi (2026-12-19 előtti) hangesemény-fájl: újrakeverésnél nem gátol
    for x in esem:
        f = os.path.join(ut("hangeffektek"), x["fajl"])
        if not os.path.exists(f): continue
        valodi = _hossz(f) - float(x.get("kezd", 0))
        # az átmenet/ütés (01_atmenetek: impact, whoosh, riser) természetes lecsengés, nem jelenethang → nem kell `hossz`
        if x.get("hossz") is None and valodi > 3.0 and not x["fajl"].startswith("01_atmenetek/"):
            h.append(f"{x.get('elem')} @{x['t']:.1f}: {x['fajl']} {valodi:.1f} s, nincs `hossz` (vágd a jelenethez, effekt_resz.py)")
        elif x.get("hossz") and x.get("elem_vege") is not None and x["t"] + x["hossz"] > x["elem_vege"] + 0.6:
            h.append(f"{x.get('elem')} @{x['t']:.1f}: a hang {x['t'] + x['hossz']:.1f} s-ig szól, az elem {x['elem_vege']:.1f}-kor véget ér")
    return h


def ellenoriz(mappa):
    mappa = os.path.abspath(mappa); nev = os.path.basename(mappa); szulo = os.path.dirname(mappa)
    esem = esemenyek(mappa)
    if esem is None: return []
    hibak, sajat = [], nagyok(esem)
    hibak += dupla_es_hosszu(mappa, esem)
    hibak += tullogo(esem)
    # 2026-12-19 (K1219): köteg-mappán a nagy hang a session saját foglalása legyen (koteg_foglalas.py)
    from koteg_foglalas import kapu as _kf
    hibak += [h for h in _kf(mappa, (), sorted(set(sajat))) if h.startswith("nagy hang")]
    for f in sorted(set(sajat)):
        if sajat.count(f) > 1: hibak.append(f"{f}: {sajat.count(f)}× ebben a videóban (nagy effekt csak egyszer)")
    elotag = nev.split("_")[0] + "_"
    elozok = sorted(d for d in os.listdir(szulo) if d.startswith(elotag) and d < nev and os.path.isdir(os.path.join(szulo, d))
                    and esemenyek(os.path.join(szulo, d)) is not None)[-2:]
    for d in elozok:
        kozos = set(sajat) & set(nagyok(esemenyek(os.path.join(szulo, d))))
        for f in sorted(kozos): hibak.append(f"{f}: már szerepelt a(z) {d}-ban (az előző 2 videóban nem ismétlődhet)")
    return hibak


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    h = ellenoriz(sys.argv[1])
    for x in h: print("  [!] EFFEKT: " + x)
    print("NAGY EFFEKT: " + ("HIBA → cseréld a `hangok` paraméterrel (diszites.json / cim.json), a katalógusból más fájlra" if h else "rendben"))
    sys.exit(1 if h else 0)
