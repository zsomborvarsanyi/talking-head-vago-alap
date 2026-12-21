r"""Kézkövető díszítések a „19 video effects” referenciából (R4, 2026-11-29, a felhasználó kérésére).
A felirat.py minden `elemek_*.py` modult importál; a végén a `diszitok.ELEMEK`-be regisztrál.

Közös: ujjhegy-követés (`ujjhegy_palya`). A `selfie_multiclass.tflite` testbőr-osztálya (2) a fej (arc + haj, kitágítva, a
nyakkal) nélkül; a legnagyobb, az állnál magasabbra érő bőrfolt legfelső pontja az ujjhegy. Rövid kiesés (≤ 5 kocka)
kitöltve, medián (5) + Gauss (σ 1,5 kocka) időbeli simítás, hogy ne rángasson. Gyorsítótár: `<mappa>\_ujjhegy_cache.json`.
Ha a szakasz elején (első 0,4 s) nincs felemelt kéz, az elem NEM indul, kivéve ha `palya` (kézi tartalék-pálya) van:
`palya`: [[dt, x, y], …] (dt = s az elem kezdetétől, x/y 0..1), lineárisan interpolálva. `kovetes: false` = mindig a kézi pálya.

  T16 leggel_marker (réteg) „air marker”: a kulcsszó (`szo`, nagy fehér Bebas, sötét kontúr) a fej fölé ugrik, és a
                    felemelt ujjhegytől induló piros filces ellipszis rajzolódik köré (óramutató irányába, `rajz_ido` alatt),
                    a végén kicsit túlfut: nyitott kör marad. Ha az ujj valóban kört ír (a követett pálya ≥ .12 W × .04 H),
                    a vonal maga az ujjhegy pályája (a kulcsszó a pálya közepére kerül). param: szo, rajz_ido (1.0),
                    kesleltet (.12), vastag (12), szin ([222, 32, 40]), meret (130 px), x / y (kézi középpont), palya, kovetes
  T17 ujjra_ragadt  (réteg) „sticky text”: fehér, lekerekített címke (`szoveg`, fekete Bebas ≥ 100 px) az ujjhegyre tapad
                    (alja az ujjhegyen), követi a kezet, a vízszintes sebességgel kicsit billeg; belépéskor elmosódottan
                    pattan rá; `pocc` időpontban (alap: a kéz leejtése, azaz a legnagyobb lefelé sebesség az utolsó 0,8 s-ban,
                    vagy t1 − .3) elpöckölődik: a kéz sebességével, gyorsulva, pörögve, mozgáselmosással kirepül.
                    Az arcra nem lóghat: ha a címke a fej-dobozba érne, a szakaszra egyetlen állandó vízszintes eltolás tolja
                    el (nem kockánként, hogy ne rángasson). param: szoveg, pocc, palya, kovetes, dolés (bool, alap true)
"""
import json, math, os, subprocess
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFilter
import diszitok as DZ
from diszitok import Elem, W, H, KI, eo, eb, lin, reteg, szoveg, arnyek, atlatszo, BEBAS, FEHER

SW, SH = 288, 512                      # a szegmentáló bemenete (mint a felirat.py-ban)

