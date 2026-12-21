"""Díszítőelem-könyvtár (motion graphics) a felirat.py-hoz. Minden elem EGYSZER van megírva, videónként csak paraméterezni kell.

Két fajta elem van:
  • RÉTEG (overlay): `rajzol(t, ctx) -> PIL RGBA (teljes kocka méret) | None`, a kép fölé kerül.
  • KÉP-ELEM (frame): `kep(frame_float, t, ctx) -> frame_float`, magát a videóképet alakítja (punch-in, frame break, osztott B-roll).
Minden elem `t0`–`t1` között él (a `diszites.json` szóhoz köti), belép (BE s) és kilép (KI s).
ctx: W, H, fej(gi) -> (x0,y0,x1,y1) normalizált fej-doboz vagy None, maszk(gi) -> alak-maszk (float 0..1, teljes méret) vagy None,
     gi (globális kocka-index), fps, mappa.
Katalógus és állapot: <skill>/references/elem_katalogus.md (ID-k, terv/kódolva/jóváhagyott).
Szabály: az ARCRA SEMMI NEM LÓGHAT RÁ (a fej fölé / mellé helyezünk, a fej-doboz alapján), a platform-UI zónák szabadok.
"""
import math, os
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter

BETU = os.path.join(os.path.dirname(os.path.abspath(__file__)), "betuk")
ARANY = (112, 187, 205); KEK = (64, 37, 27); FEHER = (255, 255, 255); VOROS = (150, 28, 36); KREM = (226, 242, 246)
MARKAK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "markak.json")

def marka_beallit(nev="MZA"):
    """Átszínezés: a jóváhagyott elemek bármely márka palettájával használhatók (eszkozok/markak.json).
    Szerepek: kiemeles (MZA: arany), sotet (MZA: sötétkék), vilagos, figyelmeztet (piros), krem."""
    import json
    global ARANY, KEK, FEHER, VOROS, KREM
    m = json.load(open(MARKAK, encoding="utf-8"))[nev]["szinek"]
    hx = lambda s: tuple(int(s[i:i + 2], 16) for i in (1, 3, 5))
    ARANY, KEK, FEHER, VOROS, KREM = hx(m["kiemeles"]), hx(m["sotet"]), hx(m["vilagos"]), hx(m["figyelmeztet"]), hx(m["krem"])
    return m
W, H = 1080, 1920
BE, KI = 0.35, 0.22

_fc = {}
def F(nev, m, suly=None):
    k = (nev, m, suly)
    if k not in _fc:
        f = ImageFont.truetype(os.path.join(BETU, nev), m)
        if suly: f.set_variation_by_axes([suly])
        _fc[k] = f
    return _fc[k]
ANTON = lambda m: F("Anton-Regular.ttf", m)
PLAY = lambda m: F("PlayfairDisplay-Italic-VF.ttf", m, 800)
JOS = lambda m: F("JosefinSans-VF.ttf", m, 700)
KEZ = lambda m: F("Caveat-VF.ttf", m, 700)
BEBAS = lambda m: F("BebasNeue-Regular.ttf", m)

def eo(x): x = min(1, max(0, x)); return 1 - (1 - x) ** 3
def eb(x, s=1.7): x = min(1, max(0, x)) - 1; return x * x * ((s + 1) * x + s) + 1
def lin(x): return min(1, max(0, x))

def reteg(): return Image.new("RGBA", (W, H), (0, 0, 0, 0))
def szoveg(d, xy, s, f, fill, stroke=0, sf=KEK, anchor="mm"):
    d.text(xy, s, font=f, fill=fill, stroke_width=stroke, stroke_fill=sf, anchor=anchor)
def arnyek(im, r=10, a=140, d=(0, 6)):
    al = im.split()[3].filter(ImageFilter.GaussianBlur(r)).point(lambda v: v * a // 255)
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0)); sh.putalpha(al)
    out = Image.new("RGBA", im.size, (0, 0, 0, 0)); out.alpha_composite(sh, d); out.alpha_composite(im); return out
def ragyogas(r, szin=(255, 215, 120), sugar=30, er=100):
    al = r.split()[3].filter(ImageFilter.GaussianBlur(sugar)).point(lambda v: min(255, v * er // 100))
    g = Image.new("RGBA", r.size, szin + (0,)); g.putalpha(al); out = reteg(); out.alpha_composite(g); out.alpha_composite(r); return out
def atlatszo(im, a):
    if a >= 0.999: return im
    al = im.split()[3].point(lambda v: int(v * max(0, a))); im = im.copy(); im.putalpha(al); return im
def skala(im, s, kx, ky):
    """im (teljes méretű réteg) skálázása a (kx,ky) pont körül."""
    if abs(s - 1) < 0.003: return im
    M = np.array([[s, 0, kx * (1 - s)], [0, s, ky * (1 - s)]], np.float32)
    a = cv2.warpAffine(np.array(im), M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))
    return Image.fromarray(a)

# A platform-UI tiltott zónái (TikTok/Reels/Shorts/FB metszete), normalizált (x0, y0, x1, y1)
TILTOTT = [(0, 0, 1, 0.11), (0, 0.82, 1, 1), (0.86, 0.42, 1, 0.82)]
KILEPESEK = {}; KILEPES_HANGOK = {}   # név -> fv(elem) -> hangesemény-lista   # kilépő effektek: név -> fv(elem, t, ctx, alap_vegso) -> RGBA; az elemek_*.py modulok töltik fel

class Elem:
    tipus = "reteg"            # "reteg" | "kep"
    hely = "fej_folott"       # kiinduló hely: fej_folott | oldal | also | teljes (az ütközésmegoldó tovább tolhatja)
    kiirja = False             # True: a díszítés kiírja, ami elhangzik -> a karaoke erre az időre elengedhető
    max_skala = 1.25           # ennyire nagyíthatja az ütközésmegoldó, ha van hely (param "max_skala" felülírja)
    min_skala = 0.5            # ennél kisebbre nem kicsinyíthet (param "min_skala"); szöveges elemeknél a betű így sem lesz
                               # kisebb a karaokénál (100 px Bebas) — a felhasználó szabálya 2026-11-06 (MZA_26_11_11)
    hangok = []                # alapértelmezett hangeffektek: (fájl a Hangeffektek mappában, eltolás s, dB); param "hangok" felülírja
    def hang_esemenyek(self):
        # 2026-12-13 (K1212_10): a gépelés-hang (5 s-os fájl) csak a begépelés idejéig szólhat (`gep`, KommentMezo: 0,6 s)
        # 2026-12-19 (K1219): opcionális 4. tag {"kezd": s, "hossz": s} = a hosszú fájl releváns része (effekt_resz.py adja)
        return [dict({"fajl": h[0], "t": round(self.t0 + h[1], 3), "db": h[2], "elem": getattr(self, "id", self.__class__.__name__)},
                     **({"hossz": round(float(getattr(self, "gep", 0.6)), 2)} if "gepeles" in h[0] else {}),
                     **(h[3] if len(h) > 3 else {}))
                for h in self.p.get("hangok", self.hangok)]
    def __init__(self, t0, t1, **p):
        self.t0, self.t1, self.p = t0, t1, p
        self.tr = (1.0, 0.0, 0.0, 0.5, 0.5)   # (skála, dx, dy, középpont x, y) normalizált; az ütközésmegoldó állítja
        self.foglalt = None; self.kar_y = None
        if "kiirja" in p: self.kiirja = bool(p["kiirja"])
    def el(self, t): return self.t0 <= t < self.t1
    def be(self, t, d=BE): return lin((t - self.t0) / d)
    def ki(self, t): return lin((self.t1 - t) / KI)
    def doboz(self):           # foglalt terület (normalizált y0,y1) a karaoke-sávválasztáshoz
        if self.foglalt: return self.foglalt
        return (0.10, 0.34) if self.hely == "fej_folott" else None
    def vegso(self, t, ctx):
        # 2026-11-29 (R4 G20): általános kilépő effekt bármely réteg-elemre, param "kilepes" (pl. "eges": elemek_r4_ui.py)
        kl = KILEPESEK.get(self.p.get("kilepes"))
        return kl(self, t, ctx, self._vegso) if kl else self._vegso(t, ctx)
    def _vegso(self, t, ctx):
        """A rajzolt réteg az ütközésmegoldó transzformációjával (eltolás/kicsinyítés)."""
        r = self.rajzol(t, ctx)
        if r is None or self.tr[:3] == (1.0, 0.0, 0.0): return r
        s, dx, dy, cx, cy = self.tr
        M = np.array([[s, 0, cx * W * (1 - s) + dx * W], [0, s, cy * H * (1 - s) + dy * H]], np.float32)
        return Image.fromarray(cv2.warpAffine(np.array(r), M, (W, H), flags=cv2.INTER_LINEAR,
                                              borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0)))
    def atalakit(self, box, t):   # kép-elemek: hova kerül a fej a kimeneti képen (az ütközésvizsgálathoz)
        return box
    def elhelyez(self, ctx):   # egyszer, renderelés előtt: a fej helyzetéből horgonypont
        fejek = [ctx.fej(i) for i in range(int(self.t0 * ctx.fps), int(self.t1 * ctx.fps)) if ctx.fej(i)]
        self.fej_teto = float(np.median([f[1] for f in fejek])) if fejek else 0.35
        self.fej_x = float(np.median([(f[0] + f[2]) / 2 for f in fejek])) if fejek else 0.5
        self.fej_also = float(np.median([f[3] for f in fejek])) if fejek else 0.5
        # a fej fölötti sáv közepe: a fej teteje és a platform-UI (felül ~.12) között
        self.y_fent = max(0.20, min(0.26, (0.12 + self.fej_teto - 0.02) / 2))

# ---------------------------------------------------------------- pirula (2026-11-07, MZB_26_11_10: „28 pirula”, „csodapirula”)
def pirula_kep(hossz=150, vastag=62, szin1=None, szin2=(250, 250, 250)):
    """Kétszínű kapszula (bal fele márkaszín, jobb fele fehér), fénycsíkkal; RGBA kép."""
    szin1 = szin1 or ARANY
    im = Image.new("RGBA", (hossz + 8, vastag + 8), (0, 0, 0, 0)); d = ImageDraw.Draw(im); r = vastag / 2
    d.rounded_rectangle((4, 4, hossz + 4, vastag + 4), r, fill=szin2 + (255,), outline=(40, 40, 50, 255), width=4)
    bal = Image.new("L", im.size, 0); ImageDraw.Draw(bal).rectangle((0, 0, 4 + hossz / 2, vastag + 8), fill=255)
    sz = Image.new("RGBA", im.size, (0, 0, 0, 0)); ImageDraw.Draw(sz).rounded_rectangle((4, 4, hossz + 4, vastag + 4), r, fill=szin1 + (255,), outline=(40, 40, 50, 255), width=4)
    im.paste(sz, (0, 0), bal)
    d.line((4 + hossz / 2, 6, 4 + hossz / 2, vastag + 2), fill=(40, 40, 50, 255), width=4)
    d.rounded_rectangle((r * 0.8, 4 + vastag * 0.22, hossz - r * 0.6, 4 + vastag * 0.36), 6, fill=(255, 255, 255, 150))
    return im

def pirulaeso_reteg(tt, cx, cy, porg=0.8, n=28):
    """Pirulák pattannak ki a szám mögül, és forogva lehullanak (a pénzeső mintájára); determinisztikus."""
    rng = np.random.RandomState(28); r = reteg()
    for i in range(n):
        t0 = (i / n) * porg * 0.9; u = tt - t0
        if u <= 0: continue
        # oldalra szóródnak, a szám sávjában maradnak és elhalványulnak: lefelé az arcra hullanának (az arcra semmi)
        vx = rng.choice([-1, 1]) * rng.uniform(380, 900); vy = rng.uniform(-420, -120); sz0 = rng.uniform(0, 360); om = rng.uniform(-400, 400)
        k = rng.uniform(0.9, 1.4); szin = [ARANY, VOROS, KREM][i % 3]
        x = cx + vx * u; y = cy + vy * u + 700 * u * u; al = 1 - lin((u - 0.45) / 0.3)
        if al <= 0 or x < -100 or x > W + 100: continue
        p = pirula_kep(int(150 * k), int(60 * k), szin).rotate(sz0 + om * u, resample=Image.BICUBIC, expand=True)
        r.alpha_composite(atlatszo(p, al), (int(x - p.width / 2), int(y - p.height / 2)))
    return r

# ---------------------------------------------------------------- T05 kulcsszó-címsor
class Cimsor(Elem):
    """T05: kis sans előmondat + nagy dőlt serif kulcsszó (+ opcionális utósor, aláhúzás, ragyogás). Fej fölé."""
    hangok = [("01_atmenetek/whoosh_rovid_02.wav", 0.0, -16)]
    kiirja = True
    min_skala = 0.9            # a kis sor (JOS 110 × 0,9 ≈ 100 px) így is legalább akkora, mint a karaoke; ha fent nem fér: oldalra / alá / keret
    def rajzol(self, t, ctx):
        p = self.p; r = reteg(); d = ImageDraw.Draw(r); y = H * self.y_fent
        a = self.be(t) * self.ki(t); kb = self.be(t - 0.12, 0.45)
        sorok = [x for x in [p.get("elo"), p.get("fo"), p.get("uto")] if x]
        ny = 185 if len(sorok) == 3 else 140
        y0 = y - ny * (len(sorok) - 1) / 2; y_teto = y0
        if p.get("elo"): szoveg(d, (W / 2, y0 + 14 * (1 - eo(self.be(t)))), p["elo"], JOS(110), FEHER, 5, KEK); y0 += ny * 0.85
        fo = Image.new("RGBA", (W, H), (0, 0, 0, 0)); fd = ImageDraw.Draw(fo)
        m = p.get("meret", 200); bb0 = PLAY(m).getbbox(p["fo"], stroke_width=8)
        m = int(min(m, m * 0.9 * W / max(1, bb0[2] - bb0[0])))       # ne lógjon ki a képből (2026-11-06: „a családod?”)
        szoveg(fd, (W / 2, y0 + 30), p["fo"], PLAY(m), ARANY, 8, KEK)
        if p.get("alahuz"):
            bb = fo.getbbox(); hossz = lin((t - self.t0 - 0.35) / 0.4)
            if bb and hossz > 0:
                x0, x1 = bb[0] + 20, bb[0] + 20 + (bb[2] - bb[0] - 40) * hossz
                fd.line([(x0, bb[3] + 6), (x1, bb[3] - 4)], fill=ARANY, width=12)
        elmos = (1 - kb) * 14
        if elmos > 0.5: fo = fo.filter(ImageFilter.GaussianBlur(elmos))
        fo = skala(atlatszo(fo, kb), 1.08 - 0.08 * eo(kb), W / 2, y0)
        r.alpha_composite(fo)
        if p.get("uto"): szoveg(d, (W / 2, y0 + ny * 0.95 + 30), p["uto"], JOS(110), FEHER, 5, KEK)
        if p.get("pirula_athuz"):   # 2026-11-07 (MZB_26_11_10, „csodapirula”): kapszula a kulcsszó fölött, piros X áthúzza
            pe = eb(lin((t - self.t0 - 0.1) / 0.35)); px_ = pirula_kep(230, 92).rotate(-18, resample=Image.BICUBIC, expand=True)
            if pe > 0:
                pr = reteg(); pr.alpha_composite(px_, (int(W / 2 - px_.width / 2), int(y_teto - 150 - px_.height / 2)))
                r.alpha_composite(skala(pr, max(0.01, pe), W / 2, y_teto - 150))
            xu = lin((t - self.t0 - 0.5) / 0.3)
            if xu > 0:
                xc, yc, s = W / 2, y_teto - 150, 120
                d.line((xc - s, yc - s * 0.7, xc - s + 2 * s * xu, yc - s * 0.7 + 1.4 * s * xu), fill=VOROS, width=22)
                xu2 = lin((t - self.t0 - 0.7) / 0.3)
                if xu2 > 0: d.line((xc + s, yc - s * 0.7, xc + s - 2 * s * xu2, yc - s * 0.7 + 1.4 * s * xu2), fill=VOROS, width=22)
        r = arnyek(r)
        if p.get("ragyog"): r = ragyogas(r, (255, 220, 150), 30, 80)
        return atlatszo(r, a)

# ---------------------------------------------------------------- G11 naptár
class Naptar(Elem):
    """G11: hétnapos naptár; a cellák felpattannak, majd egyenként aranyra töltődnek (tele = hány nap)."""
    hangok = [("02_ui_app/tap_01.wav", 0.35 + i * 0.13, -18) for i in range(5)]
    kiirja = True
    def rajzol(self, t, ctx):
        r = reteg(); d = ImageDraw.Draw(r); y = H * self.y_fent - 40; napok = self.p.get("napok", ["H", "K", "SZ", "CS", "P", "SZ", "V"])   # napok, te: más nyelvű változathoz (2026-12-07)
        w_, g = 122, 14; x0 = (W - 7 * w_ - 6 * g) / 2; tele = self.p.get("tele", 5)
        for i, n in enumerate(napok):
            pp = eb(lin((t - self.t0 - i * 0.05) / 0.25));
            if pp <= 0: continue
            x = x0 + i * (w_ + g); kozep = (x + w_ / 2, y + w_ / 2); s = w_ * pp / 2
            telt = i < tele and t - self.t0 > 0.35 + i * 0.13
            d.rounded_rectangle((kozep[0] - s, kozep[1] - s, kozep[0] + s, kozep[1] + s), 22, fill=(ARANY + (255,)) if telt else (255, 255, 255, 45), outline=FEHER, width=6)
            if pp > 0.6: szoveg(d, (kozep[0], kozep[1] + 4), n, ANTON(58), KEK if telt else FEHER)
        if self.p.get("felirat"): szoveg(d, (W / 2, y + 200), self.p["felirat"], PLAY(72), FEHER, 4, KEK)
        return atlatszo(arnyek(r), self.ki(t))

