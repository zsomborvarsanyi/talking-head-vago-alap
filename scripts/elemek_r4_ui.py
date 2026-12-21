"""UI-kártya elemek a „19 video effects” referenciából (R4 = <munkamappa>\\_referenciak\\tiktok_4\\v.mp4, 2026-11-29).
A felirat.py minden `elemek_*.py` modult importál; a végén a `diszitok.ELEMEK`-be regisztrál. Mind saját helyet keres a fej
körül (`_Sajat`: az ütközésmegoldó nem tolja), az arcra nem kerül; kézi hely: `kozep` [x, y] (0..1) + `skala`.
Minden szöveg ≥ a karaoke (Bebas 100 px), a kártya ezért nagyobb, mint a referenciában (ott ~30 px-es UI-betűk).
A bélyegképek a videó SAJÁT kockái (`vagott.mp4`), mint a referenciában; márka- és platformlogó nincs.

  G21 posztolas_allapot (R4 34–36 s) sötét app-kártya: platformsorok („KÉSZ” → forgó jel → arany „KIPOSZTOLVA” pipa
                    egymás után), lent a videó bélyegképe és a gomb „POSZTOLÁS” → „FOLYAMATBAN” (arany kitöltés halad)
                    → „KÉSZ”. param: platformok (Instagram, TikTok, YouTube, Facebook), nyom (.55 s: gombnyomás),
                    koz (.17 s: a sorok egymás után), kep_t (a bélyegkép ideje, alap az elem közepe), kozep, skala
  "eges"  ÁLTALÁNOS KILÉPŐ bármely réteg-elemre: param "kilepes": "eges", "eges_ido" (1.1 s, az elem végéből),
                    "eges_irany" (balrol | jobbrol | alulrol | fentrol | kozeprol), "eges_pont" [x, y] (a kártyán, 0..1).
                    Zajos szélű izzó front, előtte pörkölődés + hőremegés, mögötte kiég; lángnyelvek, szikra, parázs,
                    füst, narancs fény; a parázs a fejtől el sodródik, az arc dobozában semmi. Hang: `eges_hangok(el)`.
                    Bekötés: diszitok.KILEPESEK + Elem.vegso() hook.
  G20 idovonal_eges (R4 15,5–17 s) színes szerkesztő-idővonal (V2/V1 bélyegkép-klipek, T1 szövegklipek, A1 hullámforma,
                    vonalzó; felirat nélkül) a mellkas előtt, és `eg` s után a fenti égéssel tűnik el.
                    param: eg (.55 s: az égés kezdete), eges_ido (alap: hossz − eg), eges_irany, kozep, skala
  M06b kartya_szetvalas (R4 31,5–33 s) kis álló videókártya („1 VIDEÓ” címkével) a fej mellett/fölött; `szet` s-kor
                    a kis kártyából forogva szétnyílik enyhén ívelt legyezővé (`n`, 6; közös forgáspont alul, ±`ivszog` 11°, `sugar` 4,85 × kártyamagasság: enyhe ív, mint az R4-ben) (ugyanaz a kocka más kivágással
                    és színnel, felirat nélkül), a címke „1 VIDEÓ, 8 VÁLTOZAT”-ra vált. param: n, szet (.9), ivszog, sugar, kep_t, cimke,
                    cimke2, kozep, skala
"""
import math, os
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFilter
import diszitok as DZ
from diszitok import Elem, W, H, eo, eb, lin, reteg, szoveg, arnyek, atlatszo, skala, BEBAS
from elemek_kep import _Sajat, arc_px, helyek, kitolt, lekerekit

HALV = (150, 160, 185)

# ================================================================ közös
_KOCKA = {}
def _kocka(ctx, t):
    """A beszélő videójának (vagott.mp4) kockája t-ben, RGBA (a bélyegképekhez)."""
    u = os.path.join(getattr(ctx, "mappa", "") or "", "vagott.mp4"); k = (u, round(t, 2))
    if k not in _KOCKA:
        cap = cv2.VideoCapture(u); cap.set(cv2.CAP_PROP_POS_MSEC, max(0.0, t) * 1000); ok, f = cap.read(); cap.release()
        _KOCKA[k] = Image.fromarray(cv2.cvtColor(f, cv2.COLOR_BGR2RGBA)) if ok else Image.new("RGBA", (W, H), DZ.KEK + (255,))
    return _KOCKA[k]

def _legnagyobb_arc(ctx, t0, t1):
    """A bélyegkép ideje: ahol a szakaszban a legnagyobb az arc (a beszélő NAGYBAN látsszon, ne üres fal)."""
    jel = [(i, ctx.fej(i)) for i in range(int(t0 * ctx.fps), int(t1 * ctx.fps)) if ctx.fej(i)]
    if not jel: return (t0 + t1) / 2
    return max(jel, key=lambda x: (x[1][2] - x[1][0]) * (x[1][3] - x[1][1]))[0] / ctx.fps

def _hely(el, ctx, cw, ch, szogek, skalak=(1.0, 0.96), also=0.81):
    """Hely a fej körül (elemek_kep.helyek); kézi `kozep`/`skala` felülírja. Vissza: (cx, cy, s) px-ben."""
    arc = arc_px(el, ctx, 0.03); h = []
    for sk in skalak:   # 1) egyenesen a fej fölé / az áll alá, vízszintesen a képbe (és a jobb ikonsáv elé) szorítva
        w, hh = cw * sk, ch * sk
        for sz in szogek:
            if sz not in (-90, 90): continue
            cy = arc[1] - 20 - hh / 2 if sz == -90 else arc[3] + 20 + hh / 2
            if cy - hh / 2 < 0.115 * H or cy + hh / 2 > also * H: continue
            xb = 0.86 * W if cy + hh / 2 > 0.42 * H else 0.97 * W
            if w > xb - 0.03 * W: continue
            h = [(min(max((arc[0] + arc[2]) / 2, 0.03 * W + w / 2), xb - w / 2), cy, sk)]; break
        if h: break
    if not h: h = helyek(arc, 1, [(cw, ch)], szogek, also=also, skalak=skalak, tag=1.0)   # 2) a fej körül bármerre
    if not h:
        h = [(W * 0.45, H * 0.62, skalak[-1])]; print(f"  [!] {getattr(el, 'id', '')}: nincs szabad hely, adj `kozep`/`skala`-t", flush=True)
    cx, cy, s = h[0]
    if el.p.get("kozep") or el.p.get("skala"):
        kx, ky = el.p.get("kozep") or (cx / W, cy / H); cx, cy, s = kx * W, ky * H, float(el.p.get("skala", s))
    el._foglal([(cx - cw * s / 2, cy - ch * s / 2, cx + cw * s / 2, cy + ch * s / 2)])
    el.arc = arc
    print(f"  {el.__class__.__name__} {getattr(el, 'id', '')}: közép ({cx / W:.2f}, {cy / H:.2f}), skála {s:.2f}", flush=True)
    return cx, cy, s

