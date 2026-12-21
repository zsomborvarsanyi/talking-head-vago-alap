"""Hook-cím (maszkolt alak mögött/előtt) + karaoke-felirat a vágott videóra. Token nélkül fut.

Használat:  python felirat.py <videomappa> [--ki MZA_26_11_12.mp4] [--elonezet 0-6]
Bemenet: <mappa>/vagott.mp4, szavak_vagott.json, cim.json
  cim.json: {"kepernyok": [{"mogott": "...", "elott": "...", "mogott_szo": "Miért", "elott_szo": "300-500"}]}
    Egy képernyő a mogott_szo kimondásától a következő képernyőig, az utolsó a cím utáni első szóig tart.
    A cím alatt nincs karaoke; a karaoke a cím után kezdődik.
Kimenet: <mappa>/<ki> (alapból felirattal.mp4), sav_naplo.json (melyik karaoke-darab melyik sávba került és miért)
--elonezet a-b : csak ezt az időszakot rendereli (gyors próba), --anim-mag N: más animáció-sorsolás.
"""
import argparse, json, math, os, random, subprocess, sys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
sys.stdout.reconfigure(encoding="utf-8"); sys.stderr.reconfigure(encoding="utf-8")

ap = argparse.ArgumentParser(); ap.add_argument("mappa"); ap.add_argument("--ki", default="felirat.mp4")
ap.add_argument("--elonezet", default=None); ap.add_argument("--anim-mag", type=int, default=0)
ap.add_argument("--szalak", type=int, default=None, help="párhuzamos kompozitáló folyamatok (RAM: ~0,5 GB/db); nélküle 3, vagy config eroforras=auto: eroforras.py")
ap.add_argument("--resz-ki", default=None, help="(belső) gyerekfolyamat: csak kép, ide írja a részt")
ap.add_argument("--allokep", default=None, help="vesszővel elválasztott időpontok: csak ezekről a kockákról PNG (látványterv)")
a = ap.parse_args()
M = a.mappa; ESZK = os.path.dirname(os.path.abspath(__file__)); BETU = os.path.join(ESZK, "betuk")
# 2026-11-26 (INTV_26_11_09, a felhasználó: „itt nem álltunk meg díszítés tervére, és nem is hagytam jóvá semmit”): a TELJES
# render (nem --allokep / --elonezet / részleges) csak a látványterv jóváhagyása után indul: diszites.json
# "beallitas": {"latvanyterv_jovahagyva": true} — ezt CSAK a felhasználó kifejezett jóváhagyása után írd be (2. jóváhagyás).
# Kapcsoló: markak.json _alap.latvanyterv_kapu; márkánként "latvanyterv_kapu": false kikapcsolja.
if not (a.allokep or a.elonezet or a.resz_ki):
    _mkk = json.load(open(os.path.join(ESZK, "markak.json"), encoding="utf-8"))
    _dj = os.path.join(M, "diszites.json"); _dc = json.load(open(_dj, encoding="utf-8")) if os.path.exists(_dj) else {}
    _mk_ = _dc.get("beallitas", {}).get("marka", os.path.basename(os.path.abspath(M)).split("_")[0].upper())
    if _mkk.get(_mk_, {}).get("latvanyterv_kapu", _mkk.get("_alap", {}).get("latvanyterv_kapu", False)) and             not _dc.get("beallitas", {}).get("latvanyterv_jovahagyva"):
        sys.exit("LEÁLLÍTVA: a látványterv (2. jóváhagyás) nincs jóváhagyva. Küldd el a tervlapot (--allokep), várd meg a felhasználó "
                 "jóváhagyását, és csak utána írd be: diszites.json \"beallitas\": {\"latvanyterv_jovahagyva\": true}.")
sys.path.insert(0, ESZK); from kozos import ut as _cut; MOD = _cut("modellek")   # 2026-11-09: configból
if not a.resz_ki:   # 2026-11-26: gépenkénti erőforrás-elosztó (kapcsoló nélkül a régi 3 / a kézi szám); a kézi szám is foglal
    from eroforras import szal as _esz, render_alap as _ral
    a.szalak = _esz("render", a.szalak, 3, M, max_szal=1 if a.allokep else None, ram_alap=_ral(M))   # az állókép (RVM) is foglal: 1 folyamat
W, H, FPS = 1080, 1920, 30

# ---- stílus (a MZA_26_11_03/05 alapján) ----
ARANY = (112, 187, 205); SOTETKEK = (64, 37, 27); FEHER = (255, 255, 255); FEKETE = (0, 0, 0)
KAR_BETU = ImageFont.truetype(os.path.join(BETU, "BebasNeue-Regular.ttf"), 100)
KAR_KORV = 7
# Karaoke-sávok (a sor középvonala, a magasság arányában). A platform-UI miatt: felül < .12 és alul > .80 tilos,
# jobb oldalt .84 fölött ikonok -> a szöveg vízszintesen .08-.84 közé fér, a közepe .46.
SAVOK = {"felso": 0.19, "kozep_felso": 0.36, "kozep_also": 0.60, "also": 0.74}
SAV_SORREND = ["kozep_also", "also", "kozep_felso", "felso"]   # előnyben: a régi videók közép-alsó helye
SZOVEG_KOZEP_X = 0.46; SZOVEG_MAX_SZ = 0.72 * W

# ---- adatok ----
szavak = json.load(open(os.path.join(M, "szavak_vagott.json"), encoding="utf-8"))
# 2026-11-07 (STA/Dóra): a cím opcionális. Dóránál nincs hook-cím: cim.json nélkül (vagy üres "kepernyok"-kal) a karaoke
# az első szótól indul.
_CIMCFG = json.load(open(os.path.join(M, "cim.json"), encoding="utf-8")) if os.path.exists(os.path.join(M, "cim.json")) else {"kepernyok": []}
cim = _CIMCFG.get("kepernyok", [])
# Márkánkénti karaoke-elrendezés (markak.json → karaoke: max_szo, sav_sorrend), már a darabolás előtt kell.
_MARKA0 = (json.load(open(os.path.join(M, "diszites.json"), encoding="utf-8")).get("beallitas", {}).get("marka", os.path.basename(os.path.abspath(M)).split("_")[0].upper())
           if os.path.exists(os.path.join(M, "diszites.json")) else os.path.basename(os.path.abspath(M)).split("_")[0].upper())
_KAR0 = json.load(open(os.path.join(ESZK, "markak.json"), encoding="utf-8")).get(_MARKA0, {}).get("karaoke", {})
KAR_MAX_SZO = int(_KAR0.get("max_szo", 4))
# 2026-12-20 (STA_26_12_20, a felhasználó: „nem szeretném, hogy a felirat helye változzon, vagy ugráljon”): diszites.json
# beallitas.karaoke_fix_y = a sor közepe (0..1), minden karaoke-darab ide kerül, arckerülés/sávváltás nélkül. Nélküle a régi működés.
_BEALL0 = (json.load(open(os.path.join(M, "diszites.json"), encoding="utf-8")).get("beallitas", {})
           if os.path.exists(os.path.join(M, "diszites.json")) else {})
KAR_FIX_Y = _BEALL0.get("karaoke_fix_y")
if _KAR0.get("sav_sorrend"): SAV_SORREND = list(_KAR0["sav_sorrend"])
# 2026-11-09 (STB, Bence mintavideója): "stilus": "blokk" = 2 soros, max. 5 szavas blokk egyben (nincs aktív szó),
# csupa nagybetű, Montserrat Black, sárga kitöltés + narancs 3D-mélység + vékony barna körvonal, a fej fölött.
BLOKK = _KAR0.get("stilus") == "blokk"
if _KAR0.get("savok"): SAVOK.update(_KAR0["savok"])
if _KAR0.get("kozep_x"): SZOVEG_KOZEP_X = float(_KAR0["kozep_x"])
if BLOKK:
    KAR_BETU = ImageFont.truetype(os.path.join(BETU, _KAR0.get("betu", "Montserrat-VF.ttf")), int(_KAR0.get("meret", 74)))
    try: KAR_BETU.set_variation_by_axes([int(_KAR0.get("suly", 900))])
    except Exception: pass
    KAR_KORV = int(_KAR0.get("korv_px", 3))
    BLOKK_SOR_SZ = float(_KAR0.get("sor_max_szel", 0.60)) * W; BLOKK_MAX_SOR = int(_KAR0.get("max_sor", 2))
elif _KAR0.get("betu"):   # 2026-11-09 (uj_marka.py): karaoke-módban is márkánkénti betű/méret (alap: Bebas Neue 100)
    KAR_BETU = ImageFont.truetype(os.path.join(BETU, _KAR0["betu"]), int(_KAR0.get("meret", 100)))
    if _KAR0.get("suly"):
        try: KAR_BETU.set_variation_by_axes([int(_KAR0["suly"])])
        except Exception: pass
    if "korv_px" in _KAR0: KAR_KORV = int(_KAR0["korv_px"])
def _norm(s): return "".join(c for c in s.lower() if c.isalnum() or c == "-")
def szo_ido(szo, utan=-1.0):
    """A cím horgony-szava (írásjel- és kisbetű-független egyezés; 'ahelyett,' == 'ahelyett')."""
    try: return next(w["start"] for w in szavak if _norm(w["w"]) == _norm(szo) and w["start"] > utan)
    except StopIteration: sys.exit(f"cim.json: a '{szo}' szó nem található a szavak_vagott.json-ban ({utan:.2f} s után) — javítsd a mogott_szo/elott_szo-t")
kep = []; t_ = -1.0
# 2026-12-06 (MZA_26_12_10, a felhasználó: „az utolsó szóra jön ki a felirat… annyi idő alatt el kellene tudni olvasni, mindig
# előbbre kéne rakni”): markak.json _alap.cim_elott_elso_szo -> az ütős rész az `elott` ELSŐ szavának kimondásakor lép be,
# akármit ír az elott_szo (az utolsó szóra horgonyzott ütős rész a mondat végén villant fel, olvashatatlanul).
_ELSO_SZO = json.load(open(os.path.join(ESZK, "markak.json"), encoding="utf-8")).get("_alap", {}).get("cim_elott_elso_szo", False)
for k in cim:
    # 2026-11-18 (INTV_26_11_02): "t0_ido" (s) = a képernyő pontosan itt indul (pl. a snitt vágásánál), nem a mogott_szo-nál
    t0 = float(k["t0_ido"]) if "t0_ido" in k else szo_ido(k["mogott_szo"], t_)
    if _ELSO_SZO and k.get("elott", "").split():
        _e1 = k["elott"].replace("*", "").split()[0]
        if _norm(_e1) != _norm(k["elott_szo"]):
            if any(_norm(w["w"]) == _norm(_e1) and w["start"] > t0 for w in szavak):
                print(f"  [i] cím: az ütős rész az első szavára ('{_e1}') lép be, nem a(z) '{k['elott_szo']}'-ra (cim_elott_elso_szo)", flush=True)
                k = {**k, "elott_szo": _e1}
            else:
                print(f"  [!] CÍM KÉSŐN: az ütős rész első szava ('{_e1}') nem hangzik el; a(z) '{k['elott_szo']}' marad -> írd át az 'elott' elejét a kimondott szóra", flush=True)
    # "elott_utan" (2026-12-07, angol változat): az ütős rész szavát csak e szó UTÁN keressük (a „for” kétszer hangzik el a horogban)
    te = szo_ido(k["elott_szo"], szo_ido(k["elott_utan"], t0) if k.get("elott_utan") else t0); kep.append({**k, "t0": t0, "te": te}); t_ = te
# 2026-11-18 (INTV_26_11_06, a felhasználó: „Baby Zafír legyen baromira kiemelve”): "kozbenso": true = a videó KÖZEPÉN álló
# címképernyő (a nyitócím után, karaokéval közte); "vege_ido" kötelező. Csak a saját idejére veszi el a karaokét.
_kozb = [k for k in kep if k.get("kozbenso")]; kep = [k for k in kep if not k.get("kozbenso")]
for i, k in enumerate(kep):
    if i + 1 < len(kep):
        k["t1"] = kep[i + 1]["t0"]
# a cím a te (ütős rész) utáni első mondatvégi szóig tart; a karaoke az utána jövő szóval indul
cim_vege = next((w["end"] for w in szavak if kep and w["start"] >= kep[-1]["te"] and w["w"][-1] in "?.!"), -1.0) if kep else -1.0
# 2026-11-07 (MZA_26_11_10, MZB_26_11_10): kézi címvég. A mondatvég-szabály rövid horognál túl korán (1,5 s, „RÖVIDÍTSD”),
# hosszú kérdésnél túl későn (4,4 s, a következő díszítés a címre lógott) vette le a címet. "vege_szo" (+ "vege_szo_hanyadik")
# az utolsó képernyőn: a cím ennek a szónak a végéig marad, a karaoke az utána jövő szóval indul.
if kep and kep[-1].get("vege_szo"):
    _vt = [w for w in szavak if w["start"] >= kep[-1]["te"] and _norm(w["w"]) == _norm(kep[-1]["vege_szo"])]
    _n = int(kep[-1].get("vege_szo_hanyadik", 1))
    if len(_vt) < _n: sys.exit(f"cim.json: a vege_szo '{kep[-1]['vege_szo']}' ({_n}.) nem található a cím ütős része után")
    cim_vege = _vt[_n - 1]["end"]
kar_szavak = [w for w in szavak if w["start"] > cim_vege]
if kep:
    kep[-1]["t1"] = kar_szavak[0]["start"] if kar_szavak else 1e9
    # 2026-11-18 (INTV_26_11_04): "vege_ido" (s) = a cím legkésőbb itt eltűnik (pl. vágás előtt, ha utána felirat nélküli, beégetett kártya jön)
    if kep[-1].get("vege_ido"): kep[-1]["t1"] = min(kep[-1]["t1"], float(kep[-1]["vege_ido"]))
    kep[0]["t0"] = min(kep[0]["t0"], 0.0)
    # 2026-11-26 (INTV_26_11_10): a szóidők rossz sorrendje miatt a hook-cím 27 s-ig kint maradt (a karaoke első szava a montázsba
    # került). Kapu: a nem közbenső cím legfeljebb 8 s (felülírás: cim.json "max_hossz").
    _intv = float(cim[-1].get("max_hossz", 8.0)) if cim else 8.0
    if kep[-1]["t1"] - kep[-1]["t0"] > _intv and not kep[-1].get("vege_ido"):
        sys.exit(f"cim.json: a cím {kep[-1]['t1'] - kep[-1]['t0']:.1f} s-ig maradna kint (> {_intv:g} s): nézd meg a vege_szo-t és a szavak_vagott.json sorrendjét")
for k in _kozb:
    k["t1"] = float(k["vege_ido"])