# ---------------------------------------------------------------- G12 mérő
def matrica_kapu(nev, tx, font, doboz_w, margo=30):
    """2026-12-13 (K1212_02): a matrica szövege + belső margó a matrica alakján belül legyen, különben a render leáll."""
    if font.getlength(tx) + 2 * margo > doboz_w:
        raise SystemExit(f"  [!] MATRICA-KAPU {nev}: „{tx}” szövege ({font.getlength(tx):.0f} px + 2×{margo}) kilóg a {doboz_w:.0f} px-es matricából")

class Mero(Elem):
    """G12: sáv töltődik a `szint`-ig (0..1) és megáll; a cél-jel felirata + piros/arany címke."""
    hangok = [("01_atmenetek/whoosh_rovid_03.wav", 0.1, -17), ("02_ui_app/hiba_01.wav", 0.9, -15)]
    kiirja = True
    def rajzol(self, t, ctx):
        p = self.p; r = reteg(); d = ImageDraw.Draw(r); y = H * self.y_fent - 50
        a = self.be(t) * self.ki(t)
        d.rounded_rectangle((120, y, 960, y + 90), 45, outline=FEHER, width=8, fill=(0, 0, 0, 70))
        szint = p.get("szint", 0.4) * eo(lin((t - self.t0 - 0.15) / 0.7))
        if szint > 0.02: d.rounded_rectangle((132, y + 12, 132 + int(816 * szint), y + 78), 34, fill=ARANY)
        d.line((948, y - 20, 948, y + 110), fill=FEHER, width=6); szoveg(d, (948, y - 45), p.get("cel", "ELÉG"), BEBAS(56), FEHER, 4, KEK)
        pc = lin((t - self.t0 - 0.9) / 0.2)
        if pc > 0:
            ra = math.sin(min(1, (t - self.t0 - 0.9) / 0.35) * math.pi * 3) * 10 * (1 - pc * 0.5)
            cimke = Image.new("RGBA", (W, H), (0, 0, 0, 0)); cd = ImageDraw.Draw(cimke)
            tx = p.get("cimke", "NEM ELÉG"); m = 70
            while ANTON(m).getlength(tx) > 900 - 80: m -= 2
            fel = max(180, ANTON(m).getlength(tx) / 2 + 40); matrica_kapu(getattr(self, "id", "Mero"), tx, ANTON(m), 2 * fel)
            cd.rounded_rectangle((540 - fel + ra, y + 140, 540 + fel + ra, y + 240), 30, fill=VOROS if p.get("rossz", True) else ARANY)
            szoveg(cd, (540 + ra, y + 192), tx, ANTON(m), FEHER)
            r.alpha_composite(skala(cimke, 1.3 - 0.3 * eb(pc), 540, y + 190))
        return atlatszo(arnyek(r), a)

# ---------------------------------------------------------------- G13 ikon + pecsét
class IkonPecset(Elem):
    """G13: vonalrajzos ikon (ház) kirajzolódik a fej mellett, majd ráesik egy ferde pecsét (`pecset` szöveg).
    2026-12-07: `x`, `y` (0..1) kézi hely (`fix_hely`-lyel), `tele`: true = fehér alapú pecsét (a ház vonalain át olvashatatlan volt)."""
    hangok = [("03_grafika_rajz/ceruza_01.wav", 0.0, -17), ("03_grafika_rajz/pecset_01.wav", 0.55, -12)]
    kiirja = True
    hely = "oldal"
    def rajzol(self, t, ctx):
        r = reteg(); d = ImageDraw.Draw(r)
        bal = self.fej_x > 0.5; hx = W * self.p["x"] if "x" in self.p else 220 if bal else W - 220; hy = H * self.p.get("y", 0.40)
        hz = eo(lin((t - self.t0) / 0.5))
        pts = [(hx - 150, hy), (hx, hy - 140), (hx + 150, hy)]
        n = int(len(pts) * 0 + 1)
        if hz > 0:
            d.line(pts[:2] + [(pts[1][0] + (pts[2][0] - pts[1][0]) * hz, pts[1][1] + (pts[2][1] - pts[1][1]) * hz)], fill=FEHER, width=12, joint="curve")
            d.rectangle((hx - 115, hy, hx + 115, hy + 190 * hz), outline=FEHER, width=12)
            if hz > 0.8: d.rectangle((hx - 30, hy + 90, hx + 30, hy + 190), outline=FEHER, width=10)
        pp = lin((t - self.t0 - 0.55) / 0.18)
        if pp > 0:
            pe = Image.new("RGBA", (440, 160), (0, 0, 0, 0)); pd = ImageDraw.Draw(pe)
            pd.rounded_rectangle((6, 6, 434, 154), 16, outline=VOROS, width=12, fill=FEHER if self.p.get("tele") else None); szoveg(pd, (220, 82), self.p.get("pecset", "HITEL"), ANTON(100), VOROS)
            pe = pe.rotate(14, expand=True, resample=Image.BICUBIC)
            s = 1.8 - 0.8 * eo(pp); pe = pe.resize((int(pe.width * s), int(pe.height * s)), Image.BICUBIC)
            r.alpha_composite(pe, (int(hx - pe.width / 2), int(hy + 95 - pe.height / 2)))
        return atlatszo(arnyek(r), self.ki(t))

# ---------------------------------------------------------------- G10 analitika-keret
class Analitika(Elem):
    """G10: kimutatás-panel becsúszik oldalról, a sorok sorban megjelennek, a kiemelt sor („TE”) aranyban felvillan."""
    max_skala = 1.0
    hangok = [("01_atmenetek/swipe_01.wav", 0.0, -15), ("02_ui_app/kattintas_02.wav", 0.8, -15)]
    hely = "oldal"
    def rajzol(self, t, ctx):
        p = self.p; r = reteg(); d = ImageDraw.Draw(r)
        bal = self.fej_x > 0.5; pw, ph = 760, 640
        px0 = 60 if bal else W - 60 - pw; py0 = int(H * 0.20)
        cs = eo(self.be(t, 0.4)); dx = (-1 if bal else 1) * (1 - cs) * 500
        px0 += dx
        d.rounded_rectangle((px0, py0, px0 + pw, py0 + ph), 36, fill=(64, 37, 27, 220), outline=ARANY, width=4)
        szoveg(d, (px0 + 40, py0 + 60), p.get("cim", "Kimutatás"), JOS(46), FEHER, anchor="lm")
        sorok = p.get("sorok", [("#4817", .72), ("#4818", .55), ("#4819", .81), ("#4820", .47), ("#4821", .63), ("#4822", .58)])
        kiem = p.get("kiemelt", "#4821")
        for i, (az, v) in enumerate(sorok):
            ps = lin((t - self.t0 - 0.25 - i * 0.07) / 0.2)
            if ps <= 0: continue
            y = py0 + 140 + i * 78; ki_ = az == kiem and t - self.t0 > 0.8
            if ki_: d.rounded_rectangle((px0 + 20, y - 34, px0 + pw - 20, y + 34), 18, fill=ARANY + (255,))
            szoveg(d, (px0 + 50, y), az + ("  " + p.get("te", "TE") if ki_ else ""), BEBAS(52), KEK if ki_ else (200, 205, 220), anchor="lm")
            d.rounded_rectangle((px0 + 330, y - 12, px0 + 330 + int(360 * v * ps), y + 12), 12, fill=KEK if ki_ else (120, 135, 170))
        return atlatszo(arnyek(r, 16, 120), self.ki(t))

# ---------------------------------------------------------------- G15 gondolatbuborék
class Buborek(Elem):
    """G15: gondolatbuborék a fej mellett-fölött; a kis körök MINDIG a fej felé vezetnek. A helyét maga számolja a fejhez
    (simított követés ±6 kocka), ezért az ütközésmegoldó nem tolja/tükrözi (2026-11-06: tükrözés után a körök elmutattak)."""
    hangok = [("02_ui_app/pop_02.wav", 0.0, -14), ("03_grafika_rajz/ceruza_02.wav", 0.25, -19)]
    kiirja = True; sajat_hely = True
    def elhelyez(self, ctx):
        super().elhelyez(ctx); self.jobb = self.fej_x < 0.55
    def _fej(self, t, ctx):
        i0 = int(t * ctx.fps); bx = [ctx.fej(i) for i in range(i0 - 6, i0 + 7) if ctx.fej(i)]
        if not bx: return self.fej_x, self.fej_teto, 0.08
        return (float(np.median([(b[0] + b[2]) / 2 for b in bx])), float(np.median([b[1] for b in bx])),
                float(np.median([b[2] - b[0] for b in bx])))
    def rajzol(self, t, ctx):
        r = reteg(); fx, fy, fw = self._fej(t, ctx); fx *= W; fy *= H; ir = 1 if self.jobb else -1
        # körök: a fej felső-oldalsó sarkától indulnak, a buborék ennek a folytatásában
        k1 = (fx + ir * (fw * W * 0.55 + 20), fy - 10); k2 = (k1[0] + ir * 45, k1[1] - 55)
        # 2026-11-07: a buborék a szöveghez nő („ez tényleg én vagyok?” kilógott a fix 470 px-es ellipszisből);
        # ellipszisbe írt szöveghez ~1,3× szélesség kell, mert a szélein szűkül
        bw = max(470, min(W * 0.80, KEZ(92).getlength(self.p.get("szoveg", "megérdemlem?")) * 1.3 + 60)); bh = 230
        bcx = k2[0] + ir * (bw / 2 - 40); bcy = k2[1] - 40 - bh / 2
        bcy = max(H * 0.12 + bh / 2, bcy); bcx = min(W * 0.84 - bw / 2, max(W * 0.04 + bw / 2, bcx))
        pp = eb(self.be(t, 0.3))
        bub = Image.new("RGBA", (W, H), (0, 0, 0, 0)); bd = ImageDraw.Draw(bub)
        bd.ellipse((bcx - bw / 2, bcy - bh / 2, bcx + bw / 2, bcy + bh / 2), fill=(255, 255, 255, 240))
        for (x, y), rr in [(k2, 26), (k1, 15)]:
            bd.ellipse((x - rr, y - rr, x + rr, y + rr), fill=(255, 255, 255, 240))
        s = self.p.get("szoveg", "megérdemlem?"); n = int(len(s) * lin((t - self.t0 - 0.25) / 0.6))
        szoveg(bd, (bcx, bcy), s[:n], KEZ(92), KEK)
        r.alpha_composite(skala(bub, 0.4 + 0.6 * pp, k1[0], k1[1]))
        return atlatszo(arnyek(r), self.ki(t))

# ---------------------------------------------------------------- G03 számláló
class Szamlalo(Elem):
    """G03: szám felpörög `cel`-ig (ezres tagolással), alatta dőlt/sans sor; opció: emberikonok, ragyogás."""
    max_skala = 1.4
    min_skala = 0.75
    hangok = [("02_ui_app/pop_03.wav", 0.0, -15), ("03_grafika_rajz/csillogas_01.wav", 0.8, -15)]
    kiirja = True
    def hang_esemenyek(self):
        if "hangok" in self.p: return super().hang_esemenyek()
        p = self.p; porg = p.get("porges", 0.8); nev = getattr(self, "id", "Szamlalo")
        penz = p.get("penz") or "forint" in (p.get("alatta", "") + p.get("utotag", "")).lower() or "ft" in p.get("utotag", "").lower()
        if penz:   # szakmai gyakorlat: felpörgés alatt pénzszámolás, a végén „ka-ching” (2026-11-06)
            # 2026-11-06 (MZA_26_11_11): a felhasználó „igazi cash machine” hangot kért (kar meghúzása + csengő), nem csak
            # pénzszámolást: a régi pénztárgép karja a szám megjelenésekor húzódik (a fájlban 0,6 s-nál), a csengő ~1,5 s-nál.
            h = [("08_penz_vasarlas/penztargep_kar_01.wav", -0.6, -9), ("08_penz_vasarlas/penzszamolo_02.wav", 0.0, -15)]
        else:
            h = [("02_ui_app/pop_03.wav", 0.0, -15), ("02_ui_app/szamlalo_kattogas_03.wav", 0.05, -15), ("03_grafika_rajz/csillogas_01.wav", porg, -14)]
        return [{"fajl": f, "t": round(self.t0 + o, 3), "db": db, "elem": nev} for f, o, db in h]
    def rajzol(self, t, ctx):
        p = self.p; r = reteg(); d = ImageDraw.Draw(r); y = H * self.y_fent - 20
        pp = eo(lin((t - self.t0) / p.get("porges", 0.8)))
        ert = int(round(p["cel"] * pp)); sz = f"{ert:,}".replace(",", " ") + p.get("utotag", "")
        # a végső (leghosszabb) számhoz méretezve, hogy a ragyogással együtt beférjen (0,80 W): különben a rajzolásnál már
        # levágódott a széle, mielőtt az ütközésmegoldó kicsinyítette volna (2026-11-06: „1 000 000 Ft”)
        veg = f"{p['cel']:,}".replace(",", " ") + p.get("utotag", ""); m = p.get("meret", 230)
        bb = ANTON(m).getbbox(veg, stroke_width=10); m = int(min(m, m * 0.80 * W / max(1, bb[2] - bb[0])))
        if p.get("ora"):   # 2026-11-06 (MZA_26_11_11): idő-számlálónál animált óra a szám mellett (a felhasználó kérése)
            R = 120; wv = ANTON(m).getbbox(veg, stroke_width=10); wv = wv[2] - wv[0]; x_ = (W - (2 * R + 50 + wv)) / 2
            ora_rajzol(d, x_ + R, y, R, pp, eb(lin((t - self.t0) / 0.3)))
            szoveg(d, (x_ + 2 * R + 50, y), sz, ANTON(m), ARANY, 10, KEK, anchor="lm")
        else:
            szoveg(d, (W / 2, y), sz, ANTON(m), ARANY, 10, KEK)
        if p.get("penzeso"):   # 2026-11-06 (MZA_26_11_11): pénznél bankjegyek repülnek ki a szám mögül (a felhasználó kérése)
            pl = penzeso_reteg(t - self.t0, W / 2, y, p.get("porges", 0.8))
            r2 = reteg(); r2.alpha_composite(pl); r2.alpha_composite(r); r = r2; d = ImageDraw.Draw(r)
        if p.get("pirulak"):   # 2026-11-07 (MZB_26_11_10, „28 pirula”): pirulák pattannak ki a szám mögül
            pl = pirulaeso_reteg(t - self.t0, W / 2, y, p.get("porges", 0.8))
            r2 = reteg(); r2.alpha_composite(pl); r2.alpha_composite(r); r = r2; d = ImageDraw.Draw(r)
        if p.get("emberek"):
            for i in range(9):
                pe = eb(lin((t - self.t0 - 0.3 - i * 0.06) / 0.2))
                if pe <= 0: continue
                x = 160 + i * 95; yy = y + 190; k = pe
                d.ellipse((x - 22 * k, yy - 48 - 22 * k, x + 22 * k, yy - 48 + 22 * k), fill=FEHER)
                d.rounded_rectangle((x - 38 * k, yy - 18, x + 38 * k, yy - 18 + 58 * k), 30, fill=FEHER)
        if p.get("alatta"):
            f = PLAY(110) if p.get("alatta_dolt") else JOS(84)   # 56 -> 84: ne legyen kisebb a karaokénál (2026-11-06)
            szoveg(d, (W / 2, y + (300 if p.get("emberek") else 165)), p["alatta"], f, KREM if p.get("alatta_dolt") else FEHER, 5, KEK)
        r = arnyek(r)
        if p.get("ragyog"): r = ragyogas(r, (255, 215, 120), 34, int(70 + 60 * pp))
        return atlatszo(r, self.be(t, 0.2) * self.ki(t))

# ---------------------------------------------------------------- G14 mentés-ikon / komment-buborék
class MentesIkon(Elem):
    """G14a: könyvjelző-ikon felpattan a kép jobb alsó részén, és alulról aranyra töltődik."""
    max_skala = 1.0
    hangok = [("02_ui_app/pop_02.wav", 0.0, -14), ("02_ui_app/kattintas_02.wav", 0.4, -15)]
    hely = "also"
    # 2026-11-21 (MZA_26_11_26, a felhasználó, ÁLTALÁNOS SZABÁLY: „a mentsd le-nél icipici ikont tesztek oda, pedig fentre
    # egy sokkal nagyobb kifér”): alapból NAGY ikon a fej fölötti sávban, a fejjel ellentétes felső sarokban
    # (`meret` 2,4; `x`, `y` kézzel). A régi kicsi, jobb alsó változat: "nagy": false.
    def __init__(self, t0, t1, **p):
        super().__init__(t0, t1, **p)
        self.nagy = p.get("nagy", True)
        if self.nagy: self.hely = "fej_folott"
    def doboz(self):
        if self.foglalt or not self.nagy: return super().doboz()
        cy = self.p.get("y", 0.2); return (cy - 0.09, cy + 0.12)
    def rajzol(self, t, ctx):
        r = reteg(); d = ImageDraw.Draw(r)
        if self.nagy:
            k = float(self.p.get("meret", 2.4))
            fx = getattr(self, "fej_x", 0.5)
            cx = int(W * self.p.get("x", 0.24 if fx >= 0.5 else 0.76)); cy = int(H * self.p.get("y", 0.2))
        else:
            k = 1.0; cx, cy = 840, int(H * 0.66)
        pp = eb(self.be(t, 0.3)); tl = lin((t - self.t0 - 0.35) / 0.5)
        ik = Image.new("RGBA", (W, H), (0, 0, 0, 0)); idr = ImageDraw.Draw(ik)
        # (fehér háttér-négyzet NINCS: a felhasználó csak magát az ikont kérte, 2026-11-06)
        poly = [(cx - 45 * k, cy - 60 * k), (cx + 45 * k, cy - 60 * k), (cx + 45 * k, cy + 62 * k), (cx, cy + 28 * k), (cx - 45 * k, cy + 62 * k)]
        vast = int(9 * (k ** 0.6))
        if self.nagy: idr.polygon(poly, outline=KEK, width=vast + 8)   # nagyban sötét kontúr is (a háttér előtt olvasható)
        idr.polygon(poly, outline=FEHER, width=vast)
        if tl > 0:
            m = Image.new("L", (W, H), 0); ImageDraw.Draw(m).polygon(poly, fill=255)
            cut = int(cy + 62 * k - 122 * k * tl); ImageDraw.Draw(m).rectangle((0, 0, W, cut), fill=0)
            arany = Image.new("RGBA", (W, H), ARANY + (255,)); ik.paste(arany, (0, 0), m)
            idr.polygon(poly, outline=FEHER, width=vast)
        szoveg(idr, (cx, cy + 62 * k + 78), self.p.get("felirat", "MENTSD LE"), BEBAS(int(64 * (1.6 if self.nagy else 1))), ARANY, 5, KEK)
        r.alpha_composite(skala(ik, pp, cx, cy))
        return atlatszo(arnyek(r), self.ki(t))

