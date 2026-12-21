"""Két rajzolt elem (K1212_10, 2026-12-12; állapot: kódolva): `mokuskerek` (forgó kerék, benne futó nyakkendős alak,
tt-vel egyre gyorsabb) és `ebreszto` (rezgő vekker, `ora` = a mutatott óra). Param: meret, x, y (közép, 0..1)."""
import math
from PIL import ImageDraw
import diszitok as DZ
from diszitok import Elem, reteg, lin, eo, W, H, _boil, _vonal


class _Rajz(Elem):
    hely = "fej_folott"; rajzos = True; min_skala = 0.6; max_skala = 1.15
    sugar = 230
    hangok = [("03_grafika_rajz/ceruza_02.wav", 0.0, -19)]

    def _kozep(self):
        if "y" in self.p: return float(self.p["y"]) * H
        mag = 2 * self.sugar * self.p.get("meret", 1.0)
        return max(0.115 * H + mag / 2, min(getattr(self, "fej_teto", 0.35) * H - 0.02 * H - mag / 2, 0.26 * H))

    def doboz(self):
        if self.foglalt: return self.foglalt
        cy, f = self._kozep() / H, self.sugar * self.p.get("meret", 1.0) / H
        return (cy - f, cy + f)

    def rajzol(self, t, ctx):
        tt, m = t - self.t0, self.p.get("meret", 1.0)
        cx, cy = self.p.get("x", 0.5) * W, self._kozep()
        r = reteg(); d = ImageDraw.Draw(r); seed = int(self.t0 * 10)

        def V(pts, pp=1.0, w=11, szin=None, sd=0):
            q = _boil([(cx + x * m, cy + y * m) for x, y in pts], t, 2.2, seed + sd)
            _vonal(d, q, pp, DZ.KEK + (230,), w + 9); _vonal(d, q, pp, (szin or DZ.FEHER) + (255,), w)

        def kor(x, y, rr, pp=1.0, w=11, szin=None, sd=0):
            V([(x + rr * math.cos(a / 24 * math.tau), y + rr * math.sin(a / 24 * math.tau)) for a in range(25)], pp, w, szin, sd)

        self.abra(tt, V, kor)
        return r


class Mokuskerek(_Rajz):
    def abra(self, tt, V, kor):
        pp, R = eo(lin(tt / 0.4)), 190
        V([(-110, 225), (0, 0), (110, 225)], pp, 12, sd=1); V([(-160, 225), (160, 225)], pp, 12, sd=2)     # állvány
        kor(0, 0, R, pp, 13, DZ.ARANY, 3); kor(0, 0, R - 26, pp, 7, DZ.ARANY, 4)
        szog = 2.2 * tt + 1.4 * tt * tt                                                                     # gyorsul
        for k in range(8):
            a = szog + k * math.tau / 8
            V([(22 * math.cos(a), 22 * math.sin(a)), ((R - 26) * math.cos(a), (R - 26) * math.sin(a))], pp, 5, DZ.ARANY, 5 + k)
        kor(0, 0, 22, pp, 9, None, 20)
        if tt < 0.25: return
        f = 9.0 * tt + 2.0 * tt * tt; s = math.sin(f); c = math.cos(f)                                     # futó alak
        fej, vall, csipo = (44, 18), (26, 66), (0, 112)
        kor(*fej, 28, 1.0, 10, None, 30)
        V([vall, csipo], 1, 13, None, 31)
        V([vall, (vall[0] - 3, vall[1] + 8), (csipo[0] + 14, csipo[1] - 8)], 1, 7, DZ.VOROS, 32)            # nyakkendő
        for j, e in enumerate((1, -1)):
            V([vall, (vall[0] + 40 * e * s, vall[1] + 30), (vall[0] + 62 * e * s + 14, vall[1] + 8)], 1, 9, None, 33 + j)
            V([csipo, (csipo[0] + 36 * e * s + 12, csipo[1] + 28 - 8 * max(0, e * c)),
               (csipo[0] + 46 * e * s - 6, csipo[1] + 56 - 18 * max(0, e * c))], 1, 11, None, 35 + j)


class Ebreszto(_Rajz):
    sugar = 200
    hangok = [("05_test_egeszseg/ebreszto_03.wav", 0.1, -20)]

    def abra(self, tt, V, kor):
        pp = eo(lin(tt / 0.35)); r = 130
        dx = 9 * math.sin(tt * 70) if tt > 0.3 else 0.0
        kor(dx, 10, r, pp, 14, None, 1)
        for e in (-1, 1):
            V([(dx + e * 70, 125), (dx + e * 105, 172)], pp, 13, None, 2 + e)
            cx_, cy_ = dx + e * 98, -112
            V([(cx_ + 52 * math.cos(math.radians(a)), cy_ + 52 * math.sin(math.radians(a)))
               for a in range(int(-90 + e * 45 - 90), int(-90 + e * 45 + 91), 15)], pp, 13, DZ.ARANY, 5 + e)
        V([(dx, -120), (dx, -150)], pp, 11, DZ.ARANY, 9)
        a = math.radians(float(self.p.get("ora", 6)) * 30 - 90)
        V([(dx, 10), (dx + 62 * math.cos(a), 10 + 62 * math.sin(a))], pp, 13, DZ.ARANY, 10)
        V([(dx, 10), (dx, -88)], pp, 9, None, 11)
        if tt > 0.3:
            for e in (-1, 1):
                for k in (0, 1):
                    x = dx + e * (185 + 34 * k)
                    V([(x, -60 - 14 * k), (x + e * 18, -10), (x, 40 + 14 * k)], 1, 9, DZ.ARANY, 20 + k * 2 + e)


DZ.ELEMEK["mokuskerek"] = Mokuskerek
DZ.ELEMEK["ebreszto"] = Ebreszto


class KommentMezoCim(DZ.KommentMezo):
    """komment_mezo + végig látható felirat a mező fölött (param `cim`), mert a helyőrző csak 0,3 s-ig látszik."""
    def rajzol(self, t, ctx):
        r = super().rajzol(t, ctx); c = reteg()
        DZ.szoveg(ImageDraw.Draw(c), (W * 0.455, H * self.p.get("y", 0.62) - 70), self.p.get("cim", "ÍRD KOMMENTBE:"),
                  DZ.ANTON(84), DZ.FEHER, 7, DZ.KEK)
        r.alpha_composite(DZ.atlatszo(c, self.be(t, 0.3) * self.ki(t)))
        return r


DZ.ELEMEK["komment_mezo_cim"] = KommentMezoCim