kar_szavak = [w for w in kar_szavak if not any(k["t0"] - 0.05 <= w["start"] < k["t1"] for k in _kozb)]
kep += _kozb
# OLVASÁSI IDŐ: a teljes szövegnek annyi ideig kint kell lennie, amennyi alatt elolvasható. A képernyő vége kötött
# (a mondat végén el kell tűnnie), ezért hosszú szövegnél a belépés KORÁBBAN indul, mint ahogy kimondod.
# Szabály: igény = 0,5 s + 0,30 s/szó (az animáció ideje is ebbe számít); az ütős rész külön is legalább 0,4 + 0,30 s/szó.
OLV_ALAP, OLV_SZO = 0.5, 0.30
def _szoszam(s): return len(s.replace("*", "").split())
for i, k in enumerate(kep):
    # az előző képernyő a saját olvasási idejéig rövidíthető
    also_hatar = (kep[i - 1]["t0"] + kep[i - 1]["kell"]) if i > 0 else 0.0
    kell_e = 0.4 + OLV_SZO * _szoszam(k["elott"])
    if k["t1"] - k["te"] < kell_e:
        k["te"] = max(also_hatar + 0.3, k["t1"] - kell_e)
    kell = OLV_ALAP + OLV_SZO * (_szoszam(k["mogott"]) + _szoszam(k["elott"]))
    if k["t1"] - k["t0"] < kell:
        uj = max(also_hatar, k["t1"] - kell)
        if i > 0 and uj < k["t0"] and not k.get("kozbenso"):   # az előző képernyőt rövidíti (közbenső képernyőnél nem szomszédos)
            kep[i - 1]["t1"] = uj
        k["t0"] = uj
    k["te"] = max(k["te"], k["t0"] + 0.3); k["kell"] = kell
    # 2026-11-18 (INTV_26_11_03, a felhasználó): a cím nem írhatja ki előre, ami még nem hangzott el
    _te_szo = szo_ido(k["elott_szo"], szo_ido(k["elott_utan"]) if k.get("elott_utan") else -1.0 if i == 0 else kep[i - 1]["t0"])
    if k["te"] < _te_szo - 0.1:
        print(f"  [!] ELŐRE KIÍRVA: {i + 1}. képernyő ütős része {_te_szo - k['te']:.2f} s-mal a kimondás ({_te_szo:.2f}) előtt jelenik meg -> rövidebb 'elott' vagy 'vege_szo' később", flush=True)
    if k["t1"] - k["t0"] < kell - 0.05:
        print(f"  [!] {i + 1}. képernyő: {k['t1'] - k['t0']:.2f} s kint, {kell:.2f} s kellene -> RÖVIDÍTSD a címszöveget", flush=True)
    print(f"  képernyő {i + 1}: {k['t0']:.2f}–{k['t1']:.2f} s (ütős rész {k['te']:.2f}), kint: {k['t1'] - k['t0']:.2f} s, igény: {kell:.2f} s", flush=True)

# ---- karaoke-darabok: egy sor, írásjelnél / szünetnél / szélességnél tör ----
def szel(s, f=KAR_BETU): return f.getbbox(s, stroke_width=KAR_KORV)[2]
def _sorok_blokk(s):
    sorok, akt_ = [], ""
    for sz in s.split():
        j = (akt_ + " " + sz).strip()
        if akt_ and szel(j) > BLOKK_SOR_SZ: sorok.append(akt_); akt_ = sz
        else: akt_ = j
    return sorok + ([akt_] if akt_ else [])
_hx0 = lambda v, d: tuple(int(v[i:i + 2], 16) for i in (1, 3, 5)) if v else d
# Záró komment-CTA (STB: Bence kimondja): diszites.json → beallitas.cta = {"szo": "kommentbe", "kulcsszo": "ALAP"}.
# A "szo" első előfordulásától a blokkok 1,2-szeresek, a kulcsszó a márka cta_kiemeles dobozában, krém betűvel.
_CTA = ((json.load(open(os.path.join(M, "diszites.json"), encoding="utf-8")).get("beallitas", {}).get("cta") or {})
        if os.path.exists(os.path.join(M, "diszites.json")) else {})
def blokk_sprite(szoveg, kulcsszo=None):
    """STB blokk-felirat RGBA-ként. 2026-11-09 (2. kör, a felhasználó szerkesztőjének pontos beállításai): Montserrat Bold,
    90 px (1080 széles képen), sormagasság 1,2, középre zárt, csupa nagybetű, egyszínű #2BC4FF, körvonal nincs, ÉLES árnyék
    (X 8, Y 10, elmosás 0, #3ADFD6, 100%). A korábbi 3D-mélység + barna körvonal + színátmenet becslés volt, és nem stimmelt."""
    f = KAR_BETU; k = KAR_KORV
    c_fo = _hx0(_KAR0.get("kitolt"), (43, 196, 255)); c_arny = _hx0(_KAR0.get("arnyek_szin"), (58, 223, 214))
    ax, ay = _KAR0.get("arnyek_xy", [8, 10]); a_blur = float(_KAR0.get("arnyek_blur", 0))
    c_korv = _hx0(_KAR0.get("korvonal"), c_fo)
    c_cta = _hx0(_KAR0.get("cta_kiemeles"), (35, 107, 104)); krem = (232, 244, 245)
    sorok = _sorok_blokk(szoveg); lh = int(f.size * float(_KAR0.get("sor_magassag", 1.2))); asc = f.getbbox("ÁÉŐ")[1]
    szel_ = [int(f.getlength(s)) for s in sorok]; pad = 30
    w = max(szel_) + 2 * pad + abs(ax) + 2 * k
    h = (len(sorok) - 1) * lh + f.getbbox("ÁgY")[3] - asc + 2 * pad + abs(ay) + 2 * k
    alap = Image.new("RGBA", (w, h), (0, 0, 0, 0)); arny = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    dr = ImageDraw.Draw(alap); da = ImageDraw.Draw(arny)
    kulcs_n = _norm(kulcsszo) if kulcsszo else None; kulcs = []
    for si, s in enumerate(sorok):
        x0 = (w - abs(ax) - szel_[si]) // 2; y0 = pad - asc + si * lh
        da.text((x0 + ax, y0 + ay), s, font=f, fill=c_arny + (255,), stroke_width=k, stroke_fill=c_arny + (255,))
        x = x0
        for sz in s.split():
            if kulcs_n and _norm(sz) == kulcs_n:
                b_ = f.getbbox(sz); p_ = int(f.size * 0.14)
                kulcs.append((x + b_[0] - p_, y0 + b_[1] - p_, x + b_[2] + p_ + ax, y0 + b_[3] + p_ + ay, sz, x, y0))
            x += f.getlength(sz + " ")
    if a_blur > 0: arny = Image.fromarray(cv2.GaussianBlur(np.array(arny), (0, 0), a_blur))
    for (a0, b0, a1, b1, *_r) in kulcs:
        dr.rounded_rectangle((a0, b0, a1, b1), int(f.size * 0.18), fill=c_cta + (255,))
    alap = Image.alpha_composite(alap, arny); dr = ImageDraw.Draw(alap)
    for si, s in enumerate(sorok):
        x0 = (w - abs(ax) - szel_[si]) // 2; y0 = pad - asc + si * lh
        dr.text((x0, y0), s, font=f, fill=c_fo, stroke_width=k, stroke_fill=c_korv)
    for (*_d, sz, x, y0) in kulcs:
        dr.text((x, y0), sz, font=f, fill=krem)
    return np.array(alap)
def _tul_szeles(s):
    if BLOKK: return len(_sorok_blokk(s)) > BLOKK_MAX_SOR or any(szel(x) > BLOKK_SOR_SZ * 1.08 for x in _sorok_blokk(s))
    return szel(s) > SZOVEG_MAX_SZ
darabok, akt = [], []
for i, w in enumerate(kar_szavak):
    jelolt = akt + [w]
    if akt and (_tul_szeles(" ".join(x["w"].upper() for x in jelolt)) or len(jelolt) > KAR_MAX_SZO or
                w["start"] - akt[-1]["end"] > 0.45):
        darabok.append(akt); akt = [w]
    else:
        akt = jelolt
    if akt and akt[-1]["w"][-1] in ".?!" :
        darabok.append(akt); akt = []
    elif akt and akt[-1]["w"][-1] in ",;:" and len(akt) >= 2 and not BLOKK:   # blokknál a vessző nem tör (a minta szerint)
        darabok.append(akt); akt = []
if akt: darabok.append(akt)
for i, d in enumerate(darabok):
    d0, d1 = d[0]["start"], d[-1]["end"]
    nxt = darabok[i + 1][0]["start"] if i + 1 < len(darabok) else d1 + 0.4
    darabok[i] = {"szavak": d, "t0": d0, "t1": min(nxt, d1 + 0.5) if nxt - d1 < 0.8 else d1 + 0.25}
# 2026-11-26 (INTV_26_11_09): a pontos (illesztett) szóidővel a mondatvégi darab a következő snit elejére is átért („FOGOD.” a
# vágás után 0,26 s-ig) → a darab a következő VÁGÁSNÁL véget ér. Kapcsoló: markak.json "felirat_vagasig" (alap: _alap).
try:
    _mk_fv = json.load(open(os.path.join(ESZK, "markak.json"), encoding="utf-8")); _fv = _mk_fv.get("_alap", {}).get("felirat_vagasig", False)
    _tp_fv = os.path.join(M, "terkep.json")
    if _fv and os.path.exists(_tp_fv):
        _vg_fv = sorted(s_["vagott_be"] for s_ in json.load(open(_tp_fv, encoding="utf-8")) if s_["vagott_be"] > 0.05)
        for d in darabok:
            _c = next((c for c in _vg_fv if d["szavak"][-1]["end"] - 0.02 <= c < d["t1"]), None)
            if _c is not None: d["t1"] = _c
except Exception as _e: print(f"  [!] felirat_vagasig kihagyva: {_e}")

# ---- videó beolvasása + maszk + arc ----
info = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "json",
                                  os.path.join(M, "vagott.mp4")], capture_output=True, text=True).stdout)
HOSSZ = float(info["format"]["duration"])
e0, e1 = (map(float, a.elonezet.split("-")) if a.elonezet else (0.0, HOSSZ))

import mediapipe as mp
from mediapipe.tasks.python import vision, BaseOptions
seg = vision.ImageSegmenter.create_from_options(vision.ImageSegmenterOptions(
    base_options=BaseOptions(model_asset_path=os.path.join(MOD, "selfie_multiclass.tflite")),
    running_mode=vision.RunningMode.VIDEO, output_confidence_masks=True, output_category_mask=False))
arcm = vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(
    base_options=BaseOptions(model_asset_path=os.path.join(MOD, "face_landmarker.task")),
    running_mode=vision.RunningMode.VIDEO, num_faces=1))

# 2026-11-22 (STA_26_11_26): az ffmpeg 7+ (itt 9.1) kivette a `-vsync`-ot -> ott `-fps_mode passthrough` (ugyanaz, mint -vsync 0);
# régebbi ffmpeg-en (a többi gépen) a régi kapcsoló marad.
def _vsync_kapcsolo():
    try:
        v = subprocess.run(["ffmpeg", "-hide_banner", "-h", "full"], capture_output=True, text=True, errors="ignore").stdout
        return ["-fps_mode", "passthrough"] if "-vsync" not in v else ["-vsync", "0"]
    except Exception:
        return ["-vsync", "0"]
VSYNC0 = _vsync_kapcsolo()

def olvas(t0, t1):
    """KOCKAPONTOS olvasás: a k0..k1 kockák pontosan (trim kockaszámra). Az -ss + -frames:v időpontos keresés a
    részhatárokon kockákat ejtett (2026-11-06: 1223/1225 a párhuzamos renderben -> szinkroncsúszás)."""
    k0, k1 = int(round(t0 * FPS)), int(round(t1 * FPS)); s_k = max(0, k0 - 30)
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", f"{s_k / FPS:.6f}", "-i", os.path.join(M, "vagott.mp4"),
                          "-vf", f"trim=start_frame={k0 - s_k}:end_frame={k1 - s_k},setpts=PTS-STARTPTS", *VSYNC0,
                          "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    while True:
        b = p.stdout.read(W * H * 3)
        if len(b) < W * H * 3: break
        yield np.frombuffer(b, np.uint8).reshape(H, W, 3)

# 1. menet: kockánként alak-maszk (kicsiben) + fej/arc doboz (a sávválasztáshoz)
CACHE = os.path.join(M, "elemzes_cache.npz")
_vm = os.path.getmtime(os.path.join(M, "vagott.mp4"))
maszkok, fejek = {}, {}
CACHE_VER = 2   # 2026-11-07: arc-doboz minden kockán archálóval, a haj csak a fej tetejét adja (a régi cache-t újraszámolja)
def _cache_jo(): 
    if not os.path.exists(CACHE): return False
    c_ = np.load(CACHE); return float(c_["mtime"]) == _vm and int(c_["ver"]) == CACHE_VER if "ver" in c_ else False
if _cache_jo():
    _c = np.load(CACHE, allow_pickle=True)
    maszkok = dict(enumerate(_c["maszk"]))   # uint8 marad (float32-ben 1225 kocka ~720 MB volt -> MemoryError)
    fejek = {i: (tuple(b) if b[0] >= 0 else None) for i, b in enumerate(_c["fej"])}
    print(f"1. menet: gyorsítótárból ({len(maszkok)} kocka)", flush=True)
else:
    print("1. menet: maszk és arc...", flush=True)
elozo = None
for n, f in enumerate(olvas(0, HOSSZ) if not maszkok else []):
    t = n / FPS; ms = int(t * 1000)
    kicsi = cv2.resize(f, (288, 512), interpolation=cv2.INTER_AREA)
    r = seg.segment_for_video(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(kicsi)), ms)
    cm = r.confidence_masks  # multiclass: 0 háttér, 1 haj, 2 bőr test, 3 arc, 4 ruha, 5 egyéb
    alak = 1.0 - cm[0].numpy_view().squeeze()
    alak = np.clip(alak, 0, 1).astype(np.float32)
    elozo = alak if elozo is None else 0.6 * alak + 0.4 * elozo   # időbeli simítás (vibrálás ellen)
    maszkok[n] = (elozo * 255).astype(np.uint8)
    # 2026-11-07 (STA_26_11_12): a páratlan kockákon eddig csak a multiclass „arc + haj” terület adta a dobozt -> Dóra vállig
    # érő haján az „áll” .78-on volt (a valódi .62 helyett), és a felirat feleslegesen tűnt el. Most az archáló MINDEN kockán
    # fut; ha nem talál arcot, a multiclass ARC osztálya (haj nélkül) a tartalék; a haj csak a fej TETEJÉT tolja feljebb
    # (az arc szélességében), a lelógó tincsek nem számítanak.
    arcresz = cm[3].numpy_view().squeeze() > 0.5; hajresz = cm[1].numpy_view().squeeze() > 0.5
    doboz = None
    fr = arcm.detect_for_video(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(kicsi)), ms)
    if fr.face_landmarks:
        xs = [p.x for p in fr.face_landmarks[0]]; ys = [p.y for p in fr.face_landmarks[0]]
        doboz = (min(xs), min(ys), max(xs), max(ys))
    elif arcresz.sum() > 20:
        ys, xs = np.nonzero(arcresz); doboz = (xs.min() / 288, ys.min() / 512, xs.max() / 288, ys.max() / 512)
    if doboz:
        xa_, xb_ = max(0, int(doboz[0] * 288)), min(288, max(int(doboz[0] * 288) + 1, int(doboz[2] * 288)))
        hy_ = np.nonzero(hajresz[:int(doboz[3] * 512), xa_:xb_].any(1))[0]
        if len(hy_): doboz = (doboz[0], min(doboz[1], hy_.min() / 512), doboz[2], doboz[3])
    fejek[n] = doboz
if not _cache_jo():
    np.savez_compressed(CACHE, mtime=_vm, ver=CACHE_VER, maszk=np.stack([maszkok[i] for i in range(len(maszkok))]),
                        fej=np.array([fejek[i] if fejek[i] else (-1, -1, -1, -1) for i in range(len(fejek))], np.float32))
print(f"  {len(maszkok)} kocka", flush=True)