def _rak(spr, cx, cy, s, a=1.0, sk=1.0):
    """Sprite a teljes rétegre (cx, cy) közepre, s·sk skálával."""
    r = reteg(); f = s * sk
    im = spr if abs(f - 1) < 0.002 else spr.resize((max(1, round(spr.width * f)), max(1, round(spr.height * f))), Image.LANCZOS)
    r.alpha_composite(im, (round(cx - im.width / 2), round(cy - im.height / 2)))
    return atlatszo(r, a)

def _pipa_kor(d, cx, cy, R, kor, pipa, pp=1.0):
    d.ellipse((cx - R, cy - R, cx + R, cy + R), fill=kor + (255,))
    if pp > 0:
        pts = [(cx - R * 0.48, cy + R * 0.02), (cx - R * 0.12, cy + R * 0.38), (cx + R * 0.5, cy - R * 0.34)]
        L1 = math.dist(pts[0], pts[1]); L2 = math.dist(pts[1], pts[2]); c = (L1 + L2) * pp
        if c <= L1: q = [pts[0], (pts[0][0] + (pts[1][0] - pts[0][0]) * c / L1, pts[0][1] + (pts[1][1] - pts[0][1]) * c / L1)]
        else: f = (c - L1) / L2; q = [pts[0], pts[1], (pts[1][0] + (pts[2][0] - pts[1][0]) * f, pts[1][1] + (pts[2][1] - pts[1][1]) * f)]
        d.line(q, fill=pipa + (255,), width=max(4, int(R * 0.22)), joint="curve")


