"""Szöveg mint grafika (katalógus B szakasz): T02, T03, T06–T12. 2026-11-09, 2. kör: a referenciák alapján átdolgozva.

A felirat.py minden `elemek_*.py` modult importál; ez a modul a végén a `diszitok.ELEMEK` szótárba regisztrál.
A márkaszínek (DZ.ARANY, DZ.KEK, DZ.FEHER, DZ.VOROS, DZ.KREM) futáskor állítódnak be (marka_beallit), ezért rajzoláskor
MINDIG `DZ.` előtaggal hivatkozunk rájuk (név szerinti import a régi, MZA-színeket fagyasztaná be).
Szabályok: az arcra semmi nem lóghat (a fej MÖGÖTTI elemeket az alak-maszk takarja ki), a platform-UI zónák szabadok
(fent 11%, lent 18%, jobb oldali ikonsor), az olvasandó szöveg nem kisebb a karaokénál (~100 px Bebas).

Referenciák (Videóvágás/_referenciak: R1 = tiktok_1, R2 = tiktok_2, R3 = tiktok_3); elemenként a docstringben, mit vettünk át.
Betűk: a skill `betuk` mappája + a Windows betűi (C:/Windows/Fonts): Bahnschrift (szögletes sans, R2), Times (magas serif,
R1 „HUGE/NEVER”), Georgia Pro Black / Rockwell Nova / Century Schoolbook / Bookman (ransom, R3). Mind ellenőrizve: van ő/ű
(a Bodoni-családban NINCS, ezért nem az). Ha egy Windows-betű hiányzik, a `betuk` mappa megfelelője a tartalék.
"""
import math, os, zlib
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFilter, ImageFont
import diszitok as DZ
from diszitok import (Elem, reteg, szoveg, arnyek, ragyogas, atlatszo, skala, eo, eb, lin, F,
                      ANTON, PLAY, JOS, KEZ, BEBAS, W, H, KI)

# ---------------------------------------------------------------- betűk
WINF = os.path.join(os.environ.get("WINDIR", "C:/Windows"), "Fonts")
_rc = {}
def RF(fajl, m, tartalek, tengely=None):
    """Windows-betű betöltése (gyorsítótárral); ha nincs meg, a `tartalek(m)` betű."""
    k = (fajl, m, tuple(tengely) if tengely else None)
    if k not in _rc:
        try:
            f = ImageFont.truetype(os.path.join(WINF, fajl), m)
            if tengely: f.set_variation_by_axes(list(tengely))
        except Exception:
            f = tartalek(m)
        _rc[k] = f
    return _rc[k]
MONT = lambda m, s=800: F("Montserrat-VF.ttf", m, s)                    # vastag, széles grotesk (R1 „A SINGLE”, R3 sorok)
BAHN = lambda m, sz=100: RF("bahnschrift.ttf", m, BEBAS, (700, sz))     # szögletes sans (R2 „MOTION”, számok, címkék)
MONO = lambda m: RF("consolab.ttf", m, BEBAS)                           # mono (R1 időkód)
TIMES = lambda m: RF("times.ttf", m, PLAY)                              # a magas serif alapja (R1 „HUGE”)


# ---------------------------------------------------------------- közös segédfüggvények
def _illeszt(font_fn, s, m, maxw, stroke=0, minm=60):
    """A legnagyobb betűméret (legfeljebb m), amellyel az `s` szöveg kifér `maxw` szélességben."""
    bb = font_fn(m).getbbox(s, stroke_width=stroke); w = bb[2] - bb[0]
    if w <= maxw: return m
    return max(minm, int(m * maxw / max(1, w)))

def _szel(font, s, stroke=0):
    bb = font.getbbox(s, stroke_width=stroke); return bb[2] - bb[0]

def _ritkit_szel(s, f, koz): return sum(f.getlength(c) for c in s) + koz * (len(s) - 1)

def _ritkit(d, xy, s, f, fill, koz=0, anchor="lm"):
    """Betűközzel (tracking) írt szöveg; anchor: lm (bal-közép) vagy mm (közép)."""
    x = xy[0] - (_ritkit_szel(s, f, koz) / 2 if anchor == "mm" else 0)
    for c in s:
        d.text((x, xy[1]), c, font=f, fill=fill, anchor="lm"); x += f.getlength(c) + koz

def _vag(r, doboz):
    """Az r réteg alfáját a (x0,y0,x1,y1) téglalapra vágja (kibújó / becsúszó szövegekhez)."""
    v = Image.new("L", (W, H), 0); ImageDraw.Draw(v).rectangle(doboz, fill=255)
    r.putalpha(Image.fromarray(np.minimum(np.array(r)[..., 3], np.array(v)))); return r

def _maszk(ctx):
    return ctx.maszk(ctx.gi) if ctx is not None else None

def _maszk_ala(r, ctx, mk=None):
    """A réteget az alak MÖGÉ teszi: ahol az RVM alak-maszk 1, ott a réteg nem látszik (a fej, a test előtte marad)."""
    mk = _maszk(ctx) if mk is None else mk
    if mk is None or r is None: return r
    arr = np.array(r); arr[..., 3] = (arr[..., 3].astype(np.float32) * (1 - mk)).astype(np.uint8)
    return Image.fromarray(arr)

def _kontraszt(hatter):
    """Világos háttéren sötét (márka-sötét), sötéten fehér betű."""
    vil = 0.299 * hatter[0] + 0.587 * hatter[1] + 0.114 * hatter[2]
    return DZ.KEK if vil > 150 else DZ.FEHER

def _tiltott_e(x0, y0, x1, y1):
    """Normalizált téglalap belelóg-e a platform-UI tiltott zónáiba."""
    return any(not (x1 <= a or x0 >= c or y1 <= b or y0 >= d) for a, b, c, d in DZ.TILTOTT)

def _elmos(r, s):
    return r.filter(ImageFilter.GaussianBlur(s)) if s > 0.5 else r

def _arc_doboz(el, ctx, tart=0.03):
    """A fej-doboz uniója az elem idejére (normalizált), kis ráhagyással."""
    fejek = [ctx.fej(i) for i in range(int(el.t0 * ctx.fps), int(el.t1 * ctx.fps) + 1) if ctx.fej(i)]
    if not fejek: return (0.3, 0.2, 0.7, 0.5)
    return (min(f[0] for f in fejek) - tart, min(f[1] for f in fejek) - tart, max(f[2] for f in fejek) + tart, max(f[3] for f in fejek) + tart)


class _MogottesSzoveg(Elem):
    """Közös alap a fej MÖGÖTTI óriás szöveghez (T02, T09): saját helyen (az ütközésmegoldó nem mozgatja, hiszen
    szándékosan a fej mögé kerül), az alak-maszk alá rajzolva. A szó függőlegesen úgy áll, hogy az alsó része a fej
    teteje mögé bújjon (R1 „NEVER”, R2 „04”: a sapka a betűk alsó harmadát takarja), felül ne lógjon a UI-sávba (11%)."""
    sajat_hely = True
    kell_maszk = True
    kiirja = False
    def _kozep_y(self, mag, takaras):
        if self.p.get("y") is not None: return H * self.p["y"]
        cy = H * self.fej_teto + mag * (self.p.get("takaras", takaras) - 0.5)   # a magasság `takaras` része a fejtető alatt
        return min(H * 0.70, max(cy, H * 0.125 + mag / 2))
    def doboz(self):            # a karaoke ne erre a sávra kerüljön
        return getattr(self, "_sav", (0.11, 0.34))


