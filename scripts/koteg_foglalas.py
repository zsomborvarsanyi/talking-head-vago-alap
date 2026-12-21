"""Köteg-foglalási tábla (2026-12-19, K1219, a felhasználó): heti kötegben minden díszítést és nagy hangeffektet előre lefoglal
a session, és amit egy session lefoglalt, azt más nem kódolja, nem rajzolja, nem használja.

Szabályok (a felhasználó szavaival összefoglalva):
- kartya: a referencia-elemek (felirat.py REF_ELEMEK) közül amíg van SOSEM használt, minden session foglal EGYET ezek közül,
  és az csak az övé (márkától függetlenül). Ha már nincs sosem használt, a kártya-foglalás elmarad, a grafika-szabály él.
- grafika: minden rajzos elem (elem + téma, mint a _diszites_naplo „rajz” kulcsa) és minden referencia-elem: egy márkán
  belül a héten EGY session használhatja. A másik márka legfeljebb egyszer használhatja ugyanazt.
- nagyhang: a nagy hangeffekt FÁJL (effekt_ellenor.NAGY): ugyanaz a márkaszabály, mint a grafikánál. Kis hang szabad.
Ha valami foglalt: nézd meg a táblát (FOGLALAS.md), mit használnak a többiek, és rajzolj / keress (uj_hang.py) MÁST.

Hol: <munkamappa>/_koteg_<HHNN>/FOGLALAS.json (+ FOGLALAS.md, ember-olvasható). A köteget a mappanév adja: MZA_K1219_03.
Használat:
  python koteg_foglalas.py foglal <videomappa> kartya|grafika|nagyhang <kulcs> ["<mondat / ok>"]
  python koteg_foglalas.py szabad <videomappa>        (sosem használt kártyák + a többiek foglalásai)
  python koteg_foglalas.py tabla <videomappa>         (FOGLALAS.md újraírása, kiírja)
  python koteg_foglalas.py teszt
A felirat.py (rajz, ref) és az effekt_ellenor.py (nagy hang) a `kapu()`-t hívja: köteg-mappán foglalás nélkül leáll.
"""
import json, os, re, sys, time

KOTEG_RE = re.compile(r"^(MZA|MZB|STA|STB|INTV)_K(\d{4})_(\d\d)$")
TIPUSOK = ("kartya", "grafika", "nagyhang")


def koteg_info(mappa):
    """(márka, köteg-id, sorszám) vagy None, ha nem köteg-mappa. Végleges név (MZA_26_12_22) esetén a
    _koteg_<id>/NEVEK.json adja (az orchestrator írja átnevezéskor: {"MZA_26_12_22": ["MZA", "1219", "03"]})."""
    nev = os.path.basename(os.path.abspath(mappa))
    m = KOTEG_RE.match(nev)
    if m: return m.groups()
    import glob
    for p in glob.glob(os.path.join(os.path.dirname(os.path.abspath(mappa)), "_koteg_*", "NEVEK.json")):
        r = json.load(open(p, encoding="utf-8")).get(nev)
        if r: return tuple(r)
    return None


def _ut(mappa):
    k = koteg_info(mappa)
    return os.path.join(os.path.dirname(os.path.abspath(mappa)), f"_koteg_{k[1]}", "FOGLALAS.json")


class _Zar:
    """Egyszerű fájlzár (O_EXCL), hogy két session ne írja egyszerre a táblát."""
    def __init__(self, p): self.p = p + ".lock"
    def __enter__(self):
        for _ in range(200):
            try: os.close(os.open(self.p, os.O_CREAT | os.O_EXCL)); return self
            except FileExistsError:
                if time.time() - os.path.getmtime(self.p) > 60: os.remove(self.p)   # beragadt zár
                time.sleep(0.1)
        raise SystemExit("FOGLALÁS: a zár nem szerezhető meg")
    def __exit__(self, *a): os.remove(self.p)


def _olvas(p):
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else {"foglalasok": []}


def ref_elemek():
    """A felirat.py REF_ELEMEK halmaza (onnan olvasva, hogy ne legyen két lista)."""
    src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "felirat.py"), encoding="utf-8").read()
    blokk = src[src.index("REF_ELEMEK = {"):]; blokk = blokk[:blokk.index("}") + 1]
    return set(re.findall(r'"([a-z0-9_]+)"', blokk))


