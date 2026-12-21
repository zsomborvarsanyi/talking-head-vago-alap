"""Utazás / helyszín-elemek (2026-11-28, MZA_26_12_03 „ingyen Szingapúr”, a felhasználó: „egyes jelenetekben Szingapúr
legyen a háttér, vagy a betűkben benne van… de ne 100%-ig kicserélve”, „kártyás díszítés, ami még nem volt soron”).
A felirat.py minden `elemek_*.py` modult importál; a végén a `diszitok.ELEMEK`-be regisztrál.

  H01 hatter_csere  (kép-elem) a beszélő MÖGÖTT (RVM-maszk) a háttér egy B-roll helyszínre vált, lassú pásztázással;
                    belépés: `kor` (kör nyílik a fej mögül), `torles` (oldalról söpör), `kemeny`; kilépés ugyanígy,
                    vagy `kemeny` (vágásra / videó végére). param: fajl, kezdet, pan [x0, x1] (0..1, a panoráma közepe),
                    zoom [z0, z1], be_ido (.4), atmenet, ki_atmenet, telit (1.15: a B-roll kis élénkítése)
  T15 video_betu    (kép-elem) óriás szó (Anton, függőlegesen nyújtva) az alak MÖGÖTT, a betűk belseje B-roll videó,
                    arany körvonal + árnyék; betűnként esik be. param: szoveg, fajl, kezdet, pan, y (.30), szel (.94),
                    nyujt (1.55), koz (.045)
  K07 beszallokartya (réteg) beszállókártya: becsúszik, „BUD” után a repülő átrepül, „SIN” megjelenik, végül pecsét
                    (`pecset`, alap „INGYEN”). Minden felirat ≥ a karaoke-méret (a felhasználó szabálya), apró mezőcímke nincs.
                    param: honnan (BUD), hova (SIN), pecset, repul (.45 s: a repülő indulása), pecset_t (1.0)
  G18 repulout      (réteg) ív a két város között; `n` (12) lépésben a repülő végigmegy rajta, minden lépésnél egy kocka
                    kitelik és a számláló nő („1×” … „12×”); a végén landol, a cél felvillan. param: n, honnan, hova,
                    lepes_kezd (.25), lepes_veg (hossz − .5), utotag („×”)
"""
import math, os
import numpy as np, cv2
from PIL import Image, ImageDraw
import diszitok as DZ
from diszitok import Elem, W, H, KI, eo, eb, lin, reteg, szoveg, arnyek, atlatszo, ANTON, BEBAS, FEHER

# ================================================================ közös: B-roll kockák lustán (a memóriát kímélve)
def _broll_ut(nev, ctx):
    mappa = getattr(ctx, "mappa", "") or ""
    for u in ([nev] if os.path.isabs(nev) else [os.path.join(mappa, nev),
              os.path.join(os.path.dirname(os.path.abspath(mappa)), "_broll", os.path.basename(nev))]):
        if os.path.exists(u): return u
    raise FileNotFoundError(f"B-roll nem található: {nev}")