# ================================================================ ujjhegy-követés
def _szegmental(mappa, t0, t1, fps):
    """Kockánként (k0..k1) az ujjhegy nyers helye (x, y normalizált) vagy None."""
    import mediapipe as mp
    from mediapipe.tasks.python import vision, BaseOptions
    import kozos
    seg = vision.ImageSegmenter.create_from_options(vision.ImageSegmenterOptions(
        base_options=BaseOptions(model_asset_path=os.path.join(kozos.ut("modellek"), "selfie_multiclass.tflite")),
        running_mode=vision.RunningMode.IMAGE, output_confidence_masks=True, output_category_mask=False))
    k0, k1 = int(round(t0 * fps)), int(round(t1 * fps))
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", f"{k0 / fps:.6f}", "-i", os.path.join(mappa, "vagott.mp4"),
                          "-frames:v", str(k1 - k0), "-vf", f"scale={SW}:{SH}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                         stdout=subprocess.PIPE)
    ki = {}; k = k0; ker = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (13, 13))
    while k < k1:
        b = p.stdout.read(SW * SH * 3)
        if len(b) < SW * SH * 3: break
        f = np.frombuffer(b, np.uint8).reshape(SH, SW, 3)
        cm = seg.segment(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(f))).confidence_masks
        bor = cm[2].numpy_view().squeeze() > 0.5
        fej = (cm[3].numpy_view().squeeze() > 0.5) | (cm[1].numpy_view().squeeze() > 0.5)
        ki[k] = None
        if fej.sum() > 40:
            ys, xs = np.nonzero(fej); arc = cm[3].numpy_view().squeeze() > 0.5
            ally = (np.nonzero(arc)[0].max() if arc.any() else ys.max())
            tilt = cv2.dilate(fej.astype(np.uint8), ker) > 0
            fx0, fx1 = np.percentile(xs, 3), np.percentile(xs, 97); w_ = fx1 - fx0
            tilt[int(ally):int(ally + 0.12 * SH), int(max(0, fx0 + .1 * w_)):int(fx1 - .1 * w_)] = True   # nyak
            bor &= ~tilt
            n, lab, st, _ = cv2.connectedComponentsWithStats(bor.astype(np.uint8), 8)
            # a kép felső szélébe érő folt: az ujjhegy kint van, a teteje nem az ujjhegy → nincs kéz
            jo = [i for i in range(1, n) if st[i, cv2.CC_STAT_AREA] >= 250 and 2 < st[i, cv2.CC_STAT_TOP] < ally]
            if jo:
                i = max(jo, key=lambda i: st[i, cv2.CC_STAT_AREA])
                top = st[i, cv2.CC_STAT_TOP]; sor = np.nonzero(lab[top:top + 6] == i)[1]
                ki[k] = (float(sor.mean()) / SW, float(top) / SH)
        k += 1
    p.stdout.close(); p.wait(); seg.close()
    return ki

def _simit(nyers, k0, k1):
    """Kiesés-kitöltés (≤ 5 kocka), medián 5, Gauss σ 1,5; None ahol nincs kéz."""
    n = k1 - k0; xy = np.full((n, 2), np.nan)
    for k, v in nyers.items():
        if v is not None and k0 <= k < k1: xy[k - k0] = v
    ok = ~np.isnan(xy[:, 0]); i = 0
    while i < n:                                        # rövid lyukak
        if not ok[i]:
            j = i
            while j < n and not ok[j]: j += 1
            if 0 < i and j < n and j - i <= 5:
                for q in range(i, j): xy[q] = xy[i - 1] + (xy[j] - xy[i - 1]) * (q - i + 1) / (j - i + 1)
                ok[i:j] = True
            i = j
        else: i += 1
    sm = xy.copy()
    for q in range(n):                                  # medián 5 (kiugrók ellen)
        if ok[q]:
            ab = xy[max(0, q - 2):q + 3]; ab = ab[~np.isnan(ab[:, 0])]; sm[q] = np.median(ab, axis=0)
    g = np.exp(-0.5 * (np.arange(-4, 5) / 1.5) ** 2); out = {}
    for q in range(n):
        if not ok[q]: out[k0 + q] = None; continue
        idx = [q + d for d in range(-4, 5) if 0 <= q + d < n and ok[q + d]]
        ww = np.array([g[d - q + 4] for d in idx]); out[k0 + q] = tuple(float(v) for v in (sm[idx] * ww[:, None]).sum(0) / ww.sum())
    return out

def ujjhegy_palya(mappa, t0, t1, fps=30):
    """{kocka: (x, y) | None} a [t0, t1) szakaszra, simítva; gyorsítótárazva a vagott.mp4 idejéhez kötve."""
    ut = os.path.join(mappa, "_ujjhegy_cache.json"); mt = os.path.getmtime(os.path.join(mappa, "vagott.mp4"))
    kulcs = f"{t0:.3f}-{t1:.3f}"
    try: c = json.load(open(ut, encoding="utf-8"))
    except Exception: c = {}
    if c.get("mtime") != mt: c = {"mtime": mt}
    if kulcs not in c:
        k0, k1 = int(round(t0 * fps)), int(round(t1 * fps))
        c[kulcs] = {str(k): v for k, v in _simit(_szegmental(mappa, t0, t1, fps), k0, k1).items()}
        json.dump(c, open(ut, "w", encoding="utf-8"))
    return {int(k): (tuple(v) if v else None) for k, v in c[kulcs].items()}