# ---------------------------------------------------------------- T02 óriás serif szó a fej mögött
class OriasSzo(_MogottesSzoveg):
    """T02 (R1 26–27 s „HUGE”, 38–40 s „NEVER”): óriás, MAGAS, ÁLLÓ (nem dőlt) serif nagybetűs szó, krémfehér, körvonal
    nélkül, a fej MÖGÖTT (az alak-maszk kitakarja; a fej a betűk alsó részét fedi). A betűk egyenként „gépelődnek” be:
    az új betű előbb halvány, elmosott „szellem”, aztán élesedik (R1: „NE” → „NEV” → „NEVER”).
    param: szoveg, meret (alap 330 px × 1,45 függőleges nyújtás; a képszélesség 90%-ára szűkül), szin ("krem"|"feher"|
           "arany"), betu_koz (s, alap: a szó ~0,45 s alatt íródik ki), y (normalizált középpont), takaras (a betűmagasság
           hányada a fej teteje alatt, alap .30)."""
    hangok = [("03_grafika_rajz/irogep_bill_01.wav", 0.0, -19), ("01_atmenetek/whoosh_mely_01.wav", -0.05, -20)]
    NYUJT = 1.45                # függőleges nyújtás: a Times így lesz magas, keskeny, „didone” jellegű, mint a referencia
    def _betuk(self):
        """A szó betűi külön-külön (alfa-kép, nyújtva) + x helyük; egyszer készül el."""
        if getattr(self, "_cache", None): return self._cache
        p = self.p; s = p.get("szoveg", "SZÓ").upper()
        m = p.get("meret", 330); f = TIMES(m); teljes = f.getlength(s)
        if teljes > W * 0.90: m = int(m * W * 0.90 / teljes); f = TIMES(m); teljes = f.getlength(s)
        asc, desc = f.getmetrics(); bh = asc + desc + 20
        betuk = []
        for i, c in enumerate(s):
            x = f.getlength(s[:i])                                    # a kerninget a részszó hossza adja
            im = Image.new("L", (int(f.getlength(c) + 40), bh), 0)
            ImageDraw.Draw(im).text((20, 10), c, font=f, fill=255)
            betuk.append((im.resize((im.width, int(im.height * self.NYUJT)), Image.LANCZOS), x - 20))
        hb = f.getbbox("H"); cap = (hb[3] - hb[1]) * self.NYUJT
        self._cache = (betuk, teljes, cap, (hb[1] + 10) * self.NYUJT)
        return self._cache
    def rajzol(self, t, ctx):
        p = self.p; tt = t - self.t0
        betuk, teljes, cap, cap_teto = self._betuk()
        cy = self._kozep_y(cap, 0.30); self._sav = ((cy - cap / 2) / H, (cy + cap / 2) / H)
        szin = {"feher": DZ.FEHER, "arany": DZ.ARANY}.get(p.get("szin"), DZ.KREM)
        n = len(betuk); bk = p.get("betu_koz", min(0.09, 0.45 / max(1, n)))
        r = reteg(); x0 = W / 2 - teljes / 2; y_teto = cy - cap / 2 - cap_teto
        for i, (al, bx) in enumerate(betuk):
            u = (tt - i * bk) / 0.16
            if u <= -0.6: continue
            a = 0.25 * (u + 0.6) / 0.6 if u < 0 else 0.25 + 0.75 * eo(u)       # előbb halvány „szellem”, aztán teljes
            b = Image.new("RGBA", al.size, szin + (0,)); b.putalpha(al)
            if u < 1: b = _elmos(b, 8 * (1 - lin(u)))
            r.alpha_composite(atlatszo(b, a), (int(x0 + bx), int(y_teto)))
        r = arnyek(r, 18, 70, (0, 6))
        r = atlatszo(skala(r, 1 + 0.02 * lin(tt / max(0.1, self.t1 - self.t0)), W / 2, cy), self.ki(t))
        return _maszk_ala(r, ctx)


# ---------------------------------------------------------------- T09 nagy szám a fej mögött
class NagySzam(_MogottesSzoveg):
    betoltes = staticmethod(lambda p: float(p.get("porges", 0.9)))   # olvasási idő: a szám a pörgés végén áll be
    """T09 (R2 2–7 s: „100%”, majd „01”…„05”): nagy, FEHÉR, szögletes sans szám (Bahnschrift), körvonal nélkül, a fej
    MÖGÖTT (a sapka a számjegyek alsó harmadát takarja); fölötte kis márkaszínű címke („EFFECTS APPLIED”).
    Kis tartománynál (≤ 12 lépés) LÉPTETVE vált (R2: 01 → 02 → …, minden váltás kis „ütéssel”), nagynál felpörög.
    param: tol, ig, porges (s, alap .9), utotag (pl. „%”), elotag, nulla (vezető nullák, pl. 2), lepes (kézi felülírás),
           cimke (a fölötte lévő címke, opcionális), meret (alap 400), szin ("feher"|"arany"|"krem"), y, takaras (.22)."""
    def __init__(self, t0, t1, **p):
        super().__init__(t0, t1, **p)
        tol, ig = int(p.get("tol", 0)), int(p.get("ig", 100)); porg = p.get("porges", 0.9)
        self.lepes = p.get("lepes", abs(ig - tol) <= 12)
        if "hangok" not in p:
            if self.lepes:
                n = abs(ig - tol); k = porg / max(1, n)
                self.hangok = [("02_ui_app/tap_01.wav", i * k, -16) for i in range(n + 1)]
            else:
                self.hangok = [("02_ui_app/pop_03.wav", 0.0, -15), ("02_ui_app/szamlalo_kattogas_03.wav", 0.05, -15),
                               ("03_grafika_rajz/csillogas_01.wav", porg, -14)]
    def _sz(self, v):
        p = self.p; n = int(p.get("nulla", 0))
        return p.get("elotag", "") + (str(v).zfill(n) if n else f"{v:,}".replace(",", " ")) + p.get("utotag", "")
    def rajzol(self, t, ctx):
        p = self.p; tt = t - self.t0; tol, ig = int(p.get("tol", 0)), int(p.get("ig", 100)); porg = p.get("porges", 0.9)
        if self.lepes:
            n = abs(ig - tol); k = porg / max(1, n); i = min(n, int(max(0, tt) / k))
            ert = tol + (i if ig >= tol else -i); utes = 1 - lin((tt - i * k) / 0.12) if i > 0 else 0
        else:
            ert = int(round(tol + (ig - tol) * eo(lin(tt / porg)))); utes = 0
        veg = max((self._sz(tol), self._sz(ig)), key=len)
        m = _illeszt(BAHN, veg, p.get("meret", 400), W * 0.80)
        bb = BAHN(m).getbbox("0", anchor="mm"); mag = bb[3] - bb[1]
        cy = self._kozep_y(mag, 0.22)                           # R2: a sapka a számjegyek alsó negyedét takarja
        if p.get("cimke"): cy = max(cy, H * 0.125 + mag / 2 + 120)           # a címke is férjen a UI-sáv alá
        self._sav = ((cy - mag / 2 - (120 if p.get("cimke") else 0)) / H, (cy + mag / 2) / H)
        szin = {"arany": DZ.ARANY, "krem": DZ.KREM}.get(p.get("szin"), DZ.FEHER)
        r = reteg(); szoveg(ImageDraw.Draw(r), (W / 2, cy), self._sz(ert), BAHN(m), szin)
        r = skala(arnyek(r, 14, 70, (0, 6)), 1 + 0.06 * utes, W / 2, cy)
        if p.get("cimke"):         # kis címke a szám fölött (márka-kiemelés háttér, ritkított szögletes betű)
            c = reteg(); cd = ImageDraw.Draw(c); f = BAHN(70, 75); s = p["cimke"].upper()
            cw = _ritkit_szel(s, f, 6) + 44; cyc = cy - mag / 2 - 70
            cd.rounded_rectangle((W / 2 - cw / 2, cyc - 42, W / 2 + cw / 2, cyc + 42), 8, fill=DZ.ARANY + (255,))
            _ritkit(cd, (W / 2, cyc + 2), s, f, _kontraszt(DZ.ARANY), 6, "mm")
            r.alpha_composite(atlatszo(c, eo(lin((tt - 0.15) / 0.2))))
        be = eo(lin(tt / 0.3)); r = skala(_elmos(r, 10 * (1 - be)), 1.12 - 0.12 * be, W / 2, cy)
        return _maszk_ala(atlatszo(r, lin(tt / 0.2) * self.ki(t)), ctx)