class KommentBuborek(Elem):
    """G14b / G17: komment-buborék (avatar + név + kulcsszó) alulról felcsúszik és felpattan; a kulcsszó begépelődik."""
    max_skala = 1.0
    hangok = [("02_ui_app/ertesites_02.wav", 0.0, -15), ("02_ui_app/uzenet_kuldes_02.wav", 0.8, -17)]
    hely = "also"
    def rajzol(self, t, ctx):
        r = reteg(); bx, by = 150, int(H * 0.55); pp = eb(self.be(t, 0.35))
        b = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(b)
        d.rounded_rectangle((bx, by, bx + 640, by + 170), 40, fill=(255, 255, 255, 245))
        d.polygon([(bx + 80, by + 165), (bx + 60, by + 230), (bx + 150, by + 165)], fill=(255, 255, 255, 245))
        d.ellipse((bx + 30, by + 35, bx + 130, by + 135), fill=ARANY)
        szoveg(d, (bx + 160, by + 58), self.p.get("nev", "te"), JOS(40), (120, 120, 130), anchor="lm")
        s = self.p.get("szoveg", "ÉRDEKEL"); n = int(len(s) * lin((t - self.t0 - 0.3) / 0.5)) if t - self.t0 > 0.3 else 0
        szoveg(d, (bx + 160, by + 115), s[:n], ANTON(72), KEK, anchor="lm")
        if n == len(s): d.ellipse((bx + 560, by + 55, bx + 610, by + 105), fill=VOROS)   # „szív”: elküldve
        b = skala(b, 0.6 + 0.4 * pp, bx + 100, by + 200)
        r.alpha_composite(b, (0, int((1 - eo(self.be(t, 0.3))) * 120)))
        return atlatszo(arnyek(r), self.ki(t))


# ---------------------------------------------------------------- segédrajzolók: óra, bankjegy (2026-11-06, MZA_26_11_11)
def ora_rajzol(d, cx, cy, R, pp, be=1.0):
    """Analóg óra: a kismutató `pp` (0..1) alatt egy teljes kört tesz meg (12 óra), a nagymutató 12-t."""
    R = R * max(0.01, be)
    d.ellipse((cx - R, cy - R, cx + R, cy + R), fill=KEK + (215,), outline=FEHER, width=max(2, int(R * 0.1)))
    for i in range(12):
        a = math.radians(i * 30); r0 = R * (0.70 if i % 3 else 0.62)
        d.line((cx + r0 * math.sin(a), cy - r0 * math.cos(a), cx + R * 0.84 * math.sin(a), cy - R * 0.84 * math.cos(a)),
               fill=FEHER, width=max(2, int(R * (0.06 if i % 3 == 0 else 0.035))))
    for hossz, vast, szog in ((0.50, 0.10, 360 * pp), (0.74, 0.06, 360 * 12 * pp)):
        a = math.radians(szog)
        d.line((cx, cy, cx + R * hossz * math.sin(a), cy - R * hossz * math.cos(a)), fill=ARANY, width=max(2, int(R * vast)))
    d.ellipse((cx - R * 0.09, cy - R * 0.09, cx + R * 0.09, cy + R * 0.09), fill=ARANY)

_BANKJEGY = {}
def bankjegy(w=230, h=112):
    """Általános (nem valódi) bankjegy-sprite: zöldes lap, sötétkék keret, arany kör és „Ft”."""
    if (w, h) not in _BANKJEGY:
        b = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(b)
        d.rounded_rectangle((0, 0, w - 1, h - 1), 10, fill=(178, 205, 150, 255), outline=KEK, width=5)
        d.rounded_rectangle((12, 12, w - 13, h - 13), 6, outline=(90, 130, 80, 255), width=3)
        d.ellipse((w * 0.62, h * 0.2, w * 0.62 + h * 0.6, h * 0.8), fill=ARANY + (255,), outline=KEK, width=3)
        szoveg(d, (w * 0.30, h / 2), "Ft", ANTON(int(h * 0.5)), KEK)
        _BANKJEGY[(w, h)] = b
    return _BANKJEGY[(w, h)]

def penzeso_reteg(tt, x0, y0, porg=0.8, db=12):
    """Bankjegyek repülnek ki a szám mögül oldalra, lapos ívben (fölfelé a platform-UI, lefelé az arc miatt nem mehetnek
    messzire), forogva. Determinisztikus (rögzített mag)."""
    r = reteg(); rng = np.random.default_rng(7)
    for i in range(db):
        side = -1 if i % 2 else 1; ts = 0.05 + i * (porg * 0.8 / db)
        dx = side * rng.uniform(220, 400); vy = rng.uniform(60, 120); spin = rng.uniform(-1.2, 1.2)
        sk = rng.uniform(0.55, 0.85); rot0 = rng.uniform(-25, 25); dy_v = rng.uniform(-30, 30)
        u = (tt - ts) / 1.0
        if u <= 0: continue
        u = min(u, 1.0); ue = eo(u)
        x = x0 + dx * ue; y = y0 - vy * math.sin(math.pi * min(1, u * 1.1)) + dy_v * ue
        bj = bankjegy(); bj = bj.resize((int(bj.width * sk), int(bj.height * sk)), Image.BICUBIC)
        bj = bj.rotate(rot0 + 360 * spin * u, expand=True, resample=Image.BICUBIC)
        r.alpha_composite(bj, (int(x - bj.width / 2), int(y - bj.height / 2)))
    return r

# ---------------------------------------------------------------- G18 akkumulátor („nem elég” 2. változat)
class Akku(Elem):
    """G18: akkumulátor-ikon (pl. a fizetés): szegmensenként töltődik `szint`-ig, megáll, a töltés pirosra vált és villog,
    alatta remegő `cimke` (alap „NEM ELÉG”), fölötte kis `felirat`. A G12 mérő másik kinézete (2026-11-06, MZA_26_11_11)."""
    hangok = [("02_ui_app/szamlalo_kattogas_02.wav", 0.1, -16), ("02_ui_app/buzzer_01.wav", 0.75, -16)]
    kiirja = True
    min_skala = 0.9
    def rajzol(self, t, ctx):
        p = self.p; r = reteg(); d = ImageDraw.Draw(r); tt = t - self.t0
        bw, bh = 600, 230; x0 = (W - bw) / 2 - 22; y = H * self.y_fent - 60
        if p.get("felirat"): szoveg(d, (W / 2, y - 70), p["felirat"], JOS(96), FEHER, 5, KEK)
        d.rounded_rectangle((x0, y, x0 + bw, y + bh), 42, outline=FEHER, width=14, fill=(0, 0, 0, 100))
        d.rounded_rectangle((x0 + bw + 8, y + bh * 0.3, x0 + bw + 48, y + bh * 0.7), 12, fill=FEHER)
        n, g, pad = 5, 16, 26; sw = (bw - 2 * pad - (n - 1) * g) / n
        cel = max(1, round(p.get("szint", 0.35) * n)); toltott = min(cel, int(max(0, tt - 0.1) / 0.17) + (tt > 0.1))
        tv = 0.1 + cel * 0.17 + 0.12; vege = tt > tv
        for i in range(toltott):
            szin = ARANY
            if vege: szin = VOROS if int((tt - tv) * 7) % 2 == 0 else (225, 70, 70)
            d.rounded_rectangle((x0 + pad + i * (sw + g), y + pad, x0 + pad + i * (sw + g) + sw, y + bh - pad), 16, fill=szin)
        if vege:
            pc = lin((tt - tv) / 0.2)
            ra = math.sin(min(1, (tt - tv) / 0.35) * math.pi * 3) * 12 * (1 - pc * 0.5)
            c = reteg(); cd = ImageDraw.Draw(c)
            szoveg(cd, (W / 2 + ra, y + bh + 105), p.get("cimke", "NEM ELÉG"), ANTON(130), VOROS, 7, FEHER)
            r.alpha_composite(skala(c, 1.35 - 0.35 * eb(pc), W / 2, y + bh + 105))
        return atlatszo(arnyek(r), self.be(t) * self.ki(t))

# ---------------------------------------------------------------- G19 pulzus (fájdalom)
class Pulzus(Elem):
    """G19: EKG-pulzusgörbe rajzolódik ki balról jobbra, a közepén kiugrik (fájdalom-csúcs), a görbe pirosra vált és
    megremeg, alatta remegő piros `cimke` (alap „FÁJNI FOG”), fölötte kis `felirat`. Az akku helyett a fájdalomra/nehézségre
    (2026-11-07, STA_26_11_12: a felhasználó a „FÁJNI FOG”-ra más ábrázolást kért, mint az akku)."""
    hangok = [("02_ui_app/beep_01.wav", 0.15, -18), ("02_ui_app/hiba_01.wav", 0.5, -15)]
    kiirja = True
    min_skala = 0.9
    def rajzol(self, t, ctx):
        p = self.p; r = reteg(); d = ImageDraw.Draw(r); tt = t - self.t0
        x0, x1 = 150, W - 190; y = H * self.y_fent + 10; ah = 150
        if p.get("felirat"): szoveg(d, (W / 2, y - ah - 40), p["felirat"], JOS(96), FEHER, 5, KEK)
        # görbe: alapvonal, két kis hullám, középen nagy csúcs (le-fel-le), majd újra alapvonal
        pontok = []
        for i in range(161):
            u = i / 160; x = x0 + (x1 - x0) * u; v = 0.0
            for c, a_, w_ in ((0.18, 0.18, 0.025), (0.82, 0.18, 0.025)): v += a_ * math.exp(-((u - c) / w_) ** 2)
            if 0.44 < u < 0.47: v -= 0.35 * (u - 0.44) / 0.03
            elif 0.47 <= u < 0.50: v += -0.35 + 1.35 * (u - 0.47) / 0.03
            elif 0.50 <= u < 0.54: v += 1.0 - 1.45 * (u - 0.50) / 0.04
            elif 0.54 <= u < 0.57: v += -0.45 + 0.45 * (u - 0.54) / 0.03
            pontok.append((x, y - v * ah))
        rajz = eo(lin(tt / 0.6)); n = max(2, int(len(pontok) * rajz))
        csucs = tt > 0.32
        rez = math.sin(tt * 55) * 6 * lin((tt - 0.32) / 0.1) * (1 - lin((tt - 0.9) / 0.4)) if csucs else 0
        szin = VOROS if csucs else ARANY
        pt = [(x + rez, yy) for x, yy in pontok[:n]]
        d.line(pt, fill=(255, 255, 255, 230), width=30, joint="curve")   # erős fehér kontúr: a bordó sötét háttéren is látsszon
        d.line(pt, fill=szin, width=14, joint="curve")
        hx, hy = pt[-1]; d.ellipse((hx - 16, hy - 16, hx + 16, hy + 16), fill=FEHER)
        if csucs:
            pc = lin((tt - 0.5) / 0.2)
            if pc > 0:
                ra = math.sin(min(1, (tt - 0.5) / 0.35) * math.pi * 3) * 12 * (1 - pc * 0.5)
                c = reteg(); cd = ImageDraw.Draw(c)
                szoveg(cd, (W / 2 + ra, y + 160), p.get("cimke", "FÁJNI FOG"), ANTON(130), VOROS, 7, FEHER)
                r.alpha_composite(skala(c, 1.35 - 0.35 * eb(pc), W / 2, y + 160))
        return atlatszo(arnyek(r), self.be(t) * self.ki(t))