class _Broll:
    """Sorban olvasott B-roll; a kért időre a W×H-s (cover) kivágás, vízszintes pásztázással és lassú zoommal.
    Visszafelé ugrásnál újranyit (a párhuzamos render szakaszai egyenként előre haladnak)."""
    def __init__(self, ut, kezdet=0.0):
        self.ut, self.kezdet = ut, kezdet; self.cap = None; self.i = -1; self.kocka = None
        c = cv2.VideoCapture(ut); self.fps = c.get(cv2.CAP_PROP_FPS) or 25; self.n = int(c.get(cv2.CAP_PROP_FRAME_COUNT)) or 10 ** 6; c.release()
    def _olvas(self, j):
        j = max(0, min(self.n - 2, j))
        if self.cap is None or j < self.i:
            if self.cap is not None: self.cap.release()
            self.cap = cv2.VideoCapture(self.ut); self.cap.set(cv2.CAP_PROP_POS_FRAMES, j); self.i = j - 1; self.kocka = None
        while self.i < j:
            ok, k = self.cap.read()
            if not ok: break
            self.i += 1; self.kocka = k
        return self.kocka
    def kep(self, tt, pan_x=0.5, zoom=1.0, cel=(W, H)):
        k = self._olvas(int((self.kezdet + max(0.0, tt)) * self.fps))
        if k is None: return np.zeros((cel[1], cel[0], 3), np.float32)
        h, w = k.shape[:2]; cw, ch = cel
        s = max(cw / w, ch / h) * zoom                      # cover + zoom
        vw, vh = cw / s, ch / s                             # a forrásból kivágott ablak
        cx = vw / 2 + (w - vw) * min(1, max(0, pan_x)); cy = h / 2
        x0, y0 = int(round(cx - vw / 2)), int(round(max(0, min(h - vh, cy - vh / 2))))
        ab = k[y0:y0 + int(round(vh)), x0:x0 + int(round(vw))]
        return cv2.resize(ab, (cw, ch), interpolation=cv2.INTER_LINEAR)[..., ::-1].astype(np.float32)

def _telit(b, er):
    if abs(er - 1) < 0.01: return b
    g = (b[..., 0] * 0.299 + b[..., 1] * 0.587 + b[..., 2] * 0.114)[..., None]
    return np.clip(g + (b - g) * er, 0, 255)

def _fej_kozep(el, ctx):
    fejek = [ctx.fej(i) for i in range(int(el.t0 * ctx.fps), int(el.t1 * ctx.fps)) if ctx.fej(i)]
    if not fejek: return 0.5, 0.38
    return float(np.median([(f[0] + f[2]) / 2 for f in fejek])), float(np.median([(f[1] + f[3]) / 2 for f in fejek]))

_YS = np.arange(H, dtype=np.float32)[:, None]; _XS = np.arange(W, dtype=np.float32)[None, :]