# ---------------------------------------------------------------- T03 szókártyák színes háttéren
class SzoKartya(Elem):
    """T03 (R1 0–2 s: „A SINGLE / SECOND”, „OF THIS VIDEO.”): a beszélő MÖGÖTTI hátteret egyszínű márkaszín váltja (az
    alak-maszk szerint: a beszélő elöl marad), és felül, balra zárva, vastag, széles grotesk nagybetűkkel szóról szóra
    ÉPÜL a mondat (minden szó a sora alól „bukkan fel”), alatta kis futó időkód. Új kártyánál a szöveg kicserélődik.
    param: kartyak (lista a listában: [["EGY","HATALMAS"],["SZÍVÁS"]]) vagy szavak (egy lista = egy kártya),
           koz (s; szám, vagy lista: minden szó kezdete t0-tól, a kártyákon át folyamatosan), hatter ("sotet"|"arany"|
           "krem"|"voros"), meret (alap 170), idokod (alap True). Kiírja, ami elhangzik (a karaoke ilyenkor elmarad)."""
    sajat_hely = True
    kell_maszk = True
    kiirja = True
    hely = "teljes"
    def __init__(self, t0, t1, **p):
        super().__init__(t0, t1, **p)
        k = p.get("kartyak") or [p.get("szavak", ["SZÓ"])]
        self.kartyak = [[s.upper() for s in kk] for kk in k]
        n = sum(len(kk) for kk in self.kartyak); kz = p.get("koz", 0.3)
        self.idok = list(kz)[:n] if isinstance(kz, (list, tuple)) else [i * kz for i in range(n)]
        while len(self.idok) < n: self.idok.append(self.idok[-1] + 0.3)
        if "hangok" not in p:
            self.hangok = [("01_atmenetek/whoosh_rovid_03.wav", 0.0, -18)] + [("02_ui_app/tap_01.wav", o, -17) for o in self.idok[1:]]
    def doboz(self): return (0.11, 0.45)
    def rajzol(self, t, ctx):
        p = self.p; tt = t - self.t0
        hat = {"arany": DZ.ARANY, "krem": DZ.KREM, "voros": DZ.VOROS}.get(p.get("hatter"), DZ.KEK)
        bsz = DZ.KREM if hat == DZ.KEK else _kontraszt(hat)
        kk, ind = 0, 0                                   # melyik kártya él
        for ki_, kart in enumerate(self.kartyak):
            if tt >= self.idok[ind] - 1e-6: kk = ki_
            ind += len(kart)
        elso = sum(len(k_) for k_ in self.kartyak[:kk]); szavak = self.kartyak[kk]
        m = p.get("meret", 170); f = MONT(m, 900)
        while max(_ritkit_szel(s, f, -0.045 * m) for s in szavak) > W * 0.86 and m > 100: m -= 8; f = MONT(m, 900)
        tr = lambda f: -0.045 * f.size                            # R1: szoros betűköz (tömör, nagy szavak)
        def tordel(f):                                           # balra zárt sortörés
            sorok, akt, sz = [], [], 0; ws = f.getlength(" ") * 0.8
            for s in szavak:
                w = _ritkit_szel(s, f, tr(f))
                if akt and sz + ws + w > W * 0.86: sorok.append(akt); akt, sz = [], 0
                akt.append(s); sz += (ws if len(akt) > 1 else 0) + w
            if akt: sorok.append(akt)
            return sorok
        sorok = tordel(f)
        # a referenciában a felépülő szöveg nagy, és a fej FÖLÖTT áll (legfeljebb az utolsó sor alját takarja a fej):
        # ha nem fér, kisebb betű, de legalább 140 px (a beszélő úgyis ELŐTTE van, az alak-maszk szerint)
        hely_ = (getattr(self, "fej_teto", 0.3) - 0.13) * H + m * 0.3
        while m > 140 and len(sorok) * m * 0.92 > hely_: m -= 8; f = MONT(m, 900); sorok = tordel(f); hely_ = (getattr(self, "fej_teto", 0.3) - 0.13) * H + m * 0.3
        ws = f.getlength(" ") * 0.8
        sm = int(m * 0.92); x0 = W * 0.07; y0 = H * 0.13 + m * 0.5
        szr = reteg(); sd = ImageDraw.Draw(szr); j = 0
        for si, sor in enumerate(sorok):
            x = x0; y = y0 + si * sm
            for s in sor:
                u = tt - self.idok[elso + j]; j += 1; w = _ritkit_szel(s, f, tr(f))
                if u >= 0:
                    fel = eo(lin(u / 0.14))                  # a szó a sora alól bukkan fel
                    l = reteg(); _ritkit(ImageDraw.Draw(l), (x, y + (1 - fel) * m * 0.9), s, f, bsz, tr(f))
                    szr.alpha_composite(_vag(l, (x - 10, y - m * 0.62, x + w + 10, y + m * 0.5)))
                x += w + ws
        if p.get("idokod", True):     # kis futó időkód a szöveg alatt (R1: „00:00:01:09”, a kocka-szám kiemelve)
            fr = int(t * 30) % 30; s1 = f"00:00:{int(t) % 60:02d}:"; fm = MONO(62)
            yk = y0 + (len(sorok) - 1) * sm + m * 0.5 + 60
            sd.text((x0 + 6, yk), s1, font=fm, fill=bsz + (160,), anchor="lm")
            sd.text((x0 + 6 + fm.getlength(s1), yk), f"{fr:02d}", font=fm, fill=DZ.ARANY, anchor="lm")
        alap = Image.new("RGBA", (W, H), hat + (255,)); alap.alpha_composite(szr)
        a = lin(tt / 0.08) * lin((self.t1 - t) / 0.12)          # a referencia vágással vált: csak rövid átúsztatás
        return _maszk_ala(atlatszo(alap, a), ctx)               # a beszélő a lap ELŐTT marad


# ---------------------------------------------------------------- T06 vegyes betűs címke sötét dobozban
class CimkeDoboz(Elem):
    """T06 (R1 41–43 s: „BIGGER” / „captions.”, „THAT'S JUST ONE MORE” / „sentence.”): KÉT KÜLÖN, szorosan a szövegre
    szabott doboz egymás alatt, lépcsőzetesen: az első (vastag, széles grotesk nagybetű, krémfehér) sötét dobozban, balra;
    a második (dőlt serif, márka-kiemelés színnel) alatta, jobbra tolva, kicsit rálógva. Nincs forgatás. Az első doboz
    pattan be, a második később (R1: 41,0 s csak „BIGGER”, 41,7 s jön a „captions.”).
    param: elso, masodik, masodik_doboz ("sotet"|"vilagos": krém doboz sötét betűvel, mint a „sentence.”),
           meret (alap 130), kesleltet (s, alap .3), y (normalizált)."""
    min_skala = 0.85
    def __init__(self, t0, t1, **p):
        super().__init__(t0, t1, **p)
        if "hangok" not in p: self.hangok = [("02_ui_app/pop_03.wav", 0.0, -16), ("02_ui_app/pop_02.wav", p.get("kesleltet", 0.3), -16)]
    def rajzol(self, t, ctx):
        p = self.p; tt = t - self.t0
        e1 = p.get("elso", "").upper(); e2 = p.get("masodik", ""); m = p.get("meret", 130)
        f1 = MONT(_illeszt(lambda q: MONT(q, 900), e1, m, W * 0.70), 900); f2 = PLAY(_illeszt(PLAY, e2, int(m * 1.15), W * 0.66))
        px, py = 30, 16
        b1 = f1.getbbox(e1, anchor="ls"); b2 = f2.getbbox(e2, anchor="ls")
        w1, h1 = b1[2] - b1[0] + 2 * px, b1[3] - b1[1] + 2 * py
        w2, h2 = b2[2] - b2[0] + 2 * px, b2[3] - b2[1] + 2 * py
        ossz_w = max(w1, w1 * 0.35 + w2); x_bal = W / 2 - ossz_w / 2
        cy = H * p.get("y", self.y_fent); y1 = cy - (h1 + h2 - 14) / 2; y2 = y1 + h1 - 14
        vil = p.get("masodik_doboz") == "vilagos"
        r = reteg()
        for i, (x, y, w, h, s, f, bb, dsz, bsz) in enumerate([
                (x_bal, y1, w1, h1, e1, f1, b1, DZ.KEK, DZ.KREM),
                (x_bal + ossz_w - w2, y2, w2, h2, e2, f2, b2, DZ.KREM if vil else DZ.KEK, DZ.KEK if vil else DZ.ARANY)]):
            u = eb(lin((tt - i * p.get("kesleltet", 0.3)) / 0.25), 2.2)
            if u <= 0 or not s: continue
            l = reteg(); ld = ImageDraw.Draw(l)
            ld.rounded_rectangle((x, y, x + w, y + h), 10, fill=dsz + (245,))
            ld.text((x + px - bb[0], y + py - bb[1]), s, font=f, fill=bsz, anchor="ls")
            r.alpha_composite(skala(atlatszo(l, lin(u * 2)), 0.8 + 0.2 * u, x + w / 2, y + h / 2))
        r = arnyek(r, 12, 120); k = self.ki(t)
        return atlatszo(skala(r, 0.94 + 0.06 * k, W / 2, cy), k)


