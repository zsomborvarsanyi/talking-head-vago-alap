"""Fotókártyák a fej fölött (2026-11-14, MZA_26_11_17: „2 képet a nyitásnál a fejem fölé: túlsúlyos, majd fitt”).
A felirat.py minden `elemek_*.py` modult importál; ez a modul a végén a `diszitok.ELEMEK` szótárba regisztrál.

E01 fej_fotok: 1–2 polaroid-szerű fotókártya a fej fölötti üres sávban (nagytotál/félközeli), egymás után pattannak be,
    enyhén dőlve, címke-pirulával („ELŐTTE” / „1 HÉT MÚLVA”), köztük arany nyíl; opcionálisan a végén piros pecsét
    csapódik rájuk („NEM LÉTEZIK”). Saját hely: a fej-doboz fölé, a platform-UI sávja alá, az arcra soha.
    param: kepek [fájl, fájl] (videómappához relatív), cimkek, masodik (s, a 2. kártya késése), pecset (szöveg | None),
           pecset_eltol (s a t0-tól), szeles (egy kártya max. szélessége / W, .40).
"""
import math
import numpy as np
from PIL import Image, ImageDraw
import diszitok as DZ
from diszitok import Elem, W, H, eo, eb, lin, reteg, szoveg, arnyek, atlatszo, ANTON
from elemek_kep import kep_betolt, kitolt, arc_px, cimke_pill, _Sajat