# ================================================================ H01 háttércsere
class HatterCsere(Elem):
    tipus = "kep"; hely = None; kell_maszk = True
    hangok = []
    def doboz(self): return None
    def hang_esemenyek(self):
        if "hangok" in self.p: return super().hang_esemenyek()
        nev = getattr(self, "id", "hatter_csere")
        h = [] if self.p.get("atmenet", "kor") == "kemeny" else [{"fajl": "01_atmenetek/whoosh_mely_01.wav", "t": round(self.t0, 3), "db": -17, "elem": nev}]
        if self.p.get("ki_atmenet", "kor") not in ("kemeny",):
            h.append({"fajl": "01_atmenetek/swipe_03.wav", "t": round(self.t1 - self.p.get("be_ido", 0.4), 3), "db": -19, "elem": nev})
        return h
    def elhelyez(self, ctx):
        super().elhelyez(ctx)
        # 2026-11-28 (MZA_26_12_02): "klipek" = [{fajl, kezdet, hossz, pan, zoom}, …] kemény vágással egymás után (a felhasználó:
        # „lehet gyorsabban váltogatni a képeket”); nélküle a régi egyklipes működés (`fajl`)
        kl = self.p.get("klipek") or [{"fajl": self.p["fajl"], "kezdet": self.p.get("kezdet", 0.0)}]
        self.kl, t_ = [], 0.0
        for k in kl:
            self.kl.append((t_, k, _Broll(_broll_ut(k["fajl"], ctx), k.get("kezdet", 0.0)))); t_ += k.get("hossz", 1e9)
        self.b = self.kl[0][2]
        self.fx, self.fy = _fej_kozep(self, ctx); self._ctx = ctx; self._fps = ctx.fps
    def _skala(self, t):
        """2026-11-28 (MZA_26_12_02, a felhasználó: „legyek lekicsinyítve, hogy jobban lehessen látni, mi van a háttérben”):
        `alak_skala` (pl. .6) → az alak az alsó él közepe körül kicsinyedik (be: 0,35 s, ki: 0,35 s); nélküle 1."""
        a_ = self.p.get("alak_skala")
        if not a_: return 1.0
        d = 0.35; u = eo(lin((t - self.t0) / d)) * (eo(lin((self.t1 - t) / d)) if self.p.get("alak_ki", True) else 1.0)   # alak_ki false: a végén nem nő vissza (videó vége)
        return 1 - (1 - a_) * u
    # 2026-11-28 (MZA_26_12_03, a felhasználó: „sétálok, nagyon hülyén néz ki, hogy… a levegőben sétálok”): `alak` =
    # {"skala": 1.45, "cel": [x, y]} → az alak NAGYÍTVA a B-roll talajára áll: a talppontja (a maszk alja, a vízszintes közepe,
    # ±4 kockán simítva) kockánként a `cel` pontra kerül (a sétány egy pontja), így a lépései a háttér talaján maradnak.
    # Renderkor a hook-cím maszkja is ezzel alakul (`maszk_atalakit`, felirat.py). RVM nélkül (ütközésvizsgálat) a `horgony`
    # param [x, y] a becsült talppont.
    def _talp(self, ctx, gi):
        xs, ys = [], []
        for j in range(gi - 4, gi + 5):
            m = ctx.maszk(j) if j >= 0 else None
            if m is None: continue
            sor = np.nonzero(m.max(axis=1) > 0.5)[0]
            if not len(sor): continue
            ys.append(sor[-1] / H); oszl = np.nonzero(m[max(0, sor[-1] - 400):sor[-1]].max(axis=0) > 0.5)[0]; xs.append(oszl.mean() / W)
        return (float(np.median(xs)), float(np.median(ys))) if ys else None
    def _matrix(self, t, ctx=None, gi=None):
        if self.p.get("alak"):
            a = self.p["alak"]; s = a.get("skala", 1.0); cx, cy = a.get("cel", [0.5, 0.97])
            hz = (self._talp(ctx, gi) if ctx is not None and gi is not None else None) or a.get("horgony", [0.5, 0.7])
            return np.array([[s, 0, cx * W - hz[0] * W * s], [0, s, cy * H - hz[1] * H * s]], np.float32)
        if self.p.get("alak_skala"):
            s = self._skala(t); return np.array([[s, 0, W / 2 * (1 - s)], [0, s, H * (1 - s)]], np.float32)
        return None
    def maszk_atalakit(self, mk, gi):
        Mx = self._matrix(gi / self._fps, self._ctx, gi) if self.el(gi / self._fps) else None
        return mk if Mx is None or mk is None else cv2.warpAffine(mk.astype(np.float32), Mx, (W, H), flags=cv2.INTER_LINEAR)
    def atalakit(self, box, t):
        if not self.el(t) or box is None: return box
        ctx = getattr(self, "_ctx", None); gi = int(round(t * self._fps)) if ctx is not None else None
        Mx = self._matrix(t, ctx if ctx is not None and getattr(ctx, "_rvm_kesz", False) else None, gi)
        if Mx is None: return box
        s = Mx[0, 0]; dx, dy = Mx[0, 2] / W, Mx[1, 2] / H
        return (box[0] * s + dx, box[1] * s + dy, box[2] * s + dx, box[3] * s + dy)
    def _nyit(self, t):
        """0..1: mennyire látszik az új háttér (be- és kilépés)."""
        d = self.p.get("be_ido", 0.4)
        kes = self.p.get("kesleltet", 0.0)   # 2026-11-28 (MZA_26_12_03): ennyi ideig (pl. 2 kocka) még az eredeti háttér látszik
        a = 1.0 if self.p.get("atmenet", "kor") == "kemeny" else eo(lin((t - self.t0 - kes) / d))
        if self.p.get("ki_atmenet", "kor") != "kemeny": a = min(a, eo(lin((self.t1 - t) / d)))
        return a
    def _sulyterkep(self, t):
        a = self._nyit(t)
        if a >= 0.999: return None
        bel = (t - self.t0) < (self.t1 - t)
        mod = self.p.get("atmenet" if bel else "ki_atmenet", "kor")
        if mod == "ferde":   # 2026-11-28 (a felhasználó: „éles váltással, alulról vagy fölülről, ilyen sréhen”): éles, dőlt vonal söpör végig
            tg = math.tan(math.radians(self.p.get("ferde_szog", 18))); fel = self.p.get("ferde_irany", "alulrol") == "felulrol"
            y = (-0.35 * H + a * 1.7 * H) if fel else (1.35 * H - a * 1.7 * H)
            vonal = y + (_XS - W / 2) * tg
            return np.clip(((vonal - _YS) if fel else (_YS - vonal)) / 3 + 0.5, 0, 1)
        if mod == "torles":
            x = a * (W + 160) - 80
            return np.clip((x - _XS) / 80 + 0.5, 0, 1) * np.ones((H, 1), np.float32)
        R = a * math.hypot(W, H) * 1.05
        dist = np.sqrt((_XS - self.fx * W) ** 2 + (_YS - self.fy * H) ** 2)
        return np.clip((R - dist) / 60 + 0.5, 0, 1)
    def kep(self, f, t, ctx):
        tt = t - self.t0
        k0, kp, kb = next((x for x in reversed(self.kl) if x[0] <= tt), self.kl[0])
        ktt = tt - k0; kh = min(kp.get("hossz", self.t1 - self.t0 - k0), self.t1 - self.t0 - k0); u = lin(ktt / max(0.1, kh))
        p0, p1 = kp.get("pan", self.p.get("pan", [0.5, 0.5])); z0, z1 = kp.get("zoom", self.p.get("zoom", [1.0, 1.06]))
        b = _telit(kb.kep(ktt, p0 + (p1 - p0) * u, z0 + (z1 - z0) * u), self.p.get("telit", 1.15))
        mk = ctx.maszk(ctx.gi)
        if self.p.get("alak_skala") or self.p.get("alak"):   # kicsinyített / talajra nagyított alak a teljes B-roll előtt
            Mx = self._matrix(t, ctx, ctx.gi)
            m0 = mk if mk is not None else np.zeros((H, W), np.float32)
            f2 = cv2.warpAffine(f.astype(np.float32), Mx, (W, H), flags=cv2.INTER_LINEAR,
                                borderMode=cv2.BORDER_REPLICATE if self.p.get("alak") else cv2.BORDER_CONSTANT)   # nagyításnál a kép széle ne legyen fekete
            m2 = cv2.warpAffine(m0.astype(np.float32), Mx, (W, H), flags=cv2.INTER_LINEAR)[..., None]
            sw = self._sulyterkep(t) if self.p.get("alak") else None   # `alak` + átmenet: az eredeti háttér (azonos nagyításban) söpörődik át
            if sw is not None:
                hm = (1 - m2) * sw[..., None]; return f2 * (1 - hm) + b * hm
            return b * (1 - m2) + f2 * m2
        hatter = 1 - (mk if mk is not None else np.zeros((H, W), np.float32))
        s = self._sulyterkep(t)
        if s is not None: hatter = hatter * s
        hatter = hatter[..., None]
        return f * (1 - hatter) + b * hatter