# ---------------------------------------------------------------- T07 címke-pill
class Pill(Elem):
    """T07 (R2 7 s: „ZOOM 120%” → „ZOOM 100%”): kicsi, alig lekerekített, márkaszínű címke ritkított, szögletes
    nagybetűkkel, a beszélő VÁLLA mellett (a fej-doboz alsó sarkánál, a szabadabb oldalon), vonal nélkül; az értéke
    élőben változhat (szam_tol → szam_ig). Belépés: a címke balról kihúzódik, a betűk gyorsan begépelődnek; enyhén lebeg.
    param: szoveg, szam_tol, szam_ig, utotag (pl. „%”), oldal ("bal"|"jobb"), px, py (kézi középpont, normalizált),
           x, y + vonal=True (opcionális mutatóvonal), meret (alap 92: a karaoke-szabály miatt nem kisebb).
    Saját helyen van, az elhelyezést maga ellenőrzi (arc, platform-UI)."""
    sajat_hely = True
    hely = "oldal"
    hangok = [("02_ui_app/kattintas_02.wav", 0.0, -16), ("02_ui_app/gepeles_billentyu_02.wav", 0.08, -22)]
    def _szoveg(self, tt):
        p = self.p; s = p.get("szoveg", "ZOOM").upper()
        if p.get("szam_ig") is not None:
            a, b = p.get("szam_tol", p["szam_ig"]), p["szam_ig"]
            s = f"{s} {int(round(a + (b - a) * eo(lin((tt - 0.4) / 0.6))))}{p.get('utotag', '')}".strip()
        return s
    def _meret(self):
        p = self.p; f = BAHN(p.get("meret", 92), 75); koz = 8; s = p.get("szoveg", "ZOOM").upper()
        if p.get("szam_ig") is not None:   # a leghosszabb érték szerint méretezve, hogy ne ugráljon
            s = f"{s} {max(abs(p.get('szam_tol', 0)), abs(p['szam_ig']))}{p.get('utotag', '')}".strip()
        return f, koz, _ritkit_szel(s, f, koz) + 56, p.get("meret", 92) + 34
    def elhelyez(self, ctx):
        super().elhelyez(ctx)
        p = self.p; f, koz, pw, ph = self._meret(); pw /= W; ph /= H
        arc = _arc_doboz(self, ctx)
        if p.get("px") is not None:
            self.pill = (p["px"], p.get("py", 0.6))
        else:
            pref = p.get("oldal") or ("bal" if self.fej_x >= 0.5 else "jobb")
            jel = []
            for old in (pref, "jobb" if pref == "bal" else "bal"):
                for dy in (0.03, 0.0, 0.07, -0.04, 0.11):
                    cy = arc[3] + dy
                    jel.append((arc[0] - pw / 2 - 0.01 if old == "bal" else arc[2] + pw / 2 + 0.01, cy))
            # tartalék: a fej alatt, a mellkas előtt, a képen belülre szorítva (keskeny képen a váll mellé nem fér)
            for dy in (0.05, 0.09, 0.13):
                for cx in (self.fej_x - 0.18, self.fej_x + 0.18, self.fej_x):
                    jel.append((min(max(cx, 0.04 + pw / 2), 0.96 - pw / 2), arc[3] + dy))
            self.pill = (min(max(jel[0][0], 0.04 + pw / 2), 0.96 - pw / 2), jel[0][1])
            for cx, cy in jel:
                b = (cx - pw / 2, cy - ph / 2, cx + pw / 2, cy + ph / 2)
                if b[0] < 0.03 or b[2] > 0.97 or _tiltott_e(*b): continue
                if not (b[2] <= arc[0] or b[0] >= arc[2] or b[3] <= arc[1] or b[1] >= arc[3]): continue
                self.pill = (cx, cy); break
        self.foglalt = (self.pill[1] - ph, self.pill[1] + ph)
    def rajzol(self, t, ctx):
        p = self.p; tt = t - self.t0
        if not hasattr(self, "pill"): self.elhelyez(ctx)
        f, koz, pw, ph = self._meret()
        px, py = self.pill[0] * W, self.pill[1] * H + 4 * math.sin(tt * 2.6)
        s = self._szoveg(tt); r = reteg(); d = ImageDraw.Draw(r)
        if p.get("vonal") and p.get("x") is not None:
            tx, ty = p["x"] * W, p.get("y", 0.6) * H; pv = eo(lin((tt - 0.1) / 0.25))
            d.line((px, py, px + (tx - px) * pv, py + (ty - py) * pv), fill=DZ.ARANY, width=6)
            if pv > 0.95: d.ellipse((tx - 12, ty - 12, tx + 12, ty + 12), fill=DZ.ARANY)
        ny = eo(lin(tt / 0.18)) * eo(self.ki(t))                 # kihúzódás balról / visszahúzódás
        if ny <= 0: return None
        x0 = px - pw / 2
        d.rounded_rectangle((x0, py - ph / 2, x0 + pw * ny, py + ph / 2), 8, fill=DZ.ARANY + (255,))
        n = int(len(s) * lin((tt - 0.1) / 0.25))                  # begépelés
        if n > 0:
            sz = reteg(); _ritkit(ImageDraw.Draw(sz), (x0 + 28, py + 3), s[:n], f, _kontraszt(DZ.ARANY), koz)
            r.alpha_composite(_vag(sz, (x0, 0, x0 + pw * ny, H)))
        return arnyek(r, 8, 90, (0, 4))