class FejFotok(_Sajat):
    hangok = []   # hang_esemenyek számolja (a 2. kártya és a pecsét ideje paraméter)

    def hang_esemenyek(self):
        p = self.p; nev = getattr(self, "id", "fej_fotok")
        h = [("02_ui_app/kepernyokep_01.wav", 0.0, -14), ("01_atmenetek/whoosh_rovid_02.wav", 0.0, -20)]
        if len(p.get("kepek", [])) > 1:
            h += [("02_ui_app/kepernyokep_02.wav", p.get("masodik", 1.5), -14), ("01_atmenetek/whoosh_rovid_02.wav", p.get("masodik", 1.5), -20)]
        if p.get("pecset"): h.append(("03_grafika_rajz/pecset_01.wav", p.get("pecset_eltol", 4.0) + 0.12, -11))
        return [{"fajl": f, "t": round(self.t0 + o, 3), "db": db, "elem": nev, **(_x[0] if _x else {})} for f, o, db, *_x in p.get("hangok", h)]   # 2026-12-19: 4. tag {"kezd","hossz"}

    def elhelyez(self, ctx):
        super().elhelyez(ctx)
        arc = arc_px(self, ctx, 0.02)
        n = max(1, len(self.p.get("kepek", [])))
        teto, alj = 0.125 * H, arc[1] - 0.075 * H            # a címke-pirula a kártya alá lóg: hely neki
        alj = min(alj, 0.40 * H)                              # a jobb oldali ikonsáv (.42-től) fölött maradjon
        kh = max(0.16 * H, alj - teto)                        # kártya magassága (fotó + keret)
        kw = kh * 0.80
        maxw = self.p.get("szeles", 0.40) * W
        if kw > maxw: kw = maxw; kh = kw / 0.80
        fx = (arc[0] + arc[2]) / 2
        if n == 1: xs = [min(max(fx, 0.05 * W + kw / 2), 0.95 * W - kw / 2)]
        else: xs = [0.27 * W, 0.73 * W]
        self.kartya = (kw, kh, teto + kh / 2, xs)
        self._foglal([(0, teto, W, teto + kh + 0.05 * H)])
        print(f"  fej_fotok {getattr(self, 'id', '')}: kártya {kw / W:.2f}W × {kh / H:.2f}H, y {teto / H:.2f}–{(teto + kh) / H:.2f}, "
              f"arc teteje {arc[1] / H:.2f}", flush=True)

    def _kartya_kep(self, i, kw, kh, ctx):
        k = getattr(self, "_kk", {})
        if i not in k:
            keret = round(kw * 0.045)
            c = Image.new("RGBA", (round(kw), round(kh)), (250, 248, 242, 255))
            im = kep_betolt(self.p["kepek"][i], ctx)
            fw, fh = round(kw) - 2 * keret, round(kh) - 2 * keret
            if im is not None: c.alpha_composite(kitolt(im, fw, fh), (keret, keret))
            k[i] = c; self._kk = k
        return k[i]

    def rajzol(self, t, ctx):
        if not hasattr(self, "kartya"): self.elhelyez(ctx)
        p = self.p; tt = t - self.t0; kw, kh, cy, xs = self.kartya
        kepek = p.get("kepek", []); cimkek = p.get("cimkek", ["ELŐTTE", "1 HÉT MÚLVA"])
        kesesek = [0.0, p.get("masodik", 1.5)]; dolesek = [-5, 5]
        r = reteg()
        for i in range(len(kepek)):
            u = tt - kesesek[i]
            if u <= 0: continue
            s = 0.55 + 0.45 * eb(lin(u / 0.38))
            lebeg = 6 * math.sin(2 * math.pi * (u / 2.6) + i)
            c = self._kartya_kep(i, kw, kh, ctx).copy()
            d = ImageDraw.Draw(c)
            c = c.resize((max(1, round(c.width * s)), max(1, round(c.height * s))), Image.BICUBIC)
            c = c.rotate(dolesek[i % 2] * (0.4 + 0.6 * eo(lin(u / 0.38))) + (8 if i == 0 else -8) * (1 - eo(lin(u / 0.38))),
                         resample=Image.BICUBIC, expand=True)
            k = reteg(); k.alpha_composite(c, (round(xs[i] - c.width / 2), round(cy + lebeg - c.height / 2)))
            k = arnyek(k, 16, 150, (0, 12))
            # címke-pirula a kártya alsó élén
            if u > 0.18:
                dk = ImageDraw.Draw(k)
                szin = (DZ.KEK if i == 0 else DZ.ARANY)
                cimke_pill(dk, xs[i], cy + lebeg + kh * s / 2 + 8, cimkek[i] if i < len(cimkek) else "", ANTON(64),
                           szin + (255,), (255, 255, 255) if i == 0 else DZ.KEK)
            r.alpha_composite(atlatszo(k, lin(u / 0.12)))
        # arany nyíl a két kártya között (a 2. kártyával együtt)
        if len(kepek) > 1 and tt > kesesek[1]:
            pp = eo(lin((tt - kesesek[1]) / 0.3)); d = ImageDraw.Draw(r)
            x0, x1, y = W * 0.5 - 52, W * 0.5 - 52 + 104 * pp, cy - 0.02 * H
            d.line((x0, y, x1, y), fill=DZ.ARANY + (255,), width=16)
            if pp > 0.6: d.polygon([(x1 + 30, y), (x1 - 8, y - 32), (x1 - 8, y + 32)], fill=DZ.ARANY + (255,))
        # pecsét
        if p.get("pecset"):
            pp = lin((tt - p.get("pecset_eltol", 4.0)) / 0.16)
            if pp > 0:
                f = ANTON(132); bb = f.getbbox(p["pecset"]); w, h = bb[2] - bb[0] + 90, bb[3] - bb[1] + 70
                pe = Image.new("RGBA", (w, h), (0, 0, 0, 0)); pd = ImageDraw.Draw(pe)
                pd.rounded_rectangle((6, 6, w - 6, h - 6), 22, outline=DZ.VOROS + (255,), width=14, fill=(255, 255, 255, 60))
                szoveg(pd, (w / 2, h / 2 + 4), p["pecset"], f, DZ.VOROS + (255,))
                pe = pe.rotate(-12, expand=True, resample=Image.BICUBIC)
                s = 1.9 - 0.9 * eo(pp); pe = pe.resize((round(pe.width * s), round(pe.height * s)), Image.BICUBIC)
                k = reteg(); k.alpha_composite(pe, (round(W / 2 - pe.width / 2), round(cy - pe.height / 2)))
                r.alpha_composite(atlatszo(arnyek(k, 10, 120, (0, 6)), lin(pp * 3)))
        return atlatszo(r, self.ki(t))


DZ.ELEMEK.update({"fej_fotok": FejFotok})

if __name__ == "__main__":   # önellenőrzés helyőrző képekkel
    class C: fps = 30; mappa = ""; fej = staticmethod(lambda i: (0.42, 0.46, 0.58, 0.56))
    e = FejFotok(0, 6, kepek=["nincs1.jpg", "nincs2.jpg"], masodik=2.0, pecset="NEM LÉTEZIK", pecset_eltol=4.5)
    e.elhelyez(C)
    for t in (0.5, 3.0, 5.0): assert e.rajzol(t, C).getbbox()
    lo = e.foglalt; assert lo[1] < 0.46, lo
    print("ok", lo)