# ================================================================ T15 videóval kitöltött óriás szó
class VideoBetu(Elem):
    tipus = "kep"; hely = None; kell_maszk = True; kiirja = False
    hangok = []
    def doboz(self): return None
    def hang_esemenyek(self):
        if "hangok" in self.p: return super().hang_esemenyek()
        nev = getattr(self, "id", "video_betu"); koz = self.p.get("koz", 0.045)
        return ([{"fajl": "01_atmenetek/whoosh_rovid_02.wav", "t": round(self.t0, 3), "db": -16, "elem": nev}] +
                [{"fajl": "02_ui_app/pop_0%d.wav" % (1 + i % 3), "t": round(self.t0 + i * koz * 2, 3), "db": -23, "elem": nev}
                 for i in range(0, len(self.p.get("szoveg", "")), 2)])
    def elhelyez(self, ctx):
        super().elhelyez(ctx)
        p = self.p; sz = p.get("szoveg", "SZINGAPÚR").upper(); ny = p.get("nyujt", 1.55)
        self.b = _Broll(_broll_ut(p["fajl"], ctx), p.get("kezdet", 0.0))
        f0 = ANTON(300); szel = p.get("szel", 0.94) * W
        teljes = f0.getbbox(sz); m = int(300 * szel / max(1, teljes[2] - teljes[0])); f = ANTON(m)
        korv = max(6, m // 30)
        # betűnként: (x0, y0, alfa-kitöltés, alfa-körvonal) teljes képkoordinátában, függőlegesen nyújtva
        bb = f.getbbox(sz, stroke_width=korv); tw = bb[2] - bb[0]; x = (W - tw) / 2 - bb[0]
        cy = p.get("y", 0.30) * H; self.betuk = []
        for i, ch in enumerate(sz):
            cb = f.getbbox(ch, stroke_width=korv)
            if ch.strip():
                im = Image.new("L", (cb[2] + korv * 2, cb[3] + korv * 2), 0); ImageDraw.Draw(im).text((korv, korv), ch, font=f, fill=255)
                ik = Image.new("L", im.size, 0); ImageDraw.Draw(ik).text((korv, korv), ch, font=f, fill=255, stroke_width=korv, stroke_fill=255)
                nh = int(im.height * ny)
                a_in = np.asarray(im.resize((im.width, nh), Image.BICUBIC), np.float32) / 255
                a_ki = np.asarray(ik.resize((ik.width, nh), Image.BICUBIC), np.float32) / 255
                tet = cy - (m * 0.62 * ny)          # a sor függőleges közepe ~ y
                self.betuk.append((int(round(x - korv)), int(round(tet)), a_in, a_ki))
            x += f.getlength(ch)
        y0 = min(b[1] for b in self.betuk); y1 = max(b[1] + b[2].shape[0] for b in self.betuk)
        print(f"  video_betu {getattr(self, 'id', '')}: „{sz}” {m}px ×{ny} nyújtva, y {y0 / H:.2f}–{y1 / H:.2f}", flush=True)
    def kep(self, f, t, ctx):
        p = self.p; tt = t - self.t0; koz = p.get("koz", 0.045); ki = eo(self.ki(t)) if self.t1 - t < KI else 1.0
        u = lin(tt / max(0.1, self.t1 - self.t0)); p0, p1 = p.get("pan", [0.3, 0.7])
        b = _telit(self.b.kep(tt, p0 + (p1 - p0) * u, 1.0 + 0.05 * u), p.get("telit", 1.2))
        A = np.zeros((H, W), np.float32); O = np.zeros((H, W), np.float32); S = np.zeros((H, W), np.float32)
        for i, (bx, by, a_in, a_ki) in enumerate(self.betuk):
            q = lin((tt - i * koz) / 0.28)
            if q <= 0: continue
            dy = int((1 - eb(q, 2.2)) * -0.10 * H); al = lin(q * 2.5) * ki
            h_, w_ = a_in.shape; y0 = by + dy; x0 = bx
            ya, yb = max(0, y0), min(H, y0 + h_); xa, xb = max(0, x0), min(W, x0 + w_)
            if ya >= yb or xa >= xb: continue
            sl = (slice(ya - y0, yb - y0), slice(xa - x0, xb - x0))
            A[ya:yb, xa:xb] = np.maximum(A[ya:yb, xa:xb], a_in[sl] * al)
            O[ya:yb, xa:xb] = np.maximum(O[ya:yb, xa:xb], a_ki[sl] * al)
            sy, sx = min(H, yb + 14), min(W, xb + 10)          # árnyék: lefelé-jobbra tolt körvonal
            S[ya + 14:sy, xa + 10:sx] = np.maximum(S[ya + 14:sy, xa + 10:sx], a_ki[sl][:sy - ya - 14, :sx - xa - 10] * al)
        mk = ctx.maszk(ctx.gi); mog = 1 - (mk if mk is not None else 0)
        S = cv2.GaussianBlur(S, (0, 0), 9) * 0.55 * mog; O = O * mog; A = A * mog
        out = f * (1 - S[..., None])
        out = out * (1 - O[..., None]) + np.array(DZ.ARANY, np.float32) * O[..., None]
        return out * (1 - A[..., None]) + b * A[..., None]

# ================================================================ K07 beszállókártya
def _repulo(d, cx, cy, s, szin, szog=0.0):
    """Egyszerű repülő-sziluett (felülnézet), `szog` fokban (0 = jobbra néz)."""
    pts = [(1.0, 0), (0.55, 0.07), (0.15, 0.08), (-0.25, 0.55), (-0.38, 0.55), (-0.15, 0.08), (-0.62, 0.07), (-0.78, 0.28),
           (-0.88, 0.28), (-0.80, 0.0)]
    pts = pts + [(x, -y) for x, y in reversed(pts[1:-1])]
    c, sn = math.cos(math.radians(szog)), math.sin(math.radians(szog))
    d.polygon([(cx + (x * c - y * sn) * s, cy + (x * sn + y * c) * s) for x, y in pts], fill=szin)

class Beszallokartya(Elem):
    rajzos = True        # rajzolt jegy + repülő: a rajz-arányba számít
    hely = "fej_folott"; max_skala = 1.0; min_skala = 0.8
    betoltes = staticmethod(lambda p: p.get("pecset_t", 1.0) + 0.2)
    hangok = [("01_atmenetek/swipe_01.wav", 0.0, -15), ("01_atmenetek/whoosh_rovid_03.wav", 0.45, -18),
              ("03_grafika_rajz/pecset_01.wav", 1.0, -12)]
    KW, KH = 880, 430
    def elhelyez(self, ctx):   # 2026-12-08 (MZA_26_12_03_EN): opcionális `y_fent` + `fix_hely`, mint a checklistnél
        super().elhelyez(ctx)
        if "y_fent" in self.p: self.y_fent = float(self.p["y_fent"])
    def hang_esemenyek(self):
        if "hangok" in self.p: return super().hang_esemenyek()
        rp, pt = self.p.get("repul", 0.45), self.p.get("pecset_t", 1.0)
        return [{"fajl": f, "t": round(self.t0 + o, 3), "db": db, "elem": getattr(self, "id", "beszallokartya")}
                for f, o, db in [("01_atmenetek/swipe_01.wav", 0.0, -15), ("01_atmenetek/whoosh_rovid_03.wav", rp, -18),
                                 ("03_grafika_rajz/pecset_01.wav", pt, -12)]]
    def _kartya(self, tt):
        p = self.p; kw, kh = self.KW, self.KH; im = Image.new("RGBA", (kw, kh), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        csonk = int(kw * 0.74)                                   # a letéphető szelvény határa
        d.rounded_rectangle((0, 0, kw - 1, kh - 1), 34, fill=(250, 247, 238, 255))
        d.rounded_rectangle((0, 0, kw - 1, 92), 34, fill=DZ.KEK + (255,)); d.rectangle((0, 50, kw - 1, 92), fill=DZ.KEK + (255,))
        d.rectangle((0, 92, kw - 1, 102), fill=DZ.ARANY + (255,))
        _repulo(d, 70, 46, 34, DZ.ARANY + (255,), -20)          # fejléc-ikon
        for i in range(7): d.rectangle((140 + i * 26, 38, 152 + i * 26, 54), fill=(255, 255, 255, 70))   # díszcsík
        for y in range(120, kh - 20, 26): d.ellipse((csonk - 5, y, csonk + 5, y + 10), fill=(205, 200, 188, 255))   # perforáció
        d.ellipse((csonk - 26, -26, csonk + 26, 26), fill=(0, 0, 0, 0)); d.ellipse((csonk - 26, kh - 26, csonk + 26, kh + 26), fill=(0, 0, 0, 0))
        rng = np.random.RandomState(7); x = csonk + 40                                       # vonalkód a szelvényen
        while x < kw - 34:
            w_ = int(rng.choice([4, 6, 10])); d.rectangle((x, 150, x + w_, kh - 60), fill=(30, 32, 44, 255)); x += w_ + int(rng.choice([4, 6, 8]))
        fb = ANTON(150); y = 205
        szoveg(d, (40, y), p.get("honnan", "BUD"), fb, DZ.KEK, anchor="lm")
        hx = 40 + fb.getlength(p.get("honnan", "BUD")) + 30; vx = csonk - 40
        rp = lin((tt - p.get("repul", 0.45)) / 0.45)
        for k in range(int(hx), int(vx - 170), 22): d.line((k, y, k + 10, y), fill=(170, 165, 150, 255), width=5)
        px = hx + 20 + (vx - 170 - hx - 20) * eo(rp); _repulo(d, px, y, 46, DZ.ARANY + (255,), -6 * math.sin(rp * math.pi))
        if rp >= 1: szoveg(d, (vx, y), p.get("hova", "SIN"), fb, DZ.KEK, anchor="rm")
        if p.get("datum"): szoveg(d, (40, 340), p["datum"], BEBAS(100), (120, 116, 104), anchor="lm")
        return im
    def rajzol(self, t, ctx):
        p = self.p; tt = t - self.t0; r = reteg()
        k = self._kartya(tt)
        be = eo(lin(tt / 0.35)); szog = -14 + 10 * be
        k = k.rotate(szog, resample=Image.BICUBIC, expand=True)
        cx = W / 2 + (1 - be) * (W * 0.9) * (-1 if self.fej_x > 0.5 else 1)
        cy = self.y_fent * H + 40
        r.alpha_composite(k, (int(cx - k.width / 2), int(cy - k.height / 2)))
        pp = lin((tt - p.get("pecset_t", 1.0)) / 0.16)
        if pp > 0:
            pe = Image.new("RGBA", (470, 165), (0, 0, 0, 0)); pd = ImageDraw.Draw(pe)
            pd.rounded_rectangle((8, 8, 462, 157), 18, outline=DZ.VOROS + (255,), width=12)
            szoveg(pd, (235, 86), p.get("pecset", "INGYEN"), ANTON(112), DZ.VOROS)
            pe = pe.rotate(12, expand=True, resample=Image.BICUBIC); s = 1.9 - 0.9 * eo(pp)
            pe = pe.resize((int(pe.width * s), int(pe.height * s)), Image.BICUBIC)
            r.alpha_composite(atlatszo(pe, lin(pp * 3)), (int(cx - 175 - pe.width / 2), int(cy + 125 - pe.height / 2)))
        return atlatszo(arnyek(r, 14, 150, (0, 10)), self.ki(t))

# ================================================================ G18 repülőút n lépésben
class Repulout(Elem):
    rajzos = True
    hely = "fej_folott"; max_skala = 1.0; min_skala = 0.8
    betoltes = staticmethod(lambda p: 0.4)
    hangok = []
    def elhelyez(self, ctx):   # 2026-12-08 (MZA_26_12_03_EN): opcionális `y_fent` + `fix_hely`, mint a checklistnél
        super().elhelyez(ctx)
        if "y_fent" in self.p: self.y_fent = float(self.p["y_fent"])
    def _lepesek(self):
        n = self.p.get("n", 12); a = self.p.get("lepes_kezd", 0.25); b = self.p.get("lepes_veg", (self.t1 - self.t0) - 0.5)
        return [a + (b - a) * i / max(1, n - 1) for i in range(n)]
    def hang_esemenyek(self):
        if "hangok" in self.p: return super().hang_esemenyek()
        nev = getattr(self, "id", "repulout"); ls = self._lepesek()
        h = [{"fajl": "01_atmenetek/swipe_02.wav", "t": round(self.t0, 3), "db": -16, "elem": nev}]
        h += [{"fajl": "02_ui_app/kattintas_0%d.wav" % (1 + i % 3), "t": round(self.t0 + x, 3), "db": -21, "elem": nev} for i, x in enumerate(ls[:-1])]
        h.append({"fajl": "02_ui_app/ding_01.wav", "t": round(self.t0 + ls[-1], 3), "db": -22, "elem": nev})
        return h
    def rajzol(self, t, ctx):
        p = self.p; tt = t - self.t0; n = p.get("n", 12); ls = self._lepesek()
        k = sum(1 for x in ls if tt >= x)                         # megtett lépések
        r = reteg(); d = ImageDraw.Draw(r)
        cy = self.y_fent * H + 30; x0, x1 = W * 0.16, W * 0.84; iv = 150
        be = eo(lin(tt / 0.3)); al = int(255 * be)
        pont = lambda u: (x0 + (x1 - x0) * u, cy + 40 - iv * math.sin(math.pi * u))
        for j in range(60):                                       # szaggatott ív (a megtett rész arany)
            if j % 2: continue
            u0, u1 = j / 60, (j + 1) / 60
            kesz = u1 <= k / n
            d.line([pont(u0), pont(u1)], fill=(DZ.ARANY if kesz else (255, 255, 255)) + (al,), width=9 if kesz else 6)
        for u, nev in ((0, p.get("honnan", "BUD")), (1, p.get("hova", "SIN"))):
            px, py = pont(u); vill = 1.0 if (u == 0 or k < n) else 1 + 0.35 * (1 - eo(lin((tt - ls[-1]) / 0.35)))
            R = 20 * vill; d.ellipse((px - R, py - R, px + R, py + R), fill=(DZ.ARANY if (u == 0 or k >= n) else FEHER) + (al,), outline=DZ.KEK + (al,), width=6)
            szoveg(d, (px, py + 78), nev, BEBAS(100), FEHER + (al,), 6, DZ.KEK)
        # a repülő az aktuális lépésnél (lépésenként rugózva előre ugrik)
        ell = 0.0 if k == 0 else (k - 1 + eo(lin((tt - ls[k - 1]) / 0.16))) / max(1, n - 1)
        u = min(1.0, ell); px, py = pont(u); pq = pont(min(1, u + 0.01)); szog = math.degrees(math.atan2(pq[1] - py, pq[0] - px))
        _repulo(d, px, py, 52, DZ.ARANY + (al,), szog)
        # 12 kocka a hónapokhoz + nagy számláló
        kw_, koz = 46, 14; tel = n * kw_ + (n - 1) * koz; sx = (W - tel) / 2; ky = cy + 150
        for i in range(n):
            bx = sx + i * (kw_ + koz); tele = i < k
            d.rounded_rectangle((bx, ky, bx + kw_, ky + kw_), 9, fill=(DZ.ARANY if tele else (255, 255, 255)) + (al if tele else int(al * 0.35),),
                                outline=DZ.KEK + (al,), width=4)
        if k > 0:
            sp = 1 + 0.25 * (1 - eo(lin((tt - ls[k - 1]) / 0.14)))
            f = ANTON(int(150 * sp)); szoveg(d, (W / 2, cy - iv - 10), f"{k}{p.get('utotag', '×')}", f, DZ.ARANY + (al,), 9, DZ.KEK)
        return atlatszo(arnyek(r, 10, 150, (0, 6)), self.ki(t))

DZ.ELEMEK.update({"hatter_csere": HatterCsere, "video_betu": VideoBetu, "beszallokartya": Beszallokartya, "repulout": Repulout})

if __name__ == "__main__":   # önellenőrzés: a sprite-ok kirajzolódnak, a B-roll-kivágás a célméretű
    class _C: fps = 30; mappa = ""
    b = Beszallokartya(0, 3, honnan="BUD", hova="SIN"); b.fej_x = 0.5; b.y_fent = 0.22
    r = b.rajzol(2.0, _C()); assert r.size == (W, H) and r.getbbox(), "beszállókártya üres"
    g = Repulout(0, 3.2); g.y_fent = 0.22; g.t0 = 0
    assert g.rajzol(3.0, _C()).getbbox() and len(g._lepesek()) == 12
    print("elemek_utazas: önellenőrzés rendben")