# ================================================================ G21 posztolás-állapot
class PosztolasAllapot(_Sajat):
    """G21 (R4 34–36 s): sötét app-kártya: platformsorok (KÉSZ → forgó jel → arany KIPOSZTOLVA pipa, egymás után), lent
    a videó bélyegképe és a gomb (POSZTOLÁS → FOLYAMATBAN, arany kitöltés halad → pipa + KÉSZ). Minden betű Bebas 100
    (= karaoke), ezért a referencia fejléc-sorai („your reel / + 8 trial reels”) helyett a bélyegkép a gomb mellé került,
    és a kártya 0,83 W széles (a jobb oldali platform-ikonsáv szabad). Hely: a fej fölött, ha nem fér: a mellkas előtt."""
    M = 100                      # betűméret = a karaoke (kisebb nem lehet; a kártyát ezért nem kicsinyítjük)
    hangok = []
    betoltes = staticmethod(lambda p: p.get("nyom", 0.55) + 0.3 + p.get("koz", 0.17) * (len(p.get("platformok", "1234")) - 1) + 0.1)
    def _idok(self):
        p = self.p; ny = p.get("nyom", 0.55); koz = p.get("koz", 0.17); n = len(self.plat)
        return ny, [ny + 0.08 + 0.04 * i for i in range(n)], [ny + 0.3 + koz * i for i in range(n)]
    def hang_esemenyek(self):
        if "hangok" in self.p: return super().hang_esemenyek()
        nev = getattr(self, "id", "posztolas_allapot"); ny, _, kesz = self._idok(); n = len(kesz)
        h = [{"fajl": "01_atmenetek/whoosh_rovid_03.wav", "t": round(self.t0, 3), "db": -18, "elem": nev},
             {"fajl": "02_ui_app/kattintas_01.wav", "t": round(self.t0 + ny, 3), "db": -16, "elem": nev}]
        for i, k in enumerate(kesz):   # a pipák mélytől felfelé (mint a G02), legfeljebb -22 dB
            h.append({"fajl": "02_ui_app/ding_01.wav", "t": round(self.t0 + k, 3), "db": -22, "elem": nev,
                      "felhang": round(-12 + 12 * i / max(1, n - 1), 1)})
        h.append({"fajl": "02_ui_app/siker_01.wav", "t": round(self.t0 + kesz[-1] + 0.12, 3), "db": -22, "elem": nev})
        return h
    def elhelyez(self, ctx):
        super().elhelyez(ctx)
        p = self.p; m = self.M; f = BEBAS(m); self.plat = [s.upper() for s in p.get("platformok", ["Instagram", "TikTok", "YouTube", "Facebook"])]
        self.pad, self.sor, self.gh = 24, m, int(m * 1.04)
        # szélesség: a leghosszabb név + KIPOSZTOLVA + pipa (≤ 0,83 W, hogy a jobb oldali platform-ikonsáv szabad maradjon)
        self.cw = int(2 * self.pad + max(f.getlength(s) for s in self.plat) + 28 + f.getlength("KIPOSZTOLVA") + 10 + 62)
        self.ch = self.pad + self.sor * len(self.plat) + 14 + self.gh + self.pad
        kep = kitolt(_kocka(ctx, p.get("kep_t", (self.t0 + self.t1) / 2)), int(self.gh * 0.75), self.gh)
        self.kep = lekerekit(kep, 14)
        self.cx, self.cy, self.s = _hely(self, ctx, self.cw, self.ch, [-90, 90, -60, -120, 60, 120], skalak=(1.0,))
    def _kartya(self, tt):
        m = self.M; pad, sor, cw, ch = self.pad, self.sor, self.cw, self.ch
        im = Image.new("RGBA", (cw, ch), (0, 0, 0, 0)); d = ImageDraw.Draw(im); f = BEBAS(m)
        d.rounded_rectangle((0, 0, cw - 1, ch - 1), 40, fill=DZ.KEK + (245,), outline=(255, 255, 255, 40), width=3)
        ny, porog, kesz = self._idok(); y0 = pad
        for i, nev in enumerate(self.plat):
            yc = y0 + sor * i + sor / 2
            if i: d.line((pad, y0 + sor * i, cw - pad, y0 + sor * i), fill=(255, 255, 255, 34), width=2)
            szoveg(d, (pad, yc + 4), nev, f, DZ.FEHER, anchor="lm")
            xr = cw - pad
            if tt < porog[i]:                                                          # „kész”
                szoveg(d, (xr, yc + 4), "KÉSZ", f, HALV, anchor="rm")
            elif tt < kesz[i]:                                                         # forgó jel
                R = 28; a0 = (tt * 720) % 360
                d.arc((xr - 2 * R, yc - R, xr, yc + R), a0, a0 + 270, fill=DZ.FEHER + (255,), width=7)
            else:                                                                      # kiposztolva + pipa
                u = lin((tt - kesz[i]) / 0.22); R = 31 * (0.6 + 0.4 * eb(u))
                _pipa_kor(d, xr - 31, yc, R, DZ.ARANY, DZ.KEK, lin(u * 1.6))
                szoveg(d, (xr - 72, yc + 4), "KIPOSZTOLVA", f, DZ.ARANY + (int(255 * lin(u * 2)),), anchor="rm")
        gy0 = ch - pad - self.gh; gy1 = ch - pad; gc = (gy0 + gy1) / 2
        im.alpha_composite(self.kep, (pad, gy0))                                       # a videó bélyegképe a gomb mellett
        gx0, gx1 = pad + self.kep.width + 16, cw - pad; gk = (gx0 + gx1) / 2
        nyomas = 1 - 0.05 * math.sin(math.pi * lin((tt - ny + 0.06) / 0.16))          # kis „benyomódás”
        g = Image.new("RGBA", (cw, ch), (0, 0, 0, 0)); gd = ImageDraw.Draw(g)
        if tt < ny:
            gd.rounded_rectangle((gx0, gy0, gx1, gy1), self.gh // 2, fill=DZ.ARANY + (255,))
            szoveg(gd, (gk, gc + 4), "POSZTOLÁS", f, DZ.KEK)
        elif tt < kesz[-1]:
            gd.rounded_rectangle((gx0, gy0, gx1, gy1), self.gh // 2, fill=(52, 62, 92, 255))
            fr = eo(lin((tt - ny) / (kesz[-1] - ny)))
            msk = Image.new("L", (cw, ch), 0); ImageDraw.Draw(msk).rounded_rectangle((gx0, gy0, gx1, gy1), self.gh // 2, fill=255)
            msk.paste(0, (int(gx0 + (gx1 - gx0) * fr), 0, cw, ch))
            g.paste(Image.new("RGBA", (cw, ch), DZ.ARANY + (255,)), (0, 0), msk)
            szoveg(gd, (gk, gc + 4), "FOLYAMATBAN", f, DZ.FEHER, 5, DZ.KEK)
        else:
            gd.rounded_rectangle((gx0, gy0, gx1, gy1), self.gh // 2, fill=DZ.ARANY + (255,))
            tw = f.getlength("KÉSZ"); u = lin((tt - kesz[-1]) / 0.25)
            _pipa_kor(gd, gk - tw / 2 - 20, gc, 32, DZ.KEK, DZ.ARANY, u)
            szoveg(gd, (gk + 30, gc + 4), "KÉSZ", f, DZ.KEK)
        if abs(nyomas - 1) > 0.002:
            g2 = g.resize((round(cw * nyomas), round(ch * nyomas)), Image.LANCZOS); g = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
            g.alpha_composite(g2, (round(gk - gk * nyomas), round(gc - gc * nyomas)))
        im.alpha_composite(g)
        return im
    def rajzol(self, t, ctx):
        tt = t - self.t0; be = eb(lin(tt / 0.32)); ki = self.ki(t)
        return arnyek(_rak(self._kartya(tt), self.cx, self.cy + (1 - be) * 40, self.s, lin(tt / 0.15) * ki, 0.85 + 0.15 * be), 16, 140, (0, 10))


# ================================================================ ÉGÉS: általános kilépő effekt (G20, 2026-11-29)
# Bármely réteg-elemre: param "kilepes": "eges" (+ "eges_ido" s, alap 1.1; "eges_irany": "balrol" | "jobbrol" | "alulrol" |
# "kozeprol"; "eges_pont": [x, y] a kártyán belül 0..1, ha onnan induljon). Az elem az égés kezdetén kimerevedik (nincs
# kiúszó halványulás), a kész RGBA-rétege ég el: zajos szélű izzó front halad végig, előtte barnuló/pörkölődő sáv és
# hőremegés, mögötte a kártya kiég (átlátszó), a front mentén felfelé lobogó lángnyelvek, szikrák, felszálló parázs, enyhe
# füst, a fényt a környezet is kapja. A parázs és a füst a fejtől el sodródik, az arc dobozában semmi nem látszik.
LANG_K = (255, 214, 120); LANG_N = (255, 118, 24)
EG_HANG = [("08_penz_vasarlas/oongyujto_01.wav", -0.12, -16), ("01_atmenetek/whoosh_mely_03.wav", 0.0, -15),
           ("07_konyha/sistergés_02.wav", 0.15, -21)]   # az égés kezdetéhez képest

def _lang_sprite(w=64, h=256):
    """Egy lángnyelv: alul széles, felfelé elvékonyodó csepp; fehér-sárga mag, narancs-vörös szél, áttetsző csúcs."""
    y = np.linspace(0, 1, h)[:, None]; x = np.linspace(-1, 1, w)[None, :]          # y: 0 = csúcs, 1 = alap
    sz = 0.08 + 0.92 * np.sin(np.clip(y, 0, 1) * math.pi * 0.62) ** 1.3             # félszélesség
    d = np.abs(x) / np.maximum(sz, 1e-3); bel = np.clip(1 - d, 0, 1)
    mag = np.clip(1 - d * 1.9, 0, 1) * np.clip(y * 1.6, 0, 1)
    kul = np.array((235, 60, 12), np.float32) * (1 - y[..., None]) + np.array(LANG_N, np.float32) * y[..., None]
    rgb = kul * (1 - mag[..., None]) + np.array((255, 246, 200), np.float32)[None, None] * mag[..., None]
    al = (bel ** 0.7) * np.clip(y * 2.2, 0, 1) * (1 - np.clip((y - 0.9) / 0.1, 0, 1) * 0.6)
    return Image.fromarray(np.dstack([rgb, al[..., None] * 255]).clip(0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(2))
_LANG = []

def _zaj(h, w, rng):
    """Fraktál értékzaj (0..1), a front szélének szakadozottságához."""
    z = np.zeros((h, w), np.float32); a = 1.0; tot = 0
    for c in (6, 14, 32, 70):
        g = rng.uniform(0, 1, (max(2, int(c * h / w) + 2), c + 2)).astype(np.float32)
        z += a * cv2.resize(g, (w, h), interpolation=cv2.INTER_CUBIC); tot += a; a *= 0.5
    z /= tot; return (z - z.min()) / max(1e-6, z.max() - z.min())

def _eges_elo(el, ctx, alap):
    """Egyszer, az égés kezdetén: a kimerevített réteg, az égési mező és a részecskék."""
    p = el.p; dur = float(p.get("eges_ido", 1.1)); tb = el.t1 - dur
    r = alap(tb - 1e-3, ctx); bb = r.getbbox() if r is not None else None
    E = dict(dur=dur, tb=tb, ures=bb is None)
    if bb is None: el._eg = E; return E
    x0, y0, x1, y1 = bb; kep = np.array(r.crop(bb)).astype(np.float32); h, w = kep.shape[:2]
    rng = np.random.default_rng(int(el.t0 * 100) % 9973)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); xn, yn = xx / max(1, w - 1), yy / max(1, h - 1)
    ir = p.get("eges_irany", "balrol")
    if p.get("eges_pont") or ir == "kozeprol":
        px, py = p.get("eges_pont", [0.5, 0.5]); d = np.hypot((xn - px) * w, (yn - py) * h)
    else: d = {"balrol": xn, "jobbrol": 1 - xn, "alulrol": 1 - yn, "fentrol": yn}.get(ir, xn) * (w if ir in ("balrol", "jobbrol") else h)
    F = 0.66 * d / max(1e-6, d.max()) + 0.34 * _zaj(h, w, rng)
    op = kep[..., 3] > 8; Fo = F[op]; F = (F - Fo.min()) / max(1e-6, Fo.max() - Fo.min())
    # a front menti pontok kiválasztásához: az átlátszatlan pixelek F szerint rendezve
    ys_, xs_ = np.nonzero(op); rend = np.argsort(F[ys_, xs_]); Fs = F[ys_, xs_][rend]; pts = np.c_[xs_[rend] + x0, ys_[rend] + y0]
    arc = arc_px(el, ctx, 0.03)
    def front(u): return -0.04 + 1.1 * min(1.0, u / 0.8)          # a kártya az idő 80%-ánál ég el, utána csak parázs/füst
    def pont(ts, k):
        i = int(np.searchsorted(Fs, front(ts / dur))) + int(k * len(Fs) * 0.03)
        return pts[min(len(pts) - 1, max(0, i))]
    fx = (arc[0] + arc[2]) / 2
    def resz(n, elet, vy, vx, meret):
        ts = np.sort(rng.uniform(0, dur * 0.8, n)); P = np.array([pont(t_, rng.uniform(-1, 1)) for t_ in ts], np.float32)
        side = np.where(P[:, 0] >= fx, 1.0, -1.0)
        return dict(ts=ts, x=P[:, 0], y=P[:, 1], el=rng.uniform(*elet, n), vy=rng.uniform(*vy, n),
                    vx=side * rng.uniform(*vx, n), m=rng.uniform(*meret, n), f=rng.uniform(0, 6.3, n))
    E.update(bb=bb, kep=kep, F=F, h=h, w=w, front=front, Fs=Fs, pts=pts, arc=arc,
             parazs=resz(320, (0.5, 1.2), (140, 460), (20, 180), (2.5, 7.0)),
             szikra=resz(120, (0.15, 0.35), (380, 900), (60, 380), (1.5, 3.0)),
             fust=resz(16, (0.7, 1.2), (50, 120), (10, 50), (24, 46)),
             langok=rng.uniform(0, 1, (46, 3)))
    if not _LANG: _LANG.append(_lang_sprite())
    el._eg = E; return E

def _arc_maszk(arc, sv=60):
    """Lágy maszk: 0 az arc dobozában, `sv` px alatt 1-re nő (a parázs, füst, láng ne kerüljön az arcra)."""
    yy, xx = np.ogrid[0:H, 0:W]
    dx = np.maximum(np.maximum(arc[0] - xx, xx - arc[2]), 0); dy = np.maximum(np.maximum(arc[1] - yy, yy - arc[3]), 0)
    return np.clip(np.hypot(dx, dy) / sv, 0, 1).astype(np.float32)

def eges(el, t, ctx, alap):
    """KILEPESEK["eges"]: az elem utolsó `eges_ido` másodpercében elégeti a kész réteget."""
    E = getattr(el, "_eg", None) or _eges_elo(el, ctx, alap)
    if t < E["tb"]: return alap(t, ctx)
    if E["ures"]: return None
    tt = t - E["tb"]; dur = E["dur"]; u = tt / dur; fr = E["front"](u); F = E["F"]; kep = E["kep"].copy(); x0, y0, x1, y1 = E["bb"]
    rgb, al = kep[..., :3], kep[..., 3]
    eloje = F - fr                                                                     # >0: még ép, <0: kiégett
    pork = np.clip(1 - eloje / 0.26, 0, 1) * (eloje >= 0)                              # barnuló / pörkölődő sáv
    rgb[:] = rgb * (1 - 0.85 * pork[..., None] ** 1.4) + np.array((70, 34, 12), np.float32) * 0.85 * pork[..., None] ** 1.4
    hom = np.clip(1 - eloje / 0.05, 0, 1) * (eloje >= 0)                              # izzó perem
    izzo = np.array((255, 228, 150), np.float32) * (hom[..., None] ** 2) + np.array(LANG_N, np.float32) * (1 - hom[..., None] ** 2)
    rgb[:] = rgb * (1 - hom[..., None]) + izzo * hom[..., None]
    al[:] = al * (eloje >= 0)
    sav = (np.clip(1 - np.abs(eloje - 0.1) / 0.12, 0, 1) * (al > 0)).astype(np.float32)   # hőremegés a front előtt
    if sav.any():
        yy, xx = np.mgrid[0:E["h"], 0:E["w"]].astype(np.float32)
        mx = xx + 4 * sav * np.sin(yy * 0.09 + tt * 31); my = yy + 3 * sav * np.sin(xx * 0.07 + tt * 23)
        kep = cv2.remap(kep, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    out = reteg(); out.paste(Image.fromarray(kep.clip(0, 255).astype(np.uint8)), (x0, y0))
    # lángnyelvek a front mentén (az aktuális front pontjai közül, stabil horgonyokkal), felfelé lobogva
    fen = reteg(); n_ = len(E["Fs"]); i0 = int(np.searchsorted(E["Fs"], fr)); ab = max(1, int(n_ * 0.035))
    if 0 < i0 < n_ and u < 0.86:
        resz_ = E["pts"][max(0, i0 - ab):min(n_, i0 + ab)]
        rend = resz_[np.argsort(resz_[:, 1] * 3 + resz_[:, 0] * 0.01)]
        ero = min(1, u / 0.06) * (1 - lin((u - 0.72) / 0.14)); s = (E["h"] / 300) ** 0.5
        for j, (q, r2, r3) in enumerate(E["langok"]):
            px, py = rend[int(q * (len(rend) - 1))]
            hh = (110 + 170 * r2) * s * ero * (0.75 + 0.25 * math.sin(tt * (19 + 11 * r3) + j * 2.3))
            if hh < 12: continue
            sp = _LANG[0].resize((int((50 + 40 * r3) * s), int(hh)), Image.BILINEAR)
            fen.alpha_composite(sp, (int(px - sp.width / 2 + 4 * math.sin(tt * 17 + j)), int(py - hh * 0.85)))
    d = ImageDraw.Draw(fen); fu = reteg(); dfu = ImageDraw.Draw(fu)
    for nev in ("parazs", "szikra", "fust"):
        R = E[nev]; k = tt - R["ts"]
        for i in np.nonzero((k > 0) & (k < R["el"]))[0]:
            a = k[i] / R["el"][i]; x = R["x"][i] + R["vx"][i] * k[i] + 14 * math.sin(R["f"][i] + k[i] * 7); y = R["y"][i] - R["vy"][i] * k[i]
            if nev == "fust":
                rr = R["m"][i] * (1 + 1.6 * a); dfu.ellipse((x - rr, y - rr, x + rr, y + rr), fill=(80, 74, 70, int(70 * (1 - a) * min(1, a * 5))))
            elif nev == "szikra":
                d.line((x, y, x - R["vx"][i] * 0.03, y + R["vy"][i] * 0.03), fill=(255, 236, 170, int(255 * (1 - a))), width=int(R["m"][i]))
            else:
                c = (255, int(220 - 140 * a), int(110 - 90 * a)); m = R["m"][i] * (1 - 0.5 * a) * (0.7 + 0.3 * math.sin(k[i] * 40 + i))
                d.ellipse((x - m, y - m, x + m, y + m), fill=c + (int(255 * (1 - a ** 2)),))
    fu = fu.filter(ImageFilter.GaussianBlur(10))
    # fény: a perem + lángok + parázs elmosva, narancs ragyogásként a kártya alá és köré
    em = np.array(fen)[..., 3].astype(np.float32); em_k = np.zeros((H, W), np.float32)
    em_k[y0:y1, x0:x1] = hom * 255 * (E["kep"][..., 3] > 8)
    kis = cv2.resize(np.maximum(em, em_k), (W // 4, H // 4), interpolation=cv2.INTER_AREA)
    gl = cv2.resize(cv2.GaussianBlur(kis, (0, 0), 14), (W, H), interpolation=cv2.INTER_LINEAR) * 3.2
    fe = np.zeros((H, W, 4), np.uint8); fe[..., :3] = LANG_N; fe[..., 3] = np.clip(gl, 0, 215)
    vegs = Image.fromarray(fe); vegs.alpha_composite(fu); vegs.alpha_composite(out); vegs.alpha_composite(fen)
    a = np.array(vegs); a[..., 3] = (a[..., 3] * _arc_maszk(E["arc"])).astype(np.uint8)   # az arcra soha
    return Image.fromarray(a)

def eges_hangok(el, nev=None):
    """Az égés hangjai (az elem saját hangjai mellé)."""
    tb = el.t1 - float(el.p.get("eges_ido", 1.1)); nev = nev or getattr(el, "id", el.__class__.__name__)
    return [{"fajl": f, "t": round(tb + o, 3), "db": db, "elem": nev} for f, o, db in EG_HANG]

DZ.KILEPESEK["eges"] = eges
DZ.KILEPES_HANGOK["eges"] = eges_hangok


# ================================================================ G20 idővonal + égés
class IdovonalEges(_Sajat):
    """G20 (R4 15,5–17 s): színes szerkesztő-idővonal kártya (V2/V1 bélyegkép-klipek a videó kockáiból, T1 szövegklipek,
    A1 hullámforma, vonalzó; felirat nélkül) a mellkas előtt / a fej fölött; felpattan, `eg` s múlva elég (az általános
    `kilepes: "eges"` kilépővel, `eges_ido` alap: hossz − eg). Az égés bármely más kártyán is megy: lásd `eges`."""
    hangok = []
    rajzos = True
    def __init__(self, t0, t1, **p):
        super().__init__(t0, t1, **p)
        self.p.setdefault("kilepes", "eges"); self.p.setdefault("eges_ido", max(0.6, (t1 - t0) - float(p.get("eg", 0.55))))
    kilepes_hang_sajat = True   # a saját hang_esemenyek már tartalmazza az égést
    def hang_esemenyek(self):
        if "hangok" in self.p: return super().hang_esemenyek()
        return [{"fajl": "01_atmenetek/swipe_01.wav", "t": round(self.t0, 3), "db": -16, "elem": getattr(self, "id", "idovonal_eges")}] + eges_hangok(self)
    def elhelyez(self, ctx):
        super().elhelyez(ctx)
        self.cw, self.ch = 940, 300
        self.cx, self.cy, self.s = _hely(self, ctx, self.cw, self.ch, [90, -90, 70, 110], skalak=(1.0, 0.92, 0.85, 0.78))
        self.spr = self._idovonal(ctx)
    def _idovonal(self, ctx):
        cw, ch = self.cw, self.ch; im = Image.new("RGBA", (cw, ch), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        d.rounded_rectangle((0, 0, cw - 1, ch - 1), 26, fill=(22, 28, 48, 250), outline=(255, 255, 255, 36), width=3)
        x0, x1 = 70, cw - 22; ry = 18
        for k in range(57):   # vonalzó (felirat nélkül)
            xx = x0 + (x1 - x0) * k / 56; d.line((xx, ry + (0 if k % 8 == 0 else 12), xx, ry + 24), fill=(120, 132, 160, 255), width=2)
        savok = [(52, 62, "v"), (122, 62, "v"), (192, 44, "t"), (244, 46, "a")]
        szin = {"v": (120, 96, 196), "t": DZ.ARANY, "a": (64, 160, 128)}
        klipek = {0: [(0.05, 0.42), (0.47, 0.70), (0.72, 0.97)], 1: [(0.0, 0.30), (0.32, 0.55), (0.57, 0.80), (0.82, 1.0)],
                  2: [(0.06, 0.22), (0.36, 0.50), (0.60, 0.78), (0.84, 0.98)], 3: [(0.0, 0.56), (0.58, 1.0)]}
        mt = (self.t0 + self.t1) / 2; kepek = [kitolt(_kocka(ctx, max(0.1, mt + o)), 44, 56) for o in (-6, -3, 0, 3)]
        for si, (yy, hh, tip) in enumerate(savok):
            d.ellipse((24, yy + hh / 2 - 9, 42, yy + hh / 2 + 9), fill=szin[tip] + (255,))        # sáv-jelölő pötty
            for ki_, (a, b) in enumerate(klipek[si]):
                xa, xb = x0 + (x1 - x0) * a, x0 + (x1 - x0) * b - 4; c = szin[tip]
                d.rounded_rectangle((xa, yy, xb, yy + hh), 9, fill=c + (255,))
                if tip == "v":    # bélyegkép-csík a klipen
                    k = kepek[(si + ki_) % len(kepek)]; xx = xa + 5
                    while xx + 44 <= xb - 4:
                        im.alpha_composite(k, (int(xx), int(yy + 3))); xx += 46
                    d.rounded_rectangle((xa, yy, xb, yy + hh), 9, outline=tuple(min(255, v + 60) for v in c) + (255,), width=3)
                elif tip == "t":
                    d.line((xa + 14, yy + 15, xa + (xb - xa) * 0.7, yy + 15), fill=(255, 255, 255, 235), width=6)
                    d.line((xa + 14, yy + 29, xa + (xb - xa) * 0.45, yy + 29), fill=(255, 255, 255, 200), width=5)
                else:             # hullámforma
                    for j in range(int((xb - xa - 10) // 6)):
                        a_ = 4 + (hh / 2 - 7) * abs(math.sin(j * 0.37 + ki_) * math.sin(j * 0.11 + 1.3))
                        xx = xa + 6 + j * 6; d.line((xx, yy + hh / 2 - a_, xx, yy + hh / 2 + a_), fill=(235, 255, 245, 255), width=3)
        return arnyek(im, 14, 140, (0, 8))
    def rajzol(self, t, ctx):
        tt = t - self.t0; be = eb(lin(tt / 0.3))
        return _rak(self.spr, self.cx, self.cy + (1 - be) * 30, self.s, lin(tt / 0.12) * self.ki(t), 0.8 + 0.2 * be)


# ================================================================ M06b kártya-szétválás
def _pill(szoveg_, m=100):
    """Arany címke-pirula sötét betűvel (Bebas `m` px, ≥ karaoke)."""
    # 2026-12-19 (K1219_07): 1,12·m magasnál a nagybetű ékezete (Ó, É) lemaradt -> magasabb pirula, a nagybetű-test középre, kicsit lejjebb
    f = BEBAS(m); w = int(f.getlength(szoveg_)) + 64; h = int(m * 1.36)
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    cap = d.textbbox((0, 0), "H", font=f, anchor="ls")[1]   # negatív: a nagybetű teteje az alapvonalhoz képest
    d.rounded_rectangle((0, 0, w - 1, h - 1), h // 2, fill=DZ.ARANY + (255,)); szoveg(d, (w / 2, h / 2 - cap / 2 + m * 0.07), szoveg_, f, DZ.KEK, anchor="ms")
    return im

def _look(im, i):
    """Változatonként más „vágás”: szín és kontraszt (a referenciában ugyanaz a felvétel, más-más horoggal)."""
    a = np.array(im).astype(np.float32); rgb = a[..., :3]
    if i % 4 == 1: rgb = rgb * (1.08, 1.0, 0.86)                                  # meleg
    elif i % 4 == 2: rgb = rgb * (0.9, 1.0, 1.1)                                  # hideg
    elif i % 4 == 3: g = rgb.mean(-1, keepdims=True); rgb = g + (rgb - g) * 0.25  # fakó
    rgb = (rgb - 128) * (1.0 + 0.08 * (i % 3)) + 128
    a[..., :3] = rgb; return Image.fromarray(a.clip(0, 255).astype(np.uint8))

class KartyaSzetvalas(_Sajat):
    """M06b (R4 31,5–33 s, „1 video, 8 trial reels”): kis álló videókártya (a videó saját kockája) arany `cimke`-pirulával
    („1 VIDEÓ”) a fej mellett / fölött; `szet` s-kor elmosódva (szellemképes mozgással) szétválik `n` változatkártyára,
    amelyek legyezőben, kicsit dőlve, egymásra csúszva sorakoznak a fej fölött (más kivágás és szín), a pirula `cimke2`-re
    vált („1 VIDEÓ, 8 VÁLTOZAT”). A végén balra elsuhan. Letisztult: a kártyákon csak a beszélő saját képe, NAGYBAN (G21
    tanulsága, 2026-11-29); az egyetlen szöveg a pirula (Bebas 100 = karaoke). A meglévő `kartya_koteg` (M06) ezt
    `"szetvalik": true` paraméterként is megkaphatná (lásd a jelentést)."""
    hangok = []
    rajzos = True
    betoltes = staticmethod(lambda p: p.get("szet", 0.9) + 0.45)
    def hang_esemenyek(self):
        if "hangok" in self.p: return super().hang_esemenyek()
        nev = getattr(self, "id", "kartya_szetvalas"); sz = self.p.get("szet", 0.9)
        return ([{"fajl": "02_ui_app/pop_02.wav", "t": round(self.t0, 3), "db": -18, "elem": nev},
                 {"fajl": "01_atmenetek/whoosh_rovid_02.wav", "t": round(self.t0 + sz - 0.05, 3), "db": -16, "elem": nev}] +
                [{"fajl": "02_ui_app/tap_02.wav", "t": round(self.t0 + sz + 0.12 + 0.03 * i, 3), "db": -24, "elem": nev} for i in range(0, self.p.get("n", 8), 2)] +
                [{"fajl": "01_atmenetek/swipe_02.wav", "t": round(self.t1 - 0.3, 3), "db": -20, "elem": nev}])
    def elhelyez(self, ctx):
        super().elhelyez(ctx)
        p = self.p; n = int(p.get("n", 6)); self.n = n
        kw, kh = 300, 520; fw, fh = 260, 430
        if p.get("kepek"):   # 2026-12-19 (K1219_07): saját kártyaképek (png-k), a kis kártya az első; kapcsoló nélkül a régi működés
            from elemek_kep import kep_betolt
            kp = [kep_betolt(k, ctx) for k in p["kepek"]]; assert all(k is not None for k in kp), f"kartya_szetvalas: hiányzó kép {p['kepek']}"
            n = self.n = len(kp); self.arcp = (0.5, 0.35); self.kis = self._kartya_png(kp[0], kw, kh); self.lap = [self._kartya_png(k, fw, fh) for k in kp]
        else:
            kt = p.get("kep_t", _legnagyobb_arc(ctx, self.t0, self.t1)); kep = _kocka(ctx, kt)
            fb = ctx.fej(int(kt * ctx.fps)); self.arcp = ((fb[0] + fb[2]) / 2, (fb[1] + fb[3]) / 2) if fb else (0.5, 0.35)
            self.kis = self._kartya_kep(kep, kw, kh, -1)                           # kis kártya (1 videó)
        self.pill1 = _pill(p.get("cimke", "1 VIDEÓ")); self.pill2 = _pill(p.get("cimke2", f"1 VIDEÓ, {n} VÁLTOZAT"))
        # LEGYEZŐ (kézben tartott kártyalap): közös forgáspont a legyező alatt, a szög a középtől kifelé egyenletesen nő
        # (±`ivszog` fok a széleken), a kártyák teteje ívre esik, az aljuk összeér
        if not p.get("kepek"): self.lap = [self._kartya_kep(kep, fw, fh, i) for i in range(n)]
        A = math.radians(float(p.get("ivszog", 11))); R = float(p.get("sugar", 4.85)) * fh
        self.szog = [(-A + 2 * A * i / max(1, n - 1)) if n > 1 else 0.0 for i in range(n)]; self.R = R
        fel_sz = R * math.sin(A) + fw / 2 * math.cos(A) + fh / 2 * math.sin(A)
        fan_h = (R + fh / 2) - (R * math.cos(A) - fh / 2 * math.cos(A) - fw / 2 * math.sin(A))
        ph = self.pill2.height + 20; lw, lh = 2 * fel_sz + 30, ph + fan_h + 20
        self.piv_dy = -lh / 2 + ph + R + fh / 2                                    # forgáspont a blokk közepéhez képest
        self.pill_dy = -lh / 2 + self.pill2.height / 2
        arc = arc_px(self, ctx, 0.03)
        h = helyek(arc, 1, [(lw, lh)], [-90, 90, -60, -120], also=0.81, skalak=(1.0, 0.92, 0.85, 0.78, 0.72, 0.66, 0.6), tag=1.0)
        if not h: h = [(W / 2, H * 0.25, 0.6)]; print(f"  [!] {getattr(self, 'id', '')}: a legyezőnek nincs hely", flush=True)
        self.lcx, self.lcy, self.ls = h[0]
        if p.get("kozep") or p.get("skala"):
            kx, ky = p.get("kozep") or (self.lcx / W, self.lcy / H); self.lcx, self.lcy, self.ls = kx * W, ky * H, float(p.get("skala", self.ls))
        ls = self.ls; self.piv = (self.lcx, self.lcy + self.piv_dy * ls)
        # a kis kártya a fej mellett (a fejjel ellentétes oldalon), a legyező középső kártyájának magasságában
        fx = (arc[0] + arc[2]) / 2; self.kcx = fx + (1 if fx < W / 2 else -1) * W * 0.27
        self.kcx = min(max(self.kcx, W * 0.05 + kw * ls / 2), W * 0.85 - kw * ls / 2)
        self.kcy = self.piv[1] - R * ls
        self.arc = arc
        self._foglal([(self.lcx - lw * ls / 2, self.lcy - lh * ls / 2, self.lcx + lw * ls / 2, self.lcy + lh * ls / 2)])
        print(f"  KartyaSzetvalas {getattr(self, 'id', '')}: legyező közép ({self.lcx / W:.2f}, {self.lcy / H:.2f}), skála {ls:.2f}, "
              f"{n} kártya ±{math.degrees(A):.0f}°", flush=True)
    def _kartya_png(self, kep, w, h):
        # saját kártyakép (`kepek`): kitöltő méretezés középre, lekerekítve, fehér szegéllyel (mint a videókártyák)
        sk = max(w / kep.width, h / kep.height); k = kep.resize((round(kep.width * sk), round(kep.height * sk)), Image.LANCZOS)
        x0, y0 = (k.width - w) // 2, (k.height - h) // 2; k = k.crop((x0, y0, x0 + w, y0 + h))
        im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); im.alpha_composite(lekerekit(k.convert("RGBA"), 22))
        ImageDraw.Draw(im).rounded_rectangle((0, 0, w - 1, h - 1), 22, outline=(255, 255, 255, 235), width=5)
        return im
    def _kartya_kep(self, kep, w, h, i):
        # kivágás az ARC köré (a legyezőben a kártyák bal része látszik: ott legyen az arc), változatonként más nagyítással
        z = 1.0 if i < 0 else (1.45, 1.7, 1.55, 1.85, 1.45, 1.65, 1.6, 1.75)[i % 8]
        sk = max(w / kep.width, h / kep.height) * z; k = kep.resize((round(kep.width * sk), round(kep.height * sk)), Image.LANCZOS)
        ax = 0.5 if i < 0 else 0.26; fx, fy = self.arcp[0] * k.width, self.arcp[1] * k.height
        x0 = int(min(max(fx - ax * w, 0), k.width - w)); y0 = int(min(max(fy - 0.42 * h, 0), k.height - h))
        k = k.crop((x0, y0, x0 + w, y0 + h))
        if i >= 0: k = _look(k, i)
        im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); im.alpha_composite(lekerekit(k.convert("RGBA"), 22))
        d = ImageDraw.Draw(im); d.rounded_rectangle((0, 0, w - 1, h - 1), 22, outline=(255, 255, 255, 235), width=5)
        return im
    def rajzol(self, t, ctx):
        tt = t - self.t0; sz = self.p.get("szet", 0.9); ls = self.ls; ki = self.ki(t)
        r = reteg()
        ell = lin((self.t1 - t - 0.06) / 0.3); elx = -(1 - eo(ell)) * W * 0.35                    # kilépő: balra elsuhan
        if tt < sz:                                                                                  # 1) kis kártya
            be = eb(lin(tt / 0.3)); a = lin(tt / 0.15) * (tt < sz)   # a szétnyíló köteg pontosan a helyéről indul
            r.alpha_composite(arnyek(_rak(self.kis, self.kcx, self.kcy + (1 - be) * 40, ls, a, 0.8 + 0.2 * be), 14, 140, (0, 10)))
        u = (tt - sz) / 0.5
        if u > 0:                                                                                    # 2) szétnyílás a forgáspont körül
            gy = eo(lin(u / 0.35))                                     # a kis kártya a legyező közepébe ér (és nagyobb lesz)
            mx, my = self.kcx + (self.lcx - self.kcx) * gy + elx, self.kcy
            px, py = self.piv[0] + (mx - self.lcx), self.piv[1]
            for i in range(self.n):                                    # balról jobbra: a jobb oldali van felül
                nyit = lin((u - 0.3) / 0.7 - 0.02 * i)
                ni = (self.p.get("nyit_idok") or [None] * self.n)[i]   # 2026-12-19 (K1219_07): kártyánként a saját szavára nyílik
                if ni is not None:
                    nyit = lin((tt - ni) / 0.35)
                    if tt < ni - 0.02: continue                        # a kimondása előtt nem látszik
                lepes = [nyit] if nyit >= 0.8 or nyit <= 0 else [max(0, nyit - 0.1 * j) for j in range(3)]  # szellemkép forgás közben
                for j, uu in enumerate(lepes):
                    sz_ = self.szog[i] * eo(uu); R = self.R * ls
                    x = px + R * math.sin(sz_); y = py - R * math.cos(sz_)
                    if gy < 1: x, y = mx, my
                    im = self.lap[i].rotate(-math.degrees(sz_), resample=Image.BICUBIC, expand=True)
                    sk = (300 / 260) * (1 - gy) + gy
                    a = lin(u * 5) * (1.0 if len(lepes) == 1 else (0.6, 0.3, 0.15)[j])
                    r.alpha_composite(arnyek(_rak(im, x, y, ls, a, sk), 12, 120, (0, 8)) if j == 0 else _rak(im, x, y, ls, a, sk))
        # címke-pirula: „1 VIDEÓ” a kis kártya fölött → „1 VIDEÓ, 8 VÁLTOZAT” a legyező fölött
        k1 = self.kcy - (self.kis.height / 2 + 14 + self.pill1.height / 2) * ls
        k2 = self.lcy + self.pill_dy * ls
        v = eo(lin((tt - sz) / 0.35)); be = eb(lin(tt / 0.3))
        if v < 1:
            r.alpha_composite(_rak(self.pill1, self.kcx + (self.lcx - self.kcx) * v, k1 + (k2 - k1) * v, 1.0, lin(tt / 0.15) * (1 - lin(v / 0.4)), 0.8 + 0.2 * be))
        if v > 0:
            r.alpha_composite(_rak(self.pill2, self.lcx + elx + (self.kcx - self.lcx) * (1 - v), k1 + (k2 - k1) * v, 1.0, lin((v - 0.4) / 0.6), 0.85 + 0.15 * eb(v)))
        a = np.array(atlatszo(r, ki)); x0, y0, x1, y1 = (int(max(0, q)) for q in self.arc); a[y0:y1, x0:x1, 3] = 0   # az arcra soha
        return Image.fromarray(a)


DZ.ELEMEK.update({"posztolas_allapot": PosztolasAllapot, "idovonal_eges": IdovonalEges, "kartya_szetvalas": KartyaSzetvalas})