# ---- arc-dobozok időbeli medián-simítása (±4 kocka, koordinátánként) ----
# 2026-11-06: a multiclass-becslés napfény-becsillanásnál egyes kockákon a fényfoltot hajnak vette (fej teteje .21 a valós .33
# helyett) -> az ütközésvizsgáló túl kicsire vette az 1 milliót. A medián az egyedi kiugrásokat kiszűri.
_nyers_fej = dict(fejek)
for i_ in range(len(_nyers_fej)):
    ab = [_nyers_fej.get(j_) for j_ in range(i_ - 4, i_ + 5) if _nyers_fej.get(j_)]
    if len(ab) >= 3:
        # a páros kockákon az archáló a homloknál végződik, a páratlanokon a multiclass a hajat is számolja -> a fej teteje
        # váltakozott (.33 / .26). Egységesen: a teteje a ±2 kocka MINIMUMA (a haj is benne), a többi a ±4 medián.
        md = np.median(np.array(ab), axis=0)
        kozel = [b_[1] for b_ in [_nyers_fej.get(j_) for j_ in range(i_ - 2, i_ + 3)] if b_]
        teto = min(kozel) if kozel else float(md[1])
        fejek[i_] = (float(md[0]), float(teto), float(md[2]), float(md[3]))
    else:
        fejek[i_] = _nyers_fej.get(i_)

# ---- díszítőelemek (eszkozok/diszitok.py + <mappa>/diszites.json) ----
sys.path.insert(0, ESZK)
import diszitok as DZ
# 2026-11-09: a katalógus további elemei külön modulokban (elemek_*.py), ezek a DZ.ELEMEK-be regisztrálnak
import glob as _glob, importlib as _il
for _f in sorted(_glob.glob(os.path.join(ESZK, "elemek_*.py"))):
    _il.import_module(os.path.splitext(os.path.basename(_f))[0])
DISZ_CFG = json.load(open(os.path.join(M, "diszites.json"), encoding="utf-8")) if os.path.exists(os.path.join(M, "diszites.json")) else {"elemek": []}
class _Ctx:
    W, H, fps, mappa, gi = W, H, FPS, M, 0
    @staticmethod
    def fej(i): return fejek.get(i)
    @staticmethod
    def maszk(i): return (RVM[i].astype(np.float32) / 255) if i < len(RVM) else None
CTX = _Ctx()
MARKA = DISZ_CFG.get("beallitas", {}).get("marka", os.path.basename(os.path.abspath(M)).split("_")[0].upper())
_pal = DZ.marka_beallit(MARKA)
ARANY, SOTETKEK = DZ.ARANY, DZ.KEK          # a hook-cím és a karaoke is a márka színeivel
_kar = json.load(open(DZ.MARKAK, encoding="utf-8"))[MARKA].get("karaoke", {})
_hx = lambda v: tuple(int(v[i:i + 2], 16) for i in (1, 3, 5)) if v else None
KAR_AKTIV = _hx(_kar.get("aktiv")) or ARANY; KAR_HATTER = _hx(_kar.get("aktiv_hatter"))
print(f"  márka: {MARKA}", flush=True)
try:
    _VZ_AUTO = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "markak.json"), encoding="utf-8")).get("_alap", {}).get("vagaszona_auto")
    _VZ_VAGAS = [s_["vagott_be"] for s_ in json.load(open(os.path.join(M, "terkep.json"), encoding="utf-8")) if s_["vagott_be"] > 0.05]
except Exception: _VZ_AUTO, _VZ_VAGAS = False, []
# CHECKLIST-VÁLTOZAT (2026-12-13, a felhasználó: „a pipálgatós grafika túl sokszor ismétlődik”): 5 változat, a márka naplója
# szerint a legrégebben használt jön; KAPU: ugyanaz a változat 3 egymást követő videóban nem lehet.
def _checklist_valtozat():
    cl = [e for e in DISZ_CFG.get("elemek", []) if e.get("elem") == "checklist"]
    if not cl: return
    try: napl = json.load(open(os.path.join(_cut("munkamappa"), "_diszites_naplo.json"), encoding="utf-8"))
    except Exception: napl = {}
    vid = os.path.basename(os.path.abspath(M))
    elozo = [v.get("rajz", []) for _, k, v in sorted((v.get("datum", ""), k, v) for k, v in napl.items()
             if k != vid and v.get("marka") == MARKA and any(x.startswith("checklist") for x in v.get("rajz", [])))]
    elozo = [{int(x.split(":v")[1]) if ":v" in x else 1 for x in r if x.startswith("checklist")} for r in elozo]
    sorrend = sorted(range(1, 6), key=lambda v: max([i for i, h in enumerate(elozo) if v in h], default=-1))
    for j, e in enumerate(cl):
        p = e.setdefault("param", {})
        v = int(p.setdefault("valtozat", sorrend[j % 5]))
        if len(elozo) >= 2 and v in elozo[-1] and v in elozo[-2]:
            sys.exit(f"LEÁLLÍTVA: a checklist {v}. változata az előző 2 videóban is volt; vedd ki a `valtozat` paramétert vagy válassz mást")
    print("  checklist-változat: " + ", ".join(str(e["param"]["valtozat"]) for e in cl), flush=True)
_checklist_valtozat()
disz = []
for e in DISZ_CFG.get("elemek", []):
    hely = [w for w in szavak if _norm(w["w"]) == _norm(e["szo"])]
    if len(hely) < e.get("hanyadik", 1):
        print(f"  [!] díszítés: nincs '{e['szo']}' szó -> kihagyva", flush=True); continue
    t0 = hely[e.get("hanyadik", 1) - 1]["start"] + e.get("eltol", 0.0)
    p_ = dict(e.get("param", {}))
    if "fajl" in p_ and not os.path.isabs(p_["fajl"]):   # a videó mappájában, vagy a közös B-roll könyvtárban (Videóvágás/_broll)
        jel = [os.path.join(M, p_["fajl"]), os.path.join(_cut("broll"), os.path.basename(p_["fajl"])),
               os.path.join(M, "broll", os.path.basename(p_["fajl"]))]   # 2026-11-26 (INTV_26_11_13): a videómappa broll\ almappája is (a közös _broll hiányában üres listával IndexError lett)
        p_["fajl"] = next((x for x in jel if os.path.exists(x)), jel[0])
    t1_ = min(HOSSZ, t0 + e.get("hossz", 1.8))
    # 2026-11-26 (INTV_26_11_11): újravágás után a klip 0,4 s-mal rövidebb lett, az alaprajz vége a vágás előtti 0,6 s-ba lógott
    # (VÁGÁSRA CSÚSZIK), a render mégis lefutott, kézzel kellett rövidíteni → ha a vége legfeljebb 1 s-mal lóg be, és utána is
    # marad ≥ 0,8 s, a vége automatikusan a vágás − 0,6 s-ra kerül (kapcsoló: markak.json "_alap"."vagaszona_auto": true)
    if _VZ_AUTO:
        for c_ in _VZ_VAGAS:
            if p_.get("teljes") and abs(t1_ - c_) < 0.25: continue   # 2026-11-28 (MZA_26_12_03): a vágásig érő teljes képes elem (háttércsere) kemény vége maga a vágás, nem rövidítjük
            if t0 < c_ - 0.6 < t1_ <= c_ + 0.6 and t1_ - (c_ - 0.6) <= 1.0 and (c_ - 0.6) - t0 >= 0.8:
                print(f"  vágászóna: {e.get('id', e['elem'])} vége {t1_:.2f} -> {c_ - 0.6:.2f} s (vágás {c_:.2f} s)", flush=True); t1_ = c_ - 0.6
    el = DZ.ELEMEK[e["elem"]](t0, t1_, **p_); el.id = e.get("id", e["elem"])
    el.elhelyez(CTX); disz.append(el)
print(f"  díszítés: {len(disz)} elem: " + ", ".join(f"{d_.id}@{d_.t0:.1f}" for d_ in disz), flush=True)
# OLVASÁSI IDŐ (2026-11-21, MZA_26_11_25, a felhasználó: „a kövess be, meg az érdekel komment… nem bírja végigolvasni az
# ember”): a szöveges díszítés a szövege TELJES betöltődése után még legalább 0,4 s + 0,3 s/szó ideig kint legyen.
# Betöltődés: az elem `betoltes` attribútuma (alap 0,4 s) + a `kesleltet` param; a NagySzam a pörgés, a ProfilCta a buborék.
_SZOV_KULCS = ("szoveg", "alsor", "elso", "masodik", "mondat", "kulcs", "cimke", "kulcsszo", "nev", "felirat", "utana",
               "sorok", "cimek", "cim", "alcim", "x_felirat", "felirat_vege")
def _szoszam_e(p):
    n = 0
    for k in _SZOV_KULCS:
        v = p.get(k)
        for x in (v if isinstance(v, list) else [v]):
            if isinstance(x, str): n += len(x.replace("*", "").split())
    return n
_olv_hiba = []
for d_ in disz:
    n_ = _szoszam_e(d_.p)
    if not n_: continue
    bt = getattr(d_, "betoltes", None)
    bt = bt(d_.p) if callable(bt) else (bt if bt is not None else 0.4)
    k_ = d_.p.get("kesleltet"); bt += float(k_) if isinstance(k_, (int, float)) else 0.0
    kell = bt + 0.4 + 0.3 * n_
    if d_.t1 - d_.t0 + 0.02 < kell:
        _olv_hiba.append(f"{d_.id} @{d_.t0:.1f}: {d_.t1 - d_.t0:.2f} s kint, {n_} szó -> legalább {kell:.2f} s kell")
if _olv_hiba:
    print("  [!] OLVASÁSI IDŐ KEVÉS: " + "; ".join(_olv_hiba) + " -> hosszabb `hossz`, kevesebb szó vagy szöveg nélküli elem", flush=True)
# ÜTKÖZÉSVIZSGÁLAT: arc (kimeneti helyén) + platform-UI zónák; szükség esetén áthelyezés vagy keretes mód
_unaplo = []
disz += DZ.utkozes_megoldas(disz, CTX, _unaplo)
for s_ in _unaplo: print("  ütközés: " + s_, flush=True)
_atf = DZ.atfedesek(disz, CTX)
if _atf: sys.exit("LEÁLLÍTVA: díszítések átfedése: " + "; ".join(_atf) + " -> egy elembe vonni (pl. komment_mezo `fejlec`) vagy máshova tenni")
# VÁGÁS KÖRÜL TISZTA KÉP (2026-11-18, INTV_26_11_01, a felhasználó: „a vágásokat a MZA-szabály szerint is teljes egészében
# látni kell”, a díszítés/zoom rácsúszott a vágásokra, és rángatásnak hatott): vágás előtt és után 0,6 s-ig nincs díszítés.
try:
    _vg = [s_["vagott_be"] for s_ in json.load(open(os.path.join(M, "terkep.json"), encoding="utf-8")) if s_["vagott_be"] > 0.05]
    # 2026-11-26 (INTV_26_11_09): a teljes képes B-roll (osztott_broll teljes, szoba_broll) a szóhoz kötve 1 ms-mal a vágás UTÁN
    # indult → 1 kockányi villanás a letakart kamerából; 0,17 s-mal ELŐTTE indulva az előző snit végét takarta. Ha a széle
    # 0,25 s-on belül van egy vágáshoz, a vágás kockájára igazítjuk (eleje: a vágás kockájától; vége: a vágás előtti kockáig).
    for e in disz:
        if not getattr(e, "p", {}).get("teljes"): continue
        for c_ in _vg:
            if 0.001 < abs(e.t0 - c_) < 0.25 and e.t1 > c_ + 0.1:
                print(f"  teljes B-roll {getattr(e, 'id', '?')}: eleje {e.t0:.3f} → a vágásra ({c_:.3f})", flush=True); e.t0 = c_ - 0.005
            if 0.001 < abs(e.t1 - c_) < 0.25 and e.t0 < c_ - 0.1:
                print(f"  teljes B-roll {getattr(e, 'id', '?')}: vége {e.t1:.3f} → a vágásra ({c_:.3f})", flush=True); e.t1 = c_ - 0.005
    for e in disz:
        for c_ in _vg:
            if getattr(e, "p", {}).get("teljes") and (abs(e.t0 - c_) < 0.01 or abs(e.t1 - c_) < 0.01): continue   # maga a kemény vágás
            if e.t0 < c_ + 0.6 and e.t1 > c_ - 0.6:
                print(f"  [!] VÁGÁSRA CSÚSZIK: {getattr(e, 'id', '?')} {e.t0:.2f}–{e.t1:.2f} s, vágás {c_:.2f} s (±0,6 s tiszta kell)", flush=True)
except Exception as _e:
    print("  (vágás-tisztaság ellenőrzés kihagyva: " + str(_e) + ")")
# 2026-11-09 (STB): márkánkénti díszítés-sűrűség (markak.json → <márka>.diszites): STB-nél fele annyi kiemelés (~4,5/perc) és
# 7 s-ig nem „üres” a snit; a többi márkánál marad a 3 s.
_DSZ = json.load(open(DZ.MARKAK, encoding="utf-8"))[MARKA].get("diszites", {})
_URES_S = float(_DSZ.get("ures_snit_s", 3.0))
# HOSSZÚ SNIT díszítés nélkül (2026-11-06, MZA_26_11_11): a felhasználó ízlése szerint 3 s-nál tovább ne legyen „üres”
# szakasz (se vágás, se díszítés, se ráközelítés, se B-roll) -> figyelmeztetés a tervezéshez.
try:
    _esem = sorted({0.0, HOSSZ} | {round(e.t0, 2) for e in disz} | {round(e.t1, 2) for e in disz}
                   | {round(s_["vagott_be"], 2) for s_ in json.load(open(os.path.join(M, "terkep.json"), encoding="utf-8"))})
    _fed = [(e.t0, e.t1) for e in disz]
    for a_, b_ in zip(_esem, _esem[1:]):
        if b_ - a_ > _URES_S and not any(x0 < (a_ + b_) / 2 < x1 for x0, x1 in _fed):
            print(f"  [!] HOSSZÚ ÜRES SNIT {a_:.1f}–{b_:.1f} s ({b_ - a_:.1f} s): tegyél bele díszítést / punch-int / B-rollt", flush=True)
except Exception as _e:
    print("  (hosszú-snit ellenőrzés kihagyva: " + str(_e) + ")")
# RAJZ-ARÁNY (2026-11-09, a felhasználó szabálya, minden márkára): a kiemelések (időben átfedő réteg-elemek csoportja)
# legalább 40%-ánál legyen RAJZ is (vonalrajz, ikon, görbe, óra, akku…), ne csak szövegdíszítés (címsor, buborék, komment).
RAJZOS = {"Rajz", "LapNaptar", "IkonPecset", "Pulzus", "MentesIkon", "Akku", "Mero", "Szamlalo", "Analitika", "Naptar", "Telefon", "FejKartyak", "Grafikon", "IkonokAthuzva", "Timer", "Idovonal", "IdoOsszevetes", "RajzFent"}
RAJZOS |= {c.__name__ for c in DZ.ELEMEK.values() if getattr(c, "rajzos", False)}
_ret = sorted([e for e in disz if e.tipus == "reteg"], key=lambda e: e.t0); _csop = []
for e in _ret:
    if _csop and e.t0 < _csop[-1]["t1"] + 0.3: _csop[-1]["t1"] = max(_csop[-1]["t1"], e.t1); _csop[-1]["el"].append(e)
    else: _csop.append({"t0": e.t0, "t1": e.t1, "el": [e]})
# 2026-11-18 (INTV utómunka-ág): a díszítés tartalomvezérelt (minden magyarázott műszaki rész kap), a márka darabkorlátja nem él
if _csop and not DISZ_CFG.get("beallitas", {}).get("utomunka") and (_DSZ.get("suruseg_percenkent") or _DSZ.get("max_videonkent")):
    # 2026-11-18 (INTV): max_videonkent = videónként fix felső korlát, hossztól függetlenül
    _cel = float(_DSZ["max_videonkent"]) if _DSZ.get("max_videonkent") else float(_DSZ["suruseg_percenkent"]) * HOSSZ / 60
    print(f"  kiemelések: {len(_csop)} (a márka célja ~{_cel:.0f} erre a hosszra)" +
          (f" -> [!] TÚL SŰRŰ ({MARKA}): hagyj el {len(_csop) - int(_cel)}-t" if len(_csop) > (int(_cel) if _DSZ.get("suruseg_max") or _DSZ.get("max_videonkent") else _cel + 1) else ""), flush=True)   # 2026-11-09: STB-nél a cél felső korlát