# ---------------------------------------------------------------- T08 blokk-címke
class BlokkCimke(Elem):
    """T08 (R2 9 s: „MOTION” / „GRAPHICS”): két egymás alatti blokk: felül szögletes, vastag nagybetű (Bahnschrift) fehéren,
    sötét, lekerekített dobozban; alatta a második sor márkaszínű dobozban. Az első sor betűi egyenként, elforgatva
    „esnek” a helyükre; a második sor szövege a doboza aljából csúszik fel. Mögöttük vonalas díszek (ív, karika,
    háromszög) rajzolódnak ki. Nincs forgatás, a fej fölött áll.
    param: szoveg (1. sor), alsor (2. sor, opcionális), kesleltet (s, a 2. sor késleltetése), meret (alap 175), diszek (alap True), y (normalizált)."""
    hangok = [("01_atmenetek/whoosh_rovid_03.wav", 0.0, -18), ("02_ui_app/pop_03.wav", 0.25, -17), ("01_atmenetek/swipe_01.wav", 0.4, -18)]
    min_skala = 0.8
    def rajzol(self, t, ctx):
        p = self.p; tt = t - self.t0
        s1 = p.get("szoveg", "CÍM").upper(); s2 = (p.get("alsor") or "").upper()
        m1 = _illeszt(BAHN, s1, p.get("meret", 175), W * 0.74); f1 = BAHN(m1)
        f2 = BAHN(_illeszt(BAHN, s2, int(m1 * 0.72), W * 0.74)) if s2 else None
        w1 = _szel(f1, s1) + 70; h1 = int(m1 * 0.98)
        w2 = (_szel(f2, s2) + 70) if s2 else 0; h2 = int(f2.size * 1.0) if s2 else 0
        cx = W / 2; cy = H * p.get("y", self.y_fent); ossz = h1 + (h2 + 8 if s2 else 0)
        y1 = cy - ossz / 2; y2 = y1 + h1 + 8
        r = reteg(); d = ImageDraw.Draw(r)
        if p.get("diszek", True):     # vonalas díszek a blokk mögött (R2: ív, karika, háromszög)
            u = eo(lin((tt - 0.05) / 0.45)); sz = DZ.VOROS
            if u > 0.02:
                d.line([(cx - w1 * 0.22 + 170 * math.cos(math.radians(a)), y1 - 20 + 120 * math.sin(math.radians(a)))
                        for a in np.linspace(195, 195 + 200 * u, 24)], fill=sz, width=12, joint="curve")
            k = eb(lin((tt - 0.2) / 0.3))
            if k > 0:
                rx, ry = cx - w1 * 0.50, y1 + h1 + 10
                d.ellipse((rx - 28 * k, ry - 28 * k, rx + 28 * k, ry + 28 * k), outline=sz, width=9)
                tx, ty = cx + w1 * 0.44, y1 - 22
                d.polygon([(tx, ty - 32 * k), (tx + 28 * k, ty + 20 * k), (tx - 28 * k, ty + 20 * k)], outline=sz, width=8)
        bu = eb(lin(tt / 0.2), 2.0)                   # 1. sor: a doboz felpattan, a betűk egyenként esnek a helyükre
        if bu > 0:
            b = reteg(); ImageDraw.Draw(b).rounded_rectangle((cx - w1 / 2, y1, cx + w1 / 2, y1 + h1), 16, fill=DZ.KEK + (250,))
            r.alpha_composite(skala(b, 0.6 + 0.4 * bu, cx, y1 + h1 / 2))
            x = cx - (w1 - 70) / 2; rng = np.random.default_rng(zlib.crc32(s1.encode("utf-8")))
            for i, c in enumerate(s1):
                cw = f1.getlength(c); u = eo(lin((tt - 0.08 - i * 0.04) / 0.22)); fok = rng.uniform(-25, 25)
                if u > 0 and c.strip():
                    li = Image.new("RGBA", (int(cw + 60), int(m1 * 1.6)), (0, 0, 0, 0))
                    ImageDraw.Draw(li).text((li.width / 2, li.height / 2), c, font=f1, fill=DZ.FEHER, anchor="mm")
                    li = li.rotate(fok * (1 - u), resample=Image.BICUBIC)
                    r.alpha_composite(atlatszo(li, lin(u * 2)), (int(x + cw / 2 - li.width / 2), int(y1 + h1 / 2 + 4 - li.height / 2 - 50 * (1 - u))))
                x += cw
        if s2:                                         # 2. sor: a márkaszínű doboz lenyílik, a szöveg alulról csúszik fel
            tt = tt - float(p.get("kesleltet", 0))     # 2026-12-05 (MZA_26_12_08): a 2. sor csak a kimondásakor jön
            u2 = eo(lin((tt - 0.3) / 0.22))
            if u2 > 0:
                b = reteg(); ImageDraw.Draw(b).rounded_rectangle((cx - w2 / 2, y2, cx + w2 / 2, y2 + h2 * u2), 12, fill=DZ.ARANY + (255,))
                r.alpha_composite(b)
                u3 = eo(lin((tt - 0.4) / 0.25))
                sz_ = reteg(); szoveg(ImageDraw.Draw(sz_), (cx, y2 + h2 / 2 + 4 + (1 - u3) * h2), s2, f2, _kontraszt(DZ.ARANY))
                r.alpha_composite(_vag(sz_, (cx - w2 / 2, y2, cx + w2 / 2, y2 + h2 * u2)))
        r = arnyek(r, 12, 110); k = self.ki(t)
        return atlatszo(skala(r, 0.92 + 0.08 * k, cx, cy), k)


# ---------------------------------------------------------------- N01 névkártya (interjú)
class Nevkartya(Elem):
    """Interjú-névkártya (2026-11-18, INTV_26_11_05, a felhasználó: „kis névkártya fent a sarokban, egyik oldalra zárva”):
    a felső sarokban, a széléhez zárt két doboz: felül a név (sötét doboz, szögletes nagybetű), alatta a márkaszínű
    dobozban 1-2 soros szerep (pl. „ÚJ ZAFÍR-” / „TULAJDONOS”). A képernyő széléről csúszik be, kilépéskor oda vissza.
    param: nev, sorok (lista), oldal ("jobb" | "bal"), szel (a széltől mért margó, W-arány, alap .045), y (a teteje, alap .125),
    nev_meret (84), sor_meret (46). Nem kisebbedik a karaoke alá: a felhasználó kifejezetten kicsit kért."""
    hangok = [("01_atmenetek/swipe_01.wav", 0.0, -18), ("02_ui_app/pop_03.wav", 0.22, -19)]
    min_skala = 0.7
    max_skala = 1.0
    kiirja = False
    def rajzol(self, t, ctx):
        p = self.p; tt = t - self.t0; jobb = p.get("oldal", "jobb") == "jobb"
        f1 = BAHN(p.get("nev_meret", 84)); f2 = BAHN(p.get("sor_meret", 46))
        nev = p.get("nev", "NÉV").upper(); sorok = [x.upper() for x in p.get("sorok", ["ÚJ TULAJDONOS"])]
        w1 = _szel(f1, nev) + 50; h1 = int(f1.size * 1.15)
        w2 = max(_szel(f2, x) for x in sorok) + 40; sh = int(f2.size * 1.12); h2 = sh * len(sorok) + 16
        el = W * (1 - p.get("szel", 0.045)) if jobb else W * p.get("szel", 0.045)
        y1 = H * p.get("y", 0.125); y2 = y1 + h1 + 6
        be = eo(lin(tt / 0.3)); ki = self.ki(t); tol = (1 - be) * (w1 + 120) * (1 if jobb else -1)
        r = reteg(); d = ImageDraw.Draw(r)
        def doboz(w, y0, h, szin, csuszas):
            x0 = el - w if jobb else el
            d.rounded_rectangle((x0 + csuszas, y0, x0 + w + csuszas, y0 + h), 12, fill=szin + (250,)); return x0 + csuszas
        x1 = doboz(w1, y1, h1, DZ.KEK, tol)
        szoveg(d, (x1 + w1 / 2, y1 + h1 / 2 + 3), nev, f1, DZ.FEHER, 0, DZ.KEK)
        u2 = eo(lin((tt - 0.15) / 0.3)); tol2 = (1 - u2) * (w2 + 120) * (1 if jobb else -1)
        if u2 > 0:
            x2 = doboz(w2, y2, h2, DZ.ARANY, tol2)
            for i, x in enumerate(sorok):
                szoveg(d, ((x2 + w2 - 20) if jobb else (x2 + 20), y2 + 8 + sh * i + sh / 2 + 2), x, f2, _kontraszt(DZ.ARANY), 0, DZ.KEK,
                       anchor="rm" if jobb else "lm")
        r = arnyek(r, 10, 100)
        return atlatszo(r, ki)


