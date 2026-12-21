"""Kép-, kollázs- és rajzelemek (katalógus D és E szakasz, 2026-11-09). A felirat.py minden `elemek_*.py` modult importál;
ez a modul a végén a `diszitok.ELEMEK` szótárba regisztrál.

Elemek (`diszites.json` -> "elem"); mindegyik a felhasználó referenciájának adott részéhez igazítva (R1–R3 TikTok):
  M02 kepfal          (R3 02) a háttér-fal sűrűn beborul képekkel/kártyákkal az alak MÖGÖTT (RVM-maszk), gyorsan felpattanva
  M03 cikkfal         (R3 08) kis újságkivágások (arany kiemelés) + keresősáv-pirulák pattannak fel a fej körül, az arc szabad
  M04 racs            (R1 12–13, 28 s) álló reel-borítók rácsa fent az alak mögött / teljes képen; egy cella arany kerettel
  M05 doodle_korvonal (R3 14) vékony, vibráló fehér körvonal szorosan az alak körül + kis firka-ikonok (arany csillag, szív)
  M06 kartya_koteg    (R2 27–28 s) álló app-kártyák legyezőben (középső elöl), apró címke-sor fölötte; régi: egymásra rakódó köteg
  C02 zoom_atmenet    (R3 09, kép-elem) gyorsuló ráközelítés erős sugaras elmosással a vágásba, utána „kirobban”
  C04 elotte_utana    (R1 10–11 s, kép-elem) dőlt csúszka végigsöpör: mögötte meleg „utána”, előtte fakó „előtte”
  C05 look_valtas     (R1 22–25 s, kép-elem) parancssáv begépelődik, vízszintes fénycsík lesöpör, mögötte új színvilág
  K05 felso_pip       (R1 44–46 s, kép-elem) fekvő videókártya (B-roll `fajl`) felirat-panellel a fej fölött / az áll alatt;
                      `fajl` nélkül a beszélő a felső kártyában, alatta elmosott saját háttér

Képforrás (M02, M03, M04, M06): param `kepek` (fájllista; a videómappához, a skill `assets/`-hez vagy a `_broll`-hoz
relatív; videónál az 1. másodperc kockája). Ha nincs megadva: kódból generált HELYŐRZŐ kártya (sötét kártya, arany cím a
`cimek` paraméterből) — ez az alapeset. M06-nál `kartyak` = az `assets/promo_kartya_<nev>.png` rövid neve.
Elhelyezés: a saját elemek maguk keresnek helyet a fej-doboz (a szakasz percentilisei + ráhagyás) KÖRÜL, a platform-UI
tiltott zónáin és a képszélen belül (`sajat_hely`: az ütközésmegoldó nem tolja el őket). Az arcra semmi nem kerül.
A márkaszíneket mindig `DZ.ARANY` formában olvassuk (a `marka_beallit` futáskor állítja át őket).
"""
import math, os
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFilter
import diszitok as DZ
from diszitok import (Elem, W, H, KI, eo, eb, lin, reteg, szoveg, arnyek, atlatszo, skala, TILTOTT,
                      ANTON, PLAY, JOS, KEZ, BEBAS, _boil, _vonal, _csillag, _szikra)

ASSETS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets")
PAPIR = (244, 238, 224)          # újságpapír (szándékosan fix, nem márkaszín)
TINTA = (28, 28, 32)

# ================================================================ közös segédek
_KEPEK = {}
def kep_betolt(nev, ctx):
    """Kép (vagy videó 1. másodperces kockája) betöltése RGBA-ként; keresés: abszolút / videómappa / assets / _broll.
    Ha nincs meg: None (a hívó helyőrzőt rajzol)."""
    mappa = getattr(ctx, "mappa", "") or ""
    jel = [nev] if os.path.isabs(nev) else [os.path.join(mappa, nev), os.path.join(ASSETS, nev),
                                            os.path.join(os.path.dirname(os.path.abspath(mappa)), "_broll", os.path.basename(nev))]
    for u in jel:
        if not os.path.exists(u): continue
        if u not in _KEPEK:
            if os.path.splitext(u)[1].lower() in (".mp4", ".mov", ".m4v", ".webm"):
                cap = cv2.VideoCapture(u); cap.set(cv2.CAP_PROP_POS_MSEC, 1000); ok, k = cap.read(); cap.release()
                if not ok: continue
                _KEPEK[u] = Image.fromarray(cv2.cvtColor(k, cv2.COLOR_BGR2RGBA))
            else:
                _KEPEK[u] = Image.open(u).convert("RGBA")
        return _KEPEK[u]
    print(f"  [!] kép nem található: {nev} -> helyőrző kártya", flush=True)
    return None

def kitolt(im, w, h):
    """A kép kivágása + méretezése pontosan w×h-ra (cover: nincs üres sáv)."""
    s = max(w / im.width, h / im.height); im2 = im.resize((max(1, round(im.width * s)), max(1, round(im.height * s))), Image.LANCZOS)
    x0, y0 = (im2.width - w) // 2, (im2.height - h) // 2
    return im2.crop((x0, y0, x0 + w, y0 + h))

def lekerekit(im, r):
    """Lekerekített sarkú alfa-maszk a képre."""
    m = Image.new("L", im.size, 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, im.width - 1, im.height - 1), r, fill=255)
    im = im.copy(); im.putalpha(Image.fromarray(np.minimum(np.array(im.split()[3]), np.array(m)))); return im

def tordel(szoveg_, font_fn, max_w, m0, max_sor=2, m_min=26):
    """Szöveg tördelése max. `max_sor` sorba úgy, hogy a sorok beférjenek `max_w` szélességbe; a betűméret csökken, ha kell."""
    szavak = str(szoveg_).split()
    m = m0
    while True:
        f = font_fn(m); sorok = []; akt = ""
        for sz in szavak:
            prob = (akt + " " + sz).strip()
            if f.getlength(prob) <= max_w or not akt: akt = prob
            else: sorok.append(akt); akt = sz
        if akt: sorok.append(akt)
        if (len(sorok) <= max_sor and all(f.getlength(s) <= max_w for s in sorok)) or m <= m_min: return f, sorok, m
        m = int(m * 0.9)