if _csop:
    _rz = [c for c in _csop if any(x.__class__.__name__ in RAJZOS for x in c["el"])]
    _ar = len(_rz) / len(_csop)
    print(f"  rajz-arány: {len(_rz)}/{len(_csop)} kiemelésben van rajz ({_ar:.0%})" + ("" if _ar >= 0.4 else
          " -> [!] KEVESEBB MINT 40%: tegyél rajzot (D01 rajz, ikon, görbe) ezekhez: " +
          ", ".join(f"{c['t0']:.1f}" for c in _csop if c not in _rz)), flush=True)
def fej_ki(i): return DZ.fej_kimenet(disz, fejek.get, i, FPS)
# 2026-11-09 (STB_proba): Bence mintáján a blokk-felirat a HAJ tetejére is rálóg (csak az arc szabad). A fej-doboz teteje a
# haj; blokk-stílusnál a felső `haj_szabad` része (alap 0,25) nem akadály, különben a magasan ülő fej miatt a felirat a mellkasra
# került. A többi márkánál változatlan.
HAJ_SZABAD = float(_KAR0.get("haj_szabad", 0.25)) if BLOKK else 0.0
def _arc_blokk(b):
    if not b or not HAJ_SZABAD: return b
    return (b[0], b[1] + HAJ_SZABAD * (b[3] - b[1]), b[2], b[3])

# ---- sávválasztás darabonként: a fej (+ ráhagyás) ne érjen a sávba; ha lehet, marad az előző sáv ----
SAV_FEL = 0.055   # a sáv fél-magassága (a sor + körvonal)
ARC_M, ARC_M_ALL = 0.025, 0.025   # ráhagyás az arc-doboz körül (az áll alatt kicsit több)
naplo, elozo_sav, elozo_y = [], None, None
for d in darabok:
    k0, k1 = int(d["t0"] * FPS), int(d["t1"] * FPS) + 1
    dobozok = [fej_ki(i) for i in range(k0, k1) if fej_ki(i)]
    for el in disz:
        if el.t0 < d["t1"] and el.t1 > d["t0"] and el.doboz():
            y0_, y1_ = el.doboz(); dobozok += [(0.0, y0_, 1.0, y1_)] * 30   # súlyos akadály
    # Osztott kép: a karaoke a B-roll ALSÓ részére (.40) kerül, nem a választóvonalra (.50): ott a homlokra lógott (2026-11-06,
    # MZA_26_11_11). Csak akkor rögzítjük, ha a darab nagyobbik fele az osztott kép idejére esik — különben a darab az osztott
    # kép UTÁN is ott maradt, és a teljes képen az arcra lógott; ilyenkor a rendes sávválasztás dönt.
    hossz_ = max(0.01, d["t1"] - d["t0"])
    d["y_fix"] = next((0.40 for el in disz if el.__class__.__name__ == "OsztottBroll" and not el.p.get("teljes")
                       and (min(el.t1, d["t1"]) - max(el.t0, d["t0"])) / hossz_ > 0.5), None)
    d["y_fix"] = d["y_fix"] or next((el.kar_y for el in disz if el.kar_y and el.t0 < d["t1"] and el.t1 > d["t0"]), None)
    # a díszítés kiírja, ami elhangzik -> erre az időre nincs karaoke (több hely az animációnak)
    hossz_ = max(0.01, d["t1"] - d["t0"])
    d["rejtett"] = any(el.kiirja and (min(el.t1, d["t1"]) - max(el.t0, d["t0"])) / hossz_ > 0.5 for el in disz if el.tipus == "reteg")
    # 2026-11-18 (INTV_26_11_06, a felhasználó: „nem kell a caption, ahol a díszítés is kimondja ugyanazt”): param "karaoke_ki" -> minden átfedő darab rejtett
    d["rejtett"] = d["rejtett"] or any(getattr(el, "p", {}).get("karaoke_ki") and el.t0 < d["t1"] and el.t1 > d["t0"] for el in disz)
    d["_elem_atfed"] = any(el.tipus == "reteg" and el.t0 < d["t1"] and el.t1 > d["t0"] for el in disz)
    # FOLYAMATOS ARCKERÜLÉS (2026-11-07, STA_26_11_12, a felhasználó: „se a díszítések közben, se utánuk, se előttük nem
    # kerülhet felirat az arcra”). A régi 4 rögzített sáv Dóra közelijén szinte mindig ütközött, és ilyenkor a „legkevésbé
    # rossz” sáv nyert -> az állra / hajra lógott. Most: a darab VALÓDI szövegdoboza (betűméret, szélesség) a darab MINDEN
    # kockáján a kimeneti arc-doboz (+ráhagyás), a díszítések és a tiltott zónák ellen; a függőleges hely folyamatos
    # (0,005-ös lépés), a márka sávjaihoz legközelebbi szabad helyet választjuk; ha nem fér, kisebb betű; ha úgy sem,
    # a darab rejtett (inkább nincs felirat, mint az arcon).
    # 2026-11-07, 2. lépés: a darab a KÉPVÁLTÁSOKNÁL (punch-in, frame break, keret, osztott kép eleje/vége) részekre bomlik,
    # és minden rész saját helyet kap. Egy darab gyakran átnyúlt a ráközelítés határán: előtte fent volt hely, a nagyításban
    # csak lent -> egyetlen hely egyikbe sem fért. A kemény vágással egy kockán váltó felirat szándékos elrendezésnek hat.
    szoveg_ = " ".join(w["w"].upper() for w in d["szavak"])
    if BLOKK:   # a valódi kétsoros blokk mérete (az árnyék-ráhagyás nélkül)
        d["cta"] = bool(_CTA.get("szo")) and any(_norm(w["w"]) == _norm(_CTA["szo"]) and w["start"] < d["t1"]
                                                 for w in kar_szavak)
        _sp = blokk_sprite(szoveg_, _CTA.get("kulcsszo") if d["cta"] else None); d["sp"] = _sp
        _skc = 1.2 if d["cta"] else 1.0
        kw0, kh0 = (_sp.shape[1] - 50) * _skc / W, (_sp.shape[0] - 50) * _skc / H
    else:
        bb_ = KAR_BETU.getbbox(szoveg_, stroke_width=KAR_KORV); pad_ = int(KAR_BETU.size * 0.10) + 4
        kw0, kh0 = (bb_[2] - bb_[0] + 2 * pad_) / W, (bb_[3] - bb_[1] + 2 * pad_) / H
    vagas_ = sorted({x for el in disz if el.tipus == "kep" for x in (el.t0, el.t1) if d["t0"] + 0.05 < x < d["t1"] - 0.05})
    hatar_ = [d["t0"]] + vagas_ + [d["t1"]]
    d["reszek"] = []; arc_db = 0
    for r0, r1 in zip(hatar_, hatar_[1:]):
        q0, q1 = int(round(r0 * FPS)), max(int(round(r0 * FPS)) + 1, int(round(r1 * FPS)))
        arcok = [_arc_blokk(fej_ki(i)) for i in range(q0, q1 + 1) if fej_ki(i)]; arc_db += len(arcok)
        akad_ = [(b[0] - ARC_M, b[1] - ARC_M, b[2] + ARC_M, b[3] + ARC_M_ALL) for b in arcok]
        akad_ += [(0.0, el.doboz()[0], 1.0, el.doboz()[1]) for el in disz if el.t0 < r1 and el.t1 > r0 and el.doboz()]
        def _ures(y, kw, kh):
            xa, xb, ya, yb = SZOVEG_KOZEP_X - kw / 2, SZOVEG_KOZEP_X + kw / 2, y - kh / 2, y + kh / 2
            if ya < 0.11 or yb > 0.82: return False
            if xb > 0.86 and yb > 0.42: return False
            return not any(ya < b[3] and yb > b[1] and xa < b[2] and xb > b[0] for b in akad_)
        def _pont(y):   # a márka sávsorrendje szerinti kedvelt helyek; az előző hely stabilitásért előnyben
            p_ = min(r * 0.06 + abs(y - SAVOK[s]) for r, s in enumerate(SAV_SORREND))
            return p_ - (0.05 if elozo_y is not None and abs(y - elozo_y) < 0.015 else 0)
        hely_ = None
        for sk in (1.0, 0.85, 0.72):
            kw, kh = kw0 * sk, kh0 * sk
            if KAR_FIX_Y: hely_ = (float(KAR_FIX_Y), sk); break
            if d.get("y_fix") and _ures(d["y_fix"], kw, kh): hely_ = (d["y_fix"], sk); break
            jel_ = [y / 1000 for y in range(110, 821, 5) if _ures(y / 1000, kw, kh)]
            if elozo_y is not None and _ures(elozo_y, kw, kh): jel_.append(elozo_y)
            if jel_: hely_ = (min(jel_, key=_pont), sk); break
        if os.environ.get("KAR_DEBUG") and r0 - 0.05 <= float(os.environ["KAR_DEBUG"]) < r1:
            print(f"DEBUG karaoke @{r0:.2f}-{r1:.2f}: doboz {kw0:.3f}x{kh0:.3f}, hely {hely_}, akadályok (y0,y1,x0,x1): " +
                  str(sorted({(round(b[1], 2), round(b[3], 2), round(b[0], 2), round(b[2], 2)) for b in akad_}))[:1500], flush=True)
        if hely_ is None:
            d["reszek"].append({"t0": r0, "t1": r1, "y": None, "sk": 1.0, "kw": kw0, "kh": kh0})
        else:
            d["reszek"].append({"t0": r0, "t1": r1, "y": hely_[0], "sk": hely_[1], "kw": kw0 * hely_[1], "kh": kh0 * hely_[1]})
            if not d["rejtett"]: elozo_y = hely_[0]
    # villogás ellen: a 0,25 s-nál rövidebb rész, ami más magasságon lenne, mint a szomszédja, inkább kimarad
    for j_, r_ in enumerate(d["reszek"]):
        szom_ = [d["reszek"][x_] for x_ in (j_ - 1, j_ + 1) if 0 <= x_ < len(d["reszek"]) and d["reszek"][x_]["y"] is not None]
        if r_["y"] is not None and r_["t1"] - r_["t0"] < 0.25 and szom_ and all(abs(z_["y"] - r_["y"]) > 0.05 for z_ in szom_):
            r_["y"] = None
    lathato = [r for r in d["reszek"] if r["y"] is not None]
    if not lathato: d["rejtett"] = True
    d["y"] = lathato[0]["y"] if lathato else None; d["sk"] = lathato[0]["sk"] if lathato else 1.0
    sav = "nincs_hely" if not lathato else min(SAVOK, key=lambda s: abs(SAVOK[s] - d["y"]))
    d["sav"] = sav
    naplo.append({"t0": round(d["t0"], 2), "szoveg": " ".join(w["w"] for w in d["szavak"]), "sav": sav, "rejtett": d["rejtett"],
                  "reszek": [{"t0": round(r["t0"], 2), "y": r["y"] and round(r["y"], 3), "skala": r["sk"]} for r in d["reszek"]],
                  "arc_kockak": arc_db})
def kar_resz(d, t):
    return next((r for r in d.get("reszek", []) if r["t0"] <= t < r["t1"]), d["reszek"][-1] if d.get("reszek") else None)
# VÉGELLENŐRZÉS kockánként: a látható felirat szövegdoboza és a kimeneti arc-doboz (ráhagyás nélkül) nem metszheti egymást
_hibak = []; _rejt_resz = 0
for d in darabok:
    if d.get("rejtett"): continue
    _rejt_resz += sum(1 for r in d["reszek"] if r["y"] is None)
    for i in range(math.ceil(d["t0"] * FPS - 1e-6), math.ceil(d["t1"] * FPS - 1e-6)):   # pontosan a látható kockák (t0 <= t < t1)
        r = kar_resz(d, i / FPS); b = _arc_blokk(fej_ki(i))
        if not r or r["y"] is None or not b: continue
        xa, xb, ya, yb = SZOVEG_KOZEP_X - r["kw"] / 2, SZOVEG_KOZEP_X + r["kw"] / 2, r["y"] - r["kh"] / 2, r["y"] + r["kh"] / 2
        if ya < b[3] and yb > b[1] and xa < b[2] and xb > b[0]: _hibak.append((round(i / FPS, 2), " ".join(w["w"] for w in d["szavak"]))); break
print(f"  felirat-arc végellenőrzés: {len(_hibak)} ütköző darab" + (": " + str(_hibak) if _hibak else " (rendben)"), flush=True)
_nh = [d for d in darabok if d.get("rejtett") and d.get("sav") == "nincs_hely"]
print(f"  rejtett darab: {sum(1 for d in darabok if d.get('rejtett'))} / {len(darabok)} (ebből hely híján: {len(_nh)}"
      + (": " + "; ".join(f"{d['t0']:.1f} " + " ".join(w['w'] for w in d['szavak']) for d in _nh) if _nh else "")
      + f"); hely híján rejtett részdarab: {_rejt_resz}; kisebb betű: {sum(1 for d in darabok if d.get('sk', 1) < 1 and not d.get('rejtett'))}", flush=True)