# ---------------------------------------------------------------- T10 kiemelt sor
class KiemeltSor(Elem):
    """T10 (R3 19–23 s: „that claude can create” / „100% for you”): a mondat kicsi, fehér, vastag, KISBETŰS grotesk;
    alatta a kulcskifejezés nagy, márka-kiemelés színnel, ugyanabban a betűcsaládban (nem csupa nagybetű), körvonal nélkül,
    puha árnyékkal; a fej ALATT, a mellkas előtt. Átmenet: elmosásból élesedik (R3 20,5 s), kilépéskor elmosódik.
    param: mondat, kulcs, meret (a kulcs betűmérete, alap 190), y (normalizált; alap: a fej alja alatt). Kiírja, ami elhangzik."""
    kiirja = True
    hely = "also"
    min_skala = 0.85
    hangok = [("01_atmenetek/whoosh_rovid_02.wav", 0.0, -19), ("02_ui_app/pop_03.wav", 0.18, -16)]
    def elhelyez(self, ctx):
        super().elhelyez(ctx)
        self.y_le = self.p.get("y", min(0.70, max(0.56, self.fej_also + 0.12)))
    def doboz(self):
        if self.foglalt: return self.foglalt
        return (self.y_le - 0.07, self.y_le + 0.09)
    def rajzol(self, t, ctx):
        p = self.p; tt = t - self.t0
        mondat = p.get("mondat", ""); kulcs = p.get("kulcs", "")
        cy = H * getattr(self, "y_le", 0.62)
        fm = MONT(max(100, _illeszt(lambda q: MONT(q, 800), mondat, 104, W * 0.72)), 800)
        # legfeljebb .72 W: a fej alatti sávban jobbra a platform ikonsora van (x > .86), középre zárva ennyi fér
        mk = _illeszt(lambda q: MONT(q, 900), kulcs, p.get("meret", 190), W * 0.76); fk = MONT(mk, 900)   # szoros betűközzel ~.72 W
        r = reteg(); k = self.ki(t)
        a1 = eo(lin(tt / 0.22))
        if a1 > 0:
            ms = {"krem": DZ.KREM, "arany": DZ.ARANY}.get(p.get("mondat_szin"), DZ.FEHER)   # 2026-12-19 K1219_02: a fehér helyett krém/arany kérésre
            s1 = reteg(); _ritkit(ImageDraw.Draw(s1), (W / 2, cy - mk * 0.55), mondat, fm, ms, -0.04 * fm.size, "mm")   # R3: szoros betűköz
            r.alpha_composite(atlatszo(_elmos(s1, 14 * (1 - a1)), a1))
        a2 = eo(lin((tt - 0.16) / 0.26))
        if a2 > 0:
            s2 = reteg(); _ritkit(ImageDraw.Draw(s2), (W / 2, cy + mk * 0.32), kulcs, fk, DZ.ARANY, -0.05 * mk, "mm")
            r.alpha_composite(skala(atlatszo(_elmos(s2, 16 * (1 - a2)), a2), 1.08 - 0.08 * a2, W / 2, cy + mk * 0.32))
        r = arnyek(r, 14, 150, (0, 5))
        return atlatszo(_elmos(r, 12 * (1 - k)), k)


# ---------------------------------------------------------------- T11 dobozos kiemelés a feliratban
class DobozosSzo(Elem):
    """T11 (R2 felirat: „the colour grading,”, „the zoom”, „and sound”): felirat-jellegű sor (fehér, vastag, nem csupa
    nagybetűs grotesk, puha árnyékkal), a szavak egyenként jelennek meg; a kiemelt szó(ka)t márkaszínű, lekerekített doboz
    fogja körbe, ami a szó megjelenésekor kinyílik. A fej alatt, a felirat helyén. Kiírja, ami elhangzik.
    param: szoveg (a sor; egy szónál az a kiemelt), kiemelt (a dobozos szó/szavak; alap: az utolsó szó), koz (s/szó,
           alap .16), meret (alap 104), y (normalizált)."""
    kiirja = True
    hely = "also"
    min_skala = 0.85
    def __init__(self, t0, t1, **p):
        super().__init__(t0, t1, **p)
        sz = p.get("szoveg", "SZÓ").split(); kiem = [k.strip(",.!?") for k in (p.get("kiemelt") or sz[-1]).lower().split()]
        self.szavak = [(s, s.lower().strip(",.!?") in kiem) for s in sz]
        if "hangok" not in p:
            kz = p.get("koz", 0.16)
            self.hangok = [("02_ui_app/pop_02.wav", i * kz, -15) for i, (_, k) in enumerate(self.szavak) if k]
    def elhelyez(self, ctx):
        super().elhelyez(ctx)
        self.y_le = self.p.get("y", min(0.70, max(0.56, self.fej_also + 0.10)))
    def doboz(self):
        if self.foglalt: return self.foglalt
        return (self.y_le - 0.06, self.y_le + 0.06)
    def rajzol(self, t, ctx):
        p = self.p; tt = t - self.t0; kz = p.get("koz", 0.16)
        f = MONT(p.get("meret", 104), 800); ws = f.getlength(" ") * 0.9; pad = 22
        sorok, akt, sz = [], [], 0                     # sortörés
        for s, k in self.szavak:
            w = f.getlength(s) + (2 * pad if k else 0)
            if akt and sz + ws + w > W * 0.72: sorok.append((akt, sz)); akt, sz = [], 0     # ikonsor: legfeljebb .72 W
            akt.append((s, k, w)); sz += (ws if len(akt) > 1 else 0) + w
        if akt: sorok.append((akt, sz))
        cy0 = H * getattr(self, "y_le", 0.62) - (len(sorok) - 1) * 62
        r = reteg(); d = ImageDraw.Draw(r); dob = reteg(); dd = ImageDraw.Draw(dob); i = 0
        for si, (sor, szel) in enumerate(sorok):
            x = W / 2 - szel / 2; y = cy0 + si * 124
            for s, k, w in sor:
                u = tt - i * kz; i += 1
                if u >= 0:
                    a = eo(lin(u / 0.1))
                    if k:
                        ny = eb(lin(u / 0.2), 1.6); xc = x + w / 2
                        dd.rounded_rectangle((xc - w / 2 * ny, y - 62, xc + w / 2 * ny, y + 58), 18, fill=DZ.ARANY + (255,))
                        if ny > 0.5: d.text((x + pad, y), s, font=f, fill=_kontraszt(DZ.ARANY), anchor="lm")
                    else:
                        # 2026-12-19 (K1219_03): `szin` = a nem kiemelt szavak színe (DZ-név, pl. "KREM"); alap fehér
                        d.text((x, y + 8 * (1 - a)), s, font=f, fill=getattr(DZ, str(p.get("szin", "FEHER")).upper()) + (int(255 * a),), anchor="lm")
                x += w + ws
        out = arnyek(dob, 10, 120); out.alpha_composite(arnyek(r, 10, 170, (0, 4)))
        return atlatszo(out, self.ki(t))


# ---------------------------------------------------------------- T12 papírvágás (ransom-betűk + kollázs)
def _tepett(w, h, rng, er=5, n=9):
    """Papírtépés-szélű sokszög egy w×h lapra: minden oldalon apró, véletlen kicsipkézés."""
    pts = []
    for x in np.linspace(0, w, n): pts.append((x, rng.uniform(0, er)))
    for y in np.linspace(0, h, n)[1:]: pts.append((w - rng.uniform(0, er), y))
    for x in np.linspace(w, 0, n)[1:]: pts.append((x, h - rng.uniform(0, er)))
    for y in np.linspace(h, 0, n)[1:-1]: pts.append((rng.uniform(0, er), y))
    return pts

