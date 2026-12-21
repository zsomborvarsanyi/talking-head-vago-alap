"""Kamera- és átmenet-elemek a „19 video effects” referenciából (R4 = <munkamappa>\\_referenciak\\tiktok_4\\v.mp4),
kódolva 2026-11-29 (állapot: `kódolva`). A felirat.py minden `elemek_*.py` modult importál; a végén a `DZ.ELEMEK`-be
regisztrál. Mindkettő kép-elem (a teljes képkockát alakítja), az ütközésvizsgáló nem tolja.

  C07 szilank_3d       (R4 25,9–27,5 s) a kép téglalap darabokra esik (fekete hézagok), a darabok kifelé, eltérő mélységbe
                       úsznak (enyhe perspektíva, két „közeli” darab nagyított tartalommal, sárgás kerettel, árnyékkal);
                       `reped`-nél pókhálós repedés fut végig, `robban`-nál üvegszilánkokra hullik, a szilánkok a kamera felé,
                       az arctól KIFELÉ repülnek, alattuk a teljes, élő kép áll vissza. Az arcot tartalmazó darab végig a helyén
                       marad és legfelül van (az arc egyben, olvasható; a repedés sem fut át rajta).
                       param: szet (.12 s, a szétesés), reped (.87), robban (1.02), repul (.38, a szilánkok ideje),
                       melyseg (1.0, a szétúszás mértéke), seed (7). 2026-11-29 (a felhasználó: „jobban össze vannak keverve…
                       a keze jobban eltér a kéz eredeti helyéről”): elmozdulás 110–230 px, irány ±63°, mélység .74–1.08 (közeli 1.16). Ajánlott hossz 1,6 s (a végén ~0,2 s tiszta kép).
  C06 kepernyo_merules (R4 6–7,6 s) „screen dive”: telefon emelkedik be alulról a fej mellé (a fejjel ellentétes, tágasabb
                       oldalon, enyhén dőlve, kézremegéssel), a kijelzőjén már a KÖVETKEZŐ jelenet megy; `merul`-nál a kamera
                       gyorsulva a kijelzőbe zuhan (zoom-elmosással, a dőlés kiegyenesedik), és a telefon képe lesz a teljes kép
                       (pontos illesztéssel, ugrás nélkül) a `t1`-ig, ott kemény vágás vissza. A MZA-nyersanyagban nincs a
                       kamerába tartott telefon, ezért ez a mockup-változat (rajzolt telefon); valódi felvételnél is ez megy.
                       param: fajl (a következő jelenet: B-roll vagy a videó egy másik része), kezdet, oldal (auto|bal|jobb),
                       meret (.34: a telefon szélessége / W), emel (.35 s), merul (.55 s az elejétől), merul_ido (.35),
                       dol (8 fok). Ajánlott hossz ≥ 2,5 s (a teljes képes jelenet legalább 1,5 s legyen).
"""
import math
import numpy as np, cv2
import diszitok as DZ
from diszitok import Elem, W, H, eo, lin
from elemek_utazas import _Broll, _broll_ut


def _fej_burok(el, ctx, t1=None):
    """A fej-doboz burka a szakaszon (px): 5–95. percentilis, hogy a mozgó fej is benne legyen."""
    fe = [ctx.fej(i) for i in range(int(el.t0 * ctx.fps), int((t1 or el.t1) * ctx.fps) + 1) if ctx.fej(i)]
    if not fe: return (0.35 * W, 0.15 * H, 0.65 * W, 0.38 * H)
    a = np.array(fe, np.float32)
    return (float(np.percentile(a[:, 0], 5)) * W, float(np.percentile(a[:, 1], 5)) * H,
            float(np.percentile(a[:, 2], 95)) * W, float(np.percentile(a[:, 3], 95)) * H)


def _beilleszt(cel, roi_kep, roi_alfa, x0, y0):
    """roi_kep (h,w,3) float a cel-re (x0,y0)-tól, roi_alfa (h,w) 0..1; a kép szélén levágva."""
    h, w = roi_alfa.shape
    ax0, ay0, ax1, ay1 = max(0, x0), max(0, y0), min(W, x0 + w), min(H, y0 + h)
    if ax1 <= ax0 or ay1 <= ay0: return
    k = roi_kep[ay0 - y0:ay1 - y0, ax0 - x0:ax1 - x0]; a = roi_alfa[ay0 - y0:ay1 - y0, ax0 - x0:ax1 - x0, None]
    reg = cel[ay0:ay1, ax0:ax1]; reg[...] = reg * (1 - a) + k * a