def sosem_hasznalt(munkamappa):
    """Referencia-elemek, amelyek egyetlen eddigi videóban sem szerepeltek (_diszites_naplo.json, minden márka)."""
    p = os.path.join(munkamappa, "_diszites_naplo.json")
    napl = json.load(open(p, encoding="utf-8")) if os.path.exists(p) else {}
    napl = {k: v for k, v in napl.items() if not re.search(r"proba|teszt|test", k, re.I)}   # próbarenderek nem számítanak
    volt = {r for v in napl.values() for r in list(v.get("ref", [])) + [x.split(":")[0] for x in v.get("rajz", [])]}
    return sorted(ref_elemek() - volt)


def _ki(f): return f"{f['marka']}_K{f['koteg']}_{f['k']}"


def foglal(mappa, tipus, kulcs, ok=""):
    k = koteg_info(mappa)
    if not k: raise SystemExit("FOGLALÁS: nem köteg-mappa (név: MZA_K1219_03 alakú kell)")
    if tipus not in TIPUSOK: raise SystemExit(f"FOGLALÁS: típus {TIPUSOK}")
    marka, kid, sz = k; p = _ut(mappa); os.makedirs(os.path.dirname(p), exist_ok=True)
    with _Zar(p):
        d = _olvas(p); fs = d["foglalasok"]
        sajat = [f for f in fs if f["tipus"] == tipus and f["kulcs"] == kulcs and f["k"] == sz]
        if sajat: return f"már a tiéd: {tipus} {kulcs}"
        mas = [f for f in fs if f["kulcs"] == kulcs and f["tipus"] in (tipus, "kartya" if tipus == "grafika" else tipus)]
        if tipus == "kartya":
            if kulcs not in sosem_hasznalt(os.path.dirname(os.path.dirname(p))):
                raise SystemExit(f"FOGLALÁS ELUTASÍTVA: {kulcs} nem sosem használt referencia-elem (lista: szabad)")
            if [f for f in fs if f["kulcs"] == kulcs]:
                raise SystemExit(f"FOGLALÁS ELUTASÍTVA: {kulcs} már foglalt: {_ki(next(f for f in fs if f['kulcs'] == kulcs))}")
            if [f for f in fs if f["tipus"] == "kartya" and f["k"] == sz]:
                raise SystemExit("FOGLALÁS ELUTASÍTVA: sessiononként egy sosem használt kártya; a többi grafika-foglalás")
        else:
            ugyanaz = [f for f in mas if f["marka"] == marka]
            if ugyanaz: raise SystemExit(f"FOGLALÁS ELUTASÍTVA: {kulcs} ezen a héten már {_ki(ugyanaz[0])}-é "
                                         f"(márkán belül egyszer). Nézd meg a FOGLALAS.md-t, és rajzolj / keress mást.")
            # a másik márka így legfeljebb egyszer kapja meg ugyanazt (márkánként egy foglalás)
        fs.append({"tipus": tipus, "kulcs": kulcs, "marka": marka, "koteg": kid, "k": sz, "ok": ok,
                   "ido": time.strftime("%Y-%m-%d %H:%M")})
        json.dump(d, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        _md(p, d)
    return f"lefoglalva: {tipus} {kulcs} → {marka}_K{kid}_{sz}"


def _md(p, d):
    sor = {}
    for f in d["foglalasok"]: sor.setdefault(_ki(f), {t: [] for t in TIPUSOK})[f["tipus"]].append(f["kulcs"] + (f" ({f['ok']})" if f["ok"] else ""))
    L = ["# Foglalási tábla (koteg_foglalas.py írja, kézzel ne szerkeszd)", "",
         "| Videó | Sosem használt kártya | Grafikák | Nagy hangeffektek |", "|---|---|---|---|"]
    L += [f"| {k} | {'; '.join(v['kartya']) or '-'} | {'; '.join(v['grafika']) or '-'} | {'; '.join(v['nagyhang']) or '-'} |" for k, v in sorted(sor.items())]
    open(p[:-5] + ".md", "w", encoding="utf-8").write("\n".join(L) + "\n")


def _jovahagyva(mappa):
    """A látványterv jóváhagyva (diszites.json beallitas.latvanyterv_jovahagyva): utána felszabaduló kártya nem írja át a tervet."""
    p = os.path.join(mappa, "diszites.json")
    try: return bool(json.load(open(p, encoding="utf-8")).get("beallitas", {}).get("latvanyterv_jovahagyva"))
    except (OSError, ValueError): return False


def kapu(mappa, grafikak=(), nagyhangok=()):
    """Hibalista: amit a videó használ, de nem ő foglalta le; és hiányzó kártya-foglalás. Nem köteg-mappán üres."""
    k = koteg_info(mappa)
    if not k: return []
    p = _ut(mappa); d = _olvas(p); sz = k[2]; h = []
    sajat = {(f["tipus"], f["kulcs"]) for f in d["foglalasok"] if f["k"] == sz}
    for g in grafikak:
        if ("grafika", g) not in sajat and ("kartya", g) not in sajat and ("kartya", g.split(":")[0]) not in sajat:
            h.append(f"grafika nincs lefoglalva: {g} (koteg_foglalas.py foglal <mappa> grafika {g})")
    for n in nagyhangok:
        if ("nagyhang", n) not in sajat: h.append(f"nagy hang nincs lefoglalva: {n} (koteg_foglalas.py foglal <mappa> nagyhang {n})")
    if grafikak:   # a lefoglalt kártya benne is legyen a videóban
        h += [f"a lefoglalt kártya ({kk}) nincs a videó elemei között" for t, kk in sajat if t == "kartya" and kk not in {g.split(":")[0] for g in grafikak}]
    if not any(t == "kartya" for t, _ in sajat) and not _jovahagyva(mappa):   # jóváhagyott terv után már nem kötelező
        foglalt = {f["kulcs"] for f in d["foglalasok"] if f["tipus"] == "kartya"}
        szabad = [r for r in sosem_hasznalt(os.path.dirname(os.path.dirname(p))) if r not in foglalt]
        if szabad: h.append(f"nincs sosem használt kártya lefoglalva, pedig van szabad: {', '.join(szabad)}")
    return h


def _teszt():
    import tempfile, shutil
    t = tempfile.mkdtemp()
    try:
        json.dump({"MZA_26_12_01": {"marka": "MZA", "ref": ["szokartya"], "rajz": ["rajz:zseb"]}},
                  open(os.path.join(t, "_diszites_naplo.json"), "w", encoding="utf-8"))
        a, b, c = (os.path.join(t, n) for n in ("MZA_K9999_01", "MZA_K9999_02", "MZB_K9999_03"))
        szabad = sosem_hasznalt(t); assert "szokartya" not in szabad and szabad
        foglal(a, "kartya", szabad[0])
        for args in ((b, "kartya", szabad[0]), (a, "kartya", szabad[1]), (b, "kartya", "szokartya")):
            try: foglal(*args); raise AssertionError(args)
            except SystemExit: pass
        foglal(a, "grafika", "rajz:penzkoteg")
        try: foglal(b, "grafika", "rajz:penzkoteg"); raise AssertionError("márkán belül dupla")
        except SystemExit: pass
        foglal(c, "grafika", "rajz:penzkoteg")            # másik márka egyszer mehet
        foglal(a, "nagyhang", "08_penz_vasarlas/penztargep_kar_01.wav")
        assert kapu(a, ["rajz:penzkoteg"], ["08_penz_vasarlas/penztargep_kar_01.wav"])          # a kártya hiányzik
        assert kapu(a, ["rajz:penzkoteg", szabad[0]], ["08_penz_vasarlas/penztargep_kar_01.wav"]) == []
        assert kapu(b, ["rajz:penzkoteg"], []) and any("kártya" in x for x in kapu(b))
        assert kapu(os.path.join(t, "MZA_26_12_20")) == []
        os.makedirs(os.path.join(t, "_koteg_9999"), exist_ok=True)
        json.dump({"MZA_26_12_22": ["MZA", "9999", "01"]}, open(os.path.join(t, "_koteg_9999", "NEVEK.json"), "w"))
        assert koteg_info(os.path.join(t, "MZA_26_12_22")) == ("MZA", "9999", "01")
        assert kapu(os.path.join(t, "MZA_26_12_22"), ["rajz:penzkoteg", szabad[0]], ["08_penz_vasarlas/penztargep_kar_01.wav"]) == []
        assert os.path.exists(os.path.join(t, "_koteg_9999", "FOGLALAS.md"))
        print("teszt: OK")
    finally: shutil.rmtree(t)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    a = sys.argv[1:]
    if not a or a[0] == "teszt": _teszt()
    elif a[0] == "foglal": print(foglal(a[1], a[2], a[3], a[4] if len(a) > 4 else ""))
    elif a[0] in ("szabad", "tabla"):
        p = _ut(a[1]); d = _olvas(p); _md(p, d) if os.path.exists(p) else None
        if a[0] == "szabad":
            foglalt = {f["kulcs"] for f in d["foglalasok"] if f["tipus"] == "kartya"}
            print("sosem használt, szabad kártyák: " + (", ".join(r for r in sosem_hasznalt(os.path.dirname(os.path.dirname(p))) if r not in foglalt) or "nincs"))
        print(open(p[:-5] + ".md", encoding="utf-8").read() if os.path.exists(p[:-5] + ".md") else "(még nincs foglalás)")