class PapirVagas(Elem):
    """T12 (R3 13 s, „13/17 paper cut”): ransom-betűk: minden betű külön, SZÖGLETES kivágott lapkán (újság-, krém-,
    márkaszínű lapok), többnyire SERIF/SLAB betűkkel (Georgia Pro Black, Rockwell, Century, Times, Bookman, Anton), enyhén
    elforgatva, szorosan egymás mellett; betűnként pattannak be. A referencia lényege a KOLLÁZS is: a háttér helyén
    papírkollázs (krém papír, tépett sárga csík, kockás füzetlap, karton, kék firka), a beszélő fehér szélű „matricaként”
    előtte (alak-maszk), 8 fps-es stop-motion rezgéssel; a kollázs tépett szélű lapként jobbról söpör be.
    param: szoveg, meret (a lapka magassága, alap 210), koz (alap .07), kollazs (alap True), y (normalizált), mag."""
    min_skala = 0.75
    _papir = None
    def __init__(self, t0, t1, **p):
        super().__init__(t0, t1, **p)
        if p.get("kollazs", True): self.sajat_hely = True; self.kell_maszk = True
        n = len([c for c in p.get("szoveg", "PAPÍR") if c.strip()]); kz = p.get("koz", 0.07)
        if "hangok" not in p:
            self.hangok = [("03_grafika_rajz/papir_tepes_01.wav", 0.0, -17)] + \
                          [("02_ui_app/tap_01.wav", i * kz, -19) for i in range(0, n, 2)] + \
                          [("03_grafika_rajz/ragaszto_01.wav", n * kz + 0.05, -18)]
        self._lapkak = None
    def _keszit(self):
        """A lapkák egyszer, determinisztikusan (a szövegből vetett véletlennel) készülnek el."""
        p = self.p; s = p.get("szoveg", "PAPÍR").upper(); m = p.get("meret", 210)
        rng = np.random.default_rng(p.get("mag", zlib.crc32(s.encode("utf-8"))))
        betuk = [lambda q: RF("GeorgiaPro-Black.ttf", q, PLAY), lambda q: RF("RockwellNova-ExtraBold.ttf", q, ANTON),
                 lambda q: RF("SCHLBKB.TTF", q, PLAY), lambda q: RF("timesbd.ttf", q, PLAY), ANTON,
                 lambda q: RF("BOOKOSB.TTF", q, PLAY)]
        UJSAG = (222, 216, 200)
        hatterek = [DZ.KREM, UJSAG, DZ.KEK, DZ.VOROS, DZ.FEHER, DZ.ARANY, UJSAG]
        sorok = s.split(" ") if len(s) > 7 and " " in s else [s]
        lapkak = []
        for si, sor in enumerate(sorok):
            x = 0
            for c in sor:
                fi = rng.integers(len(betuk)); hi = rng.integers(len(hatterek))
                if lapkak and hi == lapkak[-1][4]: hi = (hi + 1) % len(hatterek)
                hat = hatterek[hi]; bsz = (25, 25, 28) if hat in (UJSAG, DZ.KREM, DZ.FEHER, DZ.ARANY) else DZ.FEHER
                f = betuk[fi](int(m * rng.uniform(0.70, 0.80))); bb = f.getbbox(c, anchor="mm")
                lw = int(max(bb[2] - bb[0] + 36, m * 0.60)); lh = int(m * rng.uniform(0.92, 1.06))
                im = Image.new("RGBA", (lw + 8, lh + 8), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
                d.polygon([(a + 4, b + 4) for a, b in _tepett(lw, lh, rng, 2.5, 5)], fill=hat + (255,))
                if hat == UJSAG:   # újságpapír: halvány nyomtatott sorok
                    for yy in range(12, lh, 9): d.line((8, yy, lw - 4, yy), fill=(198, 192, 176, 255), width=2)
                d.text((im.width / 2, im.height / 2), c, font=f, fill=bsz, anchor="mm")
                im = im.rotate(rng.uniform(-6, 6), resample=Image.BICUBIC, expand=True)
                lapkak.append((im, si, x, rng.uniform(-12, 12), hi))
                x += lw - 6
        sorszel = [max([l[2] + l[0].width for l in lapkak if l[1] == si] + [0]) for si in range(len(sorok))]
        self._lapkak, self._sorszel, self._sormag = lapkak, sorszel, m * 1.08
    @classmethod
    def _papir_hatter(cls):
        """A kollázs háttere (egyszer készül): krém papír szemcsével, kockás füzetlap, tépett sárga csík, karton, kék firka."""
        if cls._papir is not None: return cls._papir
        rng = np.random.default_rng(13)
        alap = np.full((H, W, 3), (241, 235, 222), np.float32) + rng.normal(0, 5, (H, W, 1))
        im = Image.fromarray(np.clip(alap, 0, 255).astype(np.uint8)).convert("RGBA"); d = ImageDraw.Draw(im)
        tp = _tepett(600, 680, rng, 12, 14)
        kl = Image.new("RGBA", (620, 700), (250, 250, 252, 255)); kd = ImageDraw.Draw(kl)
        for g in range(0, 700, 34): kd.line((g, 0, g, 700), fill=(170, 195, 230), width=2); kd.line((0, g, 620, g), fill=(170, 195, 230), width=2)
        msk = Image.new("L", kl.size, 0); ImageDraw.Draw(msk).polygon(tp, fill=255); kl.putalpha(msk)
        im.alpha_composite(arnyek(kl.rotate(4, expand=True, resample=Image.BICUBIC), 6, 60, (0, 4)), (0, 1180))
        sc = Image.new("RGBA", (900, 330), (0, 0, 0, 0)); ImageDraw.Draw(sc).polygon(_tepett(880, 310, rng, 18, 18), fill=(244, 222, 120, 255))
        sc = sc.rotate(-14, expand=True, resample=Image.BICUBIC); im.alpha_composite(arnyek(sc, 6, 60, (0, 4)), (380, 760))
        kb = Image.new("RGBA", (360, 520), (0, 0, 0, 0)); ImageDraw.Draw(kb).polygon(_tepett(340, 500, rng, 16, 12), fill=(196, 160, 112, 255))
        im.alpha_composite(arnyek(kb.rotate(8, expand=True, resample=Image.BICUBIC), 6, 60, (0, 4)), (0, 820))
        d.line([(300 + i * 20, 600 + (38 if i % 2 else -38) + rng.uniform(-10, 10)) for i in range(26)], fill=(120, 140, 210, 255), width=10, joint="curve")
        cls._papir = im
        return im
    def elhelyez(self, ctx):
        super().elhelyez(ctx)
        self.arc = _arc_doboz(self, ctx)
    def rajzol(self, t, ctx):
        p = self.p; tt = t - self.t0
        if self._lapkak is None: self._keszit()
        n = len(self._sorszel); blokk_h = n * self._sormag
        k = min(1.0, W * 0.86 / max(1, max(self._sorszel)))
        if p.get("y") is not None: cy = H * p["y"]
        else:
            if p.get("kollazs", True):   # saját helyen: a fej fölött, a felső UI-sáv alatt; ha nem fér, kicsinyít
                hely_ = (getattr(self, "arc", (0, 0.3, 0, 0))[1] - 0.125) * H - 10
                if blokk_h * k > hely_: k = max(0.55, hely_ / blokk_h)
                cy = H * 0.125 + blokk_h * k / 2 + 6
            else: cy = max(H * self.y_fent, H * 0.125 + blokk_h * k / 2)
        r = reteg(); koz = p.get("koz", 0.07)
        for i, (im, si, x, dy, _) in enumerate(self._lapkak):
            pp = eb(lin((tt - i * koz) / 0.18), 2.4)
            if pp <= 0: continue
            x0 = W / 2 - self._sorszel[si] / 2 + x; y0 = cy + (si - (n - 1) / 2) * self._sormag + dy - im.height / 2
            if k < 1:   # 2026-12-05 (MZB_26_12_09): a W-nél szélesebb sor széle a kicsinyítés ELŐTT levágódott -> lapkánként kicsinyítve
                kx_, ky_ = W / 2 + (x0 + im.width / 2 - W / 2) * k, cy + (y0 + im.height / 2 - cy) * k
                im = im.resize((max(1, round(im.width * k)), max(1, round(im.height * k))), Image.LANCZOS)
                x0, y0 = kx_ - im.width / 2, ky_ - im.height / 2
            l = reteg(); l.alpha_composite(im, (int(x0), int(y0)))
            r.alpha_composite(skala(l, max(0.01, pp), x0 + im.width / 2, y0 + im.height / 2))
        r = arnyek(r, 6, 120, (0, 6)); kk = self.ki(t)
        mk = _maszk(ctx) if p.get("kollazs", True) else None
        if mk is None: return atlatszo(r, kk)
        # KOLLÁZS: papír háttér az alak mögött, a beszélő fehér szélű matricaként, stop-motion rezgéssel (8 fps)
        fazis = int(tt * 8); rng = np.random.default_rng(fazis)
        hatt = self._papir_hatter()
        if fazis % 2: hatt = hatt.transform(hatt.size, Image.AFFINE, (1, 0, rng.uniform(-3, 3), 0, 1, rng.uniform(-3, 3)), resample=Image.BILINEAR)
        mb = (mk > 0.5).astype(np.uint8)
        tag = cv2.GaussianBlur(cv2.dilate(mb, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (31, 31))).astype(np.float32), (0, 0), 1.2)
        out = np.array(hatt).astype(np.float32)
        arny = cv2.GaussianBlur(np.roll(tag, (10, 6), (0, 1)), (0, 0), 8)                   # a matrica árnyéka a papíron
        out[..., :3] *= (1 - 0.28 * arny[..., None])
        out[..., :3] = out[..., :3] * (1 - tag[..., None]) + 255 * tag[..., None]          # fehér matrica-perem (~15 px)
        out[..., 3] = 255 * (1 - mk)                                                        # a beszélő maga átlátszik
        kol = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)); kol.alpha_composite(r)
        u = eo(lin(tt / 0.28))
        if u < 1:   # R3 13,3 s: a kollázs tépett szélű lapként jobbról söpör be
            xe = W * (1 - u) - 40; rr = np.random.default_rng(7)
            el = [(xe + rr.uniform(-28, 28), y) for y in np.linspace(-10, H + 10, 40)]
            v = Image.new("L", (W, H), 0); ImageDraw.Draw(v).polygon(el + [(W + 10, H + 10), (W + 10, -10)], fill=255)
            kol.putalpha(Image.fromarray(np.minimum(np.array(kol)[..., 3], np.array(v))))
        return atlatszo(kol, kk)