class _KezElem(Elem):
    """Közös: a pálya betöltése (követés vagy kézi tartalék), `tip(t)` → (x, y) pixelben vagy None."""
    sajat_hely = True          # a helyét a kéz adja; az ütközésvizsgáló nem tolja (az arcot maga kerüli)
    def _palya_betolt(self, ctx):
        self._fps = ctx.fps; self.kovet = {}; self.indul = False; self.forras = "nincs"
        if self.p.get("kovetes", True):
            try:
                self.kovet = ujjhegy_palya(ctx.mappa, self.t0, self.t1, ctx.fps)
            except Exception as e:
                print(f"  [!] {getattr(self, 'id', '')}: ujjhegy-követés hiba: {e}", flush=True)
            eleje = [self.kovet.get(k) for k in range(int(round(self.t0 * ctx.fps)), int(round((self.t0 + 0.4) * ctx.fps)))]
            if eleje and sum(v is not None for v in eleje) >= 0.5 * len(eleje): self.indul, self.forras = True, "követés"
        if not self.indul and self.p.get("palya"): self.indul, self.forras = True, "kézi pálya"
        if not self.indul:
            print(f"  [!] {getattr(self, 'id', '')} @{self.t0:.2f}: nincs felemelt kéz (és nincs `palya`), az elem nem indul", flush=True)
        else:
            print(f"  {getattr(self, 'id', '')} @{self.t0:.2f}: ujjhegy = {self.forras}", flush=True)
    def tip(self, t):
        if not self.indul: return None
        if self.forras == "követés":
            k = int(round(t * self._fps)); v = self.kovet.get(k)
            if v is None:                                   # követés vége / kiesés: az utolsó ismert hely
                el = [self.kovet[j] for j in sorted(self.kovet) if j <= k and self.kovet[j]]
                v = el[-1] if el else None
            return None if v is None else (v[0] * W, v[1] * H)
        pp = sorted(self.p["palya"]); dt = t - self.t0
        if dt <= pp[0][0]: return (pp[0][1] * W, pp[0][2] * H)
        for a, b in zip(pp, pp[1:]):
            if dt <= b[0]:
                u = (dt - a[0]) / max(1e-6, b[0] - a[0]); return ((a[1] + (b[1] - a[1]) * u) * W, (a[2] + (b[2] - a[2]) * u) * H)
        return (pp[-1][1] * W, pp[-1][2] * H)
    def _fej(self, ctx):
        """A szakasz fej-doboza (pixel): teteje a 10. percentilis (a legmagasabb), a többi a szélső értékek felé."""
        fe = [ctx.fej(i) for i in range(int(self.t0 * ctx.fps), int(self.t1 * ctx.fps)) if ctx.fej(i)]
        if not fe: return (0.35 * W, 0.25 * H, 0.65 * W, 0.45 * H)
        a = np.array(fe)
        return (np.percentile(a[:, 0], 10) * W, np.percentile(a[:, 1], 10) * H, np.percentile(a[:, 2], 90) * W, np.percentile(a[:, 3], 90) * H)