# ---------------------------------------------------------------- G17b komment-beviteli mező
class KommentMezo(Elem):
    """G17b: komment-beviteli mező, ahogy a platformokon: a kulcsszó NAGYBETŰVEL, nagyban begépelődik, a kurzor villog,
    a küldés gomb aranyra vált és megnyomódik. (2026-11-06, MZA_26_11_11: a felhasználó a buborék helyett ezt kérte.)"""
    max_skala = 1.0
    hely = "also"
    kiirja = True
    hangok = [("02_ui_app/pop_02.wav", 0.0, -15), ("02_ui_app/gepeles_telefon_01.wav", 0.3, -15), ("02_ui_app/kattintas_02.wav", 1.0, -14)]
    def rajzol(self, t, ctx):
        tt = t - self.t0; y = int(H * self.p.get("y", 0.62)); x0, x1, h = 60, int(W * 0.85), 200
        b = reteg(); d = ImageDraw.Draw(b)
        d.rounded_rectangle((x0, y, x1, y + h), h // 2, fill=(255, 255, 255, 250))
        d.ellipse((x0 + 28, y + 38, x0 + 152, y + 162), fill=ARANY)
        s = self.p.get("szoveg", "ÉRDEKEL").upper(); n = int(round(len(s) * lin((tt - 0.3) / 0.6))) if tt > 0.3 else 0
        tx = x0 + 185; f = ANTON(124)
        if n == 0: szoveg(d, (tx, y + h / 2), self.p.get("helyorzo", "Írj kommentet..."), JOS(54), (150, 150, 160), anchor="lm")
        else: szoveg(d, (tx, y + h / 2 + 4), s[:n], f, KEK, anchor="lm")
        kx = tx + (f.getlength(s[:n]) if n else 0) + 10
        if (n < len(s) or int(tt * 4) % 2 == 0) and tt < 1.0: d.rectangle((kx, y + 45, kx + 8, y + h - 45), fill=ARANY)
        gx, gy = x1 - 95, y + h / 2; kesz = n == len(s)
        pr = lin((tt - 1.0) / 0.1) * (1 - lin((tt - 1.12) / 0.12)); R = 62 * (1 - 0.18 * pr)
        d.ellipse((gx - R, gy - R, gx + R, gy + R), fill=ARANY if kesz else (210, 210, 215))
        d.polygon([(gx - R * 0.42, gy - R * 0.5), (gx + R * 0.55, gy), (gx - R * 0.42, gy + R * 0.5), (gx - R * 0.2, gy)], fill=FEHER)
        b = skala(b, 0.7 + 0.3 * eb(self.be(t, 0.35)), (x0 + x1) / 2, y + h / 2)
        r = reteg(); r.alpha_composite(b, (0, int((1 - eo(self.be(t, 0.3))) * 120)))
        if self.p.get("fejlec"):   # 2026-12-13 (K1212_01): a felszólítás a fej fölött, ugyanabban az elemben (nem második matrica)
            d = ImageDraw.Draw(r); s_ = self.p["fejlec"]; f_ = JOS(84); fy = H * self.p.get("fejlec_y", 0.155); bw = f_.getlength(s_) + 90
            d.rounded_rectangle((W / 2 - bw / 2, fy - 68, W / 2 + bw / 2, fy + 68), 68, fill=KEK)
            szoveg(d, (W / 2, fy + 4), s_, f_, ARANY, anchor="mm")
        return atlatszo(arnyek(r), self.ki(t))

# ================================================================ KÉP-ELEMEK
class PunchIn(Elem):
    """C01: ráközelítés (`zoom`, alap 1.35) a fej köré; kemény ugrás (jump-cut hatás), nem animált, rövid suhanással.
    2026-11-07 (MZB_26_11_10, 2. kör): az 1,12–1,25-ös ráközelítés egy folyamatos snitten belül kamera-ugrálásnak, hibának
    hatott. Legalább 1,3 kell, hogy szándékos vágásnak látsszon (a felhasználó választása: 1,35 éles ugrás)."""
    tipus = "kep"; hely = None
    hangok = [("01_atmenetek/whoosh_rovid_02.wav", -0.04, -20)]
    def doboz(self): return None
    def kep(self, f, t, ctx):
        z = self.p.get("zoom", 1.35); cx, cy = self.kozep[0] * W, self.kozep[1] * H
        M = np.array([[z, 0, cx * (1 - z)], [0, z, cy * (1 - z)]], np.float32)
        return cv2.warpAffine(f, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)

    def elhelyez(self, ctx):
        # RÖGZÍTETT középpont a szakasz átlagos arc-helyéből (2026-11-06: a kockánkénti követés „rángatott”, mert az
        # arcfelismerés minden 2. kockán fut, közte a durvább becslés -> a középpont ugrált)
        super().elhelyez(ctx)
        fejek = [ctx.fej(i) for i in range(int(self.t0 * ctx.fps), int(self.t1 * ctx.fps)) if ctx.fej(i)]
        self.kozep = ((float(np.median([(f[0] + f[2]) / 2 for f in fejek])), float(np.median([(f[1] + f[3]) / 2 for f in fejek])))
                      if fejek else (0.5, 0.4))
        # 2026-11-07 (STA_26_11_12): a fej közepe körüli 1,35-ös nagyításnál az áll .80 alá csúszott, a homlok .20 fölé ->
        # sehol nem maradt hely a karaokénak (a folyamatos arckerülés elrejtette volna). A középpont lejjebb kerül annyira,
        # hogy a nagyított áll legfeljebb "all_max" (alap .70) legyen: a felirat elfér az áll alatt, az arc felfelé nő.
        if fejek and self.p.get("kar_hely", True):
            z = self.p.get("zoom", 1.35); all_ = float(np.percentile([f[3] for f in fejek], 98)); T = float(self.p.get("all_max", 0.70))
            if z > 1 and all_ < T + 0.12:
                self.kozep = (self.kozep[0], min(0.98, max(self.kozep[1], (z * all_ - T) / (z - 1))))
        # 2026-11-26 (INTV_26_11_14): tárgyra (pl. a csörgő telefonra az asztalon) ráközelítés: param "kozep": [x, y] (0..1)
        if "kozep" in self.p: self.kozep = tuple(float(v) for v in self.p["kozep"])
        self._fps = ctx.fps
    # 2026-12-19 (MZB_26_12_26, a felhasználó: „nagyon látszik a 16-os szám előtt”): a hook-cím alatti punch-in a képet
    # nagyította, az RVM-maszkot nem -> a nagyított fej teteje (haj) a maszkon kívül esett, a mögöttes cím rálógott.
    def maszk_atalakit(self, mk, gi):
        if mk is None or not self.el(gi / self._fps): return mk
        z = self.p.get("zoom", 1.35); cx, cy = self.kozep[0] * W, self.kozep[1] * H
        M = np.array([[z, 0, cx * (1 - z)], [0, z, cy * (1 - z)]], np.float32)
        return cv2.warpAffine(mk.astype(np.float32), M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    def atalakit(self, box, t):
        if not self.el(t) or box is None: return box
        z = self.p.get("zoom", 1.35); cx, cy = self.kozep
        return (cx + (box[0] - cx) * z, cy + (box[1] - cy) * z, cx + (box[2] - cx) * z, cy + (box[3] - cy) * z)

class LassuZoom(Elem):
    """2026-12-20 (STA_26_12_20, a felhasználó: „pár belenagyítás a fontosabb résznél”): LASSÚ, folyamatos ráközelítés
    (nem ugrás): `zoom` (alap 1,12) felé `be` s alatt (alap 1,2), a végén `ki` s alatt (alap 0,8) vissza. A nagyítás a fej TETEJE
    (a haj) körül történik, így a fej fölötti sáv (felirat) szabad marad, az arc lefelé nő. Hang nincs."""
    tipus = "kep"; hely = None; hangok = []
    def doboz(self): return None
    def _z(self, t):
        z = self.p.get("zoom", 1.12); be = self.p.get("be", 1.2); ki = self.p.get("ki", 0.8)
        a = eo(min(1, max(0, (t - self.t0) / be))); b = eo(min(1, max(0, (self.t1 - t) / ki)))
        return 1 + (z - 1) * a * b
    def elhelyez(self, ctx):
        super().elhelyez(ctx)
        self.kozep = (self.fej_x, self.fej_teto) if "kozep" not in self.p else tuple(float(v) for v in self.p["kozep"])
    def kep(self, f, t, ctx):
        z = self._z(t); cx, cy = self.kozep[0] * W, self.kozep[1] * H
        M = np.array([[z, 0, cx * (1 - z)], [0, z, cy * (1 - z)]], np.float32)
        return cv2.warpAffine(f, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    def atalakit(self, box, t):
        if not self.el(t) or box is None: return box
        z = self._z(t); cx, cy = self.kozep
        return (cx + (box[0] - cx) * z, cy + (box[1] - cy) * z, cx + (box[2] - cx) * z, cy + (box[3] - cy) * z)

class FrameBreak(Elem):
    """K01: a kép lekerekített kártyába szűkül (mögötte a saját elmosott, sötétített képe), az alak „kilóg” a kártya tetején.
    Kell hozzá az alak-maszk (RVM) erre az időre."""
    hangok = [("01_atmenetek/swipe_02.wav", 0.0, -15)]
    tipus = "kep"; hely = None
    def doboz(self): return None
    # 2026-11-07 (STA_26_11_12): "kicsinyit" (alap 0,18) és "kartya" (alap igen). kartya=false = „hátralépés”: a kép az alsó
    # él körül kicsinyedik az elmosott saját háttere előtt, kártya és keret nélkül -> közelin hely lesz a fej fölött a
    # díszítésnek, és nem mindig a keretes mód jön (a felhasználó: „legyen változatos, ne mindig a keretes”).
    def _s(self, t): return 1 - self.p.get("kicsinyit", 0.18) * eo(self.be(t, 0.35)) * eo(self.ki(t) if self.t1 - t < KI else 1)
    def atalakit(self, box, t):
        if not self.el(t) or box is None: return box
        s = self._s(t)
        return (0.5 + (box[0] - 0.5) * s, 1 + (box[1] - 1) * s, 0.5 + (box[2] - 0.5) * s, 1 + (box[3] - 1) * s)
    def kep(self, f, t, ctx):
        pb = eo(self.be(t, 0.35)) * eo(self.ki(t) if self.t1 - t < KI else 1)
        s = 1 - self.p.get("kicsinyit", 0.18) * pb
        hatter = cv2.GaussianBlur(cv2.resize(f, (W // 4, H // 4)), (0, 0), 6); hatter = cv2.resize(hatter, (W, H)) * (1 - 0.45 * pb)
        # skálázás az ALSÓ él körül: a kép alja a képernyő alján marad -> a láb nem vágódik le (2026-11-06)
        M = np.array([[s, 0, W / 2 * (1 - s)], [0, s, H * (1 - s)]], np.float32)
        kicsi = cv2.warpAffine(f, M, (W, H), flags=cv2.INTER_LINEAR)
        # kártya: a kicsinyített kép közepe, a teteje lejjebb -> a fej/váll kilóg
        x0, x1 = W / 2 - W * s / 2 + 40, W / 2 + W * s / 2 - 40
        # a kártya KÖZÉPEN marad (eredeti hatás): a teteje .46-ig, az alja .85-ig húzódik be -> felül a fej, alul a láb
        # lóg ki, és mivel a kép az alsó él körül kicsinyedik, a láb a képernyő aljáig ér (2026-11-06)
        y0, y1 = H * 0.46 * pb, H - H * 0.15 * pb
        if not self.p.get("kartya", True):   # hátralépés: a teljes kicsinyített kép látszik, kártya/keret nélkül
            x0, x1, y0, y1 = W / 2 - W * s / 2, W / 2 + W * s / 2, H * (1 - s), H
        kartya = np.zeros((H, W), np.uint8); cv2.rectangle(kartya, (int(x0), int(y0)), (int(x1), int(y1)), 255, -1)
        kartya = cv2.GaussianBlur(kartya, (0, 0), 1.5).astype(np.float32)[..., None] / 255
        ki = hatter * (1 - kartya) + kicsi * kartya
        mk = ctx.maszk(ctx.gi) if self.p.get("kartya", True) else None
        if mk is not None:
            mks = cv2.warpAffine(mk, M, (W, H), flags=cv2.INTER_LINEAR)[..., None]
            ki = ki * (1 - mks) + kicsi * mks
        if pb > 0.05 and self.p.get("kartya", True):   # vékony fehér keret a kártyán
            keret = np.zeros((H, W), np.uint8); cv2.rectangle(keret, (int(x0), int(y0)), (int(x1), int(y1)), 255, 4)
            kr = keret.astype(np.float32)[..., None] / 255 * pb * (1 - (mks if mk is not None else 0))
            ki = ki * (1 - kr) + 255 * kr
        return ki

class OsztottBroll(Elem):
    """M07/K04: osztott kép: felül B-roll (`fajl`, `kezdet`), alul a beszélő a fej köré vágva (az arc mindig látszik)."""
    hangok = [("01_atmenetek/swipe_03.wav", 0.0, -15)]
    tipus = "kep"; hely = "teljes"
    def doboz(self): return (0.0, 0.5)
    def elhelyez(self, ctx):
        super().elhelyez(ctx)
        cap = cv2.VideoCapture(self.p["fajl"]); fps = cap.get(cv2.CAP_PROP_FPS) or 25
        cap.set(cv2.CAP_PROP_POS_MSEC, self.p.get("kezdet", 0) * 1000); self.kepek = []
        for _ in range(int((self.t1 - self.t0 + 0.3) * fps) + 2):
            ok, k = cap.read()
            if not ok: break
            h, w = k.shape[:2]; kh = H if self.p.get("teljes") else H // 2; cel = W / kh
            if w / h > cel: nw = int(h * cel); x_ = int((w - nw) * self.p.get("x", 0.5)); k = k[:, x_:x_ + nw]
            else: nh = int(w / cel); k = k[(h - nh) // 2:(h - nh) // 2 + nh]
            self.kepek.append(cv2.resize(k, (W, kh), interpolation=cv2.INTER_AREA)[..., ::-1].copy())   # uint8: float32-ben 3 B-roll 5,7 GB volt, szálanként (2026-12-07)
        self.bfps = fps
        fejek = [ctx.fej(i) for i in range(int(self.t0 * ctx.fps), int(self.t1 * ctx.fps)) if ctx.fej(i)]
        fy = float(np.median([(f[1] + f[3]) / 2 for f in fejek])) if fejek else 0.38
        self.y0 = int(np.clip(fy * H - H * 0.12, 0, H / 2))   # a fej az alsó fél felső részén (.62), a karaoke a választóvonalon
    def atalakit(self, box, t):
        if not self.el(t) or box is None: return box
        if self.p.get("teljes"): return None            # teljes képes B-roll: nincs arc a képen
        d = 0.5 - self.y0 / H; return (box[0], box[1] + d, box[2], box[3] + d)
    def doboz(self): return None if self.p.get("teljes") else (0.0, self.p.get("felirat_hely", 0.5))   # < 0.5: a felirat a B-roll aljára is kerülhet (különben a beszélő fölött nincs hely)
    def kep(self, f, t, ctx):
        if self.p.get("teljes"):   # 2026-11-06 (MZA_26_11_11): teljes képes B-roll (kemény vágás be/ki, a vágás látsszon)
            i = min(len(self.kepek) - 1, int((t - self.t0) * self.bfps)); return self.kepek[i].astype(np.float32)
        pb = eo(self.be(t, 0.25)) * (eo(self.ki(t)) if self.t1 - t < KI else 1)
        i = min(len(self.kepek) - 1, int((t - self.t0) * self.bfps)); b = self.kepek[i].astype(np.float32)
        y0 = self.y0                                          # rögzített (a kockánkénti követés rángatott)
        also = f[y0:y0 + H // 2]
        ki = f.copy(); eltol = int((1 - pb) * H / 2)
        ki[H // 2:] = also * pb + f[H // 2:] * (1 - pb)
        ki[:H // 2] = np.roll(b, -eltol, axis=0) * pb + f[:H // 2] * (1 - pb) if eltol < H // 2 else f[:H // 2]
        cv2.line(ki, (0, H // 2), (W, H // 2), ARANY, 6)
        return ki

class KeretMod(Elem):
    """K04 (automatikus): a videó kis kártyába kerül FENT, alatta szabad hely a grafikának. Az ütközésmegoldó teszi be,
    ha egy nagy elem sehogy sem fér el az arc és a tiltott zónák mellett (pl. a kimutatás-panel, 2026-11-06)."""
    hangok = [("01_atmenetek/swipe_01.wav", 0.0, -16)]
    tipus = "kep"; hely = None
    S, CY = 0.46, 0.30            # kártya-skála és a kártya közepének y-ja
    def doboz(self): return None
    def _p(self, t): return eo(self.be(t, 0.3)) * (eo(self.ki(t)) if self.t1 - t < KI else 1)
    def _geo(self, t):
        p = self._p(t); return p, 1 - (1 - self.S) * p, 0.5 + (self.CY - 0.5) * p
    def atalakit(self, box, t):
        if not self.el(t) or box is None: return box
        p, s, cy = self._geo(t)
        return (0.5 + (box[0] - 0.5) * s, cy + (box[1] - 0.5) * s, 0.5 + (box[2] - 0.5) * s, cy + (box[3] - 0.5) * s)
    def kep(self, f, t, ctx):
        p, s, cy = self._geo(t)
        hatter = cv2.resize(cv2.GaussianBlur(cv2.resize(f, (W // 4, H // 4)), (0, 0), 6), (W, H)) * (1 - 0.5 * p)
        M = np.array([[s, 0, W / 2 * (1 - s)], [0, s, cy * H - H / 2 * s]], np.float32)
        kicsi = cv2.warpAffine(f, M, (W, H), flags=cv2.INTER_LINEAR)
        x0, x1 = W / 2 - W * s / 2, W / 2 + W * s / 2; y0, y1 = cy * H - H * s / 2, cy * H + H * s / 2
        m = np.zeros((H, W), np.uint8); cv2.rectangle(m, (int(x0), int(y0)), (int(x1), int(y1)), 255, -1)
        m = cv2.GaussianBlur(m, (0, 0), 1.5).astype(np.float32)[..., None] / 255
        ki = hatter * (1 - m) + kicsi * m
        if p > 0.05: cv2.rectangle(ki, (int(x0), int(y0)), (int(x1), int(y1)), (255, 255, 255), 4)
        return ki

def fej_kimenet(disz, fej, i, fps):
    """A fej-doboz a KIMENETI képen (a kép-elemek: punch-in, frame break, osztott kép, keret átalakítása után)."""
    b = fej(i); t = i / fps
    for el in disz:
        if el.tipus == "kep": b = el.atalakit(b, t)
    return b

def utkozes_megoldas(disz, ctx, naplo=None):
    """Minden réteg-elemre: 7 időpontban lerajzolja (maszk-unió), és kockánként összeveti az arc KIMENETI helyével (+3%)
    és a tiltott zónákkal. Ütközésnél jelöltek: eltolás fel/le, tükrözés a másik oldalra, kicsinyítés (0,85 / 0,72) —
    az első ütközésmentes nyer. Ha egyik sem jó: KERETES MÓD (a videó fent kártyában, a grafika alatta).
    Visszaadja az új kép-elemeket (keret)."""
    LW, LH = W // 8, H // 8
    tilt = np.zeros((LH, LW), bool)
    for (x0, y0, x1, y1) in TILTOTT: tilt[int(y0 * LH):int(y1 * LH) + 1, int(x0 * LW):int(x1 * LW) + 1] = True
    uj = []
    for el in [e for e in disz if e.tipus == "reteg"]:
        mod_kenyszer = el.p.get("mod", "auto")       # keret: mindenképp keretes mód; sima: soha nem keretes
        if getattr(el, "sajat_hely", False):
            if naplo is not None: naplo.append(f"{getattr(el, 'id', el.__class__.__name__)} @{el.t0:.1f}: saját hely (a fejhez igazodik)")
            continue
        if el.p.get("fix_hely"):   # 2026-11-26 (INTV_26_11_12): kézi hely, a vizsgáló nem mozdítja (pl. kamera-átforgatásnál hamis arc-doboz); az állóképen ellenőrizd!
            if naplo is not None: naplo.append(f"{getattr(el, 'id', el.__class__.__name__)} @{el.t0:.1f}: kézi hely (fix_hely), állóképen ellenőrizd")
            continue
        m = np.zeros((LH, LW), np.uint8)
        for t in np.linspace(el.t0 + 0.12, el.t1 - 0.04, 7):
            r = el.rajzol(float(t), ctx)
            # alfa > 90: a ragyogás/árnyék halvány széle nem számít (2026-11-06: emiatt lett túl kicsi az 1 millió)
            if r is not None: m |= (cv2.resize(np.array(r)[..., 3], (LW, LH), interpolation=cv2.INTER_AREA) > 90).astype(np.uint8)
        if not m.any(): continue
        arc = np.zeros((LH, LW), bool)
        for i in range(int(el.t0 * ctx.fps), int(el.t1 * ctx.fps) + 1):
            b = fej_kimenet(disz + uj, ctx.fej, i, ctx.fps)
            if b:
                arc[max(0, int((b[1] - .03) * LH)):int((b[3] + .03) * LH) + 1, max(0, int((b[0] - .03) * LW)):int((b[2] + .03) * LW) + 1] = True
        akad = arc | tilt
        if os.environ.get("UTKOZES_DEBUG") and getattr(el, "id", "") == os.environ["UTKOZES_DEBUG"]:
            ys_, xs_ = np.nonzero(m); ya, xa = np.nonzero(arc)
            print(f"DEBUG {el.id} @{el.t0:.1f}: elem y {ys_.min()/LH:.2f}-{ys_.max()/LH:.2f} x {xs_.min()/LW:.2f}-{xs_.max()/LW:.2f} | "
                  f"arc y {ya.min()/LH if len(ya) else -1:.2f}-{ya.max()/LH if len(ya) else -1:.2f} x {xa.min()/LW if len(xa) else -1:.2f}-{xa.max()/LW if len(xa) else -1:.2f}", flush=True)
        ys, xs = np.nonzero(m); cx, cy = (xs.min() + xs.max()) / 2 / LW, (ys.min() + ys.max()) / 2 / LH
        terulet = m.sum(); jeloltek = []
        smax = float(el.p.get("max_skala", el.max_skala))
        smin = float(el.p.get("min_skala", el.min_skala))
        skalak = [x for x in (1.4, 1.3, 1.2, 1.1, 1.0, 0.9, 0.8, 0.7, 0.6, 0.5) if smin - 1e-6 <= x <= smax + 1e-6] or [smin]
        for s in skalak:
            for tuk in (False, True):
                for dy in (0, -0.015, 0.015, -0.03, 0.03, -0.045, 0.045, -0.06, 0.06, -0.08, 0.08, -0.10, 0.10, 0.14, 0.18, 0.28):
                    # a LEGNAGYOBB méret előbb, aztán a legkisebb eltolás, a tükrözés utoljára
                    jeloltek.append((-s, abs(dy), tuk, 0, s, (2 * (0.5 - cx)) if tuk else 0.0, dy))
            # 2026-11-06 (MZA_26_11_11): a fej MELLETT (a másik oldalán) is: „ha fent nem fér ki nagyobban, tegyük át az arcom
            # másik oldalára” — nagyobb méret oldalt előnyösebb, mint kicsi a fej fölött
            for dx in (-0.36, -0.30, -0.24, 0.24, 0.30, 0.36):
                for dy in (0.04, 0.08, 0.12, 0.16, 0.0):
                    jeloltek.append((-s, abs(dy) + abs(dx) * 0.5, False, 1, s, dx, dy))
        jeloltek.sort(); valasztott = None; legjobb = (1e9, None)
        for *_, s, dx, dy in jeloltek:
            M = np.array([[s, 0, cx * LW * (1 - s) + dx * LW], [0, s, cy * LH * (1 - s) + dy * LH]], np.float32)
            mm = cv2.warpAffine(m, M, (LW, LH), flags=cv2.INTER_NEAREST)
            if mm.sum() < terulet * s * s * 0.97: continue                 # kilógna a képből
            xs_m = np.nonzero(mm.any(0))[0]                             # oldalt legalább 3% margó (2026-11-06: a naptár „H”-ja levágódott)
            if len(xs_m) and (xs_m.min() < 0.03 * LW or xs_m.max() > 0.97 * LW): continue
            atfed = int((mm.astype(bool) & akad).sum())
            if atfed == 0:
                valasztott = (s, dx, dy, cx, cy); break
            if atfed < legjobb[0]: legjobb = (atfed, (s, dx, dy, cx, cy))
        # Tartalék (2026-11-06, MZA_26_11_11): ha a fej fölött/mellett sehol nincs ütközésmentes hely (közeli kép: a fej teteje
        # és a platform-UI között alig 9% marad), próbáljuk a fej ALATT (mellkas előtt), mielőtt az arcra lógna vagy keretbe menne.
        # Csak tartalék, így a korábban jóváhagyott elhelyezések nem változnak.
        if valasztott is None:
            for s in [x for x in (1.0, 0.9, 0.8, 0.7, 0.6) if smin - 1e-6 <= x <= smax + 1e-6]:
                for cel_y in (0.66, 0.62, 0.70, 0.58, 0.74):
                    dy = cel_y - cy
                    M = np.array([[s, 0, cx * LW * (1 - s)], [0, s, cy * LH * (1 - s) + dy * LH]], np.float32)
                    mm = cv2.warpAffine(m, M, (LW, LH), flags=cv2.INTER_NEAREST)
                    if mm.sum() < terulet * s * s * 0.97: continue
                    xs_m = np.nonzero(mm.any(0))[0]
                    if len(xs_m) and (xs_m.min() < 0.03 * LW or xs_m.max() > 0.97 * LW): continue
                    if not (mm.astype(bool) & akad).any():
                        valasztott = (s, 0.0, dy, cx, cy); break
                if valasztott: break
        # ha az elem idején már van képátalakító elem (frame break, osztott kép, keret), NEM teszünk rá még egy keretet
        # (2026-11-06: az „ezrei” címsor a frame break alatt keretes módba ment volna) -> a legkisebb átfedés
        mar_keretes = any(e.tipus == "kep" and not isinstance(e, PunchIn) and e.t0 < el.t1 and e.t1 > el.t0 for e in disz + uj)
        if mod_kenyszer == "keret" and not mar_keretes:
            valasztott = None                                  # a felhasználó keretet kért (pl. kimutatás)
        if valasztott is None and (mar_keretes or mod_kenyszer == "sima") and legjobb[1] is not None:
            valasztott = legjobb[1]
            # (2026-11-06) a napló a valódi okot írja: „sima” mód vagy már keretes kép; az átfedés > 0 = az ARCRA lóg, javítandó!
            ok_ = "mert már keretes a kép" if mar_keretes else "mert 'sima' mód (nincs keret)"
            if naplo is not None: naplo.append(f"{getattr(el, 'id', el.__class__.__name__)} @{el.t0:.1f}: legkisebb átfedés ({legjobb[0]} cella), {ok_}" + (" — FIGYELEM: az arcra lóg!" if legjobb[0] > 0 else ""))
        if valasztott is None:
            km = KeretMod(el.t0 - 0.05, el.t1); km.id = "K04(auto)"; uj.append(km)
            bw, bh = (xs.max() - xs.min() + 1) / LW, (ys.max() - ys.min() + 1) / LH
            s = min(1.0, 0.78 / bw, 0.22 / bh)
            valasztott = (s, 0.46 - cx, 0.69 - cy, cx, cy); el.kar_y = 0.575; mod = "KERETES MÓD"
        else:
            mod = "rendben" if valasztott[:3] == (1.0, 0.0, 0.0) else f"áthelyezve (skála {valasztott[0]}, dx {valasztott[1]:+.2f}, dy {valasztott[2]:+.2f})"
        el.tr = tuple(float(v) for v in valasztott)
        s, dx, dy, cx_, cy_ = el.tr
        el.foglalt = (cy_ + (ys.min() / LH - cy_) * s + dy, cy_ + (ys.max() / LH - cy_) * s + dy)
        if naplo is not None: naplo.append(f"{getattr(el, 'id', el.__class__.__name__)} @{el.t0:.1f}: {mod}")
    return uj

def atfedesek(disz, ctx):
    """2026-12-13 (K1212_01): két egyszerre látható szöveg-/grafikaréteg kirajzolt képpontjai nem metszhetik egymást (az „Írd kommentbe”
    felirat az „ÉRDEKEL” mezőbe lógott, keretes módban mindkettő ugyanoda került). Szándékos rétegezés: param "atfedhet": true."""
    hibak = []; r_ = [e for e in disz if e.tipus == "reteg" and not e.p.get("atfedhet")]
    for i_, a in enumerate(r_):
        for b in r_[i_ + 1:]:
            t0, t1 = max(a.t0, b.t0), min(a.t1, b.t1)
            if t1 - t0 < 0.3: continue
            for t in np.linspace(t0 + 0.2, t1 - 0.05, 4):
                x, y = a.vegso(float(t), ctx), b.vegso(float(t), ctx)
                if x is None or y is None: continue
                k = (np.array(x)[::4, ::4, 3] > 200) & (np.array(y)[::4, ::4, 3] > 200)
                if k.sum() > 40:
                    hibak.append(f"{getattr(a, 'id', '?')} és {getattr(b, 'id', '?')} egymásba lóg {t:.2f} s-nál ({int(k.sum()) * 16} képpont)"); break
    return hibak

# ---------------------------------------------------------------- K06 phone mockup
class Telefon(Elem):
    """K06: telefon a fej mellett (a fejjel ellentétes oldalon), benne a valódi app képe; oldalról becsúszik, enyhén
    dől, fölötte kis kiugró címke (`cimke`, pl. „Figyel helyetted.”). `kep`: PNG az `assets` mappában (alap: az Promó
    kalóriakeret-képernyő). 2026-11-07 (MZA_26_11_10, MZB_26_11_10: „lefejlesztettem egy applikációt”, „elhoztam nektek”)."""
    hely = "oldal"
    max_skala = 1.1
    min_skala = 0.7
    hangok = [("01_atmenetek/whoosh_rovid_02.wav", 0.0, -15), ("02_ui_app/pop_02.wav", 0.45, -15)]
    _kepek = {}
    def elhelyez(self, ctx):
        super().elhelyez(ctx)
        self.oldal = self.p.get("oldal") or ("bal" if self.fej_x >= 0.5 else "jobb")
    def rajzol(self, t, ctx):
        p = self.p; tt = t - self.t0
        ut = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", p.get("kep", "promo_telefon_kaloria.png"))
        if ut not in self._kepek: self._kepek[ut] = Image.open(ut).convert("RGBA")
        tel = self._kepek[ut]; th = int(H * p.get("magas", 0.44)); tw = round(tel.width * th / tel.height)
        tel = tel.resize((tw, th), Image.LANCZOS)
        u = eo(tt / 0.45); bal = getattr(self, "oldal", "bal") == "bal"
        cx = W * (0.215 if bal else 0.785); cy = H * p.get("y", 0.55)
        x = cx + (1 - u) * (-1 if bal else 1) * (tw + 120); szog = (6 if bal else -6) * (1 - 0.6 * u) + 2.0 * math.sin(tt * 2.2) * u
        tel = tel.rotate(szog, resample=Image.BICUBIC, expand=True)
        r = reteg(); r.alpha_composite(tel, (round(x - tel.width / 2), round(cy - tel.height / 2)))
        r = arnyek(r, 22, 150, (0, 14))
        if p.get("cimke", "Figyel helyetted."):
            c = reteg(); d = ImageDraw.Draw(c); s = p.get("cimke", "Figyel helyetted."); f = JOS(64)
            bw = f.getlength(s) + 70; by = cy - th / 2 - 70
            d.rounded_rectangle((cx - bw / 2, by - 52, cx + bw / 2, by + 52), 52, fill=ARANY)
            szoveg(d, (cx, by + 4), s, f, KEK)
            pc = (tt - 0.45) / 0.3
            if pc > 0: r.alpha_composite(skala(atlatszo(arnyek(c), lin(pc * 2)), 0.6 + 0.4 * eb(pc), cx, by))
        return atlatszo(r, self.ki(t))

# ---------------------------------------------------------------- fej körül keringő app-kártyák (orbit)
class FejKartyak(Elem):
    """M01 orbit: app-képernyő kártyák (assets/promo_kartya_<nev>.png) egy döntött 3D-gyűrűn keringenek az alak körül,
    a referencia („17 video effects” 01 orbit) szerint: a gyűrű közepe az áll alatt, a HÁTSÓ fél kisebb, halványabb, és az
    alak MÖGÖTT megy el (az RVM alak-maszk kitakarja: a fej és a test előtte marad, mint egy glória), az ELÜLSŐ fél nagyobb,
    és a mellkas előtt halad át, az áll alatt. Az arcra így soha nem kerül kártya.
    2026-11-07 (MZA/MZB_26_11_10, 2. kör): az előző (fej körüli téglalap-pálya, kockánként mozgó fej-középpont) rángatott,
    és a kártyák az arcra lógtak/ott eltűntek. Most a pálya RÖGZÍTETT (a szakasz fej-mediánja), a paraméterek egyszer, előre
    számolódnak úgy, hogy az elülső fél egyetlen szögnél se érjen az arc-dobozba (ellenőrizve 1°-onként).
    Paraméterek: kartyak (nevek), szeles (elülső kártya szélessége / W, alap .24), fordulat (fok/s, alap 62), kezdo_szog."""
    hangok = [("02_ui_app/pop_02.wav", 0.0, -15), ("02_ui_app/pop_02.wav", 0.15, -17), ("02_ui_app/pop_02.wav", 0.30, -17),
              ("01_atmenetek/whoosh_rovid_02.wav", 0.05, -19)]
    sajat_hely = True
    kell_maszk = True          # a felirat.py az RVM alak-maszkot erre az időre is kiszámolja
    _kepek = {}

    def _kep(self, nev):
        ut = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", f"promo_kartya_{nev}.png")
        if ut not in self._kepek: self._kepek[ut] = Image.open(ut).convert("RGBA")
        return self._kepek[ut]

    def _skala(self, sn): return 0.6 + 0.4 * (sn + 1) / 2          # sin -1 (hátul) .6 … +1 (elöl) 1.0

    def elhelyez(self, ctx):
        super().elhelyez(ctx)
        fejek = [ctx.fej(i) for i in range(int(self.t0 * ctx.fps), int(self.t1 * ctx.fps)) if ctx.fej(i)]
        if fejek:
            fx = float(np.median([(f[0] + f[2]) / 2 for f in fejek])) * W
            fw = float(np.percentile([f[2] - f[0] for f in fejek], 90)) * W
            fy0 = float(np.percentile([f[1] for f in fejek], 10)) * H
            ally = float(np.percentile([f[3] for f in fejek], 90)) * H       # a legalacsonyabb áll (biztonság)
        else:
            fx, fw, fy0, ally = 0.5 * W, 0.22 * W, 0.25 * H, 0.42 * H
        p = self.p; kw = p.get("szeles", 0.24) * W
        kh = max(self._kep(n).height * kw / self._kep(n).width for n in p.get("kartyak", ["kaloria", "naplo", "suly", "lecke"]))
        # vízszintes sugár: a referencia széles gyűrűje, de a kártyák a képen maradnak
        rx = min(0.40 * W, fx - 0.5 * kw * 0.8 - 0.02 * W, W - fx - 0.5 * kw * 0.8 - 0.02 * W)
        rx = max(rx, fw / 2 + 0.5 * kw * 0.8 + 0.03 * W)
        ry = p.get("ry", 0.075) * H
        arc = (fx - fw / 2 - 0.02 * W, fy0 - 0.02 * H, fx + fw / 2 + 0.02 * W, ally + 0.015 * H)
        cy = ally + 0.01 * H
        # az elülső félkör (sin > 0) egyetlen szögnél se érjen az arcba: ha mégis, a gyűrű lejjebb kerül
        for _ in range(60):
            jo = True
            for d in range(0, 181):
                th = math.radians(d); sn, cs = math.sin(th), math.cos(th); s = self._skala(sn)
                x, y = fx + rx * cs, cy + ry * sn; hw, hh = kw * s / 2, kh * s / 2
                if not (x + hw < arc[0] or x - hw > arc[2] or y + hh < arc[1] or y - hh > arc[3]): jo = False; break
            if jo: break
            cy += 0.01 * H
        cy = min(cy, 0.80 * H - ry - kh / 2)      # az elülső kártya ne lógjon a platform alsó sávjába
        self.palya = (fx, cy, rx, ry, kw)
        print(f"  orbit {getattr(self, 'id', '')}: közép ({fx / W:.2f}, {cy / H:.2f}), rx {rx / W:.2f}, ry {ry / H:.3f}, "
              f"áll {ally / H:.2f}, elöl-szabad: {'igen' if jo else 'NEM (FIGYELEM)'}", flush=True)

    def rajzol(self, t, ctx):
        p = self.p; tt = t - self.t0
        if not hasattr(self, "palya"): self.elhelyez(ctx)
        fx, cy, rx, ry, kw = self.palya
        nevek = p.get("kartyak", ["kaloria", "naplo", "suly", "lecke"]); n = len(nevek)
        mk = ctx.maszk(ctx.gi)
        lista = []
        for k, nev in enumerate(nevek):
            im = self._kep(nev)
            th = math.radians(p.get("kezdo_szog", 150) + 360 * k / n + p.get("fordulat", 62) * tt)
            sn, cs = math.sin(th), math.cos(th)
            belep = eb(lin((tt - 0.12 * k) / 0.35)); kilep = eo(self.ki(t))
            s = self._skala(sn) * belep * (0.85 + 0.15 * kilep)
            if s <= 0.02: continue
            x, y = fx + rx * cs, cy + ry * sn
            lista.append((sn, im, s, x, y, k, kilep))
        r = reteg()
        for sn, im, s, x, y, k, kilep in sorted(lista, key=lambda e: e[0]):        # hátulról előre
            kk = im.resize((max(1, round(kw * s)), max(1, round(im.height * kw * s / im.width))), Image.LANCZOS)
            kk = kk.rotate(-4 * math.cos(math.radians(p.get("kezdo_szog", 150) + 360 * k / n + p.get("fordulat", 62) * tt)),
                           resample=Image.BICUBIC, expand=True)
            c = reteg(); c.alpha_composite(kk, (round(x - kk.width / 2), round(y - kk.height / 2)))
            c = arnyek(c, 14, 120, (0, 10))
            mely = (sn + 1) / 2
            a = (0.78 + 0.22 * mely) * kilep
            if sn < 0.15 and mk is not None:
                # hátsó fél: az alak (fej, test) ELŐTTE van -> ahol a maszk, ott a kártya nem látszik; átmenet 0..0,15 között
                takar = 1 - lin(sn / 0.15) if sn > 0 else 1.0
                arr = np.array(c); al = arr[..., 3].astype(np.float32) * (1 - takar * mk)
                if sn < 0: arr[..., :3] = (arr[..., :3].astype(np.float32) * (0.82 + 0.18 * mely)).astype(np.uint8)
                arr[..., 3] = al.astype(np.uint8); c = Image.fromarray(arr)
            r.alpha_composite(atlatszo(c, a))
        return r

# ---------------------------------------------------------------- D01 rajz (2026-11-08, STA_26_11_11: „a keret mellé valamilyen rajzot”)
def _boil(pts, t, er=2.2, seed=0):
    """Kézzel rajzolt „vibrálás”: a pontok 8 fps-sel kicsit elmozdulnak (doodle boil, M05)."""
    k = int(t * 8); rng = np.random.default_rng(seed * 1000 + k)
    return [(x + rng.uniform(-er, er), y + rng.uniform(-er, er)) for x, y in pts]
def _vonal(d, pts, pp, szin, w):
    """Vonal kirajzolódása: a hossz pp (0..1) részéig."""
    if pp <= 0 or len(pts) < 2: return
    L = [math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1)]; cel = sum(L) * min(1, pp); out = [pts[0]]
    for i, l in enumerate(L):
        if cel >= l: out.append(pts[i + 1]); cel -= l
        else:
            f = cel / max(l, 1e-6); out.append((pts[i][0] + (pts[i + 1][0] - pts[i][0]) * f, pts[i][1] + (pts[i + 1][1] - pts[i][1]) * f)); break
    d.line(out, fill=szin, width=w, joint="curve")
    for q in (out[0], out[-1]): d.ellipse((q[0] - w / 2, q[1] - w / 2, q[0] + w / 2, q[1] + w / 2), fill=szin)
def _csillag(cx, cy, R, r, n=5, rot=-90):
    return [(cx + (R if i % 2 == 0 else r) * math.cos(math.radians(rot + i * 180 / n)),
             cy + (R if i % 2 == 0 else r) * math.sin(math.radians(rot + i * 180 / n))) for i in range(2 * n + 1)]
def _szikra(d, cx, cy, s, szin):
    """Négyágú csillanás (✦)."""
    if s <= 1: return
    d.polygon([(cx, cy - s), (cx + s * .22, cy - s * .22), (cx + s, cy), (cx + s * .22, cy + s * .22), (cx, cy + s),
               (cx - s * .22, cy + s * .22), (cx - s, cy), (cx - s * .22, cy - s * .22)], fill=szin)

class Rajz(Elem):
    """D01: kézzel rajzolt, vibráló vonalas rajz (doodle) a keret / frame break MELLÉ, a címsor témájához.
    param: tema = "varazspalca" | "laptop" | "nagyito" (kizoomolás) | "lufi" (felfújt, áthúzott lufi) | "levego" (szél-ívek);
           (2026-11-09) "szelet" (szaggatott kör, egy arany szelet kiugrik; `cimke`) | "merleg" (átbillenő mérleg; `billen`, `cimke`)
           | "sziv" (kirajzolódó, dobogó szív); ikonsor-ikonok: aktataska, celtabla, csillag, gyerek, sapka, gyuru;
           x, y (a rajz közepe, normalizált; az ütközésvizsgáló az arcról elviszi), meret (1.0 ≈ 380 px).
    Két réteg: sötét kontúr alatta (látszik az égen is), fölötte fehér/arany vonal. Belépés: kirajzolódás 0,5 s alatt."""
    hely = "oldal"
    min_skala = 0.7
    hangok = [("03_grafika_rajz/ceruza_02.wav", 0.0, -20)]
    def __init__(self, t0, t1, **p):
        super().__init__(t0, t1, **p)
        if "hangok" not in p and p.get("tema") in ("varazspalca", "karacsonyfa"):
            self.hangok = [("03_grafika_rajz/ceruza_02.wav", 0.0, -22), ("03_grafika_rajz/csillogas_02.wav", 0.5, -17)]
        if "hangok" not in p and p.get("tema") in ("mentes", "mentes2"):
            self.hangok = [("01_atmenetek/whoosh_rovid_03.wav", 0.1, -18), ("02_ui_app/pop_03.wav", 0.5, -14), ("02_ui_app/kepernyokep_01.wav", 0.9, -15)]
    def doboz(self):
        # 2026-11-09 (STB_proba): a hógolyó címkéje keretes módban a feliratra került (a fix ±0,1 nem fedte a rajzot) →
        # param "doboz": [y0, y1] felülírja a felirat elől foglalt sávot
        if self.p.get("doboz"): return tuple(self.p["doboz"])
        y = self.p.get("y", 0.4); return (y - 0.1, y + 0.1)
    def rajzol(self, t, ctx):
        p = self.p; tt = t - self.t0; m = p.get("meret", 1.0) * 1.0
        cx, cy = p.get("x", 0.75) * W, p.get("y", 0.40) * H
        r = reteg(); d = ImageDraw.Draw(r); seed = int(self.t0 * 10)
        def V(pts, pp, w=11, szin=None, sd=0):   # kontúros vonal
            q = _boil([(cx + x * m, cy + y * m) for x, y in pts], t, 2.2, seed + sd)
            _vonal(d, q, pp, KEK + (230,), w + 9); _vonal(d, q, pp, (szin or FEHER) + (255,), w)
        rajz = lin(tt / 0.5)
        if p.get("tema", "varazspalca") == "varazspalca":
            V([(-150, 150), (70, -70)], rajz / 0.6, 16, sd=1)                          # pálca
            V([(-150, 150), (-118, 118)], rajz / 0.6, 22, ARANY, sd=2)                 # fogó vége
            pe = eb(lin((tt - 0.3) / 0.3))                                             # csillag a hegyén
            if pe > 0:
                fo = math.sin(tt * 3) * 8
                cs = _boil(_csillag(cx + 100 * m, cy - 100 * m, 82 * m * pe, 36 * m * pe, rot=-90 + fo), t, 1.5, seed + 3)
                d.polygon(cs, fill=KEK + (230,)); d.line(cs, fill=KEK + (230,), width=16, joint="curve")
                d.polygon(cs, fill=ARANY + (255,))
            for i, (sx, sy, ss) in enumerate([(190, -170, 34), (205, -50, 24), (40, -200, 26), (-40, -120, 16), (120, -235, 14)]):
                ps = lin((tt - 0.4 - i * 0.08) / 0.2)
                if ps <= 0: continue
                tw = 0.65 + 0.35 * abs(math.sin(tt * 5 + i * 1.7))                    # csillanás (twinkle)
                _szikra(d, cx + sx * m, cy + sy * m, (ss + 6) * m * ps * tw, KEK + (200,))
                _szikra(d, cx + sx * m, cy + sy * m, ss * m * ps * tw, (FEHER if i % 2 else ARANY) + (255,))
        elif p.get("tema") == "nagyito":                                               # 2026-11-09 (STB): „zoomolj ki”
            V([(95 * math.cos(math.radians(a)) - 30, 95 * math.sin(math.radians(a)) - 40)
               for a in range(-90, 271, 12)], rajz, 13, sd=1)                          # lencse
            V([(38, 28), (150, 140)], lin((tt - 0.25) / 0.3), 24, ARANY, sd=2)         # nyél
            pk = eo(lin((tt - 0.45) / 0.35))                                           # kifelé mutató nyilak (kizoomolás)
            for i, (dx, dy) in enumerate([(-1, -1), (1, -1), (-1, 1)]):
                if pk <= 0: break
                ox, oy = -30 + dx * (150 + 40 * pk), -40 + dy * (150 + 40 * pk)
                V([(ox - dx * 55, oy - dy * 55), (ox, oy)], pk, 10, FEHER, sd=4 + i)
                V([(ox - dx * 30, oy), (ox, oy), (ox, oy - dy * 30)], pk, 10, FEHER, sd=7 + i)
        elif p.get("tema") == "lufi":                                                  # 2026-11-09 (STB): „ne fújd fel”
            fu = 0.55 + 0.45 * eo(lin((tt - 0.1) / 0.6)) + 0.03 * math.sin(tt * 9)    # felfúvódik, kicsit remeg
            bl = [(110 * fu * math.cos(math.radians(a)), -60 - 135 * fu * math.sin(math.radians(a)) + 40 * (1 - fu))
                  for a in range(-90, 271, 12)]
            V(bl, rajz, 12, sd=1)
            V([(0, 75), (-14, 92), (14, 92), (0, 75)], rajz, 9, ARANY, sd=2)            # csomó
            V([(0, 92), (-18, 130), (12, 165), (-10, 205)], lin((tt - 0.2) / 0.3), 8, FEHER, sd=3)   # zsinór
            px = lin((tt - 0.75) / 0.2)                                                # áthúzás: „ne fújd fel”
            if px > 0: V([(-150, -230), (150, 120)], px, 18, VOROS, sd=4)
        elif p.get("tema") == "levego":                                                # 2026-11-09 (STB): „vegyél egy mély levegőt”
            for i, (oy, hz) in enumerate([(-90, 1.0), (-10, 0.8), (70, 0.6)]):
                pl = lin((tt - i * 0.12) / 0.45)
                pts = [(-170 + x, oy + 22 * math.sin((x / 340) * 2 * math.pi + tt * 3)) for x in range(0, int(300 * hz), 15)]
                fx, fy = pts[-1]
                pts += [(fx + 30 * math.cos(math.radians(a)), fy - 30 - 30 * math.sin(math.radians(a))) for a in range(-90, 181, 30)]
                V(pts, pl, 11, ARANY if i == 1 else FEHER, sd=1 + i)
        elif p.get("tema") == "ikonsor":                                               # 2026-11-09 (STB): „munkával, célokkal, álmokkal”
            # három ikon egymás után, mindegyik a saját szava kimondásakor (param "kesleltet": [0, d1, d2] s)
            kes = p.get("kesleltet", [0.0, 0.7, 1.4]); ikonok = p.get("ikonok", ["aktataska", "celtabla", "csillag"])
            for j, (ik, k_) in enumerate(zip(ikonok, kes)):
                pj = lin((tt - k_) / 0.45); ox = (j - (len(ikonok) - 1) / 2) * 240
                if pj <= 0: continue
                if ik == "aktataska":
                    V([(ox - 85, -40), (ox + 85, -40), (ox + 85, 75), (ox - 85, 75), (ox - 85, -40)], pj, 11, sd=10 + j)
                    V([(ox - 35, -40), (ox - 35, -75), (ox + 35, -75), (ox + 35, -40)], pj, 11, sd=20 + j)
                    V([(ox - 85, 5), (ox + 85, 5)], lin((tt - k_ - 0.25) / 0.2), 9, ARANY, sd=30 + j)
                elif ik == "celtabla":
                    for q, rr in enumerate([90, 58, 26]):
                        V([(ox + rr * math.cos(math.radians(a)), rr * math.sin(math.radians(a))) for a in range(-90, 271, 15)],
                          lin((tt - k_ - q * 0.08) / 0.35), 10, ARANY if q == 2 else FEHER, sd=40 + q)
                    pn = eo(lin((tt - k_ - 0.35) / 0.15))                              # nyíl becsapódik
                    if pn > 0: V([(ox + 130 - 130 * pn + 0, -130 + 130 * pn), (ox + 130, -130)], 1, 9, FEHER, sd=50)
                elif ik == "gyerek":                                                   # 2026-11-09 (STB_26_11_11): „a szüleid gyerekként láttak”
                    V([(ox + 38 * math.cos(math.radians(a)), -55 + 38 * math.sin(math.radians(a))) for a in range(-90, 271, 15)], pj, 10, sd=10 + j)
                    V([(ox, -17), (ox, 45)], pj, 10, sd=11 + j)
                    V([(ox - 45, 0), (ox, -5), (ox + 45, 0)], pj, 10, sd=12 + j)
                    V([(ox - 30, 95), (ox, 45), (ox + 30, 95)], pj, 10, ARANY, sd=13 + j)
                elif ik == "sapka":                                                    # 2026-11-09 (STB_26_11_11): egyetem (diplomasapka)
                    V([(ox - 105, -20), (ox, -65), (ox + 105, -20), (ox, 25), (ox - 105, -20)], pj, 10, sd=10 + j)
                    V([(ox - 55, 5), (ox - 55, 55), (ox + 55, 55), (ox + 55, 5)], pj, 10, sd=11 + j)
                    V([(ox + 75, -10), (ox + 80, 60)], lin((tt - k_ - 0.25) / 0.2), 8, ARANY, sd=12 + j)
                    pb = eb(lin((tt - k_ - 0.4) / 0.2))
                    if pb > 0: d.ellipse((cx + (ox + 80) * m - 14 * pb * m, cy + 68 * m - 14 * pb * m, cx + (ox + 80) * m + 14 * pb * m, cy + 68 * m + 14 * pb * m), fill=ARANY + (255,), outline=KEK + (230,), width=4)
                elif ik == "gyuru":                                                    # 2026-11-09 (STB_26_11_11): társ (két összefonódó gyűrű)
                    for q, dx in enumerate((-32, 32)):
                        V([(ox + dx + 58 * math.cos(math.radians(a)), 10 + 58 * math.sin(math.radians(a))) for a in range(-90, 271, 12)],
                          lin((tt - k_ - q * 0.15) / 0.4), 10, ARANY if q else FEHER, sd=40 + q)
                    _szikra(d, cx + (ox + 20) * m, cy - 75 * m, 20 * m * eb(lin((tt - k_ - 0.5) / 0.2)), FEHER + (255,))
                elif ik == "terasz":                                                   # 2026-11-18 (INTV_26_11_03): pergola + deszkapadló
                    V([(ox - 100, -70), (ox + 100, -70)], pj, 11, sd=10 + j)                       # pergola gerenda
                    for q, lx in enumerate((-70, -25, 20, 65)):                                    # léc-árnyékoló
                        V([(ox + lx, -95), (ox + lx + 20, -70)], lin((tt - k_ - 0.1 - q * 0.05) / 0.2), 8, sd=60 + q)
                    V([(ox - 85, -70), (ox - 85, 70)], pj, 11, sd=11 + j); V([(ox + 85, -70), (ox + 85, 70)], pj, 11, sd=12 + j)
                    for q, ly in enumerate((70, 90)):                                              # arany deszkák
                        V([(ox - 115, ly), (ox + 115, ly)], lin((tt - k_ - 0.25 - q * 0.08) / 0.2), 9, ARANY, sd=14 + q)
                elif ik == "jakuzzi":                                                  # 2026-11-18 (INTV_26_11_03): kád, víz, buborékok
                    V([(ox - 105, -10), (ox - 85, 80), (ox + 85, 80), (ox + 105, -10)], pj, 11, sd=10 + j)  # kád
                    V([(ox - 105 + x, -10 + 9 * math.sin(x / 26 + tt * 4)) for x in range(0, 211, 15)],
                      lin((tt - k_ - 0.2) / 0.3), 9, ARANY, sd=11 + j)                             # hullámzó víztükör
                    for q, (bx, br) in enumerate([(-45, 14), (5, 18), (50, 12)]):                  # felszálló buborékok
                        pb = lin((tt - k_ - 0.35 - q * 0.1) / 0.2)
                        if pb <= 0: continue
                        by = -40 - ((tt * 70 + q * 25) % 60); rr = br * m * pb
                        d.ellipse((cx + (ox + bx) * m - rr, cy + by * m - rr, cx + (ox + bx) * m + rr, cy + by * m + rr), outline=FEHER + (255,), width=5)
                elif ik == "agy":                                                      # 2026-11-18 (INTV_26_11_06): ágy oldalnézetben
                    V([(ox - 110, -70), (ox - 110, 85)], pj, 11, sd=10 + j)                        # fejtámla
                    V([(ox - 110, 40), (ox + 110, 40), (ox + 110, 85)], pj, 11, sd=11 + j)         # keret + láb
                    V([(ox - 100, 10), (ox + 108, 10)], lin((tt - k_ - 0.2) / 0.25), 12, ARANY, sd=12 + j)   # matrac
                    V([(ox - 95, -12), (ox - 40, -22), (ox - 35, 0)], lin((tt - k_ - 0.35) / 0.2), 9, sd=13 + j)  # párna
                elif ik == "kanape":                                                   # 2026-11-18 (INTV_26_11_06): kanapé
                    V([(ox - 95, 10), (ox - 95, -45), (ox + 95, -45), (ox + 95, 10)], pj, 11, sd=10 + j)  # háttámla
                    V([(ox - 120, -5), (ox - 120, 60), (ox + 120, 60), (ox + 120, -5)], pj, 11, sd=11 + j) # karfák + alj
                    V([(ox - 95, 18), (ox + 95, 18)], lin((tt - k_ - 0.2) / 0.25), 12, ARANY, sd=12 + j)  # ülőpárna
                    V([(ox - 100, 60), (ox - 100, 85)], pj, 9, sd=13 + j); V([(ox + 100, 60), (ox + 100, 85)], pj, 9, sd=14 + j)
                elif ik == "szauna":                                                   # 2026-11-18 (INTV_26_11_03): pad + gőz
                    V([(ox - 100, 30), (ox + 100, 30)], pj, 12, ARANY, sd=10 + j)                  # ülőlap
                    V([(ox - 100, 55), (ox + 100, 55)], pj, 12, ARANY, sd=11 + j)
                    V([(ox - 75, 55), (ox - 75, 95)], pj, 10, sd=12 + j); V([(ox + 75, 55), (ox + 75, 95)], pj, 10, sd=13 + j)
                    for q, sx in enumerate((-45, 0, 45)):                                          # hullámzó gőz
                        V([(ox + sx + 13 * math.sin(y_ / 18 + tt * 4 + q), y_) for y_ in range(5, -111, -10)],
                          lin((tt - k_ - 0.25 - q * 0.08) / 0.3), 9, sd=70 + q)
                elif ik == "villanykorte":                                             # 2026-11-18 (INTV_26_11_05): okosabb
                    V([(ox + 62 * math.cos(math.radians(a)), -30 + 62 * math.sin(math.radians(a))) for a in range(130, 411, 15)], pj, 10, sd=10 + j)
                    V([(ox - 30, 45), (ox + 30, 45)], pj, 9, sd=11 + j); V([(ox - 24, 70), (ox + 24, 70)], pj, 9, sd=12 + j)
                    V([(ox - 18, 0), (ox - 8, -40), (ox + 8, 0), (ox + 18, -40)], lin((tt - k_ - 0.25) / 0.2), 7, ARANY, sd=13 + j)
                    pv = lin((tt - k_ - 0.4) / 0.25)                                   # felvillanó sugarak
                    if pv > 0:
                        for q in range(5):
                            a = math.radians(-160 + q * 35)
                            V([(ox + 85 * math.cos(a), -30 + 85 * math.sin(a)), (ox + (85 + 35 * pv) * math.cos(a), -30 + (85 + 35 * pv) * math.sin(a))], 1, 8, ARANY, sd=14 + q)
                elif ik == "villam":                                                   # 2026-11-18 (INTV_26_11_05): gyorsabb
                    pts = [(ox + 25, -95), (ox - 45, 10), (ox + 5, 10), (ox - 25, 95), (ox + 50, -15), (ox, -15), (ox + 25, -95)]
                    V(pts, pj, 10, sd=10 + j)
                    if pj >= 1: d.polygon(_boil([(cx + x * m, cy + y * m) for x, y in pts], t, 1.5, seed + 70 + j), fill=ARANY + (255,))
                    for q, sy in enumerate((-40, 0, 40)):                              # sebesség-csíkok
                        V([(ox - 120, sy), (ox - 75, sy)], lin((tt - k_ - 0.2 - q * 0.06) / 0.15), 7, sd=80 + q)
                elif ik == "malac":                                                    # 2026-11-18 (INTV_26_11_05): olcsóbb (malacpersely + érme)
                    V([(ox + 85 * math.cos(math.radians(a)), 15 + 60 * math.sin(math.radians(a))) for a in range(0, 361, 15)], pj, 10, sd=10 + j)
                    V([(ox + 85, 5), (ox + 110, 0), (ox + 110, 30), (ox + 85, 25)], pj, 8, sd=11 + j)     # orr
                    for lx in (-50, 40): V([(ox + lx, 70), (ox + lx, 100)], pj, 9, sd=12 + j)          # lábak
                    V([(ox - 25, -45), (ox + 25, -45)], pj, 7, sd=13 + j)                                  # pénzbedobó rés
                    pc = eo(lin((tt - k_ - 0.3) / 0.3))                                                    # arany érme beesik
                    if pc > 0 and pc < 1:
                        ey = -140 + 95 * pc; rr = 22 * m
                        d.ellipse((cx + ox * m - rr, cy + ey * m - rr, cx + ox * m + rr, cy + ey * m + rr), fill=ARANY + (255,), outline=KEK + (230,), width=4)
                else:                                                                  # csillag (álom)
                    pe = eb(pj); fo = math.sin(tt * 3) * 6
                    cs = _boil(_csillag(cx + ox * m, cy, 95 * m * pe, 42 * m * pe, rot=-90 + fo), t, 1.5, seed + 60)
                    d.line(cs, fill=KEK + (230,), width=18, joint="curve"); d.polygon(cs, fill=ARANY + (255,))
                    for i, (sx, sy, ss) in enumerate([(110, -90, 24), (-100, -80, 16), (90, 80, 14)]):
                        tw = 0.6 + 0.4 * abs(math.sin(tt * 5 + i * 1.7)); ps = lin((tt - k_ - 0.3 - i * 0.08) / 0.2)
                        if ps > 0: _szikra(d, cx + (ox + sx) * m, cy + sy * m, ss * m * ps * tw, FEHER + (255,))
                cim = (p.get("cimkek") or [None] * 3)[j] if j < len(p.get("cimkek") or []) else None
                if cim and pj > 0.5: szoveg(d, (cx + ox * m, cy + 150 * m), cim, BEBAS(int(78 * m)), FEHER, 5, KEK)
        elif p.get("tema") == "szelet":                                                # 2026-11-09 (STB_26_11_11): „csak egy szeletet lát belőled”
            R_ = 150; ny = 60                                                          # kör (szaggatott = amit nem lát), egy szelet kiugrik
            for k in range(0, 360, 20):
                if 270 <= k < 360: continue
                V([(R_ * math.cos(math.radians(a)), R_ * math.sin(math.radians(a))) for a in range(k, k + 12, 3)],
                  lin((tt - k / 900) / 0.25), 10, sd=1 + k)
            pk = eb(lin((tt - 0.45) / 0.35)); kx, ky = 50 * pk * math.cos(math.radians(315)), 50 * pk * math.sin(math.radians(315))
            if pk > 0:
                sz_ = [(cx + kx * m, cy + ky * m)] + [(cx + (kx + R_ * math.cos(math.radians(a))) * m, cy + (ky + R_ * math.sin(math.radians(a))) * m)
                                                    for a in range(270, 361, 6)] + [(cx + kx * m, cy + ky * m)]
                sz_ = _boil(sz_, t, 1.6, seed + 7)
                d.polygon(sz_, fill=ARANY + (255,)); d.line(sz_, fill=KEK + (230,), width=10, joint="curve")
            if p.get("cimke") and tt > 0.8: szoveg(d, (cx, cy + (R_ + 85) * m), p["cimke"], BEBAS(int(90 * m * eb(lin((tt - 0.8) / 0.25)))), FEHER, 5, KEK)
        elif p.get("tema") == "merleg":                                                # 2026-11-09 (STB_26_11_11): „bizonyíték az ellenkezőjére is”
            V([(0, 150), (0, -110)], rajz, 11, sd=1); V([(-70, 150), (70, 150)], rajz, 11, sd=2)
            ang = math.radians(14 * (1 - 2 * eo(lin((tt - p.get("billen", 0.9)) / 0.5))))   # előbb balra lent, aztán átbillen
            ex, ey = 170 * math.cos(ang), 170 * math.sin(ang)
            V([(-ex, -110 - ey), (ex, -110 + ey)], lin((tt - 0.2) / 0.3), 12, ARANY, sd=3)
            for q, (sx, sy) in enumerate([(-ex, -110 - ey), (ex, -110 + ey)]):
                pt = lin((tt - 0.35) / 0.3)
                if pt <= 0: continue
                V([(sx, sy), (sx - 55, sy + 85)], pt, 8, sd=4 + q); V([(sx, sy), (sx + 55, sy + 85)], pt, 8, sd=6 + q)
                V([(sx - 70, sy + 85)] + [(sx + 70 * math.cos(math.radians(a)), sy + 85 + 30 * math.sin(math.radians(a))) for a in range(180, -1, -15)],
                  pt, 10, ARANY if q else FEHER, sd=8 + q)
            if p.get("cimke") and tt > p.get("billen", 0.9) + 0.3:
                szoveg(d, (cx, cy + 250 * m), p["cimke"], BEBAS(int(80 * m * eb(lin((tt - p.get("billen", 0.9) - 0.3) / 0.25)))), FEHER, 5, KEK)
        elif p.get("tema") == "sziv":                                                  # 2026-11-09 (STB_26_11_11): „legyél kedvesebb magadhoz”
            pu = 1 + 0.06 * math.sin(tt * 6) * lin((tt - 0.6) / 0.3)                    # dobog
            pts = [(130 * pu * (16 * math.sin(a) ** 3) / 16, -130 * pu * (13 * math.cos(a) - 5 * math.cos(2 * a) - 2 * math.cos(3 * a) - math.cos(4 * a)) / 16)
                   for a in [k * math.pi / 30 for k in range(61)]]
            pf = lin((tt - 0.45) / 0.3)
            if pf > 0:
                q = _boil([(cx + x * m, cy + y * m) for x, y in pts], t, 2.2, seed + 1)
                d.polygon(q, fill=VOROS + (int(230 * pf),))
            V(pts, rajz, 12, sd=1)
            for i, (sx, sy, ss) in enumerate([(165, -120, 26), (-170, -90, 18), (140, 110, 16)]):
                tw = 0.6 + 0.4 * abs(math.sin(tt * 5 + i * 1.7)); ps = lin((tt - 0.6 - i * 0.1) / 0.2)
                if ps > 0: _szikra(d, cx + sx * m, cy + sy * m, ss * m * ps * tw, (ARANY if i % 2 else FEHER) + (255,))
        elif p.get("tema") == "hogolyo":                                               # 2026-11-09 (STB): „katasztrofálissá” — a kis gond legurul és nő
            V([(-260, -170), (260, 170)], lin(tt / 0.3), 9, FEHER, sd=1)              # lejtő
            pr = lin((tt - 0.25) / 1.3); pr = pr * pr                                  # gyorsulva gurul
            rr = 24 + 130 * pr; bx, by = -235 + 470 * pr, -155 + 310 * pr              # a lejtőn, a középpont fölötte
            nx, ny = 170 / 310.0, -260 / 310.0; nl = math.hypot(nx, ny); nx, ny = nx / nl, ny / nl
            gx, gy = cx + (bx + nx * rr) * m, cy + (by + ny * rr) * m
            if tt > 0.25:
                kor = _boil([(gx + rr * m * math.cos(math.radians(a)), gy + rr * m * math.sin(math.radians(a))) for a in range(0, 361, 12)], t, 1.8, seed + 2)
                d.polygon(kor, fill=(240, 236, 228, 255)); d.line(kor, fill=KEK + (230,), width=10, joint="curve")
                fi = pr * 1100                                                         # forgás: két belső ív
                for q in (0, 180):
                    a0 = math.radians(fi + q); d.arc((gx - rr * m * 0.6, gy - rr * m * 0.6, gx + rr * m * 0.6, gy + rr * m * 0.6),
                                                     math.degrees(a0), math.degrees(a0) + 70, fill=KEK + (200,), width=7)
            pc = eb(lin((tt - 1.45) / 0.3))
            if pc > 0: szoveg(d, (cx, cy + 290 * m), p.get("cimke", "KATASZTRÓFA?"), BEBAS(int(150 * m * pc)), VOROS, 8, FEHER)
        elif p.get("tema") == "karacsonyfa":                                           # 2026-11-13 (MZA_26_11_18): „+100 ezer karácsonyra”
            fa = [(0, -200), (60, -110), (30, -110), (110, -10), (60, -10), (150, 100), (-150, 100), (-60, -10),
                  (-110, -10), (-30, -110), (-60, -110), (0, -200)]
            pf = lin((tt - 0.45) / 0.3)
            if pf > 0: d.polygon(_boil([(cx + x * m, cy + y * m) for x, y in fa], t, 2.2, seed + 1), fill=(28, 104, 58, int(235 * pf)))
            V(fa, rajz, 11, sd=1)
            V([(-25, 100), (-25, 150), (25, 150), (25, 100)], rajz, 10, sd=2)          # törzs
            for i, g in enumerate([[(-42, -92), (50, -62)], [(-88, 4), (98, 46)]]):    # arany füzér
                V(g, lin((tt - 0.55 - i * 0.12) / 0.25), 8, ARANY, sd=3 + i)
            for i, (bx, by, sz) in enumerate([(-20, -130, VOROS), (25, -75, FEHER), (-60, -40, ARANY), (70, 10, VOROS),
                                              (-95, 70, FEHER), (15, 40, ARANY), (105, 75, FEHER), (-35, 85, VOROS)]):
                pg = eb(lin((tt - 0.55 - i * 0.05) / 0.18))                               # gömbök egyenként pattannak fel
                if pg > 0:
                    rr = 15 * m * pg; gx, gy = cx + bx * m, cy + by * m
                    d.ellipse((gx - rr, gy - rr, gx + rr, gy + rr), fill=sz + (255,), outline=KEK + (230,), width=4)
            pe = eb(lin((tt - 0.5) / 0.3))                                             # csillag a csúcson
            if pe > 0:
                cs = _boil(_csillag(cx, cy - 225 * m, 52 * m * pe, 22 * m * pe, rot=-90 + math.sin(tt * 3) * 6), t, 1.5, seed + 9)
                d.line(cs, fill=KEK + (230,), width=14, joint="curve"); d.polygon(cs, fill=ARANY + (255,))
            for i, (sx, sy, ss) in enumerate([(-130, -190, 22), (140, -140, 18), (-170, 20, 14), (175, 40, 16)]):
                tw = 0.6 + 0.4 * abs(math.sin(tt * 5 + i * 1.7)); ps = lin((tt - 0.8 - i * 0.08) / 0.2)
                if ps > 0: _szikra(d, cx + sx * m, cy + sy * m, ss * m * ps * tw, (ARANY if i % 2 else FEHER) + (255,))
        elif p.get("tema") == "hegy":                                                  # 2026-11-13 (MZA_26_11_18): „végigjárjuk az utat”
            V([(-280, 150), (-130, -30), (-70, 30), (40, -170), (160, -10), (280, 150)], rajz, 12, sd=1)
            V([(5, -125), (40, -170), (78, -120), (52, -105), (32, -128), (5, -125)], lin((tt - 0.35) / 0.25), 8, FEHER, sd=2)  # hósapka
            ut = [(-210, 150), (-90, 110), (-150, 70), (-40, 40), (-90, 0), (10, -50), (-20, -90), (40, -165)]
            pu = lin((tt - 0.35) / 0.75)                                               # szaggatott arany ösvény rajzolódik a csúcsig
            L_ = [math.dist(ut[i], ut[i + 1]) for i in range(len(ut) - 1)]; tot = sum(L_)
            def _pont(s):
                for i, l in enumerate(L_):
                    if s <= l: f = s / l; return (ut[i][0] + (ut[i + 1][0] - ut[i][0]) * f, ut[i][1] + (ut[i + 1][1] - ut[i][1]) * f)
                    s -= l
                return ut[-1]
            s_ = 0.0; k_ = 0
            while s_ < tot * pu:
                V([_pont(s_), _pont(min(s_ + 18, tot * pu))], 1, 8, ARANY, sd=20 + k_); s_ += 34; k_ += 1
            if 0 < pu:
                hx, hy = _pont(tot * pu); rr = 13 * m                                  # vándor-pont az ösvény elején
                d.ellipse((cx + hx * m - rr, cy + hy * m - rr, cx + hx * m + rr, cy + hy * m + rr), fill=FEHER + (255,), outline=KEK + (230,), width=4)
            pz = eb(lin((tt - 1.05) / 0.3))                                             # zászló a csúcson, lobog
            if pz > 0:
                V([(40, -165), (40, -165 - 95 * pz)], 1, 9, FEHER, sd=40)
                hu = math.sin(tt * 7) * 8
                zs = _boil([(cx + 40 * m, cy - 260 * m), (cx + (115 + hu) * m, cy - (238 - hu / 2) * m), (cx + 40 * m, cy - 212 * m)], t, 1.5, seed + 41)
                if pz > 0.6: d.polygon(zs, fill=ARANY + (255,), outline=KEK + (230,), width=5)
            if p.get("cimke") and tt > 0.3:
                szoveg(d, (cx, cy + 250 * m), p["cimke"], BEBAS(int(110 * m * eb(lin((tt - 0.3) / 0.25)))), FEHER, 6, KEK)
        elif p.get("tema") == "mentes":                                                # 2026-11-13 (MZA_26_11_18): nagy, rajzolt „mentsd le”
            kj = [(-115, -170), (115, -170), (115, 160), (0, 75), (-115, 160), (-115, -170)]
            pf = lin((tt - 0.45) / 0.35)                                               # arany kitöltés alulról felfelé
            if pf > 0:
                kt = Image.new("L", r.size, 0); ImageDraw.Draw(kt).polygon(_boil([(cx + x * m, cy + y * m) for x, y in kj], t, 2.2, seed + 1), fill=255)
                hat = int(cy + 160 * m - 330 * m * eo(pf)); ImageDraw.Draw(kt).rectangle((0, 0, W, hat), fill=0)
                tl = Image.new("RGBA", r.size, ARANY + (255,)); r.paste(tl, (0, 0), kt); d = ImageDraw.Draw(r)
            V(kj, rajz, 14, sd=1)
            pn = lin((tt - 0.15) / 0.35); ug = 18 * math.sin(max(0.0, tt - 0.5) * 9) * (1 - lin((tt - 0.5) / 0.8))   # lefelé mutató nyíl, belecsapódik
            if pn > 0:
                V([(0, -380 + ug), (0, -230 + ug)], pn, 14, FEHER, sd=2)
                V([(-55, -290 + ug), (0, -230 + ug), (55, -290 + ug)], lin((tt - 0.4) / 0.2), 14, FEHER, sd=3)
            V([(-50, -35), (-12, 5), (58, -85)], lin((tt - 0.85) / 0.25), 16, FEHER, sd=4)   # pipa
            for i, (sx, sy, ss) in enumerate([(-175, -150, 26), (170, -110, 30), (-160, 90, 18), (185, 80, 20)]):
                tw = 0.6 + 0.4 * abs(math.sin(tt * 5 + i * 1.7)); ps = lin((tt - 0.9 - i * 0.07) / 0.2)
                if ps > 0: _szikra(d, cx + sx * m, cy + sy * m, ss * m * ps * tw, (ARANY if i % 2 else FEHER) + (255,))
            if tt > 0.2:
                szoveg(d, (cx, cy + 265 * m), p.get("cimke", "MENTSD LE!"), BEBAS(max(1, int(150 * m * eb(lin((tt - 0.2) / 0.25))))), FEHER, 8, KEK)
        elif p.get("tema") == "mentes2":                                               # 2026-12-05 (MZA_26_12_08): 2. változat: telefon, belehulló könyvjelző
            tel = [(-130, -230), (130, -230), (130, 230), (-130, 230), (-130, -230)]
            pf = lin((tt - 0.75) / 0.35)                                               # a kijelző arannyal telik alulról
            if pf > 0:
                kt = Image.new("L", r.size, 0); ImageDraw.Draw(kt).rectangle((cx - 105 * m, cy - 195 * m, cx + 105 * m, cy + 195 * m), fill=255)
                hat = int(cy + 195 * m - 390 * m * eo(pf)); ImageDraw.Draw(kt).rectangle((0, 0, W, hat), fill=0)
                tl = Image.new("RGBA", r.size, ARANY + (200,)); r.paste(tl, (0, 0), kt); d = ImageDraw.Draw(r)
            V(tel, rajz, 14, sd=1)
            V([(-30, 205), (30, 205)], rajz, 10, sd=2)                                 # home-csík
            pk = eb(lin((tt - 0.3) / 0.4)); ug = 14 * math.sin(max(0.0, tt - 0.7) * 10) * (1 - lin((tt - 0.7) / 0.6))
            if pk > 0:                                                                 # könyvjelző fentről a kijelzőre esik
                yk = -420 + 330 * pk + ug
                V([(-45, yk - 70), (45, yk - 70), (45, yk + 60), (0, yk + 25), (-45, yk + 60), (-45, yk - 70)], 1, 12, FEHER, sd=3)
            V([(-50, 40), (-12, 80), (58, -10)], lin((tt - 1.05) / 0.25), 16, FEHER, sd=4)   # pipa
            for i, (sx, sy, ss) in enumerate([(-185, -160, 24), (180, -120, 28), (-175, 110, 18), (190, 90, 20)]):
                tw = 0.6 + 0.4 * abs(math.sin(tt * 5 + i * 1.7)); ps = lin((tt - 1.1 - i * 0.07) / 0.2)
                if ps > 0: _szikra(d, cx + sx * m, cy + sy * m, ss * m * ps * tw, (ARANY if i % 2 else FEHER) + (255,))
            if tt > 0.2:
                szoveg(d, (cx, cy + 300 * m), p.get("cimke", "MENTSD LE!"), BEBAS(max(1, int(150 * m * eb(lin((tt - 0.2) / 0.25))))), FEHER, 8, KEK)
        else:                                                                          # laptop
            V([(-150, 40), (-150, -150), (150, -150), (150, 40), (-150, 40)], rajz, 10, sd=1)        # kijelző
            V([(-190, 40), (190, 40), (215, 85), (-215, 85), (-190, 40)], rajz, 10, sd=2)           # alap
            gp = lin((tt - 0.35) / 0.5)                                                # felfutó grafikon a kijelzőn
            V([(-115, -10), (-55, -45), (0, -30), (55, -85), (110, -125)], gp, 11, ARANY, sd=3)
            if gp >= 1: V([(78, -125), (112, -127), (106, -93)], 1, 11, ARANY, sd=4)              # nyílhegy
            for i, rr in enumerate([45, 80, 115]):                                     # wifi-ívek a laptop fölött
                pw = lin((tt - 0.55 - i * 0.12) / 0.2)
                if pw <= 0: continue
                ivp = [(-rr * math.cos(math.radians(a)) * 0.9, -205 - rr * math.sin(math.radians(a)) * 0.75 + 30)
                       for a in range(40, 141, 10)]
                V(ivp, pw, 10, FEHER if i % 2 == 0 else ARANY, sd=5 + i)
            pd = eb(lin((tt - 0.55) / 0.25))
            if pd > 0: d.ellipse((cx - 13 * m * pd, cy - 172 * m - 13 * m * pd, cx + 13 * m * pd, cy - 172 * m + 13 * m * pd), fill=ARANY + (255,), outline=KEK + (230,), width=4)
        return atlatszo(arnyek(r, 8, 110), self.be(t, 0.2) * self.ki(t))

# ---------------------------------------------------------------- G02 checklist (2026-11-07, STA_26_11_09: „pipáld ki őket”)
class Checklist(Elem):
    """G02: kártya `sorok` listával (max. 4); a sorok egymás után beúsznak, majd a jelölőnégyzetek egyenként kipipálódnak
    (`pipa_kezd` s-tól, `pipa_koz` s-onként), a kipipált sor halványul és áthúzódik. A felirat ≥ a karaoke mérete."""
    hangok = [("01_atmenetek/whoosh_rovid_03.wav", 0.0, -18)] + [("02_ui_app/ding_01.wav", 0.75 + i * 0.32, -16) for i in range(4)]
    kiirja = False
    min_skala = 0.85
    def elhelyez(self, ctx):
        super().elhelyez(ctx)
        # 2026-11-28 (MZB_26_12_03): opcionális `y_fent` (a kártya felső sorának helye, 0..1); közelin a mellkas elé (pl. .62)
        # tehető, a fej fölötti sáv helyett. Paraméter nélkül a régi működés marad.
        if "y_fent" in self.p: self.y_fent = float(self.p["y_fent"])
    def hang_esemenyek(self):
        # 2026-11-14 (MZA_26_11_17): a pipa hangja akkor szóljon, amikor AZ a pipa beanimálódik (pipa_idok szerint), és ne
        # egyforma magas csipogás legyen: mélytől a mostaniig (1. sor -12, ..., utolsó 0 félhang; hang.py "felhang")
        if "hangok" in self.p: return super().hang_esemenyek()
        p = self.p; n = len(p.get("sorok", [1, 2, 3])[:4]); nev = getattr(self, "id", "Checklist")
        idok = p.get("pipa_idok") or [p.get("pipa_kezd", 0.75) + i * p.get("pipa_koz", 0.32) for i in range(n)]
        # 2026-11-28 (MZB_26_12_03): `be_hang` = a belépő hang cseréje (nagy-effekt kapu), a pipák felhangja marad
        h = [{"fajl": p.get("be_hang", "01_atmenetek/whoosh_rovid_03.wav"), "t": round(self.t0, 3), "db": -18, "elem": nev}]
        for i in range(n):
            fh = round(-12 + 12 * i / (n - 1), 1) if n > 1 else 0
            h.append({"fajl": "02_ui_app/ding_01.wav", "t": round(self.t0 + idok[i], 3), "db": -22 + (3 if fh <= -6 else 0) + min(0, p.get("ding_db", 0)),   # 2026-11-23 (MZB_26_11_24, a felhasználó): a pipa-hang FELSŐ HATÁRA -22 dB (a régi -16 kétszer is hangos volt); ding_db csak halkíthat
                      "elem": nev, "felhang": fh})   # a mély változat halkabbnak hallatszik -> +3 dB
        return h
    def rajzol(self, t, ctx):
        if int(self.p.get("valtozat", 1)) > 1: return self._valtozat(t, int(self.p["valtozat"]))
        p = self.p; r = reteg(); d = ImageDraw.Draw(r); sorok = p.get("sorok", ["1. lépés", "2. lépés", "3. lépés"])[:4]
        sm = 118; ws = 860; x0 = (W - ws) / 2; y0 = H * self.y_fent - 70; tt = t - self.t0
        cim = p.get("cim")
        if cim: szoveg(d, (W / 2, y0 - 10), cim, JOS(96), FEHER, 5, KEK); y0 += 70
        kez, koz = p.get("pipa_kezd", 0.75), p.get("pipa_koz", 0.32)
        hatter = Image.new("RGBA", (W, H), (0, 0, 0, 0)); hd = ImageDraw.Draw(hatter)
        hd.rounded_rectangle((x0 - 30, y0 - 26, x0 + ws + 30, y0 + len(sorok) * sm + 6), 36, fill=KEK + (215,))
        r.alpha_composite(atlatszo(hatter, eo(lin(tt / 0.25))))
        for i, s_ in enumerate(sorok):
            # sor_idok (2026-11-28, MZA_26_12_03): soronként akkor ússzon be, amikor elhangzik (a cím nem előzheti meg a szöveget)
            pp = eo(lin((tt - (p["sor_idok"][i] if "sor_idok" in p else 0.08 * i)) / 0.3))
            if pp <= 0: continue
            y = y0 + i * sm + (1 - pp) * 40; bx = x0 + 10
            sor = Image.new("RGBA", (W, H), (0, 0, 0, 0)); sd = ImageDraw.Draw(sor)
            sd.rounded_rectangle((bx, y + 10, bx + 84, y + 94), 18, outline=FEHER, width=8)
            pc = lin((tt - (p["pipa_idok"][i] if "pipa_idok" in p else kez + i * koz)) / 0.16)   # pipa_idok: soronkénti idő (2026-11-14)
            szin = FEHER if pc < 1 else KREM
            szoveg(sd, (bx + 120, y + 54), s_, BEBAS(100), szin, 0, KEK, anchor="lm")
            if pc > 0:
                a_ = (bx + 16, y + 52); b_ = (bx + 36, y + 76); c_ = (bx + 96, y - 6)
                if pc < 0.4: sd.line([a_, (a_[0] + (b_[0] - a_[0]) * pc / 0.4, a_[1] + (b_[1] - a_[1]) * pc / 0.4)], fill=ARANY, width=16)
                else:
                    q = (pc - 0.4) / 0.6; sd.line([a_, b_, (b_[0] + (c_[0] - b_[0]) * q, b_[1] + (c_[1] - b_[1]) * q)], fill=ARANY, width=16, joint="curve")
            r.alpha_composite(atlatszo(sor, pp))
        return atlatszo(arnyek(r), self.ki(t))


    def _valtozat(self, t, v):
        """2026-12-13 (a felhasználó: „a pipálgatós grafika túl sokszor ismétlődik”): 2 = külön fehér pirulák, kerek pipa;
        3 = függőleges útvonal pontokkal; 4 = ferde jegyzetlap, filces pipa; 5 = balról becsúszó arany szalagok."""
        p = self.p; r = reteg(); d = ImageDraw.Draw(r); tt = t - self.t0
        sorok = p.get("sorok", ["1. lépés", "2. lépés", "3. lépés"])[:4]; n = len(sorok)
        sm = 130; ws = 860; x0 = (W - ws) / 2; y0 = H * self.y_fent - 70
        cim = p.get("cim")
        if cim: szoveg(d, (W / 2, y0 - 10), cim, JOS(96), FEHER, 5, KEK); y0 += 70
        kez, koz = p.get("pipa_kezd", 0.75), p.get("pipa_koz", 0.32)
        ido = lambda i: p["pipa_idok"][i] if "pipa_idok" in p else kez + i * koz
        def pipa(dr, x, y, m, pc, szin, vast=14):
            a_, b_, c_ = (x - 26 * m, y), (x - 6 * m, y + 22 * m), (x + 32 * m, y - 26 * m)
            if pc <= 0: return
            q1, q2 = min(1, pc / 0.4), max(0, (pc - 0.4) / 0.6)
            pts = [a_, (a_[0] + (b_[0] - a_[0]) * q1, a_[1] + (b_[1] - a_[1]) * q1)]
            if q2 > 0: pts.append((b_[0] + (c_[0] - b_[0]) * q2, b_[1] + (c_[1] - b_[1]) * q2))
            dr.line(pts, fill=szin, width=vast, joint="curve")
        if v == 4:   # jegyzetlap
            lap = eo(lin(tt / 0.25))
            h_ = Image.new("RGBA", (W, H), (0, 0, 0, 0)); hd = ImageDraw.Draw(h_)
            hd.rounded_rectangle((x0 - 20, y0 - 40, x0 + ws + 20, y0 + n * sm + 20), 14, fill=KREM + (250,))
            hd.rectangle((W / 2 - 110, y0 - 66, W / 2 + 110, y0 - 22), fill=ARANY + (220,))
            r.alpha_composite(atlatszo(h_, lap))
        if v == 3:   # útvonal
            vy = y0 + 55; teljes = (n - 1) * sm
            d.line([(x0 + 55, vy), (x0 + 55, vy + teljes)], fill=FEHER + (150,), width=10)
            halad = max([min(1.0, max(0.0, (tt - ido(i)) / 0.16)) * i for i in range(n)] + [0])
            if halad > 0: d.line([(x0 + 55, vy), (x0 + 55, vy + halad * sm)], fill=ARANY, width=14)
        for i, s_ in enumerate(sorok):
            pp = eo(lin((tt - (p["sor_idok"][i] if "sor_idok" in p else 0.08 * i)) / 0.3))
            if pp <= 0: continue
            pc = lin((tt - ido(i)) / 0.16); y = y0 + i * sm
            sor = Image.new("RGBA", (W, H), (0, 0, 0, 0)); sd = ImageDraw.Draw(sor)
            if v == 2:
                y += (1 - pp) * 50
                sd.rounded_rectangle((x0, y + 6, x0 + ws, y + 116), 55, fill=(255, 255, 255, 245))
                sd.ellipse((x0 + 14, y + 16, x0 + 104, y + 106), fill=(ARANY + (255,)) if pc >= 0.4 else (0, 0, 0, 0), outline=KEK, width=7)
                pipa(sd, x0 + 57, y + 60, 1.0, pc, KEK, 13)
                szoveg(sd, (x0 + 132, y + 62), s_, BEBAS(92), KEK, 0, KEK, anchor="lm")
            elif v == 3:
                x = x0 + (1 - pp) * 60
                sd.ellipse((x0 + 17, y + 17, x0 + 93, y + 93), fill=(ARANY if pc >= 0.4 else KEK) + (255,), outline=FEHER, width=7)
                pipa(sd, x0 + 55, y + 56, 0.85, pc, KEK, 12)
                szoveg(sd, (x + 130, y + 56), s_, BEBAS(104), ARANY if pc >= 1 else FEHER, 6, KEK, anchor="lm")
            elif v == 4:
                sd.line([(x0 + 10, y + 112), (x0 + ws - 10, y + 112)], fill=KEK + (60,), width=4)
                szoveg(sd, (x0 + 150, y + 62), s_, BEBAS(98), KEK, 0, KEK, anchor="lm")
                sd.arc((x0 + 24, y + 20, x0 + 112, y + 104), 20, 380, fill=KEK + (200,), width=6)
                pipa(sd, x0 + 72, y + 60, 1.45, pc, VOROS, 18)
            else:
                dx = -(1 - pp) * (x0 + ws)
                sd.polygon([(dx + x0, y + 10), (dx + x0 + ws, y + 10), (dx + x0 + ws - 44, y + 62), (dx + x0 + ws, y + 114), (dx + x0, y + 114)],
                           fill=(ARANY if pc >= 1 else KEK) + (240,))
                szoveg(sd, (dx + x0 + 40, y + 64), s_, BEBAS(96), KEK if pc >= 1 else FEHER, 0, KEK, anchor="lm")
                pipa(sd, dx + x0 + ws - 130, y + 62, 1.25, pc, KEK if pc >= 1 else ARANY, 16)
            r.alpha_composite(atlatszo(sor, pp))
        if v == 4: r = r.rotate(-2.2, resample=Image.BICUBIC, center=(W / 2, y0 + n * sm / 2))
        return atlatszo(arnyek(r), self.ki(t))


# ---------------------------------------------------------------- G11b lapozós naptár (2026-11-09, STB_proba: „öt év múlva”)
class LapNaptar(Elem):
    """G11b: tépőnaptár-blokk; az évszám `tol`-tól `ig`-ig pörög (lapok felcsapódnak), a végén `cimke` alatta."""
    kiirja = False
    min_skala = 0.85
    def __init__(self, t0, t1, **p):
        super().__init__(t0, t1, **p)
        n = int(p.get("ig", 2031)) - int(p.get("tol", 2026))
        if "hangok" not in p:
            self.hangok = [("01_atmenetek/whoosh_rovid_03.wav", 0.0, -18)] + [("02_ui_app/tap_01.wav", 0.45 + i * p.get("koz", 0.22), -17) for i in range(n)]
    def rajzol(self, t, ctx):
        p = self.p; r = reteg(); d = ImageDraw.Draw(r); tt = t - self.t0
        tol, ig, koz = int(p.get("tol", 2026)), int(p.get("ig", 2031)), p.get("koz", 0.22)
        bw, bh = 470, 400; cx = W / 2; y0 = H * self.y_fent - 60; pb = eb(lin(tt / 0.3))
        if pb <= 0: return None
        x0, x1 = cx - bw / 2 * pb, cx + bw / 2 * pb; y1 = y0 + bh * pb
        d.rounded_rectangle((x0, y0, x1, y1), 34, fill=KREM + (255,), outline=KEK, width=8)
        d.rounded_rectangle((x0, y0, x1, y0 + 95 * pb), 34, fill=KEK + (255,))
        d.rectangle((x0, y0 + 60 * pb, x1, y0 + 95 * pb), fill=KEK + (255,))
        for rx in (-130, 0, 130):                                                     # spirál-karikák
            d.ellipse((cx + rx * pb - 14, y0 - 26, cx + rx * pb + 14, y0 + 2), outline=ARANY, width=7)
        if pb < 1: return atlatszo(arnyek(r), self.ki(t))
        k = int(max(0, (tt - 0.45)) / koz) if tt > 0.45 else -1
        ev = min(ig, tol + k + 1) if k >= 0 else tol
        szoveg(d, (cx, y0 + 50), p.get("fejlec", "ÉV"), BEBAS(64), FEHER)
        szoveg(d, (cx, y0 + 245), str(ev), ANTON(170), KEK)
        if k >= 0 and ev < ig or (ev == ig and tt - 0.45 - (ig - tol - 1) * koz < koz):   # felcsapódó lap
            fl = ((tt - 0.45) % koz) / koz
            lap = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ld = ImageDraw.Draw(lap)
            hh = (bh - 95) * (1 - fl)
            ld.rectangle((x0 + 8, y0 + 95, x1 - 8, y0 + 95 + hh), fill=KREM + (255,), outline=KEK, width=5)
            r.alpha_composite(atlatszo(lap, 1 - fl))
        pc = eb(lin((tt - 0.45 - (ig - tol) * koz) / 0.3))
        if pc > 0 and p.get("cimke"): szoveg(d, (cx, y1 + 100), p["cimke"], BEBAS(int(130 * pc)), FEHER, 7, KEK)
        return atlatszo(arnyek(r), self.ki(t))

ELEMEK = {"lapnaptar": LapNaptar, "rajz": Rajz, "checklist": Checklist, "pulzus": Pulzus, "fej_kartyak": FejKartyak, "telefon": Telefon, "cimsor": Cimsor, "naptar": Naptar, "mero": Mero, "ikon_pecset": IkonPecset, "analitika": Analitika,
          "buborek": Buborek, "szamlalo": Szamlalo, "mentes_ikon": MentesIkon, "komment": KommentBuborek, "komment_mezo": KommentMezo, "akku": Akku,
          "punch_in": PunchIn, "lassu_zoom": LassuZoom, "frame_break": FrameBreak, "osztott_broll": OsztottBroll, "keret": KeretMod}