DZ.ELEMEK.update({
    "oriasszo": OriasSzo,          # T02
    "szokartya": SzoKartya,        # T03
    "cimke_doboz": CimkeDoboz,     # T06
    "pill": Pill,                  # T07
    "blokk_cimke": BlokkCimke,     # T08
    "nevkartya": Nevkartya,        # interjú-névkártya (INTV_26_11_05)
    "nagy_szam": NagySzam,         # T09
    "kiemelt_sor": KiemeltSor,     # T10
    "dobozos_szo": DobozosSzo,     # T11
    "papirvagas": PapirVagas,      # T12
})


# ---------------------------------------------------------------- T13 helyiségnév (2026-11-18, INTV utómunka, INTV_26_11_02)
_BETUK = {"anton": lambda m: ANTON(m), "play": lambda m: PLAY(m), "jos": lambda m: JOS(m), "kez": lambda m: KEZ(m),
          "bebas": lambda m: BEBAS(m), "mont": lambda m: MONT(m, 900), "times": lambda m: TIMES(m), "bahn": lambda m: BAHN(m)}
class HelyisegNev(Elem):
    """T13 (a felhasználó: a felsorolt szobák nevét „más-más betűtípussal” kiírni, narráló grafika nélkül): egy szó/rövid név
    nagyban, a megadott betűvel, kis rugós beugrással; opcionális második sor (`alsor`, saját betűvel, `alsor_ido` s-mal később).
    Címkártyaként is (`doboz`: sötét, arany szegélyű doboz mögötte, pl. a bemutatópont címe).
    param: szoveg, betu (anton|play|jos|kez|bebas|mont|times|bahn), szin (arany|feher|krem), meret (alap 150), nagybetu,
           alsor, alsor_betu, alsor_szin, alsor_meret (alap .55×), alsor_ido, doboz (bool), y, x."""
    min_skala = 0.8
    max_skala = 1.1
    def __init__(self, t0, t1, **p):
        super().__init__(t0, t1, **p)
        if "hangok" not in p:
            self.hangok = [("02_ui_app/pop_03.wav", 0.0, -16)] + ([("02_ui_app/pop_02.wav", p.get("alsor_ido", 0.4), -17)] if p.get("alsor") else [])
    def _szin(self, k): return {"arany": DZ.ARANY, "feher": DZ.FEHER, "krem": DZ.KREM}.get(k, DZ.FEHER)
    def rajzol(self, t, ctx):
        p = self.p; tt = t - self.t0; m = int(p.get("meret", 150))
        s1 = p["szoveg"].upper() if p.get("nagybetu", p.get("betu", "anton") in ("anton", "bebas", "mont", "bahn")) else p["szoveg"]
        fb = _BETUK[p.get("betu", "anton")]; f1 = fb(_illeszt(fb, s1, m, W * 0.80, 8))
        cx = W * p.get("x", 0.5); cy = H * p.get("y", getattr(self, "y_fent", 0.23))
        s2 = p.get("alsor"); f2 = None
        if s2:
            fb2 = _BETUK[p.get("alsor_betu", "kez")]; f2 = fb2(_illeszt(fb2, s2, int(m * p.get("alsor_meret", 0.55)), W * 0.80, 6))
        h1 = f1.getbbox(s1, anchor="mm"); h2 = f2.getbbox(s2, anchor="mm") if s2 else (0, 0, 0, 0)
        y1 = cy - ((h2[3] - h2[1]) / 2 + 10 if s2 else 0); y2 = y1 + h1[3] + (h2[3] - h2[1]) / 2 + 26
        r = reteg(); d = ImageDraw.Draw(r)
        if p.get("doboz"):
            bw = max(h1[2] - h1[0], h2[2] - h2[0]) / 2 + 44; ft = y1 + h1[1] - 30; fa = (y2 + h2[3] + 30) if s2 else y1 + h1[3] + 30
            u = eo(lin(tt / 0.25))
            d.rounded_rectangle((cx - bw * u, ft, cx + bw * u, fa), 18, fill=DZ.KEK + (235,), outline=DZ.ARANY + (255,), width=4)
        u1 = eb(lin(tt / 0.3), 2.2)
        if u1 > 0:
            l = reteg(); szoveg(ImageDraw.Draw(l), (cx, y1), s1, f1, self._szin(p.get("szin", "feher")) + (255,), 7, DZ.KEK)
            r.alpha_composite(skala(atlatszo(l, lin(u1 * 2)), 0.75 + 0.25 * u1, cx, y1))
        if s2:
            u2 = eo(lin((tt - p.get("alsor_ido", 0.4)) / 0.3))
            if u2 > 0:
                l = reteg(); szoveg(ImageDraw.Draw(l), (cx, y2 + 20 * (1 - u2)), s2, f2, self._szin(p.get("alsor_szin", "arany")) + (int(255 * u2),), 5, DZ.KEK)
                r.alpha_composite(l)
        r = arnyek(r, 10, 120); k = self.ki(t)
        return atlatszo(r, k)
    def doboz(self):
        if self.foglalt: return self.foglalt
        cy = self.p.get("y", getattr(self, "y_fent", 0.23)); return (cy - 0.07, cy + 0.09)

DZ.ELEMEK["helyiseg_nev"] = HelyisegNev