# ================================================================ T16 léggel rajzolt filces kör
class LeggelMarker(_KezElem):
    rajzos = True
    hangok = []
    betoltes = staticmethod(lambda p: p.get("kesleltet", 0.12) + p.get("rajz_ido", 1.0))
    def hang_esemenyek(self):
        if "hangok" in self.p: return super().hang_esemenyek()
        nev = getattr(self, "id", "leggel_marker"); k = self.p.get("kesleltet", 0.12)
        return [{"fajl": "02_ui_app/pop_02.wav", "t": round(self.t0, 3), "db": -18, "elem": nev},
                {"fajl": "03_grafika_rajz/filc_01.wav", "t": round(self.t0 + k, 3), "db": -20, "elem": nev,
                 "hossz": round(self.p.get("rajz_ido", 1.0), 2)}]
    def elhelyez(self, ctx):
        super().elhelyez(ctx); self._palya_betolt(ctx)
        p = self.p; self.font = BEBAS(int(p.get("meret", 130))); sz = p.get("szo", "").upper()
        bb = self.font.getbbox(sz); tw, th = bb[2] - bb[0], bb[3] - bb[1]
        fx0, fy0, fx1, fy1 = self._fej(ctx)
        k0 = self.t0 + p.get("kesleltet", 0.12); k1 = k0 + p.get("rajz_ido", 1.0)
        pts = [self.tip(k0 + (k1 - k0) * i / 40) for i in range(41)] if self.indul else []
        pts = [q for q in pts if q]
        ext = (np.ptp([q[0] for q in pts]), np.ptp([q[1] for q in pts])) if pts else (0, 0)
        self.mod = "kovet" if self.forras == "követés" and ext[0] >= 0.12 * W and ext[1] >= 0.04 * H else "ellipszis"
        if self.mod == "kovet":
            xs, ys = [q[0] for q in pts], [q[1] for q in pts]; cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
            rx, ry = ext[0] / 2, ext[1] / 2
        else:
            rx, ry = tw / 2 + 0.07 * W, th / 2 + 0.028 * H
            felso, also = 0.115 * H + ry, fy0 - 0.012 * H - ry          # a fej fölötti sáv (a platform-UI alatt)
            cy = (felso + also) / 2 if also >= felso else felso
            cx = min(max((fx0 + fx1) / 2, rx + 0.04 * W), W - rx - 0.04 * W)
            if also < felso: print(f"  [!] {getattr(self, 'id', '')}: a kör nem fér a fej fölé ({(felso - also) / H:.3f} H hiányzik), adj `y`-t", flush=True)
        cx = p["x"] * W if "x" in p else cx; cy = p["y"] * H if "y" in p else cy
        self.k = (cx, cy, rx, ry, tw, th)
        t_ = self.tip(k0) if self.indul else None
        self.th0 = math.atan2((t_[1] - cy) / ry, (t_[0] - cx) / rx) if t_ else math.pi   # az ujjhegynél kezd
        print(f"  leggel_marker {getattr(self, 'id', '')}: mód {self.mod}, közép ({cx / W:.2f}, {cy / H:.2f}), rx {rx / W:.2f}, ry {ry / H:.3f}, "
              f"fej teteje {fy0 / H:.2f}", flush=True)
    def _ellipszis_pont(self, u):
        """u 0..1 a vonal mentén; a végén ~25°-kal túlfut és kifelé tér: nyitott kör. Kicsit egyenetlen (kézi)."""
        cx, cy, rx, ry, *_ = self.k; th = self.th0 + u * math.radians(385)
        r = 1 + 0.035 * math.sin(3 * th + 0.7) + 0.07 * lin((u - 0.9) / 0.1)
        return (cx + rx * r * math.cos(th), cy + ry * r * math.sin(th))
    def rajzol(self, t, ctx):
        if not getattr(self, "indul", False): return None
        p = self.p; tt = t - self.t0; r = reteg(); d = ImageDraw.Draw(r)
        cx, cy, rx, ry, tw, th = self.k; al = self.ki(t)
        pb = eb(lin(tt / 0.18)); f = BEBAS(max(10, int(p.get("meret", 130) * (0.75 + 0.25 * pb))))
        szoveg(d, (cx, cy), p.get("szo", "").upper(), f, FEHER + (int(255 * lin(tt / 0.1)),), 7, DZ.KEK)
        u = eo(lin((tt - p.get("kesleltet", 0.12)) / p.get("rajz_ido", 1.0)))
        if u > 0:
            n = max(2, int(120 * u))
            if self.mod == "kovet":
                k0 = self.t0 + p.get("kesleltet", 0.12)
                pts = [self.tip(k0 + (t - k0) * i / (n - 1)) for i in range(n)]
                pts = [q for q in pts if q]
            else:
                pts = [self._ellipszis_pont(u * i / (n - 1)) for i in range(n)]
                tp = self.tip(self.t0 + p.get("kesleltet", 0.12))                       # az első 8%: az ujjhegytől a körre
                if tp: pts = [((tp[0] + (q[0] - tp[0]) * lin(i / 10)), (tp[1] + (q[1] - tp[1]) * lin(i / 10))) for i, q in enumerate(pts)]
            szin = tuple(p.get("szin", [222, 32, 40])); v = int(p.get("vastag", 12))
            if len(pts) > 1:
                d.line(pts, fill=szin + (235,), width=v, joint="curve")
                d.line([(x + 1.5, y - 1.5) for x, y in pts], fill=tuple(min(255, c + 30) for c in szin) + (120,), width=max(2, v // 3), joint="curve")
                for q in (pts[0], pts[-1]): d.ellipse((q[0] - v / 2, q[1] - v / 2, q[0] + v / 2, q[1] + v / 2), fill=szin + (235,))
        return atlatszo(arnyek(r, 6, 90, (0, 4)), al)

# ================================================================ T17 ujjra ragadt címke
class UjjraRagadt(_KezElem):
    hangok = []
    betoltes = staticmethod(lambda p: 0.15)
    def hang_esemenyek(self):
        if "hangok" in self.p: return super().hang_esemenyek()
        nev = getattr(self, "id", "ujjra_ragadt")
        return [{"fajl": "02_ui_app/pop_02.wav", "t": round(self.t0, 3), "db": -16, "elem": nev},
                {"fajl": "01_atmenetek/whoosh_rovid_02.wav", "t": round(getattr(self, "t_pocc", self.t1 - 0.3), 3), "db": -17, "elem": nev}]
    def _cimke(self):
        f = BEBAS(int(self.p.get("meret", 110))); sz = self.p.get("szoveg", "")
        bb = f.getbbox(sz); tw, th = bb[2] - bb[0], bb[3] - bb[1]; px, py = 44, 30
        im = Image.new("RGBA", (tw + 2 * px, th + 2 * py + 6), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        d.rounded_rectangle((0, 0, im.width - 1, im.height - 1), 28, fill=(255, 255, 255, 255), outline=(225, 225, 225, 255), width=3)
        d.text((im.width / 2, im.height / 2 + 2), sz, font=f, fill=(18, 18, 20, 255), anchor="mm")
        return im
    def elhelyez(self, ctx):
        super().elhelyez(ctx); self._palya_betolt(ctx); self.im = self._cimke()
        if not self.indul: return
        ts = np.arange(self.t0, self.t1, 1 / ctx.fps); tp = [self.tip(t) for t in ts]
        # pöccintés: a kéz leejtése (a legnagyobb lefelé sebesség az utolsó 0,8 s-ban), ha nincs: t1 − .3
        self.t_pocc = self.t1 - 0.3
        if "pocc" in self.p: self.t_pocc = self.t0 + float(self.p["pocc"])
        elif self.forras == "követés":
            vy = [(tp[i + 2][1] - tp[i][1]) / 2 if tp[i] and tp[i + 2] else 0 for i in range(len(tp) - 2)]
            jel = [(v, i) for i, v in enumerate(vy) if ts[i] >= self.t1 - 0.8 and ts[i] <= self.t1 - 0.25]
            if jel and max(jel)[0] > 0.004 * H: self.t_pocc = float(ts[max(jel)[1]])
        a = self.tip(self.t_pocc - 2 / ctx.fps); b = self.tip(self.t_pocc)
        v = ((b[0] - a[0]) / 2 * ctx.fps, (b[1] - a[1]) / 2 * ctx.fps) if a and b else (0, 0)
        sp = math.hypot(*v); self.v_pocc = (v[0] / sp * max(sp, 2600), v[1] / sp * max(sp, 2600)) if sp > 1 else (1300, 2300)
        # az arc: egyetlen állandó vízszintes eltolás a szakaszra, ha a címke bárhol a fej-dobozba érne
        cw, ch = self.im.size; dx = 0.0
        for i, t in enumerate(ts):
            if t >= self.t_pocc or not tp[i]: continue
            fb = ctx.fej(int(round(t * ctx.fps)))
            if not fb: continue
            x0, y0 = tp[i][0] - cw / 2, tp[i][1] - ch - 10
            ax0, ay0, ax1, ay1 = (fb[0] - .03) * W, (fb[1] - .03) * H, (fb[2] + .03) * W, (fb[3] + .03) * H
            if y0 < ay1 and y0 + ch > ay0 and x0 < ax1 and x0 + cw > ax0:
                need = (ax0 - (x0 + cw)) if tp[i][0] < (ax0 + ax1) / 2 else (ax1 - x0)
                dx = need if abs(need) > abs(dx) else dx
        self.dx = dx
        print(f"  ujjra_ragadt {getattr(self, 'id', '')}: pöcc @{self.t_pocc:.2f} v ({self.v_pocc[0]:.0f}, {self.v_pocc[1]:.0f}) px/s, "
              f"arc miatti eltolás {dx / W:+.2f} W", flush=True)
    def _hely(self, t):
        x, y = self.tip(min(t, self.t_pocc)); cw, ch = self.im.size
        x = min(max(x + self.dx, cw / 2 + 0.03 * W), W - cw / 2 - 0.03 * W)
        y = max(y - ch / 2 + 0.012 * H, 0.115 * H + ch / 2)   # alja kicsit az ujjakra fed (a bőrmaszk teteje az ujjhegy alatt van); a felső platform-sávba nem lóg
        return x, y
    def rajzol(self, t, ctx):
        if not getattr(self, "indul", False): return None
        tt = t - self.t0; r = reteg(); x, y = self._hely(t)
        a, b = self.tip(max(self.t0, t - 1 / self._fps)), self.tip(t)
        vx = (b[0] - a[0]) * self._fps if a and b else 0.0
        szog = max(-12, min(12, -vx / 140)) if self.p.get("doles", True) else 0.0
        mos = (0.0, 0.0); s = 1.0
        if t >= self.t_pocc:                                 # elpöckölés: gyorsulva, pörögve kirepül
            dt = t - self.t_pocc; vx_, vy_ = self.v_pocc
            x += vx_ * dt * (1 + 1.6 * dt); y += vy_ * dt * (1 + 1.6 * dt)
            szog += math.copysign(1, vx_ or 1) * -540 * dt; mos = (vx_ * (1 + 3.2 * dt) / self._fps, vy_ * (1 + 3.2 * dt) / self._fps)
        else:
            be = lin(tt / 0.16); s = 1.25 - 0.25 * eb(be)
            mos = (0.0, -(1 - be) * 90)                         # belépés: felülről, elmosódva tapad rá
        im = self.im if abs(s - 1) < 0.01 else self.im.resize((int(self.im.width * s), int(self.im.height * s)), Image.BICUBIC)
        im = im.rotate(szog, resample=Image.BICUBIC, expand=True)
        L = math.hypot(*mos)
        if L > 3:                                          # mozgáselmosás a mozgás irányában (vonal-kernel)
            pad = int(L / 2) + 4; arr = np.zeros((im.height + 2 * pad, im.width + 2 * pad, 4), np.float32)
            arr[pad:pad + im.height, pad:pad + im.width] = np.asarray(im, np.float32)
            n = int(L) | 1; ker = np.zeros((n, n), np.float32); c = n // 2
            cv2.line(ker, (int(c - mos[0] / L * c), int(c - mos[1] / L * c)), (int(c + mos[0] / L * c), int(c + mos[1] / L * c)), 1.0, 1)
            ker /= ker.sum(); pm = arr[..., :3] * arr[..., 3:] / 255
            al = cv2.filter2D(arr[..., 3], -1, ker); pm = cv2.filter2D(pm, -1, ker)
            rgb = np.where(al[..., None] > 1e-3, pm * 255 / np.maximum(al[..., None], 1e-3), 0)
            im = Image.fromarray(np.dstack([rgb, al]).clip(0, 255).astype(np.uint8))
        ox, oy = int(x - im.width / 2), int(y - im.height / 2)          # a képből kilógó rész levágva (negatív hely)
        cx0, cy0 = max(0, -ox), max(0, -oy); cx1, cy1 = min(im.width, W - ox), min(im.height, H - oy)
        if cx1 > cx0 and cy1 > cy0: r.alpha_composite(im.crop((cx0, cy0, cx1, cy1)), (ox + cx0, oy + cy0))
        return atlatszo(arnyek(r, 12, 110, (0, 8)), lin(tt / 0.06) * (self.ki(t) if t < self.t_pocc else 1.0))

DZ.ELEMEK.update({"leggel_marker": LeggelMarker, "ujjra_ragadt": UjjraRagadt})

if __name__ == "__main__":   # önellenőrzés kézi pályával (videó nélkül)
    class _C:
        fps = 30; mappa = ""
        @staticmethod
        def fej(i): return (0.40, 0.30, 0.66, 0.50)
    pal = [[0, .22, .30], [0.6, .25, .26], [1.4, .30, .40]]
    m = LeggelMarker(0, 1.8, szo="hajnalban", palya=pal, kovetes=False); m.elhelyez(_C())
    assert m.indul and m.mod == "ellipszis" and m.rajzol(1.3, _C()).getbbox()
    u = UjjraRagadt(0, 1.8, szoveg="5:00", palya=pal, kovetes=False, pocc=1.4); u.elhelyez(_C())
    assert u.rajzol(0.8, _C()).getbbox() and abs(u.t_pocc - 1.4) < 1e-6
    n = UjjraRagadt(0, 1.8, szoveg="x", kovetes=False); n.elhelyez(_C()); assert n.rajzol(0.5, _C()) is None
    xy = _simit({0: (.5, .5), 1: None, 2: (.5, .7), 3: (.5, .5)}, 0, 4); assert xy[1] is not None
    print("elemek_r4_kez: önellenőrzés rendben")