# ================================================================ C07 szilánk 3D
class Szilank3D(Elem):
    tipus = "kep"; hely = None
    hangok = []
    def doboz(self): return None
    def hang_esemenyek(self):
        if "hangok" in self.p: return super().hang_esemenyek()
        n = getattr(self, "id", "szilank_3d"); r = self.t0 + self.p.get("robban", 1.02)
        return [{"fajl": "01_atmenetek/glitch_01.wav", "t": round(self.t0, 3), "db": -18, "elem": n},
                {"fajl": "01_atmenetek/impact_01.wav", "t": round(r, 3), "db": -15, "elem": n},
                {"fajl": "06_termek_ital/jegkocka_01.wav", "t": round(r, 3), "db": -14, "elem": n}]

    def elhelyez(self, ctx):
        super().elhelyez(ctx)
        rng = np.random.RandomState(self.p.get("seed", 7))
        x0, y0, x1, y1 = _fej_burok(self, ctx)
        # az arc-darab: a fej + haj + áll, bőven (ez a darab nem mozdul, legfelül van)
        F = (max(0, x0 - 0.035 * W), max(0, y0 - 0.05 * H), min(W, x1 + 0.035 * W), min(H, y1 + 0.035 * H))
        self.F = tuple(int(round(v)) for v in F); fx0, fy0, fx1, fy1 = self.F
        self.Fc = np.array([(fx0 + fx1) / 2, (fy0 + fy1) / 2], np.float32)
        # téglalap-felosztás az arc-darab köré: felső sáv, a fej két oldala, alsó két sor
        def oszt(a, b, n):
            if b - a < 160: return [a, b]
            v = np.sort(rng.uniform(0.25, 0.75, n - 1)) if n > 1 else []
            return [a] + [int(a + (b - a) * (i + 1) / n + (u - 0.5) * (b - a) / n * 0.5) for i, u in enumerate(v)] + [b]
        R = []
        if fy0 > 80:
            xs = oszt(0, W, 3); R += [(xs[i], 0, xs[i + 1], fy0) for i in range(len(xs) - 1)]
        for a, b in ((0, fx0), (fx1, W)):
            if b - a > 60:
                ys = oszt(fy0, fy1, 2); R += [(a, ys[i], b, ys[i + 1]) for i in range(len(ys) - 1)]
        if fy1 < H - 80:
            ya, yb = int(fy1 + (H - fy1) * rng.uniform(0.28, 0.38)), int(fy1 + (H - fy1) * rng.uniform(0.62, 0.72))
            for a, b, n in ((fy1, ya, 3), (ya, yb, 2), (yb, H, 3)):
                xs = oszt(0, W, n); R += [(xs[i], a, xs[i + 1], b) for i in range(len(xs) - 1)]
        R = [r for r in R if r[2] - r[0] > 40 and r[3] - r[1] > 40]
        mely = self.p.get("melyseg", 1.0)
        # két „közeli” darab (nagyított tartalom, sárgás keret, árnyék): a referencián a szem- és a kéz-darab
        jel = sorted(range(len(R)), key=lambda i: -abs((R[i][2] - R[i][0]) * (R[i][3] - R[i][1]) - 0.06 * W * H))
        kozel = set(rng.choice(jel[-max(2, len(jel) // 2):], 2, replace=False)) if len(R) >= 4 else set()
        self.dar = []
        for i, (a, b, c, d) in enumerate(R):
            pc = np.array([(a + c) / 2, (b + d) / 2], np.float32); ir = pc - self.Fc; fi = math.atan2(ir[1], ir[0]) + rng.uniform(-1.1, 1.1)
            ir = np.array([math.cos(fi), math.sin(fi)], np.float32); k = i in kozel
            self.dar.append(dict(r=(a, b, c, d), ir=ir, res=rng.uniform(110, 230) * mely, s=(1.16 if k else rng.uniform(0.74, 1.08)),
                                 dol=rng.uniform(-1, 1) * 0.05 * mely, kozel=k))
        # repedés: sugarak + gyűrűk a fej alól (a mellkasról) indulva; csúcsaikból lesznek a szilánkok
        C = np.array([self.Fc[0] + rng.uniform(-0.05, 0.05) * W, min(H * 0.8, fy1 + 0.12 * H)], np.float32)
        nsug = 15; sz0 = rng.uniform(0, 2 * math.pi); sugarak = []
        for j in range(nsug):
            fi = sz0 + 2 * math.pi * j / nsug + rng.uniform(-0.15, 0.15); pts = [C.copy()]; r = 0
            for _ in range(6):
                r += rng.uniform(170, 330); fi += rng.uniform(-0.18, 0.18)
                pts.append(C + r * np.array([math.cos(fi), math.sin(fi)], np.float32))
            sugarak.append(pts)
        self.vonalak = []                                             # (p, q, távolság a középtől)
        for pts in sugarak:
            for p_, q_ in zip(pts, pts[1:]): self.vonalak.append((p_, q_, float(np.linalg.norm(p_ - C))))
        for g in range(1, 6):                                         # gyűrűk a szomszédos sugarak azonos csúcsai közt
            for j in range(nsug):
                if rng.rand() < 0.75:
                    p_, q_ = sugarak[j][g], sugarak[(j + 1) % nsug][g]; self.vonalak.append((p_, q_, float(np.linalg.norm(p_ - C))))
        self.C = C; self.rmax = max(v[2] for v in self.vonalak) + 1
        # szilánkok: Delaunay a repedés csúcsaira + a keret pontjaira; az arc-darab belsejében nincs szilánk
        pont = [p for pts in sugarak for p in pts[1:]] + [C]
        pont += [np.array([x, y], np.float32) for x in np.linspace(0, W - 1, 6) for y in (0, H - 1)]
        pont += [np.array([x, y], np.float32) for y in np.linspace(0, H - 1, 9)[1:-1] for x in (0, W - 1)]
        sd = cv2.Subdiv2D((-W, -H, 3 * W, 3 * H))
        for p in pont: sd.insert((float(min(W - 1, max(0, p[0]))), float(min(H - 1, max(0, p[1])))))
        # az arc szabad: a szilánkok fölé az élő arc kerül vissza (lágy szélű ellipszis a fej-doboz körül)
        am = np.zeros((H, W), np.float32)
        cv2.ellipse(am, (int((x0 + x1) / 2), int((y0 + y1) / 2 - 0.01 * H)), (int((x1 - x0) / 2 + 0.035 * W), int((y1 - y0) / 2 + 0.045 * H)), 0, 0, 360, 1.0, -1)
        self.arcm = cv2.GaussianBlur(am, (0, 0), 12)[..., None]
        self.szil = []
        for t in sd.getTriangleList():
            tri = t.reshape(3, 2).astype(np.float32)
            if (tri < -1).any() or (tri[:, 0] > W).any() or (tri[:, 1] > H).any(): continue
            c = tri.mean(0)
            if fx0 <= c[0] <= fx1 and fy0 <= c[1] <= fy1: continue
            ir = c - self.Fc; ir /= max(1e-3, np.linalg.norm(ir)); ir = ir + rng.uniform(-0.25, 0.25, 2)
            self.szil.append(dict(tri=tri, c=c, ir=ir.astype(np.float32), v=rng.uniform(250, 700), s=rng.uniform(0.5, 2.0),
                                  w=rng.choice([-1, 1]) * rng.uniform(120, 420), feny=rng.uniform(0.4, 1.0)))

    # ---- a széteső kép (élő tartalommal): u = 0..1 a szétesés foka
    def _szetesett(self, f, tt):
        p = self.p; u = eo(lin(tt / p.get("szet", 0.12)))
        S = np.full_like(f, 10.0)
        arnyek = np.zeros((H, W), np.float32); felso = []
        for d in self.dar:
            a, b, c, e = d["r"]; w, h = c - a, e - b; pc = np.array([(a + c) / 2, (b + e) / 2], np.float32)
            s = 1 + (d["s"] - 1) * u; el = pc + d["ir"] * (d["res"] * u + 10 * tt)   # lassú sodródás a tartás alatt
            hw, hh = w * s / 2, h * s / 2; dl = d["dol"] * u * h                        # dőlés: az egyik függőleges él rövidebb
            dst = np.float32([[el[0] - hw, el[1] - hh + dl], [el[0] + hw, el[1] - hh - dl], [el[0] + hw, el[1] + hh + dl], [el[0] - hw, el[1] + hh - dl]])
            z = 1.3 if d["kozel"] else 1.0                                              # közeli darab: nagyított tartalom
            zx, zy = w / 2 * (1 - 1 / z), h / 2 * (1 - 1 / z)
            src = np.float32([[a + zx, b + zy], [c - zx, b + zy], [c - zx, e - zy], [a + zx, e - zy]])
            if d["kozel"]: felso.append((src, dst))
            else: self._darab(S, f, src, dst)
        for src, dst in felso:
            m = np.zeros((H, W), np.float32); cv2.fillConvexPoly(m, (dst + [0, 14]).astype(np.int32), 1.0); arnyek = np.maximum(arnyek, m)
        if felso:
            arnyek = cv2.GaussianBlur(arnyek, (0, 0), 14) * 0.55; S *= (1 - arnyek[..., None])
            for src, dst in felso:
                self._darab(S, f, src, dst)
                cv2.polylines(S, [dst.astype(np.int32)], True, (238, 228, 150), 3, cv2.LINE_AA)
        fx0, fy0, fx1, fy1 = self.F; S[fy0:fy1, fx0:fx1] = f[fy0:fy1, fx0:fx1]     # az arc-darab: helyben, legfelül
        return S

    def _darab(self, S, f, src, dst):
        bx0, by0 = np.floor(dst.min(0)).astype(int); bx1, by1 = np.ceil(dst.max(0)).astype(int)
        bw, bh = bx1 - bx0, by1 - by0
        if bw <= 1 or bh <= 1: return
        Mh = cv2.getPerspectiveTransform(src, (dst - [bx0, by0]).astype(np.float32))
        roi = cv2.warpPerspective(f, Mh, (bw, bh), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        m = np.zeros((bh, bw), np.float32); cv2.fillConvexPoly(m, (dst - [bx0, by0]).astype(np.int32), 1.0, cv2.LINE_AA)
        _beilleszt(S, roi, m, bx0, by0)

    def _repedes(self, S, pr):
        if pr <= 0: return S
        L = np.zeros((H, W), np.float32); R = pr * self.rmax
        for p_, q_, d in self.vonalak:
            if d < R: cv2.line(L, tuple(map(int, p_)), tuple(map(int, q_)), 1.0, 2, cv2.LINE_AA)
        fx0, fy0, fx1, fy1 = self.F; L[fy0:fy1, fx0:fx1] = 0                         # az arcon nem fut át
        a = L[..., None] * 0.85
        return S * (1 - a) + 245 * a

    def kep(self, f, t, ctx):
        p = self.p; tt = t - self.t0
        reped, robban, repul = p.get("reped", 0.87), p.get("robban", 1.02), p.get("repul", 0.38)
        if tt >= robban + repul: return f                                            # tiszta, teljes kép
        S = self._repedes(self._szetesett(f, min(tt, robban)), lin((tt - reped) / max(0.02, robban - reped)))
        if tt < robban: return S
        ts = tt - robban; out = f.copy()                                             # alul a teljes, élő kép áll vissza
        for sz in self.szil:
            for lag, sul in ((0.05, 0.25), (0.025, 0.45), (0.0, 1.0)):              # mozgáselmosás: két halvány előző helyzet
                if ts - lag < 0: continue
                self._szilank(out, S, sz, ts - lag, repul, sul)
        return out * (1 - self.arcm) + f * self.arcm

    def _szilank(self, out, S, sz, ts, repul, sul):
        tri, c = sz["tri"], sz["c"]
        el = c + sz["ir"] * (sz["v"] * ts + 1800 * ts * ts); s = 1 + sz["s"] * ts / repul
        fi = math.radians(sz["w"] * ts); cs, sn = math.cos(fi) * s, math.sin(fi) * s
        M = np.float32([[cs, -sn, el[0] - cs * c[0] + sn * c[1]], [sn, cs, el[1] - sn * c[0] - cs * c[1]]])
        dst = tri @ M[:, :2].T + M[:, 2]
        bx0, by0 = np.floor(dst.min(0)).astype(int); bx1, by1 = np.ceil(dst.max(0)).astype(int)
        if bx1 < 0 or by1 < 0 or bx0 >= W or by0 >= H or bx1 - bx0 < 2 or by1 - by0 < 2: return
        M2 = M.copy(); M2[:, 2] -= [bx0, by0]
        roi = cv2.warpAffine(S, M2, (bx1 - bx0, by1 - by0), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        roi = roi * 0.78 + 255 * 0.22 * sz["feny"]                                    # üveges csillanás (világosabb szilánk)
        m = np.zeros(roi.shape[:2], np.float32); cv2.fillConvexPoly(m, (dst - [bx0, by0]).astype(np.int32), 1.0, cv2.LINE_AA)
        al = (1 - lin((ts - repul * 0.45) / (repul * 0.55))) * 0.92 * sul
        cv2.polylines(roi, [(dst - [bx0, by0]).astype(np.int32)], True, (235, 240, 245), 2, cv2.LINE_AA)   # üvegél
        _beilleszt(out, roi, m * al, bx0, by0)


# ================================================================ C06 képernyő-merülés
def _lekerekitett(w, h, r):
    m = np.zeros((h, w), np.uint8); r = int(max(1, min(r, w // 2, h // 2)))
    cv2.rectangle(m, (r, 0), (w - 1 - r, h - 1), 255, -1); cv2.rectangle(m, (0, r), (w - 1, h - 1 - r), 255, -1)
    for cx, cy in ((r, r), (w - 1 - r, r), (r, h - 1 - r), (w - 1 - r, h - 1 - r)): cv2.circle(m, (cx, cy), r, 255, -1, cv2.LINE_AA)
    return m.astype(np.float32) / 255


def _zoom_elmos(img, c, b, n=8):
    """Sugaras (zoom-) elmosás a c pont körül: b = a legnagyobb nagyítás-többlet."""
    if b < 0.004: return img
    acc = img.copy()
    for j in range(1, n):
        k = 1 + b * j / (n - 1)
        acc += cv2.warpAffine(img, np.float32([[k, 0, c[0] * (1 - k)], [0, k, c[1] * (1 - k)]]), (W, H),
                              flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    return acc / n


class KepernyoMerules(Elem):
    tipus = "kep"; hely = None
    hangok = []
    def doboz(self): return None
    # shortcut: az atalakit nem követi az arcot a merülés alatt; ne tegyél más elemet erre az időre (amúgy is teljes képes átmenet)
    def hang_esemenyek(self):
        if "hangok" in self.p: return super().hang_esemenyek()
        n = getattr(self, "id", "kepernyo_merules")
        return [{"fajl": "01_atmenetek/whoosh_rovid_02.wav", "t": round(self.t0, 3), "db": -19, "elem": n},
                {"fajl": "01_atmenetek/whoosh_mely_01.wav", "t": round(self.t0 + self.p.get("merul", 0.55), 3), "db": -15, "elem": n}]

    def elhelyez(self, ctx):
        super().elhelyez(ctx)
        p = self.p
        self.b = _Broll(_broll_ut(p["fajl"], ctx), p.get("kezdet", 0.0))
        x0, y0, x1, y1 = _fej_burok(self, ctx, self.t0 + p.get("merul", 0.55) + p.get("merul_ido", 0.35))   # csak amíg a telefon látszik
        bal_hely, jobb_hely = x0, W - x1
        o = p.get("oldal", "auto"); self.jobb = (jobb_hely >= bal_hely) if o == "auto" else (o == "jobb")
        hely = (jobb_hely if self.jobb else bal_hely) - 0.05 * W                 # hézag a fejtől + képszél
        pw = min(p.get("meret", 0.34) * W, max(0.24 * W, hely))
        if pw > hely: print(f"  [!] kepernyo_merules: a telefon ({pw / W:.2f} W) a fejre lóghat (hely {hely / W:.2f} W)", flush=True)
        self.pw, self.ph = pw, pw * 2.05; self.bz = 0.04 * pw
        self.sw, self.sh = self.pw - 2 * self.bz, self.ph - 2 * self.bz
        self.cx = (x1 + 0.03 * W + pw / 2) if self.jobb else (x0 - 0.03 * W - pw / 2)
        self.cx = min(W - pw / 2 - 0.015 * W, max(pw / 2 + 0.015 * W, self.cx))
        self.cy = max(0.12 * H + self.ph / 2, (y0 + y1) / 2 + 0.04 * H)             # a felső platform-UI sáv szabad
        self.dol = p.get("dol", 8.0) * (-1 if self.jobb else 1)                     # a teteje a fej felé dől
        self.R_veg = max(W / self.sw, H / self.sh) * 1.04                           # ekkora nagyításnál a kijelző kitölti a képet

    def _sprite(self, Rk, tt):
        """A telefon RGBA-képe Rk-szoros felbontásban; a kijelzőn a következő jelenet (cover)."""
        pw, ph, bz = int(round(self.pw * Rk)), int(round(self.ph * Rk)), self.bz * Rk
        sw, sh = pw - int(round(2 * bz)), ph - int(round(2 * bz))
        test = _lekerekitett(pw, ph, 0.13 * pw); bel = _lekerekitett(pw - 6, ph - 6, 0.13 * pw - 3)
        kep = np.zeros((ph, pw, 3), np.float32); kep[...] = (22, 22, 26)
        perem = test.copy(); perem[3:-3, 3:-3] -= bel; kep += perem[..., None] * 100     # világos fémperem
        kij = self.b.kep(tt, cel=(sw, sh)); km = _lekerekitett(sw, sh, 0.10 * sw)
        x0, y0 = (pw - sw) // 2, (ph - sh) // 2
        reg = kep[y0:y0 + sh, x0:x0 + sw]; reg[...] = reg * (1 - km[..., None]) + kij * km[..., None]
        iw, ih = int(0.30 * sw), max(4, int(0.028 * sw * 2.05 * 0.5))              # „dynamic island”
        cv2.rectangle(kep, (pw // 2 - iw // 2 + ih // 2, y0 + int(0.018 * sh)), (pw // 2 + iw // 2 - ih // 2, y0 + int(0.018 * sh) + ih), (4, 4, 4), -1)
        for xx in (pw // 2 - iw // 2 + ih // 2, pw // 2 + iw // 2 - ih // 2): cv2.circle(kep, (xx, y0 + int(0.018 * sh) + ih // 2), ih // 2, (4, 4, 4), -1, cv2.LINE_AA)
        return kep, test

    def kep(self, f, t, ctx):
        p = self.p; tt = t - self.t0
        mk, md = p.get("merul", 0.55), p.get("merul_ido", 0.35)
        if tt >= mk + md:                                                            # a telefon képe = a teljes kép
            cw, ch = int(round(self.sw * self.R_veg)), int(round(self.sh * self.R_veg))
            b = self.b.kep(tt, cel=(cw, ch)); x0, y0 = (cw - W) // 2, (ch - H) // 2
            return _zoom_elmos(np.ascontiguousarray(b[y0:y0 + H, x0:x0 + W]), (W / 2, H / 2), 0.07 * (1 - lin((tt - mk - md) / 0.12)))
        v = lin((tt - mk) / md); e = v * v                                           # gyorsuló merülés
        s = math.exp(math.log(self.R_veg) * e)
        emel = eo(lin(tt / p.get("emel", 0.35)))
        q = np.array([self.cx + 3 * math.sin(tt * 9), self.cy + (1 - emel) * (H - self.cy + self.ph * 0.6) + 2 * math.cos(tt * 7)], np.float32)
        m = q + (np.array([W / 2, H / 2], np.float32) - q) * ((1 - 1 / s) / (1 - 1 / self.R_veg))   # a középre húzás a nagyítással együtt nő: a kép széle nem látszik ki
        th0 = math.radians(self.dol * (1 - 0.4 * emel) + 1.2 * math.sin(tt * 6)); th = th0 * (1 - v)
        # beszélő: out = m + s·Rot(−th0·v)·(x − q): a kamera a telefonnal együtt kiegyenesedik
        fi = -th0 * v
        A = s * np.float32([[math.cos(fi), -math.sin(fi)], [math.sin(fi), math.cos(fi)]])
        Mb = np.hstack([A, (m - A @ q)[:, None]]).astype(np.float32)
        out = cv2.warpAffine(f, Mb, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101) if s > 1.0005 else f.copy()
        # telefon: out = m + s·Rot(th)·x_egység; a sprite Rk = s felbontású (a kijelző nagyítva is éles marad)
        Rk = max(1.0, s); kep, al = self._sprite(Rk, tt)
        k = s / Rk; cs, sn = math.cos(th) * k, math.sin(th) * k
        sx, sy = kep.shape[1] / 2, kep.shape[0] / 2
        Mt = np.float32([[cs, -sn, m[0] - cs * sx + sn * sy], [sn, cs, m[1] - sn * sx - cs * sy]])
        tk = cv2.warpAffine(kep, Mt, (W, H), flags=cv2.INTER_LINEAR)
        ta = cv2.warpAffine(al, Mt, (W, H), flags=cv2.INTER_LINEAR)
        if v < 0.6:                                                                  # puha árnyék a telefon alatt
            sh_ = cv2.GaussianBlur(cv2.warpAffine(ta, np.float32([[1, 0, 10], [0, 1, 22]]), (W, H)), (0, 0), 18) * 0.45 * (1 - v / 0.6)
            out *= (1 - sh_[..., None])
        out = out * (1 - ta[..., None]) + tk * ta[..., None]
        return _zoom_elmos(out, (float(m[0]), float(m[1])), 0.16 * e)


DZ.ELEMEK.update({"szilank_3d": Szilank3D, "kepernyo_merules": KepernyoMerules})