def helyorzo_kartya(cim, w, h, i=0, stilus="kartya"):
    """Kódból generált helyőrző: sötét (márka-sötét) lekerekített kártya, arany cím, app-szerű tartalom (sávok, pötty-sor).
    stilus: "kartya" (álló / fekvő app-kártya) | "thumb" (16:9 bélyegkép lejátszás-gombbal és időtartammal)."""
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im); r = int(min(w, h) * 0.09)
    sk = DZ.KEK; vil = tuple(min(255, int(c * 1.6 + 18)) for c in sk)
    # enyhe függőleges színátmenet a sötét márkaszínből (kártyánként kicsit más)
    gr = np.linspace(0, 1, h)[:, None, None]; v = 0.10 + 0.06 * (i % 3)
    a = (np.array(sk, np.float32)[None, None] * (1 - gr * v) + np.array(vil, np.float32)[None, None] * gr * v)
    hatter = Image.fromarray(np.repeat(a, w, axis=1).astype(np.uint8)).convert("RGBA")
    m = Image.new("L", (w, h), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, w - 1, h - 1), r, fill=255)
    im.paste(hatter, (0, 0), m)
    d.rounded_rectangle((0, 0, w - 1, h - 1), r, outline=DZ.ARANY + (255,), width=max(3, w // 70))
    pad = int(w * 0.08)
    if stilus == "reel":   # álló (9:16) reel-borító: nagy, egymás alatti cím középen, kis lejátszás-jel és nézettség lent
        f, sorok, mm = tordel(str(cim).upper(), ANTON, w - 2 * pad, int(w * 0.24), 3, 18)
        y = h * 0.46 - (len(sorok) - 1) * mm * 0.55
        for k, s in enumerate(sorok):
            szoveg(d, (w / 2, y), s, f, DZ.ARANY if k == len(sorok) - 1 else DZ.FEHER, max(2, mm // 14), DZ.KEK); y += mm * 1.1
        fi = JOS(max(14, int(w * 0.09))); yy = h - pad * 1.2
        d.polygon([(pad, yy - w * 0.04), (pad + w * 0.07, yy), (pad, yy + w * 0.04)], fill=(255, 255, 255, 230))
        szoveg(d, (pad + w * 0.1, yy), f"{(i * 37) % 90 + 9},{i % 10}E", fi, (255, 255, 255), anchor="lm")
        return im
    if stilus == "thumb":
        f, sorok, mm = tordel(cim, BEBAS, w - 2 * pad, int(h * 0.30), 2)
        y = h * 0.38 - (len(sorok) - 1) * mm * 0.5
        for s in sorok: szoveg(d, (w / 2, y), s, f, DZ.ARANY, max(2, mm // 18), DZ.KEK); y += mm * 0.95
        R = h * 0.12; cx, cy = w / 2, h * 0.76                                       # lejátszás-gomb
        d.ellipse((cx - R, cy - R, cx + R, cy + R), fill=(255, 255, 255, 230))
        d.polygon([(cx - R * 0.32, cy - R * 0.45), (cx + R * 0.5, cy), (cx - R * 0.32, cy + R * 0.45)], fill=DZ.KEK + (255,))
        ido = f"{3 + (i * 7) % 9}:{(i * 23 + 14) % 60:02d}"; fi = BEBAS(max(16, int(h * 0.13)))
        tw = fi.getlength(ido) + 14; d.rounded_rectangle((w - pad / 2 - tw, h - pad / 2 - h * 0.16, w - pad / 2, h - pad / 2), 6, fill=(0, 0, 0, 190))
        szoveg(d, (w - pad / 2 - tw / 2, h - pad / 2 - h * 0.08), ido, fi, (255, 255, 255))
        return im
    # app-kártya: fejléc-pöttyök, cím, sávok
    for k in range(3):
        R = max(3, w // 60); d.ellipse((pad + k * R * 3.2, pad * 0.7, pad + k * R * 3.2 + 2 * R, pad * 0.7 + 2 * R), fill=DZ.ARANY + (200,) if k == 0 else (255, 255, 255, 90))
    f, sorok, mm = tordel(cim, ANTON, w - 2 * pad, int(min(h * 0.20, w * 0.17)), 2)
    y = pad * 1.5 + mm * 0.55
    for s in sorok: szoveg(d, (pad, y), s, f, DZ.ARANY, 0, DZ.KEK, anchor="lm"); y += mm * 1.02
    y += mm * 0.15; sz = (255, 255, 255, 70)
    for k in range(4):                                                               # „tartalom” sorok
        if y + h * 0.05 > h - pad: break
        hossz = (w - 2 * pad) * (0.92, 0.70, 0.84, 0.55)[(k + i) % 4]
        d.rounded_rectangle((pad, y, pad + hossz, y + max(6, h * 0.035)), 6, fill=sz); y += h * 0.075
    if y + h * 0.07 < h - pad:                                                       # haladás-sáv aranyban
        yy = h - pad - h * 0.05; d.rounded_rectangle((pad, yy, w - pad, yy + h * 0.045), 20, fill=(255, 255, 255, 50))
        d.rounded_rectangle((pad, yy, pad + (w - 2 * pad) * (0.35 + 0.2 * (i % 3)), yy + h * 0.045), 20, fill=DZ.ARANY + (255,))
    return im

def kereso_pill(szoveg_, w):
    """Keresősáv-pirula (nagyító + begépelt kérdés), mint a referencia „headline wall”-ján. RGBA kép."""
    f, sorok, mm = tordel(szoveg_, JOS, w - 110, int(w * 0.075), 1, 18); h = int(mm * 2.1)
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, w - 1, h - 1), h // 2, fill=(255, 255, 255, 250), outline=(205, 205, 210, 255), width=2)
    R = h * 0.22; cx, cy = h * 0.55, h * 0.47
    d.ellipse((cx - R, cy - R, cx + R, cy + R), outline=(90, 90, 100, 255), width=max(2, h // 18))
    d.line((cx + R * 0.7, cy + R * 0.7, cx + R * 1.5, cy + R * 1.5), fill=(90, 90, 100, 255), width=max(2, h // 16))
    szoveg(d, (h * 1.0, h / 2), sorok[0], f, (40, 40, 48), anchor="lm")
    return im

def ujsag_kivagas(cim, w, i=0, kep=None, lap="NAPI HÍREK", kiemel=True):
    """Újságcikk-kivágás kódból: papír, kis fejléc + vonal, serif (Playfair dőlt) címsor, opcionális kép, szürke szövegsorok
    két hasábban, tépett szélek (determinisztikus a sorszámra). RGBA kép."""
    rng = np.random.default_rng(100 + i); pad = int(w * 0.07)
    f, sorok, mm = tordel(cim, PLAY, w - 2 * pad, int(w * 0.16), 3, 28)
    fejlec = JOS(max(14, int(w * 0.045)))
    h_cim = len(sorok) * mm * 1.08
    h_kep = int(w * 0.42) if kep is not None else 0
    h = int(pad * 0.9 + w * 0.06 + h_cim + (h_kep + pad * 0.4 if h_kep else 0) + w * 0.30 + pad)
    im = Image.new("RGBA", (w, h), PAPIR + (255,)); d = ImageDraw.Draw(im)
    # papír-textúra: halvány zaj és foltok
    zaj = (rng.normal(0, 5, (h, w, 1))).astype(np.int16); a = np.array(im).astype(np.int16); a[..., :3] = np.clip(a[..., :3] + zaj, 0, 255)
    im = Image.fromarray(a.astype(np.uint8)); d = ImageDraw.Draw(im)
    y = pad * 0.9
    szoveg(d, (pad, y + w * 0.02), lap, fejlec, (110, 105, 95), anchor="lm")
    szoveg(d, (w - pad, y + w * 0.02), f"{(i * 7) % 28 + 1}. oldal", fejlec, (110, 105, 95), anchor="rm")
    y += w * 0.05; d.line((pad, y, w - pad, y), fill=TINTA, width=max(2, w // 160)); y += w * 0.03
    for k, s in enumerate(sorok):
        if k == 0 and kiemel:   # szövegkiemelő-csík (márka-arany) az első szó mögött, mint a referencián
            ws = f.getlength(s.split()[0]); d.rectangle((pad - 4, y + mm * 0.22, pad + ws + 6, y + mm * 0.92), fill=DZ.ARANY + (255,))
        szoveg(d, (pad, y + mm * 0.5), s, f, TINTA, anchor="lm"); y += mm * 1.08
    if kep is not None:
        y += pad * 0.2; k = kitolt(kep, w - 2 * pad, h_kep).convert("L").convert("RGBA")   # újságfotó: fekete-fehér
        im.paste(k, (pad, int(y))); y += h_kep + pad * 0.2
    hw = (w - 2 * pad - w * 0.05) / 2                                                # két hasáb szürke sor
    for oszl in range(2):
        yy = y + w * 0.02; x0 = pad + oszl * (hw + w * 0.05)
        while yy < h - pad * 0.9:
            ho = hw * (0.55 if rng.random() < 0.12 else rng.uniform(0.86, 1.0))
            d.rectangle((x0, yy, x0 + ho, yy + max(3, w * 0.013)), fill=(150, 146, 138)); yy += w * 0.035
    # tépett szél: alul és jobb oldalon cakkos, a többi egyenes (ollóval vágott)
    m = Image.new("L", (w, h), 0); pts = [(0, 0), (w - 6, 0)]
    for yy in range(0, h, 9): pts.append((w - 2 - rng.uniform(0, 10), yy))
    for xx in range(w, -1, -9): pts.append((xx, h - 2 - rng.uniform(0, 12)))
    pts.append((0, h - 6)); ImageDraw.Draw(m).polygon(pts, fill=255)
    im.putalpha(m)
    return im

def arc_px(el, ctx, tag=0.035):
    """A szakasz fej-dobozának burka (5/95 percentilis) + ráhagyás, PIXELBEN. Ha nincs fej: becsült közép-fej."""
    fejek = [ctx.fej(i) for i in range(int(el.t0 * ctx.fps), int(el.t1 * ctx.fps) + 1) if ctx.fej(i)]
    if not fejek: return (0.36 * W, 0.24 * H, 0.64 * W, 0.48 * H)
    a = np.array(fejek)
    return ((np.percentile(a[:, 0], 5) - tag) * W, (np.percentile(a[:, 1], 5) - tag) * H,
            (np.percentile(a[:, 2], 95) + tag) * W, (np.percentile(a[:, 3], 95) + tag) * H)

def _metsz(a, b): return not (a[2] <= b[0] or a[0] >= b[2] or a[3] <= b[1] or a[1] >= b[3])
def _atfed(a, b):
    ix = max(0, min(a[2], b[2]) - max(a[0], b[0])); iy = max(0, min(a[3], b[3]) - max(a[1], b[1]))
    return ix * iy / max(1, min((a[2] - a[0]) * (a[3] - a[1]), (b[2] - b[0]) * (b[3] - b[1])))
TILT_PX = [(x0 * W, y0 * H, x1 * W, y1 * H) for (x0, y0, x1, y1) in TILTOTT]
HATAR = (0.03 * W, 0.115 * H, 0.97 * W, 0.815 * H)       # a képszél margója és a platform-UI felső/alsó sávja

def helyek(arc, n, meretek, szogek, also=0.70, atfedes=0.12, skalak=(1.0, 0.88, 0.76, 0.66, 0.56), tag=1.06, kerul=()):
    """Helykeresés a fej körül: minden szögirányban (fok; 0 = jobbra, -90 = fel) a fej közepéből kifelé lép, amíg a
    (dőlés miatt `tag`-szorosra növelt) téglalap már nem metszi az arc-dobozt; aztán a képbe szorítja (oldalt 3%, fent a
    platform-UI .115, lent `also`), és újra ellenőrzi az arcot, a jobb oldali ikonsávot és a már lerakott elemeket.
    meretek: [(w, h)] elemenként (ciklikusan). Vissza: [(cx, cy, s)] — legfeljebb n db."""
    fx, fy = (arc[0] + arc[2]) / 2, (arc[1] + arc[3]) / 2; out, dobozok = [], list(kerul)
    alsoh = min(also * H, HATAR[3])
    for sz in szogek:
        if len(out) >= n: break
        kw, kh = meretek[len(out) % len(meretek)]
        dx, dy = math.cos(math.radians(sz)), math.sin(math.radians(sz))
        for s in skalak:
            w, h = kw * s * tag, kh * s * tag
            if w > HATAR[2] - HATAR[0] or h > alsoh - HATAR[1]: continue
            # kifelé lépés; minden lépésben a képbe szorítva nézzük (a szorítás visszatolhatná az arcra)
            for lep in range(0, 2500, 10):
                cx = min(max(fx + dx * lep, HATAR[0] + w / 2), HATAR[2] - w / 2)
                cy = min(max(fy + dy * lep, HATAR[1] + h / 2), alsoh - h / 2)
                if not _metsz((cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2), arc): break
            r = (cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2)
            if _metsz(r, arc) or any(_metsz(r, z) for z in TILT_PX): continue
            if any(_atfed(r, o) > atfedes for o in dobozok): continue
            out.append((cx, cy, s)); dobozok.append(r); break
    return out

def maszk_alatt(r, mk):
    """Réteg az alak MÖGÉ: ahol az alak-maszk 1, ott a réteg nem látszik."""
    if mk is None: return r
    a = np.array(r); a[..., 3] = (a[..., 3].astype(np.float32) * (1 - mk)).astype(np.uint8); return Image.fromarray(a)

def ra_rak(cel, r):
    """PIL RGBA réteg rárakása a float RGB képre (kép-elemekhez: címke, csúszka)."""
    bb = r.getbbox()
    if not bb: return cel
    ra = np.asarray(r.crop(bb), dtype=np.float32); al = ra[..., 3:4] / 255
    reg = cel[bb[1]:bb[3], bb[0]:bb[2]]; reg[...] = reg * (1 - al) + ra[..., :3] * al
    return cel

def _forras(el, ctx, n_alap=4):
    """(kép vagy None, cím) párok a `kepek` / `cimek` paraméterekből."""
    kepek = el.p.get("kepek") or []; cimek = el.p.get("cimek") or []
    n = max(len(kepek), len(cimek)) or n_alap
    return [(kep_betolt(kepek[i], ctx) if i < len(kepek) else None, cimek[i] if i < len(cimek) else f"{i + 1}. kép") for i in range(n)]

class _Sajat(Elem):
    """Közös alap: saját helykeresés (az ütközésmegoldó nem mozgatja), a karaoke elől foglalt sáv a lerakott elemekből."""
    sajat_hely = True; hely = None
    def doboz(self): return self.foglalt
    def _foglal(self, rects):
        if rects: self.foglalt = (min(r[1] for r in rects) / H, max(r[3] for r in rects) / H)

# ================================================================ M02 kép-fal az alak mögött
class Kepfal(_Sajat):
    """M02 couch wall (referencia: R3 02/17): a háttér „falát” sűrűn, egymásra csúszva beborítják a képernyőképek /
    kártyák, gyors egymásutánban felpattanva, enyhe dőléssel — mind az alak MÖGÖTT (RVM-maszk), így a fej és a test előtte
    marad, az arc mindig szabad. A kártyák a fej közeléből indulnak kifelé.
    param: kepek | cimek (ciklikusan ismétlődnek, ha kevesebb van, mint hely), meret (kártya szélesség / W, alap .30),
           koz (s, .07), also (a fal alja, .62), suru (cellaköz a kártyamérethez, .78; kisebb = sűrűbb)."""
    kell_maszk = True
    hangok = []
    def hang_esemenyek(self):
        if "hangok" in self.p: return super().hang_esemenyek()
        n = len(getattr(self, "lerak", [])) or 8; koz = self.p.get("koz", 0.07); nev = getattr(self, "id", "kepfal")
        return ([{"fajl": "01_atmenetek/whoosh_rovid_01.wav", "t": round(self.t0, 3), "db": -19, "elem": nev}] +
                [{"fajl": "02_ui_app/pop_0%d.wav" % (1 + i % 3), "t": round(self.t0 + i * koz, 3), "db": -20, "elem": nev} for i in range(0, n, 2)])
    def elhelyez(self, ctx):
        super().elhelyez(ctx)
        p = self.p; kw = p.get("meret", 0.30) * W; rng = np.random.default_rng(int(self.t0 * 10) + 3)
        arc = arc_px(self, ctx, 0.0); fx, fy = (arc[0] + arc[2]) / 2, (arc[1] + arc[3]) / 2
        also = p.get("also", 0.62) * H; lep = kw * p.get("suru", 0.78)
        jel = []
        for y in np.arange(HATAR[1] + kw * 0.30, also, lep * 0.72):
            for x in np.arange(HATAR[0] + kw * 0.42, HATAR[2] - kw * 0.30, lep):
                x_, y_ = x + rng.uniform(-0.12, 0.12) * kw + (lep / 2 if int(y / lep) % 2 else 0), y + rng.uniform(-0.1, 0.1) * kw
                if y_ > 0.42 * H and x_ > 0.86 * W - kw * 0.45: continue               # a jobb oldali ikonsáv szabad
                if arc[0] < x_ < arc[2] and arc[1] < y_ < arc[3]: continue           # az arc mögé eső kártya úgyis eltűnne
                jel.append((math.hypot(x_ - fx, (y_ - fy) * 1.3), x_, y_))
        jel.sort()
        forras = _forras(self, ctx, 4)
        self.lerak = [(x, y, 0.85 + 0.3 * rng.random(), k) for k, (_, x, y) in enumerate(jel)]
        self.forras = forras; self.kw = kw
        self._foglal([(HATAR[0], HATAR[1], HATAR[2], also)])
        self._spr = {}
        print(f"  kepfal {getattr(self, 'id', '')}: {len(self.lerak)} kép a falon", flush=True)
    def doboz(self): return None          # az alak mögött van: a karaoke rámehet
    def _sprite(self, k, s):
        if k not in self._spr:
            kep, cim = self.forras[k % len(self.forras)]
            arany = (0.62, 0.78, 0.56, 1.0)[k % 4]
            w = round(self.kw * s); h = round(w * arany); keret = max(5, w // 45)
            belso = (kitolt(kep, w - 2 * keret, h - 2 * keret) if kep is not None else
                     helyorzo_kartya(cim, w - 2 * keret, h - 2 * keret, k, "thumb" if k % 2 else "kartya"))
            im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); ImageDraw.Draw(im).rounded_rectangle((0, 0, w - 1, h - 1), 12, fill=(248, 248, 246, 255))
            im.alpha_composite(lekerekit(belso, 8), (keret, keret))
            self._spr[k] = im
        return self._spr[k]
    def rajzol(self, t, ctx):
        tt = t - self.t0; koz = self.p.get("koz", 0.07); r = reteg()
        for k, (cx, cy, s, sorsz) in enumerate(self.lerak):
            pp = lin((tt - k * koz) / 0.25)
            if pp <= 0: continue
            sz = (-5, 3, -2, 6, -4, 2, -6, 4)[k % 8] * (1 + 0.8 * (1 - eo(pp)))
            spr = self._sprite(k, s).rotate(sz, resample=Image.BICUBIC, expand=True)
            c = reteg(); c.alpha_composite(spr, (round(cx - spr.width / 2), round(cy - spr.height / 2)))
            c = arnyek(c, 12, 140, (0, 8))
            r.alpha_composite(skala(c, max(0.02, eb(pp, 2.0)), cx, cy))
        return atlatszo(maszk_alatt(r, ctx.maszk(ctx.gi)), self.ki(t))

# ================================================================ M03 headline wall
class Cikkfal(_Sajat):
    """M03 headline wall (referencia: R3 08/17): kis, fehér-krém újságkivágások (serif címsor, az első szó arany
    szövegkiemelővel, apró fejléc és szürke sorok, tépett szél) és keresősáv-pirulák („…?”) pattannak fel egymás után
    a fej körül, a fej fölötti sávban sűrűsödve, egymásra csúszva; az arc szabad.
    param: cimek, keresesek (keresősáv-szövegek), kepek (fekete-fehér fotó a cikkbe), meret (cikk / W, .25),
           koz (.14), lap („NAPI HÍREK”), also (.58), mogott (alak mögé)."""
    hangok = []
    @property
    def kell_maszk(self): return bool(self.p.get("mogott"))
    def hang_esemenyek(self):
        if "hangok" in self.p: return super().hang_esemenyek()
        n = len(getattr(self, "lerak", [])) or 5; koz = self.p.get("koz", 0.14); nev = getattr(self, "id", "cikkfal")
        h = [{"fajl": "03_grafika_rajz/papir_zorges_01.wav", "t": round(self.t0, 3), "db": -20, "elem": nev}]
        return h + [{"fajl": "02_ui_app/pop_03.wav", "t": round(self.t0 + 0.05 + i * koz, 3), "db": -18, "elem": nev} for i in range(n)]
    def elhelyez(self, ctx):
        super().elhelyez(ctx)
        p = self.p; kw = int(p.get("meret", 0.25) * W)
        cimek = p.get("cimek") or ["Megdöbbentő adatok", "Így változott meg minden", "A szakértők szerint", "Senki sem számított rá"]
        kepek = p.get("kepek") or []
        spr = [ujsag_kivagas(cimek[i], kw, i, kep_betolt(kepek[i], ctx) if i < len(kepek) else None, p.get("lap", "NAPI HÍREK"))
               for i in range(len(cimek))]
        pill = [kereso_pill(s, int(kw * 1.35)) for s in (p.get("keresesek") or [])]
        # sorrend: cikk, cikk, kereső, cikk, … (a referencián vegyesen jönnek)
        self.spr = []
        while spr or pill:
            if spr: self.spr.append(spr.pop(0))
            if spr: self.spr.append(spr.pop(0))
            if pill: self.spr.append(pill.pop(0))
        arc = arc_px(self, ctx, 0.03); szogek = p.get("szogek", [-150, -30, -105, -75, 200, -10, 165, 15])
        self.lerak = []; foglalt = []
        for i, im in enumerate(self.spr):
            if p.get("helyek"):   # kézi lerakás [[x, y, s], …] (W/H arány), a megjelenés sorrendjében; ha a fej teli a képet (MZA_26_12_26)
                if i >= len(p["helyek"]): continue
                x, y, s = p["helyek"][i]; h = [(x * W, y * H, s)]
            else:
                h = helyek(arc, 1, [(im.width, im.height)], szogek, also=p.get("also", 0.58), atfedes=0.22, kerul=foglalt,
                           skalak=(1.0, 0.9, 0.8, 0.7))
            if not h: continue
            cx, cy, s = h[0]; self.lerak.append((i, cx, cy, s))
            foglalt.append((cx - im.width * s / 2, cy - im.height * s / 2, cx + im.width * s / 2, cy + im.height * s / 2))
            szogek = szogek[1:] + szogek[:1]
        self._foglal(foglalt)
        print(f"  cikkfal {getattr(self, 'id', '')}: {len(self.lerak)} elem", flush=True)
    def rajzol(self, t, ctx):
        tt = t - self.t0; koz = self.p.get("koz", 0.14); r = reteg()
        for k, (i, cx, cy, s) in enumerate(self.lerak):
            pp = lin((tt - 0.05 - k * koz) / 0.2)
            if pp <= 0: continue
            im = self.spr[i]; im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
            sz = (-4, 3, 0, 5, -3, 2, -5)[k % 7] + 4 * (1 - eo(pp))
            im = im.rotate(sz, resample=Image.BICUBIC, expand=True)
            c = reteg(); c.alpha_composite(im, (round(cx - im.width / 2), round(cy - im.height / 2)))
            c = arnyek(c, 10, 140, (3, 8))
            r.alpha_composite(skala(atlatszo(c, lin(pp * 3)), 1.25 - 0.25 * eb(pp, 2.5), cx, cy))
        if self.p.get("mogott"): r = maszk_alatt(r, ctx.maszk(ctx.gi))
        return atlatszo(r, self.ki(t))

# ================================================================ M04 bélyegkép-rács
class Racs(_Sajat):
    """M04 reel-borító rács (referencia: R1 12–13 s és 28 s): ÁLLÓ (9:16) videó-bélyegképek. mod "fent" (alap): 2 sor
    a kép felső részén, az alak MÖGÖTT (a fej előtte marad), cellánként alulról beúszik; mod "teljes": a teljes képet
    beborító rács sötét márka-háttéren (mint a referencia 28 s-a; ilyenkor az alak nem látszik, B-roll-szerű).
    A `kiemelt` cella arany kerettel kiemelődik (nagyobb lesz, a többi elhalványul), alatta opcionális `cimke`.
    param: kepek | cimek, mod ("fent"|"teljes"), sorok (fent 2 / teljes 4), oszlopok (fent 4 / teljes 4), kiemelt,
           kiemel_ido (.9), magas (fent: a rács magassága / H, .40), cimke."""
    hangok = []
    @property
    def kell_maszk(self): return self.p.get("mod", "fent") == "fent"
    def hang_esemenyek(self):
        if "hangok" in self.p: return super().hang_esemenyek()
        nev = getattr(self, "id", "racs"); n = len(getattr(self, "cellak", [])) or 8
        return ([{"fajl": "01_atmenetek/swipe_01.wav", "t": round(self.t0, 3), "db": -18, "elem": nev}] +
                [{"fajl": "02_ui_app/tap_01.wav", "t": round(self.t0 + 0.05 + i * 0.05, 3), "db": -22, "elem": nev} for i in range(0, n, 2)] +
                [{"fajl": "02_ui_app/kattintas_02.wav", "t": round(self.t0 + self.p.get("kiemel_ido", 0.9), 3), "db": -14, "elem": nev}])
    def elhelyez(self, ctx):
        super().elhelyez(ctx)
        p = self.p; teljes = p.get("mod", "fent") == "teljes"
        so = int(p.get("sorok", 4 if teljes else 2)); osz = int(p.get("oszlopok", 4)); n = so * osz
        rs = _forras(self, ctx, 6)
        rs = [rs[k % len(rs)] for k in range(n)]; arc = arc_px(self, ctx, 0.02); g = 16
        if teljes:
            y0, y1 = 0.125 * H, 0.80 * H; ch = (y1 - y0 - (so - 1) * g) / so; cw = ch * 9 / 16
            cw = min(cw, (0.84 * W - (osz - 1) * g) / osz); ch = cw * 16 / 9
        else:
            y0 = 0.125 * H; ch = (p.get("magas", 0.40) * H - (so - 1) * g) / so; cw = ch * 9 / 16
            cw = min(cw, (0.92 * W - (osz - 1) * g) / osz); ch = cw * 16 / 9
        rx0 = (W * (0.86 if teljes else 1.0) - (osz * cw + (osz - 1) * g)) / 2 + (0.02 * W if teljes else 0)
        self.cellak = [(rx0 + (k % osz) * (cw + g), y0 + (k // osz) * (ch + g), rx0 + (k % osz) * (cw + g) + cw, y0 + (k // osz) * (ch + g) + ch)
                       for k in range(n)]
        self.cw, self.ch = int(cw), int(ch)
        self.spr = [lekerekit(kitolt(kep, self.cw, self.ch), 14) if kep is not None else helyorzo_kartya(cim, self.cw, self.ch, i, "reel")
                    for i, (kep, cim) in enumerate(rs)]
        ki = p.get("kiemelt")
        if ki is None: ki = next((k for k, c in enumerate(self.cellak) if not _metsz(c, arc)), 0)
        self.kiemelt = int(ki) % n
        self._foglal([self.cellak[0], self.cellak[-1]])
    def doboz(self): return (0.10, 0.82) if self.p.get("mod") == "teljes" else self.foglalt
    def rajzol(self, t, ctx):
        p = self.p; tt = t - self.t0; r = reteg(); ki_t = p.get("kiemel_ido", 0.9)
        cr = reteg(); cdr = ImageDraw.Draw(cr); d = ImageDraw.Draw(r)            # cr: a címke az alak ELŐTT (nem maszkolt)
        teljes = p.get("mod", "fent") == "teljes"
        x0, y0 = self.cellak[0][:2]; x1, y1 = self.cellak[-1][2:]
        ph = eo(lin(tt / 0.2))
        if teljes: d.rectangle((0, 0, W, H), fill=DZ.KEK + (int(250 * ph),))
        else: d.rounded_rectangle((x0 - 20, y0 - 20, x1 + 20, y1 + 20), 28, fill=DZ.KEK + (int(160 * ph),))
        kp = eo(lin((tt - ki_t) / 0.3)); lebeg = 6 * math.sin(tt * 2.0)
        for k, (cx0, cy0, cx1, cy1) in enumerate(self.cellak):
            pp = eo(lin((tt - 0.04 - k * 0.05) / 0.3))
            if pp <= 0 or k == self.kiemelt: continue
            c = reteg(); c.alpha_composite(self.spr[k], (round(cx0), round(cy0 + (1 - pp) * 70 + lebeg * (k % 2))))
            r.alpha_composite(atlatszo(c, pp * (1 - 0.5 * kp)))
        k = self.kiemelt; pp = eo(lin((tt - 0.04 - k * 0.05) / 0.3))
        if pp > 0:
            cx0, cy0, cx1, cy1 = self.cellak[k]; c = reteg(); cd = ImageDraw.Draw(c)
            c.alpha_composite(self.spr[k], (round(cx0), round(cy0 + (1 - pp) * 70)))
            if kp > 0: cd.rounded_rectangle((cx0 - 8, cy0 - 8, cx1 + 8, cy1 + 8), 20, outline=DZ.ARANY + (int(255 * kp),), width=10)
            c = atlatszo(c, pp)
            if kp > 0: c = arnyek(c, 16, int(170 * kp), (0, 10))
            r.alpha_composite(skala(c, 1 + 0.12 * eb(kp), (cx0 + cx1) / 2, (cy0 + cy1) / 2))
            if p.get("cimke") and kp > 0.5:
                cy_ = min(y1 + 80, 0.78 * H) if not teljes else cy1 + 70
                szoveg(cdr, ((cx0 + cx1) / 2 if not teljes else W * 0.45, cy_), p["cimke"], BEBAS(int(84 * eb(lin((tt - ki_t - 0.15) / 0.25)) + 1)), DZ.ARANY, 5, DZ.KEK)
        if not teljes: r = maszk_alatt(r, ctx.maszk(ctx.gi))
        r.alpha_composite(cr)
        return atlatszo(r, self.ki(t))

# ================================================================ M05 doodle-körvonal
def _ikon_pontok(nev):
    """Firka-ikonok vonallistái (egységnyi ~ ±70 px, középpont 0,0): [(pontok, szín-szerep, vastagság, kitöltés?)]."""
    if nev == "sziv":
        pts = [(70 * (16 * math.sin(a) ** 3) / 16, -70 * (13 * math.cos(a) - 5 * math.cos(2 * a) - 2 * math.cos(3 * a) - math.cos(4 * a)) / 16)
               for a in [k * math.pi / 24 for k in range(49)]]
        return [(pts, "feher", 8, False)]
    if nev == "csillag": return [(_csillag(0, 0, 72, 32), "arany", 7, True)]
    if nev == "szikra":
        return [([(0, -70), (14, -14), (70, 0), (14, 14), (0, 70), (-14, 14), (-70, 0), (-14, -14), (0, -70)], "arany", 6, True)]
    if nev == "kerdojel":
        iv = [(34 * math.cos(math.radians(a)), -30 + 34 * math.sin(math.radians(a))) for a in range(190, 420, 15)]
        return [(iv + [(4, 12), (2, 32)], "feher", 9, False), ([(2, 58), (2, 60)], "feher", 14, False)]
    if nev == "felkialto": return [([(0, -70), (0, 28)], "feher", 10, False), ([(0, 56), (0, 58)], "feher", 15, False)]
    if nev == "tuz":    # 2026-12-05 (MZB_26_12_10, a felhasználó: „a villámok mellett tűz és robbanás ikon is”): láng, sárga maggal
        ki = [(0, -78), (22, -40), (46, -52), (52, -6), (58, 30), (40, 62), (0, 76), (-40, 62), (-58, 30), (-50, -12), (-34, -36), (-22, -10), (-12, -50), (0, -78)]
        be = [(4, -24), (20, 8), (26, 38), (0, 58), (-24, 40), (-20, 12), (-8, 18), (4, -24)]
        return [(ki, "narancs", 6, True), (be, "sarga", 5, True)]
    if nev == "robbanas":   # 2026-12-05 (MZB_26_12_10): cakkos robbanás-csillag, vörös, sárga maggal
        ki = [((78 if j % 2 == 0 else 40) * math.cos(math.radians(j * 22.5 + 8)), (74 if j % 2 == 0 else 38) * math.sin(math.radians(j * 22.5 + 8))) for j in range(17)]
        be = [((44 if j % 2 == 0 else 22) * math.cos(math.radians(j * 30)), (42 if j % 2 == 0 else 21) * math.sin(math.radians(j * 30))) for j in range(13)]
        return [(ki, "voros", 6, True), (be, "sarga", 5, True)]
    if nev == "villam": return [([(14, -72), (-24, 6), (8, 6), (-14, 72)], "arany", 9, False)]
    if nev == "nyil_fel":   # 2026-12-06 (MZA_26_12_10, a felhasználó: „ne szívecske legyen, hanem felfelé növekvő nyíl”): emelkedő trendnyíl
        return [([(-66, 60), (-26, 14), (2, 34), (54, -38)], "arany", 10, False),
                ([(22, -46), (60, -46), (60, -8)], "arany", 10, False)]
    return [([(4 * a ** 0.85 * math.cos(a * 0.9), 4 * a ** 0.85 * math.sin(a * 0.9)) for a in np.linspace(0.3, 17, 40)], "feher", 7, False)]

class DoodleKorvonal(_Sajat):
    """M05 doodle boil (referencia: R3 14/17): vékony, kézzel rajzolt, kissé egyenetlen fehér körvonal SZOROSAN az alak
    körül (kockánként az RVM-maszk kontúrjából, `tav` px-szel kifelé, 8 fps-es remegéssel), a fej tetejétől két irányba
    rajzolódik ki; mellette 2–4 kis firka-ikon (arany csillag/szikra, fehér szív, kérdőjel…) a fej mellett-fölött, a fejet
    követve. A kontúr a maszkon KÍVÜL fut, az arcra nem kerül semmi; a platform alsó sávjánál (.80) véget ér.
    param: ikonok (alap ["szikra", "sziv", "csillag"]), tav (px, 14), szin ("feher"|"arany"), vastag (6),
           ikon_meret (1.0 ≈ 115 px), also (.80)."""
    rajzos = True   # 2026-11-09: rajz-arányba számít (felirat.py RAJZOS)
    kell_maszk = True
    hangok = [("03_grafika_rajz/filc_01.wav", 0.0, -19), ("03_grafika_rajz/csillogas_01.wav", 0.4, -21)]
    _SZ = {"voros": lambda: (226, 64, 76), "arany": lambda: DZ.ARANY, "feher": lambda: DZ.FEHER,
           "rozsa": lambda: (232, 118, 160), "sarga": lambda: (246, 226, 92), "narancs": lambda: (244, 132, 38)}
    # 2026-11-21 (MZA_26_11_26, a felhasználó a referencia [R3 14/17] alapján: „nem látszanak jól a háttérre, kevés, és
    # teljesen körbe kellene érnie a vonalnak”): "kreta": true → krétás, szemcsés vonal a kép aljáig (also 1,0), az ikonok
    # nagyobbak, SZÍNNEL KITÖLTVE (szív rózsaszín, villám/szikra/csillag sárga), mellettük apró sárga csillanás-vonások.
    # 2026-11-21 (a felhasználó): a krétás változat az ALAPÉRTELMEZETT; a régi vékony, sima vonal: "kreta": false.
    _KRETA_IKON = {"sziv": "rozsa", "villam": "sarga", "szikra": "sarga", "csillag": "sarga", "nyil_fel": "sarga"}
    _VILLAM_TELE = [(14, -78), (-34, 10), (-2, 10), (-16, 78), (36, -14), (4, -14), (14, -78)]
    @staticmethod
    def _kor(x, y, r_): return [(x + r_ * math.cos(a), y + r_ * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 17)]
    @classmethod
    def _tele(cls, nev):
        """2026-11-21 (a felhasználó: „legyen belső része, amit ki lehet tölteni, és legyenek színezve, nagyobbak”):
        a kérdőjel és a felkiáltójel krétás módban vastag, kitölthető formaként (1,35×), színes belsővel, fehér körvonallal."""
        k = 1.35
        if nev == "felkialto":
            idom = [[(-22, -80), (22, -80), (10, 32), (-10, 32), (-22, -80)], cls._kor(0, 62, 17)]; szin = "voros"
        else:   # kerdojel
            ki = [(50 * math.cos(math.radians(a)), -32 + 50 * math.sin(math.radians(a))) for a in range(180, 421, 12)]
            be = [(24 * math.cos(math.radians(a)), -32 + 24 * math.sin(math.radians(a))) for a in range(420, 179, -12)]
            idom = [ki + [(14, 34), (-10, 34), (-6, 8)] + be + [ki[0]], cls._kor(2, 62, 17)]; szin = "rozsa"
        return [([(x * k, y * k) for x, y in pts], szin, 6, True) for pts in idom]
    def elhelyez(self, ctx):
        super().elhelyez(ctx)
        p = self.p; m = 115 * p.get("ikon_meret", 2.0 if p.get("kreta", True) else 1.0)
        fejek = [ctx.fej(i) for i in range(int(self.t0 * ctx.fps), int(self.t1 * ctx.fps) + 1) if ctx.fej(i)]
        a = np.median(np.array(fejek), 0) if fejek else np.array([0.4, 0.28, 0.6, 0.46])
        self.fk = ((a[0] + a[2]) / 2 * W, (a[1] + a[3]) / 2 * H)                       # a fej medián-közepe (követéshez)
        arc = ((a[0] - 0.03) * W, (a[1] - 0.03) * H, (a[2] + 0.03) * W, (a[3] + 0.0) * H)
        self.ikonok = p.get("ikonok", ["szikra", "sziv", "csillag"])[:5]
        self.lerak = helyek(arc, len(self.ikonok), [(m, m)], p.get("szogek", [-35, -145, -60, 200, -15, 160]),
                            also=0.55, atfedes=0.0, skalak=(1.0, 0.85, 0.7))
        self._foglal([(cx - m / 2, cy - m / 2, cx + m / 2, cy + m / 2) for cx, cy, s in self.lerak])
    def doboz(self): return self.foglalt
    def _kontur(self, mk):
        """Az alak kontúrja (pixel), két ágban a fej tetejétől; None, ha nincs maszk."""
        if mk is None: return None
        k = 4; kicsi = cv2.resize(mk, (W // k, H // k), interpolation=cv2.INTER_AREA)
        b = (kicsi > 0.5).astype(np.uint8)
        if b.sum() < 50: return None
        rr = max(1, int(round(self.p.get("tav", 14) / k)))
        b = cv2.dilate(b, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * rr + 1, 2 * rr + 1)))
        b = cv2.morphologyEx(b, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7)))
        cs, _ = cv2.findContours(b, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
        if not cs: return None
        c = max(cs, key=cv2.contourArea)[:, 0, :].astype(np.float32) * k
        # egyenletes újramintavétel (~12 px) + körkörös simítás -> kézzel húzott, lágy vonal
        L = np.r_[0, np.cumsum(np.hypot(*np.diff(np.vstack([c, c[:1]]), axis=0).T))]
        cz = np.vstack([c, c[:1]]); u = np.arange(0, L[-1], 12.0)
        P = np.stack([np.interp(u, L, cz[:, 0]), np.interp(u, L, cz[:, 1])], 1)
        n = len(P); ker = 4
        P = np.stack([np.convolve(np.r_[P[-ker:, j], P[:, j], P[:ker, j]], np.ones(2 * ker + 1) / (2 * ker + 1), "valid") for j in (0, 1)], 1)[:n]
        also = self.p.get("also", 1.0 if self.p.get("kreta", True) else 0.80) * H
        ok = (P[:, 1] < min(also, H - 6)) & (P[:, 0] > 8) & (P[:, 0] < W - 8) & (P[:, 1] > 8)
        i0 = int(np.argmin(np.where(ok, P[:, 1], 1e9)))                            # a fej teteje
        agak = []
        for ir in (1, -1):
            ag = []; i = i0
            for _ in range(n):
                if not ok[i]: break
                ag.append((float(P[i, 0]), float(P[i, 1]))); i = (i + ir) % n
            agak.append(ag)
        return agak
    def rajzol(self, t, ctx):
        p = self.p; tt = t - self.t0; r = reteg(); d = ImageDraw.Draw(r); seed = int(self.t0 * 10)
        foszin = self._SZ.get(p.get("szin", "feher"), self._SZ["feher"])(); vast = p.get("vastag", 6)
        agak = self._kontur(ctx.maszk(ctx.gi))
        pp = eo(lin(tt / 0.6))
        if agak:
            for j, ag in enumerate(agak):
                if len(ag) < 2: continue
                q = _boil(ag, t, 2.6, seed + j)
                _vonal(d, q, pp, (0, 0, 0, 90), vast + 5)                              # halvány árnyék: világos égen is látsszon
                _vonal(d, q, pp, foszin + (255,), vast)
                q2 = _boil([(x + 4, y - 3) for x, y in ag], t, 3.6, seed + 10 + j)      # második, vékony „vázlat”-vonal
                _vonal(d, q2, lin((tt - 0.12) / 0.6), foszin + (170,), max(2, vast // 2))
        bx = [ctx.fej(i) for i in range(ctx.gi - 6, ctx.gi + 7) if ctx.fej(i)]
        ex, ey = ((float(np.median([(b[0] + b[2]) / 2 for b in bx])) * W - self.fk[0], float(np.median([(b[1] + b[3]) / 2 for b in bx])) * H - self.fk[1])
                  if bx else (0.0, 0.0))
        kreta = bool(p.get("kreta", True))
        if kreta and agak:                                                            # szemcsés krétatextúra a vonalon (8 fps-sel vált)
            a_ = np.array(r); rng = np.random.default_rng(seed + int(t * 8))
            zaj = rng.random((H // 3 + 1, W // 3 + 1)) > 0.33
            zaj = np.repeat(np.repeat(zaj, 3, 0), 3, 1)[:H, :W]
            a_[..., 3] = (a_[..., 3] * zaj).astype(np.uint8); r = Image.fromarray(a_); d = ImageDraw.Draw(r)
        for k, ((cx, cy, s), nev) in enumerate(zip(self.lerak, self.ikonok)):
            hm = 60 * s; cx = min(max(cx + ex, HATAR[0] + hm), HATAR[2] - hm); cy = min(max(cy + ey, HATAR[1] + hm), H * 0.80 - hm)
            if cy > 0.42 * H and cx > TILT_PX[2][0] - hm: cx = TILT_PX[2][0] - hm         # jobb oldali ikonsáv
            pk = lin((tt - 0.3 - k * 0.15) / 0.3)
            if pk <= 0: continue
            sk = s * p.get("ikon_meret", 2.0 if p.get("kreta", True) else 1.0) * 115 / 140 * (0.85 + 0.15 * eb(pk)); fo = math.radians(8 * math.sin(tt * 2.4 + k))
            ik_lista = _ikon_pontok(nev)
            if kreta and nev == "villam": ik_lista = [(self._VILLAM_TELE, "sarga", 6, True)]
            if kreta and nev in ("kerdojel", "felkialto"): ik_lista = self._tele(nev)
            if kreta: ik_lista = [(pts_, self._KRETA_IKON.get(nev, sz_), w_ + 3, tl_ or nev in self._KRETA_IKON) for pts_, sz_, w_, tl_ in ik_lista]
            if kreta and pk >= 1:                                                     # apró sárga csillanás-vonások az ikon mellett
                for j_ in range(3):
                    a2 = math.radians(-60 + 35 * j_ + 180 * (k % 2)); r0, r1 = 95 * sk, 125 * sk
                    _vonal(d, [(cx + r0 * math.cos(a2), cy + r0 * math.sin(a2)), (cx + r1 * math.cos(a2), cy + r1 * math.sin(a2))], 1, (0, 0, 0, 90), 11)
                    _vonal(d, [(cx + r0 * math.cos(a2), cy + r0 * math.sin(a2)), (cx + r1 * math.cos(a2), cy + r1 * math.sin(a2))], 1, self._SZ["sarga"]() + (255,), 6)
            for vi, (pts, szerep, w_, tolt) in enumerate(ik_lista):
                q = [(cx + sk * (x * math.cos(fo) - y * math.sin(fo)), cy + sk * (x * math.sin(fo) + y * math.cos(fo)) + 5 * math.sin(tt * 3 + k)) for x, y in pts]
                q = _boil(q, t, 1.8, seed + 20 + k * 5 + vi); sz = self._SZ[szerep]()
                if tolt and pk >= 1:
                    if kreta:                                                         # zsírkrétás, nem teljesen fedő kitöltés
                        tl = reteg(); ImageDraw.Draw(tl).polygon(q, fill=sz + (235,)); ta = np.array(tl)
                        ta[..., 3] = (ta[..., 3] * (np.random.default_rng(seed + k + int(t * 8)).random((H, W)) > 0.22)).astype(np.uint8)
                        r.alpha_composite(Image.fromarray(ta)); d = ImageDraw.Draw(r)
                    else: d.polygon(q, fill=sz + (255,))
                kv = DZ.FEHER if (kreta and tolt and nev != "villam") else sz
                _vonal(d, q, pk, (0, 0, 0, 90), int(w_ * sk) + 5); _vonal(d, q, pk, kv + (255,), max(3, int(w_ * sk)))
        return atlatszo(r, self.be(t, 0.1) * self.ki(t))

# ================================================================ M06 kártya-köteg / legyező
class KartyaKoteg(_Sajat):
    """M06 (referencia: R2 27–28 s): álló telefon/app-kártyák LEGYEZŐBEN: egymás után alulról beúsznak, az oldalsók
    hátul, befelé dőlve, a középső elöl, nagyobban; fölöttük apró címke-sor (`cimke`, pl. „— AZ ÉN APPOM · 2026”).
    elrendezes "koteg": a régi változat (oldalról becsúsznak és egymásra rakódnak).
    A helyét maga keresi a fej körül (közelin a fej alatt, a mellkas előtt / mellett); az arcra nem kerül.
    param: kartyak (assets/promo_kartya_<nev>.png rövid nevei) | kepek | cimek, szeles (kártya / W, alap .27),
           koz (.22), elrendezes ("legyezo"|"koteg"), cimke, oldal ("bal"|"jobb", csak köteg)."""
    hangok = []
    def hang_esemenyek(self):
        if "hangok" in self.p: return super().hang_esemenyek()
        nev = getattr(self, "id", "kartya_koteg"); koz = self.p.get("koz", 0.22)
        return sum([[{"fajl": "01_atmenetek/swipe_0%d.wav" % (1 + i % 3), "t": round(self.t0 + i * koz, 3), "db": -19, "elem": nev},
                     {"fajl": "02_ui_app/tap_02.wav", "t": round(self.t0 + i * koz + 0.3, 3), "db": -17, "elem": nev}]
                    for i in range(len(getattr(self, "spr", [])) or 3)], [])
    def elhelyez(self, ctx):
        super().elhelyez(ctx)
        p = self.p; self.legyezo = p.get("elrendezes", "legyezo") == "legyezo"
        kw = int(p.get("szeles", 0.27 if self.legyezo else 0.34) * W)
        src = ([(kep_betolt(f"promo_kartya_{n}.png", ctx), (p.get("cimek") or [""] * 99)[j]) for j, n in enumerate(p["kartyak"])]
               if p.get("kartyak") else _forras(self, ctx, 3))
        self.spr = []
        for i, (kep, cim) in enumerate(src):
            if kep is not None:
                im = kep.resize((kw, round(kep.height * kw / kep.width)), Image.LANCZOS)
                if self.legyezo:   # álló telefon-kártya: a kép egy sötét „telefon” kijelzőjén, felül címkével
                    ph = int(kw * 1.6); tel = helyorzo_kartya(str(cim), kw, ph, i)
                    k2 = lekerekit(kitolt(kep, kw - 24, min(ph - int(ph * 0.30), round(kep.height * (kw - 24) / kep.width))), 12)
                    tel.alpha_composite(k2, (12, ph - k2.height - 14)); im = tel
            else: im = helyorzo_kartya(cim, kw, int(kw * (1.6 if self.legyezo else 1.05)), i)
            self.spr.append(im)
        n = len(self.spr); kh = max(s.height for s in self.spr); arc = arc_px(self, ctx, 0.035)
        if self.legyezo:
            self.terit = kw * 0.62; tw, th = kw + 2 * self.terit * min(1, n - 1) + kw * 0.2, kh * 1.12 + 90
            szogek = [90, 125, 55, 200, -20]
        else:
            self.melyseg = (16, 26); tw, th = kw + self.melyseg[0] * (n - 1), kh + self.melyseg[1] * (n - 1)
            oldal = p.get("oldal") or ("bal" if arc[0] >= W * 0.86 - arc[2] else "jobb")
            szogek = [145, 200, 125, 160] if oldal == "bal" else [35, -20, 55, 20]
        h = helyek(arc, 1, [(tw, th)], szogek, also=0.80, skalak=(1.0, 0.9, 0.8, 0.7, 0.62, 0.55, 0.48))
        if not h: h = [(W * 0.45, H * 0.62, 0.45)]; print("  [!] kartya_koteg: nincs szabad hely, kis méret", flush=True)
        # 2026-11-28 (MZB_26_12_01): kézi hely/méret (`kozep` [x, y] normalizált, `skala`), ha az automatikus túl kicsi;
        # az arcot NEM ellenőrzi: állóképen nézd meg (a mellkas előtt, a fej alatt jó)
        if p.get("kozep") or p.get("skala"):
            kx, ky = p.get("kozep") or (h[0][0] / W, h[0][1] / H); h = [(kx * W, ky * H, float(p.get("skala", h[0][2])))]
        self.kozep = (h[0][0], h[0][1]); self.s = h[0][2]
        self.bal = self.kozep[0] < (arc[0] + arc[2]) / 2
        self._foglal([(self.kozep[0] - tw * self.s / 2, self.kozep[1] - th * self.s / 2, self.kozep[0] + tw * self.s / 2, self.kozep[1] + th * self.s / 2)])
        print(f"  kartya_koteg {getattr(self, 'id', '')}: {n} kártya ({'legyező' if self.legyezo else 'köteg'}), közép "
              f"({self.kozep[0] / W:.2f}, {self.kozep[1] / H:.2f}), skála {self.s:.2f}", flush=True)
    def _legyezo(self, t):
        tt = t - self.t0; koz = self.p.get("koz", 0.22); n = len(self.spr); s = self.s; cx0, cy0 = self.kozep
        r = reteg(); d = ImageDraw.Draw(r)
        # helyek: a középső (elöl) az utolsó; az oldalsók hátul, befelé dőlve
        if n == 1: helyk = [(0, 0, 1.0)]
        else:
            oldal = list(range(n - 1)); helyk = [None] * n
            for j, i in enumerate(oldal):
                ir = -1 if j % 2 == 0 else 1; lv = j // 2 + 1
                helyk[i] = (ir * self.terit * lv / max(1, (len(oldal) + 1) // 2), ir * 9 * lv, 0.86 ** lv)
            helyk[n - 1] = (0, 0, 1.0)
        rend = sorted(range(n), key=lambda i: helyk[i][2])                             # hátulról előre
        for i in rend:
            u = (tt - i * koz) / 0.4
            if u <= 0: continue
            ue = eo(lin(u)); ox, szog, sk = helyk[i]
            x = cx0 + ox * s * ue; y = cy0 + 40 * s + (1 - ue) * 160; ns = s * sk * (0.9 + 0.1 * eb(lin(u)))
            im = self.spr[i].resize((max(1, round(self.spr[i].width * ns)), max(1, round(self.spr[i].height * ns))), Image.LANCZOS)
            im = im.rotate(-szog * ue, resample=Image.BICUBIC, expand=True)
            c = reteg(); c.alpha_composite(im, (round(x - im.width / 2), round(y - im.height / 2)))
            r.alpha_composite(atlatszo(arnyek(c, 16, 150, (0, 12)), lin(u * 2)))
        if self.p.get("cimke"):
            pc = lin((tt - 0.15) / 0.3)
            if pc > 0:
                kh = max(sp.height for sp in self.spr) * s
                szoveg(d, (cx0, cy0 + 40 * s - kh / 2 - 45), self.p["cimke"], JOS(44), (240, 236, 226, int(255 * pc)), 4, DZ.KEK)
        return r
    def rajzol(self, t, ctx):
        if self.legyezo: return atlatszo(self._legyezo(t), self.ki(t))
        tt = t - self.t0; koz = self.p.get("koz", 0.32); n = len(self.spr); s = self.s; ir = -1 if self.bal else 1
        cx0, cy0 = self.kozep; r = reteg()
        megjelent = sum(1 for i in range(n) if tt - i * koz > 0)
        for i in range(n):
            u = (tt - i * koz) / 0.38
            if u <= 0: continue
            mely = max(0, megjelent - 1 - i)                                         # hány kártya van fölötte
            vx = cx0 - ir * self.melyseg[0] * s * mely * 0.9; vy = cy0 + self.melyseg[1] * s * ((n - 1) / 2) - self.melyseg[1] * s * mely
            vszog = (-4, 3, -2, 5, -3)[i % 5]; ue = eo(lin(u))
            x = vx + ir * (1 - ue) * (W * 0.75); y = vy + (1 - ue) * 80; szog = vszog + ir * (1 - ue) * -18
            leszall = lin((u - 1) / 0.4) if u > 1 else 0
            ns = s * (1 + 0.05 * (1 - abs(2 * leszall - 1)) * (u > 1))                 # kis „puffanás” lerakáskor
            im = self.spr[i].resize((max(1, round(self.spr[i].width * ns)), max(1, round(self.spr[i].height * ns))), Image.LANCZOS)
            if mely: im = self._sotetit(im, mely)
            im = im.rotate(szog, resample=Image.BICUBIC, expand=True)
            c = reteg(); c.alpha_composite(im, (round(x - im.width / 2), round(y - im.height / 2)))
            r.alpha_composite(arnyek(c, 16, 140, (0, 12)))
        return atlatszo(r, self.ki(t))
    @staticmethod
    def _sotetit(im, mely):
        a = np.array(im).astype(np.float32); a[..., :3] *= 1 - 0.13 * min(mely, 3); return Image.fromarray(a.clip(0, 255).astype(np.uint8))

# ================================================================ C02 zoom-átmenet (kép-elem)
class ZoomAtmenet(Elem):
    """C02 zoom-through cut (referencia: R3 09/17): a snitt végén gyors, gyorsuló ráközelítés erős zoom-elmosással
    (sugaras elkenődés), a vágás „beszippant”; ha a `kozep` az elemen belül van (a vágás fölé tett elem), a következő
    snitt ugyanígy elmosódva „kirobban” vissza. `kozep`: s az elem elejétől (alap = az elem vége), `ido` (.32) mindkét fél,
    `zoom` (2.2), `elmos` (az elkenés erőssége, 1.0). A középpont rögzített (a szakasz fej-mediánja)."""
    tipus = "kep"; hely = None
    hangok = []
    def doboz(self): return None
    def hang_esemenyek(self):
        if "hangok" in self.p: return super().hang_esemenyek()
        tc = self.t0 + self.p.get("kozep", self.t1 - self.t0); d = self.p.get("ido", 0.32)
        return [{"fajl": "01_atmenetek/whoosh_rovid_03.wav", "t": round(tc - d - 0.03, 3), "db": -14, "elem": getattr(self, "id", "zoom_atmenet")}]
    def elhelyez(self, ctx):
        super().elhelyez(ctx)
        fejek = [ctx.fej(i) for i in range(int(self.t0 * ctx.fps), int(self.t1 * ctx.fps)) if ctx.fej(i)]
        self.kozep = ((float(np.median([(f[0] + f[2]) / 2 for f in fejek])), float(np.median([(f[1] + f[3]) / 2 for f in fejek])))
                      if fejek else (0.5, 0.38))
    def _z(self, t):
        tc = self.t0 + self.p.get("kozep", self.t1 - self.t0); d = self.p.get("ido", 0.32); zm = self.p.get("zoom", 2.2)
        if t <= tc: u = lin((t - (tc - d)) / d); return 1 + (zm - 1) * u ** 2.2      # gyorsulva be
        u = lin((t - tc) / d); return 1 + (zm - 1) * (1 - u) ** 2.2                  # lassulva ki
    def atalakit(self, box, t):
        if not self.el(t) or box is None: return box
        z = self._z(t); cx, cy = self.kozep
        return (cx + (box[0] - cx) * z, cy + (box[1] - cy) * z, cx + (box[2] - cx) * z, cy + (box[3] - cy) * z)
    def kep(self, f, t, ctx):
        z = self._z(t)
        if z < 1.002: return f
        z_elo = self._z(t - 1.0 / ctx.fps); cx, cy = self.kozep[0] * W, self.kozep[1] * H
        dz = (z_elo - z) * 1.6 * self.p.get("elmos", 1.0)                               # az elkenés: a mozgás 1,6-szorosa
        n = 9 if abs(dz) > 0.01 else 1; acc = np.zeros_like(f)
        for k in range(n):
            zz = max(1.0, z + dz * (k / max(1, n - 1)))
            M = np.array([[zz, 0, cx * (1 - zz)], [0, zz, cy * (1 - zz)]], np.float32)
            acc += cv2.warpAffine(f, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        return acc / n

# ================================================================ C04 előtte/utána csúszka (kép-elem)
def _fako(f, er=1.0):
    """„Előtte” kinézet: szürkés, fakó, emelt feketék, kicsit hideg."""
    g = (f[..., 0] * 0.299 + f[..., 1] * 0.587 + f[..., 2] * 0.114)[..., None]
    k = g * 0.80 + f * 0.20; k = k * 0.80 + 32; k = k * np.array([0.97, 1.0, 1.05], np.float32)
    return f * (1 - er) + k * er
def _eleink(f, er=1.0):
    """„Utána” kinézet: telített, meleg, kontrasztos."""
    g = (f[..., 0] * 0.299 + f[..., 1] * 0.587 + f[..., 2] * 0.114)[..., None]
    k = g + (f - g) * 1.22; k = (k - 128) * 1.07 + 131; k = k * np.array([1.05, 1.01, 0.93], np.float32)
    return np.clip(f * (1 - er) + k * er, 0, 255)
def _moody(f, er=1.0):
    """„Moody” kinézet (R1 „make it moody”): lehúzott fények, sötétebb, kékes-zöldes árnyék, meleg csúcsfény."""
    g = (f[..., 0] * 0.299 + f[..., 1] * 0.587 + f[..., 2] * 0.114)[..., None]
    k = g + (f - g) * 0.80; k = (k - 128) * 1.18 + 100
    arny = np.clip(1 - g / 150, 0, 1); k = k + arny * np.array([-12, 0, 8], np.float32) + (1 - arny) * np.array([10, 4, -8], np.float32)
    return np.clip(f * (1 - er) + k * er, 0, 255)
LOOKOK = {"fako": _fako, "meleg": _eleink, "eleink": _eleink, "moody": _moody, "ff": lambda f, er=1.0: np.repeat(
    ((f[..., 0] * 0.299 + f[..., 1] * 0.587 + f[..., 2] * 0.114)[..., None] - 128) * 1.15 + 128, 3, 2) * er + f * (1 - er)}

def cimke_pill(d, x, y, s, f, hatter, szin, keret=None):
    """Lekerekített címke-pirula (pl. „ELŐTTE”), középre igazítva."""
    bb = f.getbbox(s); w = bb[2] - bb[0] + 44; h = bb[3] - bb[1] + 24
    d.rounded_rectangle((x - w / 2, y - h / 2, x + w / 2, y + h / 2), h / 2, fill=hatter, outline=keret, width=4 if keret else 0)
    szoveg(d, (x, y + 2), s, f, szin)

class ElotteUtana(Elem):
    """C04 before/after csúszka (referencia: R1 10–11 s, „the whole thing warms up”): enyhén DŐLT csúszka-vonal (kis kerek
    fogantyúval) végigsöpör a képen; mögötte az „utána” kinézet (meleg, telített), előtte még az „előtte” (fakó). Alapból
    végigmegy, a végén az egész kép „utána” (`veg` 0..1 megadásával ott megáll). A vonal az ALAK MÖGÖTT fut (alak-maszk),
    az arcon nem megy át (a referencián az arc előtt megy: itt az arcszabály erősebb); kis címkék a két felső sarokban.
    param: bal ("ELŐTTE"), jobb ("UTÁNA"), irany ("balra": jobbról balra söpör, „utána” jobbról nő | "jobbra"),
           veg (None = végig), ido (.9), dol (fok, 8), elotte_look ("fako"|"ff"), utana_look ("meleg"|"moody"), cimkek (true)."""
    tipus = "kep"; hely = None; kell_maszk = True
    hangok = [("01_atmenetek/swipe_02.wav", 0.0, -15)]
    def doboz(self):
        return (self.cy - 0.03, self.cy + 0.03) if hasattr(self, "cy") and self.p.get("cimkek", True) else None
    def elhelyez(self, ctx):
        super().elhelyez(ctx)
        arc = arc_px(self, ctx, 0.02)
        self.cy = self.p.get("cimke_y") or 0.145
        self.fy = min(0.74, arc[3] / H + 0.10)
    def _x(self, t):
        u = eo(lin((t - self.t0) / self.p.get("ido", 0.9))); veg = self.p.get("veg")
        x0, x1 = (1.12, -0.12 if veg is None else veg) if self.p.get("irany", "balra") == "balra" else (-0.12, 1.12 if veg is None else veg)
        return x0 + (x1 - x0) * u
    def kep(self, f, t, ctx):
        p = self.p; a = self.be(t, 0.12) * (eo(self.ki(t)) if self.t1 - t < KI else 1)
        xl = self._x(t) * W; tg = math.tan(math.radians(p.get("dol", 8))); balra = p.get("irany", "balra") == "balra"
        el = LOOKOK.get(p.get("elotte_look", "fako"), _fako)(f, a); ut = LOOKOK.get(p.get("utana_look", "meleg"), _eleink)(f, a)
        xs = np.arange(W, dtype=np.float32)[None, :]; ys = np.arange(H, dtype=np.float32)[:, None]
        vonal = xl + (ys - H / 2) * tg                                                   # a dőlt vonal x-e soronként
        bal = np.clip((vonal - xs) / 2 + 0.5, 0, 1)[..., None]                           # 1 = a vonaltól balra
        ki = el * bal + ut * (1 - bal) if balra else ut * bal + el * (1 - bal)
        r = reteg(); d = ImageDraw.Draw(r)
        pa, pb = (xl - H / 2 * tg, 0), (xl + H / 2 * tg, H)
        d.line((pa, pb), fill=(0, 0, 0, 70), width=10); d.line((pa, pb), fill=(255, 255, 255, 255), width=5)
        r = maszk_alatt(r, ctx.maszk(ctx.gi))
        r2 = reteg(); d2 = ImageDraw.Draw(r2); fy = self.fy * H; hx = xl + (fy - H / 2) * tg; R = 26
        d2.ellipse((hx - R, fy - R, hx + R, fy + R), fill=(255, 255, 255, 255), outline=(0, 0, 0, 60), width=2)
        for ir in (-1, 1):
            d2.polygon([(hx + ir * 17, fy), (hx + ir * 6, fy - 8), (hx + ir * 6, fy + 8)], fill=(60, 60, 66, 255))
        if p.get("cimkek", True):
            fb = BEBAS(46); cy = self.cy * H; lx = xl + (cy - H / 2) * tg
            bal_s, jobb_s = (p.get("bal", "ELŐTTE"), p.get("jobb", "UTÁNA"))
            if not balra: bal_s, jobb_s = jobb_s, bal_s
            bal_h, jobb_h = ((40, 40, 44, 215), (225, 225, 225)), (DZ.ARANY + (255,), DZ.KEK)
            if not balra: bal_h, jobb_h = jobb_h, bal_h
            # a referencia szerint kicsi címkék a két felső sarokban (amíg az adott oldal látszik)
            if lx > 120: cimke_pill(d2, 0.13 * W, cy, bal_s, fb, *bal_h)
            if lx < W * 0.84 - 60: cimke_pill(d2, 0.74 * W, cy, jobb_s, fb, *jobb_h)
        r.alpha_composite(arnyek(r2, 6, 110, (0, 4)))
        return ra_rak(ki, atlatszo(r, a * (1 - lin((abs(xl / W - 0.5) - 0.55) / 0.07))))

# ================================================================ C05 look-váltás (kép-elem)
class LookValtas(Elem):
    """C05 (referencia: R1 22–25 s, „make it moody” -> „the colors go dark”): opcionális parancssáv fent (`parancs`
    begépelődik, mint egy chat-mezőben), majd a `valtas` pillanatában egy vékony vízszintes fénycsík fentről lefelé
    végigsöpör, és mögötte a kép az új színvilágra vált (alap: fakó/normál -> moody vagy meleg). Opcionális `cimke` a fej
    fölött felpattan. `atmenet: "villanas"`: törlés helyett fehér villanás + kis rándulás. A végén KI s alatt visszaúszik.
    param: valtas (s, alap min(.8, hossz/3)), elotte ("normal"|"fako"|"ff"), utana ("moody"|"meleg"), parancs, cimke,
           atmenet ("torles"|"villanas"), torles_ido (.45)."""
    tipus = "kep"; hely = None
    hangok = []
    def hang_esemenyek(self):
        if "hangok" in self.p: return super().hang_esemenyek()
        tv = self.t0 + self._tv(); nev = getattr(self, "id", "look_valtas"); h = []
        if self.p.get("parancs"):
            h += [{"fajl": "02_ui_app/gepeles_billentyu_01.wav", "t": round(self.t0 + 0.05, 3), "db": -20, "elem": nev},
                  {"fajl": "02_ui_app/uzenet_kuldes_01.wav", "t": round(tv - 0.12, 3), "db": -18, "elem": nev}]
        h.append({"fajl": "01_atmenetek/whoosh_mely_01.wav" if self.p.get("atmenet", "torles") == "torles" else "01_atmenetek/impact_02.wav",
                  "t": round(tv, 3), "db": -16, "elem": nev})
        if self.p.get("cimke"): h.append({"fajl": "03_grafika_rajz/shimmer_01.wav", "t": round(tv + 0.3, 3), "db": -19, "elem": nev})
        return h
    def _tv(self): return self.p.get("valtas", min(0.8, (self.t1 - self.t0) / 3))
    def doboz(self):
        if not hasattr(self, "y_fent"): return None
        if self.p.get("cimke") or self.p.get("parancs"): return (0.12, self.y_fent + 0.05)
        return None
    def elhelyez(self, ctx):
        super().elhelyez(ctx)
        fejek = [ctx.fej(i) for i in range(int(self.t0 * ctx.fps), int(self.t1 * ctx.fps)) if ctx.fej(i)]
        self.kozep = ((float(np.median([(f[0] + f[2]) / 2 for f in fejek])), float(np.median([(f[1] + f[3]) / 2 for f in fejek])))
                      if fejek else (0.5, 0.38))
    def _z(self, t):
        if self.p.get("atmenet", "torles") != "villanas": return 1.0
        u = t - self.t0 - self._tv(); return 1 + 0.05 * (1 - eo(lin(u / 0.25))) if u >= 0 else 1.0
    def atalakit(self, box, t):
        if not self.el(t) or box is None: return box
        z = self._z(t); cx, cy = self.kozep
        return (cx + (box[0] - cx) * z, cy + (box[1] - cy) * z, cx + (box[2] - cx) * z, cy + (box[3] - cy) * z)
    def kep(self, f, t, ctx):
        p = self.p; tt = t - self.t0; tv = self._tv(); er = eo(self.ki(t)) if self.t1 - t < KI else 1.0
        elo = p.get("elotte", "normal"); elo_f = (lambda x, e=1.0: x) if elo == "normal" else LOOKOK.get(elo, _fako)
        uta_f = LOOKOK.get(p.get("utana", "moody"), _moody)
        torles = p.get("atmenet", "torles") == "torles"
        if tt < tv: ki = elo_f(f, self.be(t, 0.08))
        elif torles:
            u = eo(lin((tt - tv) / p.get("torles_ido", 0.45))); yw = u * (H + 40) - 20
            uj = uta_f(f, er)
            if u < 1:
                regi = elo_f(f, 1.0); ys = np.arange(H, dtype=np.float32)[:, None, None]
                m = np.clip((yw - ys) / 3 + 0.5, 0, 1); ki = uj * m + regi * (1 - m)
                cs = np.exp(-((ys - yw) / 3.0) ** 2) * 0.85 + np.exp(-((ys - yw) / 14.0) ** 2) * 0.25   # fénycsík + derengés
                ki = ki * (1 - cs) + 255 * cs
            else: ki = uj
        else:
            ki = uta_f(f, er); z = self._z(t)
            if z > 1.001:
                cx, cy = self.kozep[0] * W, self.kozep[1] * H
                ki = cv2.warpAffine(ki, np.array([[z, 0, cx * (1 - z)], [0, z, cy * (1 - z)]], np.float32), (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
            vi = p.get("villanas", 0.6) * (1 - lin((tt - tv) / 0.14))
            if vi > 0: ki = ki * (1 - vi) + 255 * vi
        r = reteg(); d = ImageDraw.Draw(r); van = False
        if p.get("parancs"):   # chat-parancssáv: begépelődik, a váltás után eltűnik
            pa = self.be(t, 0.2) * (1 - lin((tt - tv - 0.25) / 0.25))
            if pa > 0:
                van = True; y0 = max(0.125 * H, self.y_fent * H - 70); x0, x1 = 0.06 * W, 0.84 * W; hb = 118
                b = reteg(); bd = ImageDraw.Draw(b)
                bd.rounded_rectangle((x0, y0, x1, y0 + hb), 28, fill=(250, 248, 242, 245), outline=(215, 210, 200, 255), width=2)
                szoveg(bd, (x0 + 34, y0 + 30), self.p.get("sav_cimke", "PROMO"), JOS(24), (150, 145, 135), anchor="lm")
                s = p["parancs"]; n = int(len(s) * lin((tt - 0.1) / max(0.2, tv - 0.35)))
                szoveg(bd, (x0 + 34, y0 + 76), s[:n] + ("|" if n < len(s) and int(tt * 4) % 2 == 0 else ""), JOS(46), (30, 30, 36), anchor="lm")
                gx, gy = x1 - 52, y0 + hb / 2; bd.ellipse((gx - 28, gy - 28, gx + 28, gy + 28), fill=DZ.KEK + (255,))
                bd.line((gx, gy + 12, gx, gy - 12), fill=(255, 255, 255, 255), width=5); bd.line((gx - 10, gy - 2, gx, gy - 12, gx + 10, gy - 2), fill=(255, 255, 255, 255), width=5)
                r.alpha_composite(atlatszo(arnyek(b, 10, 90, (0, 6)), pa))
        if p.get("cimke") and tt >= tv:
            pc = lin((tt - tv - (0.3 if torles else 0.04)) / 0.3)
            if pc > 0:
                van = True; c = reteg(); cd = ImageDraw.Draw(c); y = self.y_fent * H
                m = 150; bb = ANTON(m).getbbox(p["cimke"], stroke_width=9); m = int(min(m, m * 0.80 * W / max(1, bb[2] - bb[0])))
                szoveg(cd, (W / 2, y), p["cimke"], ANTON(m), DZ.ARANY, 9, DZ.KEK)
                c = DZ.ragyogas(arnyek(c), (255, 215, 140), 28, 90)
                r.alpha_composite(atlatszo(skala(c, 1.4 - 0.4 * eb(pc), W / 2, y), lin(pc * 2) * er))
        return ra_rak(ki, r) if van else ki

# ================================================================ K05 felső PiP-kártya (kép-elem)
class FelsoPip(Elem):
    """K05 (referencia: R1 44–46 s): fekvő (16:9) videókártya a kép felső részén, alatta sötét felirat-panel (`cim` serif,
    `alcim` apró sor), mint egy lejátszó: a beszélő teljes képe közben LÁTSZIK alatta. A kártya tartalma a `fajl`
    (B-roll / képernyőfelvétel, a videómappából vagy a `_broll`-ból; `kezdet` s), és a kártya a fej FÖLÉ kicsinyedik
    (az arcra nem lóg). `fajl` nélkül, vagy ha a fej fölött nincs elég hely: a beszélő maga kerül a felső kártyába, alatta
    a saját elmosott, sötétített képe (a régi K05 viselkedés), a panellel.
    param: fajl, kezdet, cim, alcim, ablak (három pötty a panelen), skala, magas, fej_y (csak a saját módban)."""
    tipus = "kep"; hely = None
    hangok = [("01_atmenetek/swipe_01.wav", 0.0, -16)]
    def doboz(self): return getattr(self, "foglalt_", None)
    def elhelyez(self, ctx):
        super().elhelyez(ctx)
        p = self.p; fejek = [ctx.fej(i) for i in range(int(self.t0 * ctx.fps), int(self.t1 * ctx.fps)) if ctx.fej(i)]
        fx = float(np.median([(f[0] + f[2]) / 2 for f in fejek])) if fejek else 0.5
        fy = float(np.median([(f[1] + f[3]) / 2 for f in fejek])) if fejek else 0.38
        arc = arc_px(self, ctx, 0.02); y0 = 0.125 * H; panel = 120 if (p.get("cim") or p.get("alcim")) else 0
        self.panel = panel; self.kepek = None
        if p.get("fajl") and os.path.exists(p["fajl"]) and p.get("allo") and self._allo_hely(arc, fx, panel):
            return
        if p.get("fajl") and os.path.exists(p["fajl"]):
            hmax = arc[1] - y0 - panel - 10; w = min(0.88 * W, hmax * 16 / 9); hol = "a fej fölött"
            if w < 0.55 * W:   # közelin a fej fölött nincs hely: az áll ALÁ (mellkas elé), a platform alsó sávja fölé
                y0 = arc[3] + 0.01 * H; w = min(0.84 * W, (0.80 * H - y0 - panel) * 16 / 9); hol = "az áll alatt"
            if w >= 0.55 * W:
                h = w * 9 / 16; x0 = (W * 0.93 - w) / 2; self.kartya = (x0, y0, x0 + w, y0 + h); self.mod = "fajl"
                cap = cv2.VideoCapture(p["fajl"]); fps = cap.get(cv2.CAP_PROP_FPS) or 25
                cap.set(cv2.CAP_PROP_POS_MSEC, p.get("kezdet", 0) * 1000); self.kepek = []; self.bfps = fps
                for _ in range(int((self.t1 - self.t0 + 0.3) * fps) + 2):
                    ok, k = cap.read()
                    if not ok: break
                    self.kepek.append(np.asarray(kitolt(Image.fromarray(k[..., ::-1]), int(w), int(h)), np.uint8))
                cap.release()
                if not self.kepek: self.kepek = None
                self.foglalt_ = (y0 / H, (y0 + h + panel) / H)
                print(f"  felso_pip {getattr(self, 'id', '')}: fájl-kártya {w / W:.2f} W {hol}", flush=True); return
            print(f"  felso_pip {getattr(self, 'id', '')}: nincs hely a fájl-kártyának -> saját mód", flush=True)
            y0 = 0.125 * H
        self.mod = "sajat"
        x0, x1 = 0.06 * W, 0.94 * W; y1 = y0 + p.get("magas", 0.30) * H
        s = max(p.get("skala", 0.92), (x1 - x0) / W, (y1 - y0) / H)
        cx, cy = (x0 + x1) / 2, y0 + (y1 - y0) * p.get("fej_y", 0.46)
        tx = min(x0, max(x1 - s * W, cx - s * fx * W)); ty = min(y0, max(y1 - s * H, cy - s * fy * H))
        self.geo = (s, tx, ty); self.kartya = (x0, y0, x1, y1); self.foglalt_ = (y0 / H, (y1 + panel) / H)
    def _allo_hely(self, arc, fx, panel):
        """2026-11-26 (INTV_26_11_11): `"allo": true` = ÁLLÓ (9:16) B-roll-kártya a fej MELLETT, az arccal ellentétes oldalon,
        oldalról beúszva, arany kerettel (álló telefonos B-rollhoz: a fekvő vágás csak egy sávot hagyna belőle). `szeles`
        (alap .40 W), `y` (a kártya közepe, alap .44). Ha a fej mellett nincs legalább .26 W hely: a régi (fekvő) működés."""
        p = self.p; jobbra = fx < 0.5
        x_lo, x_hi = (arc[2] + 0.02 * W, 0.85 * W) if jobbra else (0.05 * W, arc[0] - 0.02 * W)
        w = min(p.get("szeles", 0.40) * W, x_hi - x_lo); h = w * 16 / 9
        if h > 0.66 * H - panel: h = 0.66 * H - panel; w = h * 9 / 16
        if w < 0.26 * W: return False
        x0 = x_lo if jobbra else x_hi - w
        y0 = min(max(0.13 * H, p.get("y", 0.44) * H - (h + panel) / 2), 0.80 * H - h - panel)
        self.kartya = (x0, y0, x0 + w, y0 + h); self.mod = "fajl"; self.allo_irany = 1 if jobbra else -1
        cap = cv2.VideoCapture(p["fajl"]); fps = cap.get(cv2.CAP_PROP_FPS) or 25
        cap.set(cv2.CAP_PROP_POS_MSEC, p.get("kezdet", 0) * 1000); self.kepek = []; self.bfps = fps
        for _ in range(int((self.t1 - self.t0 + 0.3) * fps) + 2):
            ok, k = cap.read()
            if not ok: break
            self.kepek.append(np.asarray(kitolt(Image.fromarray(k[..., ::-1]), int(w), int(h)), np.uint8))
        cap.release()
        if not self.kepek: return False
        self.foglalt_ = (y0 / H, (y0 + h + panel) / H)
        print(f"  felso_pip {getattr(self, 'id', '')}: ÁLLÓ kártya {w / W:.2f} W, {'jobb' if jobbra else 'bal'} oldalt", flush=True)
        return True
    def _p(self, t): return eo(self.be(t, 0.35)) * (eo(self.ki(t)) if self.t1 - t < KI else 1)
    def atalakit(self, box, t):
        if not self.el(t) or box is None or self.mod == "fajl": return box
        p = self._p(t); s, tx, ty = self.geo; s = 1 + (s - 1) * p; tx, ty = tx * p, ty * p
        return (box[0] * s + tx / W, box[1] * s + ty / H, box[2] * s + tx / W, box[3] * s + ty / H)
    def kep(self, f, t, ctx):
        p = self._p(t); x0, y0, x1, y1 = self.kartya
        if self.mod == "fajl":
            # a kártya a kép tetejéről lecsúszik és kinagyobbodik; a beszélő képe alatta változatlan
            ki = f; dy = -(1 - p) * 120; sk = 0.85 + 0.15 * p
            cx = (x0 + x1) / 2; w, h = (x1 - x0) * sk, (y1 - y0) * sk; X0, Y0 = cx - w / 2, y0 + dy
            if getattr(self, "allo_irany", 0):      # álló kártya: oldalról úszik be (a kép széle felől), függőlegesen a helyén
                X0 = cx - w / 2 + (1 - p) * 180 * self.allo_irany; Y0 = (y0 + y1) / 2 - h / 2
            i = min(len(self.kepek) - 1, int((t - self.t0) * self.bfps)) if self.kepek else 0
            tart = Image.fromarray(np.clip(self.kepek[i], 0, 255).astype(np.uint8)).resize((max(1, int(w)), max(1, int(h)))) if self.kepek else helyorzo_kartya("videó", int(w), int(h), 0, "thumb").convert("RGB")
            r = reteg(); r.alpha_composite(lekerekit(tart.convert("RGBA"), 22), (int(X0), int(Y0)))
            if getattr(self, "allo_irany", 0):
                ImageDraw.Draw(r).rounded_rectangle((X0, Y0, X0 + w, Y0 + h), 22, outline=DZ.ARANY + (255,), width=5)
            self._panel(r, X0, Y0 + h, X0 + w, sk)
            return ra_rak(ki, atlatszo(arnyek(r, 16, 140, (0, 10)), p))
        s, tx, ty = self.geo; s = 1 + (s - 1) * p; tx, ty = tx * p, ty * p
        x0, y0, x1, y1 = x0 * p, y0 * p, W + (x1 - W) * p, H + (y1 - H) * p
        hatter = cv2.resize(cv2.GaussianBlur(cv2.resize(f, (W // 4, H // 4)), (0, 0), 7), (W, H)) * (1 - 0.55 * p)
        kicsi = cv2.warpAffine(f, np.array([[s, 0, tx], [0, s, ty]], np.float32), (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        rr = int(32 * p)
        m = Image.new("L", (W, H), 0); ImageDraw.Draw(m).rounded_rectangle((x0, y0, x1, y1), rr, fill=255)
        m = np.asarray(m.filter(ImageFilter.GaussianBlur(1.2)), np.float32)[..., None] / 255
        ki = hatter * (1 - m) + kicsi * m
        if p > 0.05:
            r = reteg(); ImageDraw.Draw(r).rounded_rectangle((x0, y0, x1, y1), rr, outline=(255, 255, 255, int(200 * p)), width=3)
            self._panel(r, x0, y1, x1, 1.0, p)
            ki = ra_rak(ki, r)
        return ki
    def _panel(self, r, x0, y, x1, sk=1.0, a=1.0):
        """A kártya alatti sötét felirat-panel: serif cím + apró alsor (a referencia „How I edit videos…” sávja)."""
        if not self.panel: return
        d = ImageDraw.Draw(r); h = self.panel * sk
        d.rounded_rectangle((x0, y - 20, x1, y + h), 22, fill=DZ.KEK + (int(240 * a),))
        d.rectangle((x0, y - 20, x1, y + 4), fill=DZ.KEK + (int(240 * a),))
        tx = x0 + 34
        if self.p.get("ablak"):
            for k, sz in enumerate([(235, 95, 85), (240, 190, 70), (110, 200, 110)]):
                d.ellipse((x1 - 130 + k * 34, y + 22, x1 - 108 + k * 34, y + 44), fill=sz + (int(255 * a),))
        if self.p.get("cim"):
            f, sorok, mm = tordel(self.p["cim"], PLAY, x1 - x0 - (60 if getattr(self, "allo_irany", 0) else 200), int(52 * sk), 1, 24)
            szoveg(d, (tx, y + h * 0.36), sorok[0], f, DZ.FEHER + (int(255 * a),), anchor="lm")
        if self.p.get("alcim"):
            szoveg(d, (tx, y + h * 0.76), self.p["alcim"], JOS(int(30 * sk)), DZ.ARANY + (int(255 * a),), anchor="lm")

DZ.ELEMEK.update({"kepfal": Kepfal, "cikkfal": Cikkfal, "racs": Racs, "doodle_korvonal": DoodleKorvonal,
                  "kartya_koteg": KartyaKoteg, "zoom_atmenet": ZoomAtmenet, "elotte_utana": ElotteUtana,
                  "look_valtas": LookValtas, "felso_pip": FelsoPip})