json.dump(naplo, open(os.path.join(M, "sav_naplo.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

# ---- szöveg-sprite-ok ----
def sprite(szoveg, betu, kitolt, korv_szin, korv, arnyek=True, szinek=None):
    """RGBA kép a szövegről. szinek: szavanként eltérő kitöltés (karaoke)."""
    bb = betu.getbbox(szoveg, stroke_width=korv)
    w, h = bb[2] - bb[0] + 40, bb[3] - bb[1] + 40
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); dr = ImageDraw.Draw(im)
    ox, oy = 20 - bb[0], 20 - bb[1]
    if arnyek:
        sh = Image.new("RGBA", (w, h), (0, 0, 0, 0)); ds = ImageDraw.Draw(sh)
        ds.text((ox + 4, oy + 6), szoveg, font=betu, fill=(0, 0, 0, 150), stroke_width=korv, stroke_fill=(0, 0, 0, 150))
        sh = Image.fromarray(cv2.GaussianBlur(np.array(sh), (0, 0), 6)); im = Image.alpha_composite(im, sh); dr = ImageDraw.Draw(im)
    if szinek is None:
        dr.text((ox, oy), szoveg, font=betu, fill=kitolt, stroke_width=korv, stroke_fill=korv_szin)
    else:
        x = ox
        for i, e_ in enumerate(szinek):
            sz, c = e_[0], e_[1]; hatter = e_[2] if len(e_) > 2 else None
            s = sz + (" " if i < len(szinek) - 1 else "")
            if hatter:   # márkánkénti karaoke: az aktív szó dobozban (Dóra: #166231), 2026-11-06
                b_ = betu.getbbox(sz, stroke_width=korv); pad = int(betu.size * 0.10)
                dr.rounded_rectangle((x + b_[0] - pad, oy + b_[1] - pad, x + b_[2] + pad, oy + b_[3] + pad), int(betu.size * 0.10), fill=hatter)
            dr.text((x, oy), s, font=betu, fill=c, stroke_width=korv, stroke_fill=korv_szin)
            x += betu.getlength(s)
    return np.array(im)

def tordel(szoveg, betu, korv, max_sz):
    sorok, akt = [], ""
    for sz in szoveg.split():
        j = (akt + " " + sz).strip()
        if akt and betu.getbbox(j, stroke_width=korv)[2] > max_sz: sorok.append(akt); akt = sz
        else: akt = j
    return sorok + ([akt] if akt else [])

KREM = (226, 242, 246)
KIEM_STILUS = _CIMCFG.get("kiemeles", "uveg_kivagott")
if os.environ.get("KIEM_STILUS"): KIEM_STILUS = os.environ["KIEM_STILUS"]
_cimcfg = _CIMCFG
# üveg-világosítás: szám (0-1, ennyi fehér keveredik az elmosott háttérbe) vagy "auto": kockánként annyi, hogy a betű
# átlagos fényessége ~UVEG_KONTRASZT-tal a környezete fölött legyen (sötét háttér előtt kevesebb, világos előtt több).
UVEG_VIL = os.environ.get("UVEG_VIL", str(_cimcfg.get("uveg_vilagositas", "auto")))
UVEG_KORV = os.environ.get("UVEG_KORV", str(_cimcfg.get("uveg_korvonal", "0"))) not in ("0", "false", "False")
UVEG_KONTRASZT = float(os.environ.get("UVEG_KONTRASZT", "95"))
def _5(r):
    """RGBA -> RGBAU (U = üveg-alfa: ott a háttér elmosva + kivilágosítva látszik)."""
    return r if r.shape[2] == 5 else np.concatenate([r, np.zeros(r.shape[:2] + (1,), np.uint8)], 2)
def _ratesz(out, r, x, y):
    reg = out[y:y + r.shape[0], x:x + r.shape[1]]; al = r[..., 3:4] / 255.0
    reg[..., :3] = (r[..., :3] * al + reg[..., :3] * (1 - al)).astype(np.uint8)
    reg[..., 3] = np.maximum(reg[..., 3], r[..., 3]); reg[..., 4] = np.maximum(reg[..., 4], r[..., 4])
def _kiemelt(s, f, korv):
    """A kiemelt szó a KIEM_STILUS szerint (2026-11-06: a krémfehér túl erős volt)."""
    if KIEM_STILUS == "forditott":  return _5(sprite(s, f, SOTETKEK, ARANY, korv, arnyek=False))
    if KIEM_STILUS == "arany":      return _5(sprite(s, f, ARANY, SOTETKEK, korv, arnyek=False))
    if KIEM_STILUS == "krem":       return _5(sprite(s, f, KREM, SOTETKEK, korv, arnyek=False))
    if KIEM_STILUS == "uveg_betu":
        # fordított punch-out: maguk a BETŰK üvegből (elmosott + kivilágosított háttér), keret nélkül,
        # vékony sötétkék körvonallal, hogy a betűforma a világos háttér előtt is kirajzolódjon
        tele = sprite(s.rstrip(), f, (0, 0, 0), SOTETKEK, korv if UVEG_KORV else 0, arnyek=False)
        mag = sprite(s.rstrip(), f, (0, 0, 0), (0, 0, 0), 0, arnyek=False)          # csak a betű
        out = np.zeros(tele.shape[:2] + (5,), np.uint8)
        dy, dx = (tele.shape[0] - mag.shape[0]) // 2, (tele.shape[1] - mag.shape[1]) // 2
        belso = np.zeros(tele.shape[:2], np.uint8); belso[dy:dy + mag.shape[0], dx:dx + mag.shape[1]] = mag[..., 3]
        out[..., :3] = SOTETKEK
        out[..., 3] = np.clip(tele[..., 3].astype(np.int16) - belso, 0, 255).astype(np.uint8)   # csak a körvonal-gyűrű
        out[..., 4] = belso
        return out
    # üveg (punch-out): lekerekített keret, mögötte elmosott, kivilágosított háttér
    bet = sprite(s.rstrip(), f, (0, 0, 0), (0, 0, 0), 0, arnyek=False)    # csak a betűforma
    h, w = bet.shape[:2]; pad = int(f.size * 0.10)
    out = np.zeros((h + 2 * pad, w + 2 * pad, 5), np.uint8)
    doboz = np.zeros(out.shape[:2], np.uint8)
    rr = int(f.size * 0.18); x0, y0, x1, y1 = pad + 12, pad + 10, w + pad - 12, h + pad - 6
    cv2.rectangle(doboz, (x0 + rr, y0), (x1 - rr, y1), 255, -1); cv2.rectangle(doboz, (x0, y0 + rr), (x1, y1 - rr), 255, -1)
    for cx_, cy_ in [(x0 + rr, y0 + rr), (x1 - rr, y0 + rr), (x0 + rr, y1 - rr), (x1 - rr, y1 - rr)]:
        cv2.circle(doboz, (cx_, cy_), rr, 255, -1, lineType=cv2.LINE_AA)
    doboz = cv2.GaussianBlur(doboz, (0, 0), 1.2)
    betu_al = np.zeros(out.shape[:2], np.uint8); betu_al[pad:pad + h, pad:pad + w] = bet[..., 3]
    if KIEM_STILUS == "uveg_kek":
        out[..., 4] = doboz
        out[pad:pad + h, pad:pad + w, :3] = SOTETKEK; out[..., 3] = betu_al
    else:  # uveg_kivagott: a betű helyén lyuk, ott az éles eredeti háttér látszik
        out[..., 4] = (doboz.astype(np.float32) * (1 - betu_al / 255.0)).astype(np.uint8)
    return out
def _betu(nev, meret, suly=None):
    f = ImageFont.truetype(os.path.join(BETU, nev), meret)
    if suly: f.set_variation_by_axes([suly])
    return f
def _tokenek(szoveg):
    """'Miért dolgozol *másnak*' -> [('MIÉRT', False), ('DOLGOZOL', False), ('másnak', True)]"""
    ki = []
    if _CIMCFG.get("betu_mix"):   # 2026-11-20 (INTV_26_11_08): szavanként váltakozó betűstílus, lásd _MIX_STILUS
        for i, sz in enumerate(szoveg.replace("*", "").split()):
            st = _mix_st(i); ki.append((sz if st in ("kiemelt", "caveat") else sz.upper(), st))
        return ki
    for sz in szoveg.split():
        kiem = sz.startswith("*") or sz.endswith("*") or sz.strip("*,.?!") != sz.strip(",.?!") and "*" in sz
        tiszta = sz.replace("*", "")
        ki.append((tiszta if kiem else tiszta.upper(), kiem))
    return ki
def _sor_kep(tok, meret):
    """Egy sor vegyes betűkkel; a kiemelt szó dőlt Playfair (kicsit nagyobb, mert kisbetűs), a többi Anton."""
    reszek = []
    for i, (s, kiem) in enumerate(tok):
        s2 = s + (" " if i < len(tok) - 1 else "")
        if kiem in ("montserrat", "caveat"):
            reszek.append(_5(_mix_szo(s2, kiem, meret, arnyek=False)))
        elif kiem:
            f = _betu("PlayfairDisplay-Italic-VF.ttf", int(meret * 1.12), 900)
            reszek.append(_kiemelt(s2, f, max(4, meret // 26)))
        else:
            f = _betu("Anton-Regular.ttf", meret)
            reszek.append(_5(sprite(s2, f, ARANY, SOTETKEK, max(4, meret // 22), arnyek=False)))
    # közös alapvonal: alulra igazítva
    h = max(r.shape[0] for r in reszek); w = sum(r.shape[1] - 40 for r in reszek) + 40
    out = np.zeros((h, w, 5), np.uint8); x = 0
    for r in reszek:
        _ratesz(out, r, x, h - r.shape[0]); x += r.shape[1] - 40
    return out
def mogott_sprite(szoveg, szel=0.94, max_meret=330, teljes_alj=False):
    tok = _tokenek(szoveg)
    # sortörés: max. 2 sor; azt a felosztást választjuk, ahol a KISEBBIK sor betűmérete a legnagyobb
    # (2026-11-06: a felezés karakterszám szerint „AHELYETT, HOGY magadnak / DOLGOZNÁL” lett, az első sor apró)
    def _meret(s): return min(max_meret, int(200 * szel * W / (_sor_kep(s, 200).shape[1] - 40)))
    if len(tok) <= 1: sorok = [tok]
    else:
        jeloltek = [[tok]] + [[tok[:i], tok[i:]] for i in range(1, len(tok))]
        sorok = max(jeloltek, key=lambda ss: (min(_meret(s) for s in ss), -len(ss)))
    kepek = []
    for s in sorok:   # minden sor a teljes szélességre méretezve (magazincímlap-szerű)
        k0 = _sor_kep(s, 200); m = min(max_meret, int(200 * szel * W / (k0.shape[1] - 40)))
        kepek.append(_sor_kep(s, m))
    w = max(k.shape[1] for k in kepek); h = sum(k.shape[0] - 40 for k in kepek) + 40
    out = np.zeros((h, w, 5), np.uint8); y = 0
    for k in kepek:
        _ratesz(out, k, (w - k.shape[1]) // 2, y)
        y += k.shape[0] - 40 - int(k.shape[0] * 0.06)
    # 2026-11-26 (INTV_26_11_14, 3. kör: „a nagy számoknak az alja még mindig le van vágva”): a sorátfedés miatti 6% az utolsó
    # sor aljáról is levágott; óriásszámnál ez a körvonalat vitte → teljes_alj: az utolsó sor teljes magassága megmarad
    if teljes_alj and kepek: y += int(kepek[-1].shape[0] * 0.06)
    return out[:max(y + 40, 1)]

# 2026-11-13 (MZA_26_11_19, a felhasználó: „a dolgozolt más betűtípussal, hogy jobban kijöjjön”): cim.json "elott_betu": "serif"
# → az ütős rész vastag dőlt Playfair, fehér (az Anton arany beleolvadt a mögöttes arany címbe)
# 2026-11-18 (INTV_26_11_04, a felhasználó: a kiemelt szó „ugyanebben a betűtípusban” jöjjön a szereplő elé): "elott_betu": "kiemelt"
# → az ütős rész a mögöttes kiemelt szó stílusában (dőlt Playfair, éjkék betű, arany körvonal = "forditott")
_ELOTT_KIEM = _CIMCFG.get("elott_betu") == "kiemelt"
# 2026-11-23 (MZB_26_11_24, a felhasználó: „a fehér … elugrik a képtől”, „vegyük ki annak a lehetőségét, hogy fehérre lehessen
# színezni”): markak.json <márka>.cim_feher = false → a hook-címben sehol nincs fehér betű (kapcsoló nélkül a régi működés).
_CIM_FEHER = json.load(open(os.path.join(ESZK, "markak.json"), encoding="utf-8")).get(_MARKA0, {}).get("cim_feher", True)
_ELOTT_SERIF = _CIMCFG.get("elott_betu") == "serif" or _ELOTT_KIEM
def _elott_betu(meret):
    if not _ELOTT_SERIF: return ImageFont.truetype(os.path.join(BETU, "Anton-Regular.ttf"), meret)
    f = ImageFont.truetype(os.path.join(BETU, "PlayfairDisplay-Italic-VF.ttf"), int(meret * 1.05)); f.set_variation_by_axes([900]); return f

# 2026-11-20 (INTV_26_11_08, a felhasználó: „a címben többfajta betűtípus legyen keverve”): cim.json "betu_mix": true
# (vagy stíluslista) → a mögöttes és az előtte álló rész szavai váltakozó betűvel: Anton, dőlt Playfair (kiemelt),
# Montserrat Black, Caveat (kézírás). Kapcsoló nélkül a régi működés marad.
_MIX_ALAP = ["anton", "kiemelt", "montserrat", "caveat"]
def _mix_st(i, eltol=0):
    m = _CIMCFG.get("betu_mix"); lst = m if isinstance(m, list) else _MIX_ALAP
    return lst[(i + eltol) % len(lst)]
def _mix_szo(s, st, meret, arnyek=True, elott=False):
    korv = max(4, meret // 22)
    if st == "montserrat": f = _betu("Montserrat-VF.ttf", int(meret * 0.86), 900)
    elif st == "caveat": f = _betu("Caveat-VF.ttf", int(meret * 1.30), 700)
    elif st == "kiemelt": f = _betu("PlayfairDisplay-Italic-VF.ttf", int(meret * 1.12), 900)
    else: f = _betu("Anton-Regular.ttf", meret)
    if elott:   # az előtte álló részben arany és fehér váltakozik, éjkék körvonallal, árnyékkal
        if st in ("kiemelt", "caveat") and not _CIM_FEHER:   # fehér tiltva: a mögöttes kiemelés stílusa (sötét betű, arany körvonal)
            return sprite(s, f, SOTETKEK, ARANY, korv + 3, arnyek=arnyek)
        kit = (255, 255, 255) if st in ("kiemelt", "caveat") else ARANY
        return sprite(s, f, kit, SOTETKEK, korv + 3, arnyek=arnyek)
    if st == "caveat": return sprite(s, f, KREM, SOTETKEK, korv, arnyek=arnyek)
    return sprite(s, f, ARANY, SOTETKEK, korv, arnyek=arnyek)
def elott_mix_sprite(szoveg, meret=210, max_sor=2, csillag=False):
    # 2026-11-21 (MZA_26_11_25, a felhasználó: az ütős részben is legyen kiemelő betű): csillag=True → a *csillagos* szó
    # kiemelt (dőlt Playfair, fehér), a többi alap Anton nagybetűvel (arany); a betu_mix váltakozása helyett
    szavak = szoveg.split()
    if csillag:
        stil = ["kiemelt" if "*" in sz else "anton" for sz in szavak]
        szavak = [sz.replace("*", "") if "*" in sz else sz.upper() for sz in szavak]
    while True:
        sp = [_mix_szo(sz + " ", stil[i] if csillag else _mix_st(i, 1), meret, elott=True) for i, sz in enumerate(szavak)]
        sorok, akt, sz_ = [], [], 40
        for k in sp:
            if akt and sz_ + k.shape[1] - 40 > 0.88 * W: sorok.append(akt); akt, sz_ = [], 40
            akt.append(k); sz_ += k.shape[1] - 40
        sorok.append(akt)
        # 2026-11-26 (INTV_26_11_11, a felhasználó: „egyre többször látom, hogy a címek kilógnak a teljes képméretből”): eddig
        # csak a sorok SZÁMÁT nézte; egy tördelhetetlen hosszú szó (pl. „mobilház!” dőlt Playfairrel) szélesebb lett a képnél.
        # Most a legszélesebb sor is legfeljebb 0,88 W (ugyanaz a határ, mint a nem kevert ütős résznél).
        szel = max(sum(k.shape[1] - 40 for k in so) + 40 for so in sorok)
        if (len(sorok) <= max_sor and szel <= 0.88 * W) or meret < 60: break
        meret = int(meret * 0.9)
    kepek = []
    for so in sorok:   # egy sor: alapvonalra (alulra) igazítva
        h = max(k.shape[0] for k in so); w = sum(k.shape[1] - 40 for k in so) + 40
        o = np.zeros((h, w, 4), np.uint8); x = 0
        for k in so:
            y = h - k.shape[0]; reg = o[y:y + k.shape[0], x:x + k.shape[1]]; al = k[..., 3:4] / 255.0
            reg[..., :3] = (k[..., :3] * al + reg[..., :3] * (1 - al)).astype(np.uint8); reg[..., 3] = np.maximum(reg[..., 3], k[..., 3])
            x += k.shape[1] - 40
        kepek.append(o)
    w = max(k.shape[1] for k in kepek); h = sum(k.shape[0] - 40 for k in kepek) + 40
    out = np.zeros((h, w, 4), np.uint8); y = 0
    for k in kepek:
        x = (w - k.shape[1]) // 2; reg = out[y:y + k.shape[0], x:x + k.shape[1]]; al = k[..., 3:4] / 255.0
        reg[..., :3] = (k[..., :3] * al + reg[..., :3] * (1 - al)).astype(np.uint8); reg[..., 3] = np.maximum(reg[..., 3], k[..., 3])
        y += k.shape[0] - 40
    return out

def cim_sprite(szoveg, tipus, max_sor=2):
    # 2026-11-26 (INTV_26_11_09): betu_mix mellett a *csillagos* ütős rész SZÓ SZERINT, csillaggal jelent meg (a betu_mix ág
    # előbb futott, csillag-kezelés nélkül) → a csillag-ág az első.
    if tipus == "elott" and "*" in szoveg: return elott_mix_sprite(szoveg, max_sor=max_sor, csillag=True)
    if tipus == "elott" and _CIMCFG.get("betu_mix"): return elott_mix_sprite(szoveg, max_sor=max_sor)
    if tipus == "mogott":
        return mogott_sprite(szoveg)
    if tipus == "mogott_regi":
        f = ImageFont.truetype(os.path.join(BETU, "JosefinSans-VF.ttf"), 124); f.set_variation_by_axes([700]); korv = 9
    else:
        f = _elott_betu(190); korv = 11
        if not _ELOTT_SERIF: szoveg = szoveg.upper()
    sorok = tordel(szoveg, f, korv, 0.88 * W)
    while tipus == "mogott" and len(sorok) > 2 and f.size > 70:   # a mögöttes rész max. 2 sor
        f = ImageFont.truetype(os.path.join(BETU, "JosefinSans-VF.ttf"), int(f.size * 0.9)); f.set_variation_by_axes([700])
        sorok = tordel(szoveg, f, korv, 0.88 * W)
    while tipus == "elott" and len(sorok) > max_sor:   # az ütős rész max. 2 sor (szűk helyen 1, lásd lent)
        f = _elott_betu(int(f.size * 0.88)); sorok = tordel(szoveg, f, korv, 0.80 * W)
    # 2026-11-18 (INTV_26_11_04): egyetlen hosszú szó („anyukádéknál?”) nem törhető → kilógott; addig kicsinyítünk, amíg kifér
    while tipus == "elott" and f.size > 60 and max(f.getlength(s) for s in sorok) + 2 * korv > 0.88 * W:
        f = _elott_betu(int(f.size * 0.93)); sorok = tordel(szoveg, f, korv, 0.88 * W)
    kitolt = (255, 255, 255) if tipus == "elott" and _ELOTT_SERIF and _CIM_FEHER else ARANY
    korvszin = SOTETKEK
    if tipus == "elott" and _ELOTT_KIEM: kitolt, korvszin = SOTETKEK, ARANY
    sp = [sprite(s, f, kitolt, korvszin, korv, arnyek=(tipus == "elott")) for s in sorok]
    w = max(s.shape[1] for s in sp); sorkoz = int(f.size * (0.02 if tipus == "elott" else 0.10))
    h = sum(s.shape[0] for s in sp) - (len(sp) - 1) * 40 + (len(sp) - 1) * sorkoz
    out = np.zeros((h, w, 4), np.uint8); y = 0
    for s in sp:
        x = (w - s.shape[1]) // 2; reg = out[y:y + s.shape[0], x:x + s.shape[1]]
        al = s[..., 3:4] / 255.0; reg[...] = (s * al + reg * (1 - al)).astype(np.uint8); reg[..., 3] = np.maximum(reg[..., 3], s[..., 3])
        y += s.shape[0] - 40 + sorkoz
    return out

# ---- animáció-könyvtár (belépés); címenként sorsolva, hogy ne legyen mindig ugyanaz ----
def ease_out(x): return 1 - (1 - x) ** 3
def ease_back(x, s=1.7): x -= 1; return x * x * ((s + 1) * x + s) + 1
ANIM = {
    "csuszas_fel":   lambda p: dict(dy=(1 - ease_out(p)) * 90, alfa=min(1, p * 1.6), skala=1, szog=0),
    "pop":           lambda p: dict(dy=0, alfa=min(1, p * 3), skala=0.3 + 0.7 * ease_back(p), szog=0),
    "forgo_becsapodas": lambda p: dict(dy=0, alfa=min(1, p * 4), skala=1 + 0.9 * (1 - ease_out(p)), szog=-22 * (1 - ease_out(p))),
    "oldalrol":      lambda p: dict(dx=-(1 - ease_out(p)) * 700, dy=0, alfa=min(1, p * 2), skala=1, szog=0),
    "zuhanas":       lambda p: dict(dy=-(1 - ease_back(p, 1.2)) * 260, alfa=min(1, p * 3), skala=1, szog=6 * (1 - p)),
    "nyujtas":       lambda p: dict(dy=0, alfa=min(1, p * 2.5), skala=1, szog=0, sx=0.2 + 0.8 * ease_back(p)),
}
MOGOTT_ANIM = ["csuszas_fel", "oldalrol", "nyujtas", "pop"]
ELOTT_ANIM = ["forgo_becsapodas", "pop", "zuhanas", "oldalrol"]
import hashlib   # a beépített hash() folyamatonként véletlen (PYTHONHASHSEED) -> futásonként más animáció lett
rnd = random.Random(int(hashlib.md5(json.dumps(cim, ensure_ascii=False).encode()).hexdigest()[:8], 16) + a.anim_mag)
volt = set()
for k in kep:
    k["anim_m"] = rnd.choice([x for x in MOGOTT_ANIM if x not in volt] or MOGOTT_ANIM)
    k["anim_e"] = rnd.choice([x for x in ELOTT_ANIM if x not in volt and x != k["anim_m"]] or ELOTT_ANIM)
    volt = {k["anim_m"], k["anim_e"]}
    k["sp_m"] = cim_sprite(k["mogott"], "mogott"); k["sp_e"] = cim_sprite(k["elott"], "elott")
    # 2026-11-26 (INTV_26_11_14, a felhasználó: „ha van szám a címben, lehet egy hatalmas szám a háttérben, és úgy jön hozzá a
    # szöveg”): képernyőnként "mogott_max" (px, pl. 900) → a mögöttes rész (pl. „14”) óriásszámként, a 330-as korlát nélkül
    # (2. kör, a felhasználó: „a nagyszámos címeknél az oldalak le vannak vágva”): az óriásszám vastag körvonala a 0,94 W-s
    # méretezésen túllógott → alapból 0,80 W ("mogott_szel" felülírja)
    if "mogott_max" in k: k["sp_m"] = mogott_sprite(k["mogott"], szel=float(k.get("mogott_szel", 0.80)), max_meret=int(k["mogott_max"]), teljes_alj=True)
    # 2026-12-06 (MZB_26_12_07, a felhasználó: „rácsúszik az arcomra a felirat”): nagytotálban a kis fej maszkja durva →
    # "mogott_szel" óriásszám nélkül is kicsinyít, hogy a cím a fej FÖLÉ férjen ("mogott_y"), ne a maszkon múljon
    elif "mogott_szel" in k: k["sp_m"] = mogott_sprite(k["mogott"], szel=float(k["mogott_szel"]))
BELEP = 0.45; KILEP = 0.15
def mogott_y(k):
    sp = k["sp_m"]; h, w = sp.shape[:2]; al = sp[..., 3].astype(np.float32) / 255
    kockak = [i for i in range(int(k["t0"] * FPS), int(min(k["t1"], HOSSZ) * FPS), 3) if i in maszkok]
    jeloltek = []
    for y in np.arange(0.13, 0.42, 0.01):
        y0 = int(H * y - h / 2); x0 = (W - w) // 2
        if y0 < 0 or y0 + h > H: continue
        fed = []
        for i in kockak:
            mk = cv2.resize(maszkok[i], (W // 4, H // 4)).astype(np.float32)[y0 // 4:(y0 + h) // 4, x0 // 4:(x0 + w) // 4] / 255
            a_ = cv2.resize(al, (mk.shape[1], mk.shape[0]))
            fed.append(float((a_ * (mk > 0.5)).sum() / max(1, a_.sum())))
        jeloltek.append((float(np.mean(fed)) if fed else 0.0, round(float(y), 2)))
    jo = [j for j in jeloltek if 0.06 <= j[0] <= 0.20]
    if jo: return min(jo, key=lambda j: abs(j[0] - 0.12))[1], jeloltek
    kicsi = [j for j in jeloltek if j[0] < 0.06]          # pl. nagytotál: az alak kicsi -> a legtöbb takarás, ami még < 6%
    return (max(kicsi)[1] if kicsi else min(jeloltek)[1]), jeloltek
for k in kep:
    k["y_m"], _j = mogott_y(k)
    if "mogott_y" in k: k["y_m"] = float(k["mogott_y"])   # 2026-11-23 (MZB_26_11_24): kézi magasság (képernyő közepe, 0..1)
    print(f"  cím '{k['mogott']}': y={k['y_m']} (takarás {dict((y, round(f, 2)) for f, y in _j).get(k['y_m'])})", flush=True)

def rak(cel, sp, cx, cy, alfa=1.0, skala=1.0, szog=0.0, dx=0, dy=0, sx=1.0, maszk=None):
    """sp (RGBA) ráhelyezése cel-re (RGB float) középponttal; maszk: ahol 1, ott a szöveg NEM látszik (alak előtte)."""
    if alfa <= 0.01: return
    if abs(sx - 1) > 0.01:
        sp = cv2.resize(sp, (max(2, int(sp.shape[1] * sx)), sp.shape[0]), interpolation=cv2.INTER_LINEAR)
    h, w = sp.shape[:2]
    Mx = cv2.getRotationMatrix2D((w / 2, h / 2), szog, skala)
    Mx[0, 2] += cx + dx - w / 2; Mx[1, 2] += cy + dy - h / 2
    sarok = np.array([[0, 0, 1], [w, 0, 1], [0, h, 1], [w, h, 1]], np.float32) @ Mx.T
    bx0, by0 = max(0, int(sarok[:, 0].min()) - 2), max(0, int(sarok[:, 1].min()) - 2)
    bx1, by1 = min(W, int(sarok[:, 0].max()) + 3), min(H, int(sarok[:, 1].max()) + 3)
    if bx1 <= bx0 or by1 <= by0: return
    Mx[0, 2] -= bx0; Mx[1, 2] -= by0
    rgba = cv2.warpAffine(np.ascontiguousarray(sp[..., :4]), Mx, (bx1 - bx0, by1 - by0), flags=cv2.INTER_LINEAR,
                          borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))
    al = rgba[..., 3:4].astype(np.float32) / 255.0 * alfa
    if maszk is not None: al = al * (1 - maszk[by0:by1, bx0:bx1, None])
    reg = cel[by0:by1, bx0:bx1]
    if sp.shape[2] == 5 and sp[..., 4].any():   # üveg: elmosott + kivilágosított háttér a keretben
        u = cv2.warpAffine(np.ascontiguousarray(sp[..., 4]), Mx, (bx1 - bx0, by1 - by0), flags=cv2.INTER_LINEAR)
        ua = u[..., None].astype(np.float32) / 255.0 * alfa
        if maszk is not None: ua = ua * (1 - maszk[by0:by1, bx0:bx1, None])
        homaly = cv2.GaussianBlur(reg, (0, 0), 16)
        if UVEG_VIL == "auto":
            sulyok = ua[..., 0]
            if sulyok.sum() > 1:
                lb = float((homaly.mean(2) * sulyok).sum() / sulyok.sum())          # a betű mögötti háttér
                gy = (sulyok < 0.05); lk = float(reg.mean(2)[gy].mean()) if gy.any() else lb   # a környezete
                cel_l = min(250.0, max(lb, lk) + UVEG_KONTRASZT)
                v = float(np.clip((cel_l - lb) / max(1.0, 255 - lb), 0.55, 0.85))
            else:
                v = 0.45
        else:
            v = float(UVEG_VIL)
        uveg = homaly * (1 - v) + 255 * v
        reg[...] = reg * (1 - ua) + uveg * ua
    reg[...] = reg * (1 - al) + rgba[..., :3].astype(np.float32) * al

# ---- 2. menet: kompozitálás ----
# ---- éles alak-maszk a cím alatt: Robust Video Matting (RVM) teljes felbontáson ----
# (2026-11-06: a selfie_multiclass 256 px-es maszkja felnagyítva + elmosva + időben simítva „felhős”, homályos szélt adott
#  a nagy mögöttes szöveg körül. Az RVM videós matting, hajat is kezel; csak a cím kockáira fut, gyorsítótárral.)
RVM_ARANY = float(os.environ.get("RVM_ARANY", "0.5"))
# 0,25-ös kicsinyítésnél a nagytotál kicsi alakjánál a kar és a test közti rés „alak” lett (a könyök alatt a háttér
# látszott a betű helyett, 2026-11-06) -> 0,5 az alap.
def rvm_maszkok(t_vege):
    # Lemezen .npy (tömörítetlen), memóriatérképezve olvasva: a gépen gyakran csak ~2 GB szabad, a teljes felbontású
    # tömb (136 kocka ≈ 270 MB) egyben betöltve MemoryError-t adott (2026-11-06).
    npy = os.path.join(M, "rvm_cache.npy"); meta = os.path.join(M, "rvm_cache.json")
    if os.path.exists(npy) and os.path.exists(meta):
        mt = json.load(open(meta))
        # 2026-11-09 (kivag.py): 2 kocka tűrés — a kivágás után a kerekítés miatt a tárolt vég 1 kockával rövidebb lehetett, és
        # emiatt a teljes RVM újraszámolódott (~10 perc); a hiányzó utolsó kocka(k)ra a RVM-indexelés amúgy is védett.
        if mt["mtime"] == _vm and mt["t_vege"] >= t_vege - 2.0 / FPS and mt.get("arany") == RVM_ARANY:
            return np.load(npy, mmap_mode="r")
    import onnxruntime as ort
    s = ort.InferenceSession(os.path.join(MOD, "rvm_mobilenetv3_fp32.onnx"), providers=["CPUExecutionProvider"])
    r = [np.zeros((1, 1, 1, 1), np.float32)] * 4; ds = np.array([RVM_ARANY], np.float32)
    n = int(t_vege * FPS) + 1
    arr = np.lib.format.open_memmap(npy, mode="w+", dtype=np.uint8, shape=(n, H, W)); i = 0
    print(f"  RVM maszk 0–{t_vege:.2f} s...", flush=True)
    for f in olvas(0, t_vege):
        if i >= n: break
        src = (f.astype(np.float32) / 255).transpose(2, 0, 1)[None]
        _, pha, *r = s.run(None, {"src": src, "r1i": r[0], "r2i": r[1], "r3i": r[2], "r4i": r[3], "downsample_ratio": ds})
        arr[i] = (pha[0, 0] * 255).astype(np.uint8); i += 1
    arr.flush(); del arr
    json.dump({"mtime": _vm, "t_vege": t_vege, "arany": RVM_ARANY}, open(meta, "w"))
    return np.load(npy, mmap_mode="r")
_rvm_veg = max([k["t1"] for k in kep] + [el.t1 for el in disz if el.__class__.__name__ == "FrameBreak" or getattr(el, "kell_maszk", False)] + [0])   # 2026-11-07: az orbit (fej_kartyak) is maszkot kér
# 2026-11-27 (MZA_26_12_02, a felhasználó): „a háttérbe annyi színt, amennyit lehet, az arcom színe ne változzon” -> kapcsoló
# diszites.json beallitas.hatter_szin {"look": "hatter", "erosseg": 1.0}: a háttér (RVM-maszkon kívül) külön, élénkítő LUT-ot kap.
# 2026-11-28 (MZB_26_12_01): beallitas.szin_profil = elnevezett profil (szinkorrekcio.PROFILOK), a kézi kulcsok felülírják
import szinkorrekcio as _SZP
_sp = DISZ_CFG.setdefault("beallitas", {}).get("szin_profil")
if _sp: DISZ_CFG["beallitas"] = {**_SZP.PROFILOK[_sp], **DISZ_CFG["beallitas"]}
_HSZ = DISZ_CFG.get("beallitas", {}).get("hatter_szin")
# 2026-12-12 (K1212, jóváhagyott D változat): gépenkénti kapcsoló config "elenk_zold_olcso": true -> a háttér-színezés nem kér
# teljes videós RVM-et (az csak a címig / maszkot kérő elemekig fut), a háttér a kis alakmaszkon kívül színeződik (SZK.hatter_olcso)
from kozos import CFG as _KCFG
_HSZ_OLCSO = bool(_HSZ) and bool(_KCFG.get("elenk_zold_olcso"))
if _HSZ and not _HSZ_OLCSO: _rvm_veg = HOSSZ
RVM = rvm_maszkok(min(HOSSZ, _rvm_veg + 0.2)) if _rvm_veg > 0 else np.zeros((0, H, W), np.uint8)
# 2026-12-05 (MZA_26_12_08, a felhasználó): az RVM a kabáttal egyszínű száraz füvet (a könyök alatt, a kép szélén) alaknak vette,
# és a szókártya kék hátterén kilátszott az erdei talaj. Kapcsoló: beallitas.maszk_metszet -> ahol a multiclass szegmentáló
# biztosan hátteret lát (ráhagyással az alak körül), ott az RVM is háttér; az RVM éles széle, haja, ujjai maradnak.
class _RvmMetszet:
    def __init__(s, r, m): s.r, s.m = r, m
    def __len__(s): return len(s.r)
    def __getitem__(s, i):
        r = np.asarray(s.r[i])
        mi = s.m.get(i) if isinstance(s.m, dict) else (s.m[i] if i < len(s.m) else None)
        if mi is None: return r
        m = cv2.dilate((np.asarray(mi) > 128).astype(np.uint8) * 255, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3)))
        m = cv2.GaussianBlur(cv2.resize(m, (W, H), interpolation=cv2.INTER_LINEAR), (0, 0), 4)
        return (r.astype(np.uint16) * m // 255).astype(np.uint8)
if DISZ_CFG.get("beallitas", {}).get("maszk_metszet") and len(RVM): RVM = _RvmMetszet(RVM, maszkok)

# ---- színkorrekció klipenként (szinkorrekcio.py), a klipek egymáshoz igazítva ----
import szinkorrekcio as SZK
_beall = DISZ_CFG.get("beallitas", {})
_look, _eros = _beall.get("szinkorrekcio", "termeszetes"), float(_beall.get("szin_erosseg", 0.5))
_terkep = json.load(open(os.path.join(M, "terkep.json"), encoding="utf-8")) if os.path.exists(os.path.join(M, "terkep.json")) else []
SZIN = []
# 2026-12-05 (MZA_26_12_08): snit közbeni fehéregyensúly-váltás kiegyenlítése kockánként (kapcsoló nélkül a régi működés)
KIEGY = SZK.kiegyenlito_meres(os.path.join(M, "vagott.mp4"), FPS, klipek=[(s_["vagott_be"], s_["vagott_ki"]) for s_ in _terkep]) if _beall.get("szin_kiegyenlites") else None
def _kiegy(f, gi):
    if KIEGY is None: return f
    i_ = min(gi, len(KIEGY[0]) - 1); return SZK.kiegyenlit(f, KIEGY[0][i_], KIEGY[1][i_])
for s_ in _terkep:
    minta = [_kiegy(SZK.kocka(os.path.join(M, "vagott.mp4"), t_, 540), int(round(t_ * FPS))) for t_ in
             (s_["vagott_be"] + (s_["vagott_ki"] - s_["vagott_be"]) * q for q in (0.2, 0.5, 0.8))]
    SZIN.append((s_["vagott_be"], s_["vagott_ki"], SZK.klip_lut(minta, _look, _eros),
                 SZK.klip_lut(minta, _HSZ.get("look", "hatter"), float(_HSZ.get("erosseg", 1.0))) if _HSZ else None))
print(f"  színkorrekció: {_look}, erősség {_eros}, {len(SZIN)} klip", flush=True)
if KIEGY is not None:
    _ki = np.where((KIEGY[0] > 1.02) | (KIEGY[1] > 1))[0]
    print(f"  szín-kiegyenlítés: {len(_ki)} kocka" + (f" ({_ki[0] / FPS:.2f}–{_ki[-1] / FPS:.2f} s, max telítettség ×{KIEGY[0].max():.2f}, melegség +{KIEGY[1].max():.0f})" if len(_ki) else ""), flush=True)

# ---- hangesemények (a hang.py keveri össze): díszítések + hook-cím ----
_hang = [e for el in disz for e in el.hang_esemenyek()]
# 2026-12-19 (K1219, a felhasználó: „a hangeffekt addig tartson, ameddig szeretném”): az elem hangja alapból az elem végéig
# (+0,5 s lecsengés) szól, hosszabb fájlból csak ennyi; tovább csak kifejezett `hossz`-szal (az effekt_ellenor ezt is méri)
_t1 ={getattr(el, "id", el.__class__.__name__): el.t1 for el in disz}
for e in _hang:
    if e.get("elem") in _t1 and not any(k in e["fajl"] for k in ("dobpergés_tadaa", "penztargep", "01_atmenetek/")):   # tervezett lecsengés
        e.setdefault("elem_vege", round(_t1[e["elem"]], 3))
        e.setdefault("hossz", round(max(0.3, e["elem_vege"] + 0.5 - e["t"]), 3))
# 2026-11-29 (R4): a kilépő effekt (pl. "kilepes": "eges") hangja bármely elemhez; a saját hangot adó elemnél nem duplázza
_hang += [e for el in disz if el.p.get("kilepes") in DZ.KILEPES_HANGOK and not getattr(el, "kilepes_hang_sajat", False)
          for e in DZ.KILEPES_HANGOK[el.p["kilepes"]](el)]
for k in kep:
    # 2026-11-20 (INTV_26_11_08): cim.json "hangok": {"mogott": [fájl, dB], "elott": [fájl, dB]} felülírja (a nagy effekt ne ismétlődjön)
    _ch = _CIMCFG.get("hangok", {}); _hm = _ch.get("mogott", ["01_atmenetek/whoosh_rovid_01.wav", -16]); _he = _ch.get("elott", ["01_atmenetek/impact_02.wav", -14])
    _hang.append({"fajl": _hm[0], "t": round(k["t0"], 3), "db": _hm[1], "elem": "cim-mogott"})
    _hang.append({"fajl": _he[0], "t": round(k["te"], 3), "db": _he[1], "elem": "cim-elott"})
# 2026-11-26 (INTV_26_11_12): diszites.json "extra_hangok": [{"fajl", "t", "db", "elem"}] = elemhez nem kötött hang (pl. beégetett kompozit, ház-kiemelkedés)
_dj = os.path.join(M, "diszites.json")
if os.path.exists(_dj): _hang += [dict(e) for e in json.load(open(_dj, encoding="utf-8")).get("extra_hangok", [])]
# 2026-11-26 (INTV_26_11_11, a felhasználó): „a kis hangeffektek ismétlődhetnek (suhanás, ping…), de a nagy hangeffektek (pl. cash
# machine) nem”. A nagyok listája: markak.json "_alap"."nagy_effektek" (csoportnév, a _01/_02 változatszám nélkül); kapcsoló:
# "_alap"."nagy_effekt_egyszer": true → egy nagy csoport a videóban csak az ELSŐ előfordulásával szól, a többi kimarad (naplózva).
def _effekt_valtogat(esem):
    import re as _re
    try: _a = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "markak.json"), encoding="utf-8")).get("_alap", {})
    except Exception: _a = {}
    if not _a.get("nagy_effekt_egyszer"): return esem
    nagy = set(_a.get("nagy_effektek", [])); volt = set(); ki = []
    for e in sorted(esem, key=lambda e: e["t"]):
        csop = _re.sub(r"(_rovid)?_\d{2}(_rovid)?\.wav$", "", os.path.basename(e["fajl"]))
        csop = min((n_ for n_ in nagy if csop == n_ or csop.startswith(n_ + "_")), key=len, default=csop)   # penztargep_kar = penztargep
        if csop in nagy:
            if csop in volt:
                print(f"  hang: {e['elem']} @{e['t']:.1f} {os.path.basename(e['fajl'])} kimarad (nagy effekt, a videóban már szólt)"); continue
            volt.add(csop)
        ki.append(e)
    return ki
_hang = _effekt_valtogat(_hang)
json.dump(sorted(_hang, key=lambda e: e["t"]), open(os.path.join(M, "hang_esemenyek.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(f"  hangesemények: {len(_hang)}", flush=True)
# 2026-11-18 (a felhasználó: a videó legelső kockája a teljes cím legyen = automatikus cover). Az 1. képernyő teljesen
# kint lévő szakaszának (belépés kész, kilépés előtt) közepe -> cim_kocka.json; a hang.py ezt a kockát fűzi a videó elé.
_ck = os.path.join(M, "cim_kocka.json")
if kep:
    _a, _b = kep[0]["te"] + BELEP, kep[0]["t1"] - KILEP
    json.dump({"t": round((_a + _b) / 2 if _b > _a else kep[0]["t1"] - KILEP, 3)}, open(_ck, "w"))
elif os.path.exists(_ck): os.remove(_ck)

kar_cache = {}
def _kompozit(f, gi):
    t = gi / FPS
    CTX.gi = gi
    lut, lut_h = next(((l_, h_) for (a_, b_, l_, h_) in SZIN if a_ <= t < b_), (None, None))
    f = _kiegy(f, gi)
    if lut_h is not None and _HSZ_OLCSO:   # 2026-12-12: a cím alatti (RVM-es) kockákon is a D, egységes kinézet
        f = SZK.hatter_olcso(f, lut, lut_h, maszkok.get(gi))
    elif lut_h is not None and gi < len(RVM):
        m_ = RVM[gi].astype(np.float32)[..., None] / 255   # alak = 1: a rendes korrekció; háttér: az élénkítő
        f = (SZK.alkalmaz(f, lut) * m_ + SZK.alkalmaz(f, lut_h) * (1 - m_)).astype(np.uint8)
    elif lut is not None: f = SZK.alkalmaz(f, lut)
    cel = f.astype(np.float32)
    for el in disz:
        if el.tipus == "kep" and el.el(t): cel = el.kep(cel, t, CTX)
    for k in kep:
        if not (k["t0"] <= t < k["t1"]): continue
        ki_p = max(0.0, min(1.0, (k["t1"] - t) / KILEP))
        if gi < len(RVM):
            mk = RVM[gi].astype(np.float32) / 255
            for el in disz:   # 2026-11-28 (MZA_26_12_03): átméretezett alak (hatter_csere `alak`) → a cím maszkja is vele mozog
                if el.tipus == "kep" and el.el(t) and hasattr(el, "maszk_atalakit"): mk = el.maszk_atalakit(mk, gi)
        else:
            mk = maszkok.get(gi)
            mk = cv2.resize(mk, (W, H), interpolation=cv2.INTER_LINEAR).astype(np.float32) / 255 if mk is not None else None
            if mk is not None:
                mk = np.clip((mk - 0.35) / 0.3, 0, 1); mk = cv2.GaussianBlur(mk, (0, 0), 2.0)
        p = min(1.0, (t - k["t0"]) / BELEP); an = ANIM[k["anim_m"]](p)
        rak(cel, k["sp_m"], W * k.get("x", 0.5), H * k["y_m"],   # "x": 2026-11-18 (INTV_26_11_02) a szélen álló alak ne takarja alfa=an.get("alfa", 1) * ki_p, skala=an.get("skala", 1), szog=an.get("szog", 0),
            dx=an.get("dx", 0), dy=an.get("dy", 0), sx=an.get("sx", 1), maszk=mk)
        if t >= k["te"]:
            p = min(1.0, (t - k["te"]) / BELEP); an = ANIM[k["anim_e"]](p)
            # 2026-11-06 (MZA_26_11_11): „hogy csóró vagy?” túl közel volt a mögöttes címhez, összefolyt. Az ütős rész alapból
            # .70-en van, de legalább 6% hézag kell a mögöttes cím alja alatt; legfeljebb a platform-UI alsó sávjáig (.82).
            # Kézi felülírás: cim.json képernyőnként "elott_y".
            # Ha két sorban nem fér ki a hézaggal (a .82-es korlát köt), az ütős rész EGY sorba kerül, kisebb betűvel.
            if "ye" not in k:
                mal = H * k["y_m"] + k["sp_m"].shape[0] / 2 - 40
                if k.get("elott_y"): k["ye"] = k["elott_y"] * H
                else:
                    for sor in (2, 1):
                        sp = k["sp_e"] if sor == 2 else cim_sprite(k["elott"], "elott", max_sor=1)
                        he = sp.shape[0] - 40; kell = mal + 0.06 * H + he / 2
                        if kell <= H * 0.82 - he / 2 or sor == 1:
                            k["sp_e"] = sp; k["ye"] = min(max(H * 0.70, kell), H * 0.82 - he / 2); break
            rak(cel, k["sp_e"], W * 0.5, k["ye"], alfa=an.get("alfa", 1) * ki_p, skala=an.get("skala", 1), szog=an.get("szog", 0),
                dx=an.get("dx", 0), dy=an.get("dy", 0), sx=an.get("sx", 1))
    for el in disz:
        if el.tipus == "reteg" and el.el(t):
            r_ = el.vegso(t, CTX)
            if r_ is None: continue
            bb = r_.getbbox()
            if not bb: continue
            ra = np.asarray(r_.crop(bb), dtype=np.float32); al_ = ra[..., 3:4] / 255
            reg = cel[bb[1]:bb[3], bb[0]:bb[2]]; reg[...] = reg * (1 - al_) + ra[..., :3] * al_
    for di, d in enumerate(darabok):
        if not (d["t0"] <= t < d["t1"]) or d.get("rejtett"): continue
        if BLOKK:   # STB: a blokk egyben, rövid „pop” belépéssel (a minta szerint szinte azonnal kint van)
            r = kar_resz(d, t)
            if r is None or r["y"] is None: continue
            # 2026-11-09 (2. kör): a minta szerkesztőjében nincs belépő animáció, a blokk egy kockán jelenik meg ("belepes": "nincs")
            p = 1.0 if _KAR0.get("belepes") == "nincs" else min(1.0, (t - d["t0"]) / 0.08); skc = 1.2 if d.get("cta") else 1.0
            rak(cel, d["sp"], W * SZOVEG_KOZEP_X, H * r["y"], alfa=min(1, p * 2), skala=skc * r["sk"] * (0.92 + 0.08 * ease_out(p)))
            continue
        aktiv =max((i for i, w in enumerate(d["szavak"]) if w["start"] <= t + 0.03), default=0)
        kulcs = (di, aktiv)
        if kulcs not in kar_cache:
            kar_cache[kulcs] = sprite(" ".join(w["w"].upper() for w in d["szavak"]), KAR_BETU, FEHER, FEKETE, KAR_KORV,
                                      szinek=[(w["w"].upper(), KAR_AKTIV, KAR_HATTER) if i == aktiv else (w["w"].upper(), FEHER)
                                              for i, w in enumerate(d["szavak"])])
        r = kar_resz(d, t)
        if r is None or r["y"] is None: continue      # erre a részre nincs arcmentes hely -> nincs felirat
        p = min(1.0, (t - d["t0"]) / 0.12)
        rak(cel, kar_cache[kulcs], W * SZOVEG_KOZEP_X, H * r["y"], alfa=min(1, p * 1.5), skala=r["sk"] * (0.85 + 0.15 * ease_out(p)))
    return cel

# RAJZKERESÉS (2026-11-14, a felhasználó: „ott volt a karácsony, a zakó, az »ugyanitt voltam«, és magától nem rajzolt”):
# a látványterv előtt az agent MAGA végigolvassa a szöveget, és minden rajzolható pillanatot felír a diszites.json
# "rajzkereses" listájába: {"t", "szo", "jelent": mit jelent ITT a mondat, "rajz": "<elem id>" | "kihagy: <indok>"}.
# Nincs előre megírt szólista: a kép-ötletet a mondatból kell kitalálni. Hiányos lista mellett nincs látványterv.
_rk = DISZ_CFG.get("rajzkereses") or []; _rk_hiba = []
_ids = {e.get("id") for e in DISZ_CFG.get("elemek", [])}
_rk_min = max(2, int(HOSSZ / 8))          # legalább egy jelölt ~8 s-onként (a kihagyottak is számítanak)
if len(_rk) < _rk_min: _rk_hiba.append(f"csak {len(_rk)} jelölt, legalább {_rk_min} kell erre a hosszra ({HOSSZ:.0f} s)")
for r_ in _rk:
    if len(str(r_.get("jelent", ""))) < 8: _rk_hiba.append(f"„{r_.get('szo')}”: hiányzik, mit jelent ott a mondat (jelent)")
    rz = str(r_.get("rajz", ""))
    if rz.startswith("kihagy"):
        if len(rz) < 16: _rk_hiba.append(f"„{r_.get('szo')}”: a kihagyásnak indok kell")
    elif rz not in _ids: _rk_hiba.append(f"„{r_.get('szo')}”: a rajz ({rz or '-'}) nincs az elemek között")
_rk_be = sum(1 for r_ in _rk if not str(r_.get("rajz", "")).startswith("kihagy"))
print(f"  rajzkeresés: {len(_rk)} jelölt, ebből {_rk_be} rajzolva" + ("" if not _rk_hiba else " -> [!] " + "; ".join(_rk_hiba)), flush=True)
# ISMÉTLŐDÉS (2026-11-14, a felhasználó: „nagyon sokszor ugyanazokat a díszítéseket használja újra”): márkánként a legutóbbi
# 3 videó rajzos elemei (elem + téma) a <munkamappa>/_diszites_naplo.json-ban; ismétlődésnél új változat kell (pl. másik
# rajzolású karácsonyfa: tema "karacsonyfa2"), ami visszatér, abból 2–3 változat legyen.
_rkulcs = lambda e: (e.get("elem", "") + (":" + e["param"]["tema"] if e.get("param", {}).get("tema") else "")
                     + (f":v{e['param']['valtozat']}" if e.get("elem") == "checklist" else ""))
# a K06 Promó-telefon szándékosan visszatérő (a termék maga), nem számít ismétlődésnek
_rajzos_cfg = [e for e in DISZ_CFG.get("elemek", []) if DZ.ELEMEK.get(e.get("elem")) and (DZ.ELEMEK[e["elem"]].__name__ in RAJZOS or e.get("elem") == "checklist") and e.get("elem") != "telefon"]
_np = os.path.join(_cut("munkamappa"), "_diszites_naplo.json"); _VID = os.path.basename(os.path.abspath(M))
try: _napl = json.load(open(_np, encoding="utf-8"))
except Exception: _napl = {}
_sajat = lambda k: k.endswith("_EN") == _VID.endswith("_EN")   # 2026-12-08: az angol változat külön fiókba megy, csak egymással vetjük össze
_elozo = sorted([(v.get("datum", ""), k) for k, v in _napl.items() if k != _VID and v.get("marka") == MARKA and _sajat(k)])[-3:]
_ism = [f"{_rkulcs(e)} ({', '.join(k for _, k in _elozo if _rkulcs(e) in _napl[k].get('rajz', []))})"
        for e in _rajzos_cfg if any(_rkulcs(e) in _napl[k].get("rajz", []) for _, k in _elozo)]
if _ism: print("  [!] ISMÉTLŐDÉS az előző videókból: " + "; ".join(_ism) + " -> másik elem vagy új rajzváltozat", flush=True)
# REFERENCIA-ELEMEK (2026-11-14, a felhasználó: „vannak kártyák a referenciavideókból, de magától nem használja őket”):
# MZA-en és MZB-on 20 s-onként legalább egy KÜLÖNBÖZŐ referencia-elem, és egyik sem lehet benne a márka előző 2 videójában.
# Hogy melyik és hova: ahol a mondathoz a legjobban illik (nincs előre megírt trigger-lista). Lista: elem_katalogus.md „Referencia-elemek”.
REF_ELEMEK = {"oriasszo", "szokartya", "cimke_doboz", "pill", "blokk_cimke", "nagy_szam", "kiemelt_sor", "dobozos_szo", "papirvagas",
              "grafikon", "ido_osszevetes", "timer", "chat_sav", "chat_buborekok", "ikonok_athuzva", "idovonal", "arc_keret", "profil_cta",
              "kepfal", "cikkfal", "racs", "doodle_korvonal", "kartya_koteg", "zoom_atmenet", "elotte_utana", "look_valtas", "felso_pip",
              "fej_kartyak",
              "blackout", "jelenet_szoveg", "szilank_3d", "kepernyo_merules", "szohalom", "idovonal_eges", "kartya_szetvalas"}   # 2026-11-29: R4, jóváhagyva (a kézhez kötött T16/T17 nem: gesztus kell)
_mkk_ref = json.load(open(os.path.join(ESZK, "markak.json"), encoding="utf-8"))
_ref = sorted({e.get("elem") for e in DISZ_CFG.get("elemek", []) if e.get("elem") in REF_ELEMEK}); _ref_hiba = []
if _mkk_ref.get(MARKA, {}).get("referencia_elemek"):
    _ref_min = max(1, math.ceil(HOSSZ / 20 - 0.05))
    # sorrend = a KIRAKÁS napja a névből (BRAND_ÉÉ_HH_NN[_n]), nem a render ideje; a tiltás a feedben ±2 videóra szól
    # (ami később készül, de korábban megy ki, az se ismételjen)
    import re as _re
    def _kirak(k):
        m_ = _re.search(r"_(\d\d)_(\d\d)_(\d\d)(?:_(\d+))?(?:_EN)?$", k)
        return (m_.groups()[:3] + (m_.group(4) or "0",)) if m_ else ("", "", "", _napl.get(k, {}).get("datum", ""))
    _sor = sorted({k for k, v in _napl.items() if v.get("marka") == MARKA and _sajat(k)} | {_VID}, key=_kirak); _i = _sor.index(_VID)
    _el2 = [k for k in _sor[max(0, _i - 2):_i + 3] if k != _VID]
    _ref_volt = {r: k for k in _el2 for r in set(_napl[k].get("ref", [])) | {x.split(":")[0] for x in _napl[k].get("rajz", [])} if r in REF_ELEMEK}
    if len(_ref) < _ref_min: _ref_hiba.append(f"{len(_ref)} különböző referencia-elem van, legalább {_ref_min} kell ({HOSSZ:.0f} s / 20 s)")
    _ref_hiba += [f"{r}: benne van itt: {_ref_volt[r]} (a kirakási sorban 2 videón belül)" for r in _ref if r in _ref_volt]
    _utolso = {}
    for k in _sor:
        if k != _VID:
            for r in set(_napl[k].get("ref", [])) | {x.split(":")[0] for x in _napl[k].get("rajz", [])}: _utolso[r] = k
    _szabad = sorted((r for r in REF_ELEMEK if r not in _ref_volt), key=lambda r: (r in _utolso, _kirak(_utolso[r]) if r in _utolso else (), r))
    print(f"  referencia-elemek: {', '.join(_ref) or '-'}" + ("" if not _ref_hiba else " -> [!] " + "; ".join(_ref_hiba)), flush=True)
    print("    választható (elöl a sosem / rég használtak): " + ", ".join(r + ("" if r not in _utolso else f" [{_utolso[r]}]") for r in _szabad), flush=True)
if not a.resz_ki:
    import datetime as _dt
    _napl[_VID] = {"marka": MARKA, "datum": _dt.datetime.now().strftime("%Y-%m-%d %H:%M"), "rajz": sorted({_rkulcs(e) for e in _rajzos_cfg}), "ref": _ref}
    try: json.dump(_napl, open(_np, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    except Exception as _e: print("  (díszítés-napló nem írható: " + str(_e) + ")")
if a.allokep and _rk_hiba and not os.environ.get("RAJZKERESES_KESOBB"):
    sys.exit("LÁTVÁNYTERV LEÁLLÍTVA: előbb a rajzkeresés (references/lepesek/4_diszites.md, 1b. pont). "
             "Csak kép-ellenőrzéshez (pl. javítókörben): RAJZKERESES_KESOBB=1")
if a.allokep and _ref_hiba and not os.environ.get("REFELEM_KESOBB"):
    sys.exit("LÁTVÁNYTERV LEÁLLÍTVA: referencia-elem hiányzik vagy ismétlődik (references/lepesek/4_diszites.md, 1e. pont). "
             "Csak kép-ellenőrzéshez (pl. javítókörben): REFELEM_KESOBB=1")
# KÖTEG-FOGLALÁS (2026-12-19, K1219, a felhasználó: „ugyanazok a grafikák kerültek bele”): köteg-mappán (MZA_K1219_03) minden
# rajz és referencia-elem a session saját foglalása legyen (koteg_foglalas.py), különben leáll (javítókörben is: ott már foglalt).
from koteg_foglalas import kapu as _kf_kapu
_kf_hiba = _kf_kapu(M, sorted({_rkulcs(e) for e in _rajzos_cfg} | set(_ref)))
if _kf_hiba:
    print("  [!] FOGLALÁS: " + "; ".join(_kf_hiba), flush=True)
    if not os.environ.get("FOGLALAS_KESOBB"):
        sys.exit("LEÁLLÍTVA: köteg-foglalás hiányzik (references/koteg_orchestrator.md, Foglalási tábla). "
                 "Csak kép-ellenőrzéshez, foglalás előtt: FOGLALAS_KESOBB=1 (végleges rendernél tilos)")
if _olv_hiba and json.load(open(os.path.join(ESZK, "markak.json"), encoding="utf-8")).get(_MARKA0, {}).get("olvasasi_kapu") and not os.environ.get("OLVASIDO_KESOBB"):
    sys.exit("LEÁLLÍTVA: szöveges díszítés túl rövid ideig van kint (references/lepesek/4_diszites.md, Olvasási idő). "
             "Csak kép-ellenőrzéshez: OLVASIDO_KESOBB=1")
# ---- ÁLLÓKÉP-MÓD (látványterv / ellenőrzés a valódi motorral): --allokep 8.2,14.0,36.6 ----
if a.allokep:
    kepek = []
    for tt in [float(x) for x in a.allokep.split(",")]:
        gi = int(round(tt * FPS)); f = next(olvas(gi / FPS, (gi + 1) / FPS))
        cel = np.clip(_kompozit(f, gi), 0, 255).astype(np.uint8)
        p_ = os.path.join(M, f"allokep_{tt:05.2f}.png"); open(p_, "wb").write(cv2.imencode(".png", cel[..., ::-1])[1].tobytes())   # 2026-11-09: imwrite ékezetes úton csendben nem ír; kepek.append(p_)
        print(f"  állókép: {p_}", flush=True)
    from eroforras import meres_ment as _mm; _mm()
    sys.exit(0)

# ---- PÁRHUZAMOS RENDER: a gyorsítótárak (maszk, RVM) már készen vannak -> részekre bontva gyerekfolyamatok ----
if a.szalak > 1 and not a.resz_ki and (e1 - e0) > 6:
    import concurrent.futures as cf
    k0, k1 = int(round(e0 * FPS)), int(round(e1 * FPS)); hatar = np.linspace(k0, k1, a.szalak + 1).astype(int)
    reszek = [(hatar[i] / FPS, hatar[i + 1] / FPS, os.path.join(M, f"_resz_{i}.mp4")) for i in range(a.szalak)]
    print(f"2. menet: párhuzamosan, {a.szalak} folyamat...", flush=True)
    def _fut(r):
        return subprocess.run([sys.executable, "-I", os.path.abspath(__file__), M, "--elonezet", f"{r[0]:.4f}-{r[1]:.4f}", "--szalak", "1",
                               "--resz-ki", r[2], "--anim-mag", str(a.anim_mag)], capture_output=True, encoding="utf-8", errors="replace")
    from eroforras import meres_ment as _mm; _mm("tart")
    with cf.ThreadPoolExecutor(a.szalak) as ex: futasok = list(ex.map(_fut, reszek))
    kodok = [f.returncode for f in futasok]
    if any(kodok):   # 2026-11-13: a gyerek hibaüzenete eddig elveszett
        print(next(f.stderr or f.stdout for f in futasok if f.returncode)[-1500:], flush=True); sys.exit(f"Párhuzamos rész hibás: {kodok}")
    # UTF-8 + perjel: az ékezetes útvonalat az ffmpeg concat UTF-8-ként olvassa (cp1250-ben „Impossible to open”)
    lista = os.path.join(M, "_reszek.txt")
    open(lista, "w", encoding="utf-8").write("".join(f"file '{os.path.abspath(r[2]).replace(os.sep, '/')}'\n" for r in reszek))
    ki = os.path.join(M, a.ki if not a.elonezet else f"elonezet_{e0:g}-{e1:g}.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lista, "-ss", f"{e0}", "-t", f"{e1 - e0}",
                    "-i", os.path.join(M, "vagott.mp4"), "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                    "-t", f"{e1 - e0}", ki], check=True)   # 2026-11-08 (STA_26_11_09): -shortest a rövidebb hangnál 3 kockát levágott
    for r in reszek: os.remove(r[2])
    os.remove(lista)
    _mm()
    print(f"KÉSZ: {ki}"); sys.exit(0)

print("2. menet: kompozitálás...", flush=True)
ki = os.path.join(M, a.ki if not a.elonezet else f"elonezet_{e0:g}-{e1:g}.mp4")
if a.resz_ki:
    ki = a.resz_ki
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                            "-i", "-", "-c:v", "libx264", "-crf", "17", "-preset", "medium", "-pix_fmt", "yuv420p", ki], stdin=subprocess.PIPE)
else:
  enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                        "-i", "-", "-ss", f"{e0}", "-t", f"{e1 - e0}", "-i", os.path.join(M, "vagott.mp4"),
                        "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-crf", "17", "-preset", "medium", "-pix_fmt", "yuv420p",
                        "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-c:a", "aac", "-b:a", "192k", "-t", f"{e1 - e0}", ki], stdin=subprocess.PIPE)
for n, f in enumerate(olvas(e0, e1)):
    gi = int(round(e0 * FPS)) + n
    cel = _kompozit(f, gi)
    enc.stdin.write(np.clip(cel, 0, 255).astype(np.uint8).tobytes())
enc.stdin.close(); enc.wait()
from eroforras import meres_ment as _mm; _mm("szal" if a.resz_ki else None)   # 2026-12-07: mért RAM-csúcs (config eroforras_tanul)
print(f"KÉSZ: {ki}  | cím: {[(k['mogott'], k['anim_m'], k['anim_e'], round(k['t0'],2), round(k['t1'],2)) for k in kep]}")
print(f"karaoke: {len(darabok)} darab; sávok: " + ", ".join(f"{s}={sum(d['sav']==s for d in darabok)}" for s in SAVOK))
