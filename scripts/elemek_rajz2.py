"""Nagy, rajzolt (doodle) elemek a fej FÖLÖTTI szabad helyre (2026-11-13, MZA_26_11_19).
A felhasználó: „akkora hely van a fejem fölött, miért a mellkasomra / kicsiben mellé rakjuk” → több saját, rajzolt elem, nagyban fent.
A vonalstílus a D01 `rajz`-é (sötét kontúr + fehér/arany vonal, vibrálás), hogy a videóban egységes legyen.

`rajz_fent` param: tema = "terkep" (összehajtott térkép, szaggatott arany út, a végén piros X; „én is itt voltam”)
                        | "csapat" (pálcikaemberek egymás után, összefogott kézzel, a középső arany; „találtam egy csapatot”)
                        | "osszevetes" (bal: drága kis panellakás, `x_ido`-nál piros X; jobb: mobilház `jobb_ido`-tól, arany pipa;
                          feliratok `bal`/`jobb` = [alapterület, ár]; INTV, 2026-11-18)
                        | "fal_ablak" (bal: falmetszet, a 20 cm-es szigetelés `szig_ido`-tól cikcakkal „kitöltődik”, alatta
                          mérőnyíl + `szig_felirat`; jobb: ablakmetszet, `ablak_ido`-tól a 3 üvegréteg egymás után beúszik,
                          alatta `ablak_felirat`; INTV utómunka, 2026-11-18, INTV_26_11_02)
                        | "alaprajz" (felülnézeti alaprajz: külső fal, két válaszfal, ágyak/asztal, arany mérőnyíl, `felirat` =
                          [nagy, kicsi], alap ["60 m²", "BRUTTÓ"]; INTV utómunka, 2026-11-18, INTV_26_11_04)
                        | "szallitas" (mobilház utánfutón, `alap_ido`-nál alatta betontömb + piros X, `indul_ido`-tól mozgásvonalak; „nem kell fix alap, el lehet szállítani”; INTV_26_11_09)
                        | "toloajto" (háromtagú tolóajtó, `nyit_ido`-tól a tagok egymásra csúsznak, a nyílásban nap + sugarak; „fényárba ússzon”; INTV_26_11_09)
                        | "haz" (hosszú, alacsony mobilház: tető, falak, ablakok, arany ajtó, a végén arany pipa; INTV, 2026-11-18)
                        | "ajandek" (kinyíló ajándékdoboz, `nyit` s-nál felpattan a fedél, csillagok és hópelyhek repülnek ki; INTV karácsony 2026-11-18)
                        | "bejgli" (KITÖLTÖTT mákos bejgli tálon, `szelet_ido`-tól két szelet ledől, porcukor; INTV_26_11_13)
                        | "kovetok" (felpörgő követőszám `szam`, alatta 11 egyenként felpattanó fej; `cimke` pl. „FACEBOOKON”; INTV 2026-11-18)
                        | "mentoov" (piros-fehér mentőöv arany kötéllel, felülről bedobva, ringatózik; „hoztam neked egy segítséget”, MZB_26_12_27)
                        | bármely téma + `hopehely: true`: lassan hulló arany/fehér hópelyhek a rajz két oldalán (ünnepi videó)
                        | "testsulymero" (fürdőszobai mérleg, a kijelzőn a szám `tol`-ról `ig`-re pörög, `x_ido` s-nál piros X;
                          „mivel fogyott le 30 kilót? Semmivel.”, 2026-11-14, MZB_26_11_17);
                   cimke (opcionális, Bebas, a rajz alatt; `cimke_ido` = belépése, alap 0,6), meret (1,0 ≈ 640 px széles), y (a közép, H-arány; alap: a fej fölött).
"""
import math
from PIL import Image, ImageDraw
import diszitok as DZ
from diszitok import Elem, reteg, szoveg, lin, eo, eb, BEBAS, W, H, _boil, _vonal  # noqa


class RajzFent(Elem):
    hely = "fej_folott"
    rajzos = True
    min_skala = 0.75
    max_skala = 1.15
    hangok = [("03_grafika_rajz/ceruza_02.wav", 0.0, -19)]

    def __init__(self, t0, t1, **p):
        super().__init__(t0, t1, **p)
        if "hangok" not in p and p.get("tema") == "testsulymero":
            self.hangok = [("03_grafika_rajz/ceruza_02.wav", 0.0, -19), ("03_grafika_rajz/pecset_01.wav", p.get("x_ido", 0.95), -13)]
        if "hangok" not in p and p.get("tema") == "osszevetes":
            j = p.get("jobb_ido", 1.0)
            self.hangok = [("03_grafika_rajz/ceruza_02.wav", 0.0, -19), ("03_grafika_rajz/pecset_01.wav", p.get("x_ido", 0.7) + 0.12, -12),
                           ("03_grafika_rajz/ceruza_02.wav", j, -19), ("03_grafika_rajz/csillogas_01.wav", j + 0.75, -15)]
        if "hangok" not in p and p.get("tema") == "fal_ablak":
            sz_, ab = p.get("szig_ido", 0.3), p.get("ablak_ido", 1.5)
            self.hangok = [("03_grafika_rajz/ceruza_02.wav", 0.0, -19), ("02_ui_app/pop_03.wav", sz_, -15),
                           *[("02_ui_app/tap_01.wav", ab + 0.15 + 0.18 * i, -15) for i in range(3)], ("03_grafika_rajz/csillogas_01.wav", ab + 0.75, -16)]
        if "hangok" not in p and p.get("tema") == "alaprajz":
            self.hangok = [("03_grafika_rajz/ceruza_02.wav", 0.0, -19), ("02_ui_app/pop_03.wav", 1.0, -14), ("03_grafika_rajz/csillogas_01.wav", 1.15, -17)]
        if "hangok" not in p and p.get("tema") == "terkep":
            self.hangok = [("03_grafika_rajz/ceruza_02.wav", 0.0, -19), ("02_ui_app/pop_01.wav", 0.85, -16)]
        if "hangok" not in p and p.get("tema") == "eltevedes":
            self.hangok = [("03_grafika_rajz/ceruza_02.wav", 0.0, -19), *[("02_ui_app/pop_01.wav", q, -16) for q in (0.45, 0.95, 1.45)]]
        if "hangok" not in p and p.get("tema") == "penzkoteg":
            self.hangok = [*[("02_ui_app/tap_01.wav", 0.12 * k, -17) for k in range(5)], ("08_penz_vasarlas/penztargep_kar_01.wav", 0.2, -11)]
        if "hangok" not in p and p.get("tema") == "melypont":
            self.hangok = [("03_grafika_rajz/ceruza_02.wav", 0.0, -19), ("02_ui_app/pop_01.wav", 0.6, -16),
                           ("01_atmenetek/whoosh_rovid_03.wav", p.get("fel_ido", 1.2), -15)]
        if "hangok" not in p and p.get("tema") == "lakokocsi":
            self.hangok = [("03_grafika_rajz/ceruza_02.wav", 0.0, -19), ("03_grafika_rajz/pecset_01.wav", p.get("x_ido", 1.0) + 0.1, -12)]
        if "hangok" not in p and p.get("tema") == "arcedula":
            self.hangok = [("02_ui_app/pop_03.wav", 0.05, -15), ("01_atmenetek/swipe_01.wav", p.get("alatt_ido", 0.65), -17)]
        if "hangok" not in p and p.get("tema") == "kezfogas":
            self.hangok = [("01_atmenetek/whoosh_rovid_03.wav", 0.0, -18), ("03_grafika_rajz/csillogas_01.wav", 0.65, -15)]
        if "hangok" not in p and p.get("tema") == "csillagok":
            self.hangok = [("02_ui_app/pop_03.wav", 0.1 + j * p.get("koz", 0.12), -17) for j in range(int(p.get("db", 5)))] + \
                          [("03_grafika_rajz/csillogas_01.wav", 0.1 + int(p.get("db", 5)) * p.get("koz", 0.12), -15)]
        if "hangok" not in p and p.get("tema") == "ajandek":                       # 2026-11-18 (INTV_26_11_07, karácsony)
            ny = p.get("nyit", 0.55)
            self.hangok = [("03_grafika_rajz/ceruza_02.wav", 0.0, -19), ("02_ui_app/pop_03.wav", ny, -13), ("03_grafika_rajz/csillogas_01.wav", ny + 0.15, -14)]
        if "hangok" not in p and p.get("tema") in ("szallitas", "elkelt_haz"):     # 2026-11-26 (INTV_26_11_09, _14)
            self.hangok = [("03_grafika_rajz/ceruza_02.wav", 0.0, -19), ("03_grafika_rajz/pecset_01.wav", p.get("alap_ido", 0.75) + 0.2, -13),
                           ("01_atmenetek/whoosh_rovid_03.wav", p.get("indul_ido", 1.3), -17)]
        if "hangok" not in p and p.get("tema") == "toloajto":                      # 2026-11-26 (INTV_26_11_09)
            self.hangok = [("03_grafika_rajz/ceruza_02.wav", 0.0, -19), ("01_atmenetek/swipe_01.wav", p.get("nyit_ido", 0.55), -16),
                           ("03_grafika_rajz/csillogas_01.wav", p.get("nyit_ido", 0.55) + 0.6, -16)]
        if "hangok" not in p and p.get("tema") == "kovetok":                       # 2026-11-18 (INTV_26_11_07)
            self.hangok = [("02_ui_app/szamlalo_kattogas_03.wav", 0.05, -17), *[("02_ui_app/pop_01.wav", 0.1 + 0.08 * j, -22) for j in range(0, 10, 3)]]
        if "hangok" not in p and p.get("tema") == "homokora":
            self.hangok = [("03_grafika_rajz/ceruza_02.wav", 0.0, -19), ("01_atmenetek/whoosh_rovid_03.wav", p.get("fordul", 1.5), -16),
                           ("02_ui_app/pop_03.wav", p.get("fordul", 1.5) + 0.15, -14)]

        if "hangok" not in p and p.get("tema") == "alvaz":                         # 2026-11-26 (INTV_26_11_12)
            self.hangok = [("03_grafika_rajz/ceruza_02.wav", 0.0, -19), ("03_grafika_rajz/csillogas_01.wav", 0.45, -17),
                           ("02_ui_app/pop_03.wav", p.get("tengely_ido", 0.75), -15), ("03_grafika_rajz/pecset_01.wav", p.get("alap_ido", 1.5) + 0.3, -13)]
        if "hangok" not in p and p.get("tema") == "vontatas":
            self.hangok = [("03_grafika_rajz/ceruza_02.wav", 0.0, -19), ("01_atmenetek/whoosh_rovid_03.wav", 0.4, -18), ("02_ui_app/pop_03.wav", p.get("daru_ido", 1.15), -15)]
        if "hangok" not in p and p.get("tema") == "kozmu":
            self.hangok = [("02_ui_app/pop_01.wav", q, -16) for q in p.get("idok", [0.3, 0.75, 1.2])] + [("03_grafika_rajz/csillogas_01.wav", p.get("egy_ido", 1.6) + 0.2, -15)]
        if "hangok" not in p and p.get("tema") == "tv_haz":
            self.hangok = [("03_grafika_rajz/ceruza_02.wav", 0.0, -19), ("01_atmenetek/whoosh_rovid_03.wav", 0.5, -19), ("02_ui_app/pop_03.wav", p.get("csillag_ido", 1.9), -16)]
        if "hangok" not in p and p.get("tema") == "bejgli":                        # 2026-11-26 (INTV_26_11_13)
            szi = p.get("szelet_ido", 0.55)
            self.hangok = [("02_ui_app/pop_03.wav", 0.0, -16), ("02_ui_app/tap_01.wav", szi + 0.2, -17), ("02_ui_app/tap_01.wav", szi + 0.42, -18)]
        if "hangok" not in p and p.get("tema") == "agy":                           # 2026-12-05 (MZB_26_12_10)
            ci = p.get("csepp_ido", 0.55)
            self.hangok = [("02_ui_app/pop_03.wav", 0.0, -16), ("03_grafika_rajz/ceruza_02.wav", 0.15, -20),
                           ("02_ui_app/pop_01.wav", ci + 0.3, -14), ("03_grafika_rajz/csillogas_01.wav", ci + 0.35, -15)]
        if "hangok" not in p and p.get("tema") == "hal":                           # 2026-12-05 (MZB_26_12_10)
            ri = p.get("rud_ido", 1.8)
            self.hangok = [("02_ui_app/pop_03.wav", 0.0, -16), ("01_atmenetek/swipe_01.wav", ri, -17), ("03_grafika_rajz/pecset_01.wav", ri + 0.32, -13)]
        if "hangok" not in p and p.get("tema") == "szamologep":                    # 2026-12-12 (K1212_05)
            self.hangok = [("02_ui_app/pop_03.wav", 0.0, -16), *[("02_ui_app/tap_01.wav", 0.12 + 0.09 * k, -22) for k in range(3)],
                           ("03_grafika_rajz/pecset_01.wav", p.get("x_ido", 0.5) + 0.12, -13)]
        if "hangok" not in p and p.get("tema") == "pirula":                        # 2026-12-05 (MZB_26_12_10)
            self.hangok = [("02_ui_app/pop_03.wav", 0.0, -16), ("02_ui_app/tap_01.wav", 0.2, -18), ("03_grafika_rajz/pecset_01.wav", p.get("x_ido", 0.7) + 0.12, -13)]
        if "hangok" not in p and p.get("tema") == "mentoov":                       # 2026-12-19 (MZB_26_12_27)
            self.hangok = [("01_atmenetek/whoosh_rovid_03.wav", 0.0, -17), ("02_ui_app/pop_03.wav", 0.3, -14)] + \
                          ([("03_grafika_rajz/pecset_01.wav", p.get("cimke_ido", 0.6), -13)] if p.get("cimke") else [])
        if "hangok" not in p and p.get("tema") == "ingyen_cedula":                 # 2026-12-19 (K1219_07); a felfedést a tadaa viszi
            self.hangok = [("02_ui_app/pop_03.wav", 0.05, -15), ("01_atmenetek/swipe_01.wav", p.get("x_ido", 1.0), -18)]
        if "hangok" not in p and p.get("tema") == "lufi_sulyzo":                   # 2026-12-19 (K1219_07)
            self.hangok = [*[("02_ui_app/pop_01.wav", 0.2 + 0.15 * k, -17) for k in range(3)], ("01_atmenetek/swipe_03.wav", p.get("emel_ido", 0.75), -19)]
        if "hangok" not in p and p.get("tema") == "mutogatas":                     # 2026-12-19 (K1219_08)
            self.hangok = [("02_ui_app/pop_01.wav", 0.05 + p.get("koz", 0.13) * k, -18) for k in range(4)] + [("02_ui_app/tap_01.wav", 0.45 + 0.13 * 3, -18)]
        if "hangok" not in p and p.get("tema") == "adatlap":
            self.hangok = [("03_grafika_rajz/ceruza_02.wav", 0.0, -19), ("03_grafika_rajz/ceruza_02.wav", 0.35, -21)]
        if "hangok" not in p and p.get("tema") == "kulcs":                         # 2026-12-19 (K1219_03)
            self.hangok = [("01_atmenetek/whoosh_rovid_03.wav", 0.0, -18), ("02_ui_app/tap_01.wav", p.get("be_ido", 0.5), -15),
                           ("02_ui_app/pop_03.wav", p.get("nyit_ido", 0.95), -14), ("03_grafika_rajz/csillogas_01.wav", p.get("nyit_ido", 0.95) + 0.1, -16)]
        if "hangok" not in p and p.get("tema") == "egyutt_no":                     # 2026-12-19 (K1219_03)
            self.hangok = [("02_ui_app/pop_01.wav", p.get("en_ido", 0.8), -16), ("02_ui_app/pop_01.wav", p.get("ok_ido", 1.7), -16),
                           ("01_atmenetek/swipe_03.wav", p.get("no_ido", p.get("ok_ido", 1.7) + 0.15), -19)]
        if "hangok" not in p and p.get("tema") == "tehetseg":                      # 2026-12-19 (K1219_03)
            self.hangok = [("02_ui_app/pop_03.wav", 0.0, -16), ("03_grafika_rajz/csillogas_01.wav", 0.3, -16),
                           ("03_grafika_rajz/pecset_01.wav", p.get("x_ido", 0.8) + 0.1, -13)]

    def _kozep(self):
        m = self.p.get("meret", 1.0); mag = ({"terkep": 250, "osszevetes": 420, "fal_ablak": 560, "alaprajz": 520, "eltevedes": 330, "lakokocsi": 420,
                                                       "arcedula": 420, "kezfogas": 300, "homokora": 500, "csillagok": 220, "agy_befer": 420, "ajandek": 400, "kovetok": 330, "melypont": 400, "kave": 420, "hocipo": 560, "zseb": 480, "szallitas": 400, "elkelt_haz": 400, "toloajto": 420, "alvaz": 560, "vontatas": 560, "kozmu": 420, "tv_haz": 640, "adatlap": 520, "bejgli": 330, "agy": 560, "hal": 480, "pirula": 380, "lejto": 330, "szamologep": 420, "mentoov": 420, "ingyen_cedula": 300, "lufi_sulyzo": 720, "mutogatas": 460, "kulcs": 340, "egyutt_no": 480, "tehetseg": 380}.get(self.p.get("tema"), 340) + (110 if self.p.get("cimke") else 0)) * m
        if "y" in self.p: return float(self.p["y"]) * H
        teto = getattr(self, "fej_teto", 0.35) * H
        return max(0.115 * H + mag / 2 + 6, min(teto - 0.03 * H - mag / 2, 0.26 * H))

    def doboz(self):
        if self.foglalt: return self.foglalt
        cy = self._kozep() / H; return (cy - 0.12, cy + 0.12)

    def _hopehely(self, d, t, x, y, r, sd, arany=False):
        if r < 2: return
        for k in range(6):                                                             # 6 ág, mindegyiken két kis tüske
            a_ = math.radians(k * 60 + 15 * math.sin(t + sd)); ux, uy = math.cos(a_), math.sin(a_)
            pts = [(x, y), (x + ux * r, y + uy * r)]
            for f in (0.55,):
                bx_, by_ = x + ux * r * f, y + uy * r * f
                for e in (-1, 1):
                    b_ = a_ + e * math.radians(40); pts2 = [(bx_, by_), (bx_ + math.cos(b_) * r * 0.35, by_ + math.sin(b_) * r * 0.35)]
                    _vonal(d, _boil(pts2, t, 0.8, sd + k * 3 + e), 1, DZ.KEK + (200,), 7); _vonal(d, _boil(pts2, t, 0.8, sd + k * 3 + e), 1, (DZ.ARANY if arany else DZ.FEHER) + (255,), 3)
            q = _boil(pts, t, 0.8, sd + k)
            _vonal(d, q, 1, DZ.KEK + (200,), 8); _vonal(d, q, 1, (DZ.ARANY if arany else DZ.FEHER) + (255,), 4)

    def rajzol(self, t, ctx):
        p = self.p; tt = t - self.t0; m = p.get("meret", 1.0)
        cx, cy = p.get("x", 0.46) * W, self._kozep() - (55 * m if p.get("cimke") else 0)
        r = reteg(); d = ImageDraw.Draw(r); seed = int(self.t0 * 10)
        lap = 0.72 if p.get("tema", "terkep") == "terkep" else 1.0   # a térkép lapos: a fej fölötti sáv alacsony, de széles
        def V(pts, pp, w=11, szin=None, sd=0):
            q = _boil([(cx + x * m, cy + y * m * lap) for x, y in pts], t, 2.2, seed + sd)
            _vonal(d, q, pp, DZ.KEK + (230,), w + 9); _vonal(d, q, pp, (szin or DZ.FEHER) + (255,), w)
        tema = p.get("tema", "terkep")
        if tema == "terkep":
            rajz = eo(lin(tt / 0.45))
            V([(-300, -140), (-100, -165), (100, -140), (300, -165), (300, 140), (100, 165), (-100, 140), (-300, 165),
               (-300, -140)], rajz, 11, sd=1)                                          # összehajtott térkép (3 panel)
            V([(-100, -165), (-100, 140)], lin((tt - 0.25) / 0.2), 7, sd=2)
            V([(100, -140), (100, 165)], lin((tt - 0.3) / 0.2), 7, sd=3)
            ut = [(-240 + 22 * i, 95 - 70 * math.sin(i / 19 * math.pi * 1.2) - 4 * i) for i in range(20)]
            pu = lin((tt - 0.35) / 0.5); n = int(len(ut) * pu)
            for i in range(0, max(0, n - 1), 2):                                       # szaggatott arany út
                V([ut[i], ut[i + 1]], 1, 9, DZ.ARANY, sd=10 + i)
            px = eb(lin((tt - 0.85) / 0.25))                                            # a piros X becsapódik
            if px > 0:
                hx, hy = 200, -70; s = 48 * px
                V([(hx - s, hy - s), (hx + s, hy + s)], 1, 18, DZ.VOROS, sd=40)
                V([(hx + s, hy - s), (hx - s, hy + s)], 1, 18, DZ.VOROS, sd=41)
        elif tema == "testsulymero":
            k, r_ = 165, 42                                                            # lekerekített négyzet (lap)
            lap_pts = []
            for cx_, cy_, a0 in ((k - r_, -k + r_, -90), (k - r_, k - r_, 0), (-k + r_, k - r_, 90), (-k + r_, -k + r_, 180)):
                lap_pts += [(cx_ + r_ * math.cos(math.radians(a)), cy_ + r_ * math.sin(math.radians(a))) for a in range(a0, a0 + 91, 15)]
            V(lap_pts + lap_pts[:1], eo(lin(tt / 0.3)), 11, sd=1)
            V([(-125, -145), (125, -145), (125, -45), (-125, -45), (-125, -145)], lin((tt - 0.25) / 0.2), 8, sd=2)   # kijelző
            for sx in (-1, 1):                                                         # talpnyomok
                V([(sx * 22, -10), (sx * 95, -10), (sx * 95, 130), (sx * 22, 130), (sx * 22, -10)], lin((tt - 0.3) / 0.25), 7, sd=3 + sx)
            ps = lin((tt - 0.15) / max(0.2, p.get("x_ido", 0.95) - 0.2))     # a szám az X előtt ér célba
            if ps > 0:
                sz = round(p.get("tol", 100) + (p.get("ig", 70) - p.get("tol", 100)) * eo(ps))
                szoveg(d, (cx, cy - 95 * m), f"{sz} KG", BEBAS(int(96 * m)), DZ.ARANY + (255,), 5, DZ.KEK)
            px = eb(lin((tt - p.get("x_ido", 0.95)) / 0.2))
            if px > 0:
                s_ = 150 * px
                V([(-s_, -s_), (s_, s_)], 1, 20, DZ.VOROS, sd=40); V([(s_, -s_), (-s_, s_)], 1, 20, DZ.VOROS, sd=41)
        elif tema == "osszevetes":                                                     # 2026-11-18 (INTV): drága kis lakás X vs. olcsóbb nagy ház pipa
            xi, j = p.get("x_ido", 0.7), p.get("jobb_ido", 1.0); bal, jobb = p.get("bal", ["45 M²", "70 M FT"]), p.get("jobb", ["60 M²", "30 M ALATT"])
            pb = eo(lin(tt / 0.35)); cy_ = -20
            V([(-310, -160), (-130, -160), (-130, 110), (-310, 110), (-310, -160)], pb, 10, sd=1)         # panelház
            for r_ in range(2):
                for c_ in range(3):
                    x0 = -290 + c_ * 58
                    V([(x0, -138 + r_ * 50), (x0 + 36, -138 + r_ * 50), (x0 + 36, -106 + r_ * 50), (x0, -106 + r_ * 50), (x0, -138 + r_ * 50)],
                      lin((tt - 0.2 - 0.03 * (r_ * 3 + c_)) / 0.15), 5, sd=2 + r_ * 3 + c_)
            pt = eo(lin((tt - 0.3) / 0.25))
            if pt > 0:
                szoveg(d, (cx - 220 * m, cy + 50 * m), bal[0], BEBAS(int(92 * m)), DZ.FEHER + (int(255 * pt),), 5, DZ.KEK)
                szoveg(d, (cx - 220 * m, cy + 185 * m), bal[1], BEBAS(int(118 * m)), DZ.FEHER + (int(255 * pt),), 7, DZ.KEK)
            px = eb(lin((tt - xi) / 0.2))
            if px > 0:
                s_ = 135 * px
                V([(-220 - s_, cy_ - s_), (-220 + s_, cy_ + s_)], 1, 20, DZ.VOROS, sd=40); V([(-220 + s_, cy_ - s_), (-220 - s_, cy_ + s_)], 1, 20, DZ.VOROS, sd=41)
            tj = tt - j
            if tj > 0:
                V([(50, -30), (100, -130), (340, -130), (390, -30)], eo(lin(tj / 0.3)), 10, sd=50)            # mobilház: tető
                V([(70, -30), (70, 110), (370, 110), (370, -30)], eo(lin((tj - 0.1) / 0.3)), 10, sd=51)      # falak
                V([(305, 110), (305, 25), (345, 25), (345, 110)], lin((tj - 0.35) / 0.15), 7, DZ.ARANY, sd=52)  # ajtó
                pt2 = eo(lin((tj - 0.3) / 0.25))
                if pt2 > 0:
                    szoveg(d, (cx + 175 * m, cy + 50 * m), jobb[0], BEBAS(int(92 * m)), DZ.FEHER + (int(255 * pt2),), 5, DZ.KEK)
                    szoveg(d, (cx + 220 * m, cy + 185 * m), jobb[1], BEBAS(int(118 * m)), DZ.ARANY + (int(255 * pt2),), 7, DZ.KEK)
                pp = eb(lin((tj - 0.75) / 0.25))
                if pp > 0: V([(300, -100), (345, -55), (430, -175)], pp, 18, DZ.ARANY, sd=53)
        elif tema == "fal_ablak":                                                      # 2026-11-18 (INTV_26_11_02): 20 cm szigetelés + 3 rétegű ablak
            sz_, ab = p.get("szig_ido", 0.3), p.get("ablak_ido", 1.5)
            pf = eo(lin(tt / 0.35))
            V([(-330, -150), (-330, 150)], pf, 12, sd=1); V([(-110, -150), (-110, 150)], pf, 12, sd=2)    # a fal két héja
            V([(-330, -150), (-110, -150)], pf, 7, sd=3); V([(-330, 150), (-110, 150)], pf, 7, sd=4)
            pz = lin((tt - sz_) / 0.6)                                                 # szigetelés: cikcakk felülről lefelé tölt
            if pz > 0:
                V([(-305 if i % 2 == 0 else -135, -135 + 18 * i) for i in range(16)], pz, 8, DZ.ARANY, sd=5)
            pm = eo(lin((tt - sz_ - 0.35) / 0.3))                                      # mérőnyíl + felirat
            if pm > 0:
                V([(-330, 190), (-110, 190)], pm, 6, sd=6)
                for x_ in (-330, -110): V([(x_, 172), (x_, 208)], pm, 6, sd=7)
                f1_, f2_ = p.get("szig_felirat", ["20 CM", "SZIGETELÉS"])
                szoveg(d, (cx - 220 * m, cy + 270 * m), f1_, BEBAS(int(120 * m)), DZ.ARANY + (int(255 * pm),), 6, DZ.KEK)
                szoveg(d, (cx - 220 * m, cy + 355 * m), f2_, BEBAS(int(62 * m)), DZ.FEHER + (int(255 * pm),), 5, DZ.KEK)
            pa = eo(lin((tt - ab) / 0.3))                                              # ablakkeret
            if pa > 0:
                V([(40, -150), (330, -150), (330, 150), (40, 150), (40, -150)], pa, 11, sd=10)
                for i in range(3):                                                     # 3 üvegréteg, egymás után beúszik felülről
                    pg = eb(lin((tt - ab - 0.15 - 0.18 * i) / 0.22))
                    if pg <= 0: continue
                    x_ = 115 + 70 * i; dy = -60 * (1 - pg)
                    V([(x_, -130 + dy), (x_, 130 + dy)], 1, 10, DZ.KREM, sd=11 + i)
                    V([(x_ + 16, -95 + dy), (x_ + 16, -50 + dy)], 1, 4, DZ.FEHER, sd=20 + i)      # csillanás
                pl = eo(lin((tt - ab - 0.65) / 0.3))
                if pl > 0:
                    f1_, f2_ = p.get("ablak_felirat", ["3 RÉTEG", "ÜVEG"])
                    szoveg(d, (cx + 185 * m, cy + 270 * m), f1_, BEBAS(int(120 * m)), DZ.ARANY + (int(255 * pl),), 6, DZ.KEK)
                    szoveg(d, (cx + 185 * m, cy + 355 * m), f2_, BEBAS(int(62 * m)), DZ.FEHER + (int(255 * pl),), 5, DZ.KEK)
        elif tema == "haz":                                                            # 2026-11-18 (INTV): hosszú, alacsony mobilház
            V([(-300, -40), (-240, -150), (240, -150), (300, -40)], eo(lin(tt / 0.35)), 11, sd=1)          # tető
            V([(-260, -40), (-260, 140), (260, 140), (260, -40)], eo(lin((tt - 0.15) / 0.35)), 11, sd=2)  # falak
            for i, (x0, x1) in enumerate(((-215, -125), (-95, -25), (90, 180))):                          # ablakok
                V([(x0, 0), (x1, 0), (x1, 65), (x0, 65), (x0, 0)], lin((tt - 0.4 - 0.08 * i) / 0.2), 7, sd=5 + i)
            V([(25, 140), (25, 15), (75, 15), (75, 140)], lin((tt - 0.6) / 0.2), 8, DZ.ARANY, sd=9)       # arany ajtó
            pp = eb(lin((tt - 0.85) / 0.25))                                                              # arany pipa a tetőn
            if pp > 0:
                V([(150, -105), (185, -70), (255, -165)], pp, 16, DZ.ARANY, sd=12)
        elif tema == "alaprajz":                                                       # 2026-11-18 (INTV_26_11_04): bruttó 60 m², felülnézet
            pk = eo(lin(tt / 0.4))                                                     # külső fal (hosszú, keskeny ház)
            V([(-310, -110), (310, -110), (310, 110), (-310, 110), (-310, -110)], pk, 12, sd=1)
            pb = eo(lin((tt - 0.3) / 0.3))                                             # két válaszfal: háló | nappali+konyha | háló
            for i, x_ in enumerate((-150, 150)):
                V([(x_, -110), (x_, 30)], pb, 8, sd=3 + i)
            for i, (x0, x1) in enumerate(((-280, -180), (180, 280), (-100, 100))):    # ágyak + étkezőasztal jelzése
                V([(x0, -80), (x1, -80), (x1, -10), (x0, -10), (x0, -80)], lin((tt - 0.5 - 0.1 * i) / 0.25), 5, DZ.KREM, sd=6 + i)
            pm = eo(lin((tt - 0.8) / 0.3))                                             # arany mérőnyíl a ház alatt
            if pm > 0:
                V([(-310, 150), (-310 + 620 * pm, 150)], 1, 7, DZ.ARANY, sd=10)
                for x_ in (-310, 310): V([(x_, 132), (x_, 168)], pm, 7, DZ.ARANY, sd=11)
            pl = eb(lin((tt - 1.0) / 0.3), 2.0)                                        # felirat: 60 m² beugrik
            if pl > 0:
                f1_, f2_ = p.get("felirat", ["60 m²", "BRUTTÓ"])
                szoveg(d, (cx, cy + 250 * m), f1_, BEBAS(int(150 * m * (0.7 + 0.3 * pl))), DZ.ARANY + (int(255 * min(1, pl * 2)),), 7, DZ.KEK)
                szoveg(d, (cx, cy + 345 * m), f2_, BEBAS(int(62 * m)), DZ.FEHER + (int(255 * min(1, pl * 2)),), 5, DZ.KEK)
        elif tema == "elkelt_haz":
            # 2026-11-26 (INTV_26_11_14, a felhasználó: „közelebbi képet az mintahaz-ról”): KITÖLTÖTT mintahaz a a márka weboldala fotói
            # alapján (lapos sötét fémtető, vízszintes deszkás barna homlokzat, fekete spaletták, középen üveg tolóajtó, fali
            # lámpák, faterasz) utánfutón; `alap_ido`-nál piros ELKELT pecsét, `indul_ido`-tól jobbra elgurul, mozgásvonalakkal
            pp = eb(lin(tt / 0.35)); s = m * (0.55 + 0.45 * pp); al = int(255 * min(1.0, tt / 0.15))
            dx = 150 * m * eo(lin((tt - p.get("indul_ido", 1.3)) / 0.8))
            def P(pts): return [(cx + dx + x * s, cy + y * s) for x, y in pts]
            def F(rgb): return tuple(rgb) + (al,)
            KV = F(DZ.KEK); vw = max(3, int(6 * s))
            d.line(P([(-300, 128), (330, 128), (395, 145)]), fill=F(DZ.ARANY), width=max(3, int(12 * s)))   # alváz + vonórúd
            for kx in (-170, -95):                                                         # kerekek
                d.ellipse(P([(kx - 32, 118), (kx + 32, 182)]), fill=F((35, 35, 42)), outline=KV, width=vw)
                d.ellipse(P([(kx - 12, 138), (kx + 12, 162)]), fill=F((170, 170, 175)))
            d.polygon(P([(-325, 92), (325, 92), (325, 116), (-325, 116)]), fill=F((196, 146, 92)), outline=KV, width=vw)  # terasz
            d.polygon(P([(-300, -52), (300, -52), (300, 92), (-300, 92)]), fill=F((158, 104, 60)), outline=KV, width=vw)  # homlokzat
            for y_ in range(-36, 92, 16): d.line(P([(-298, y_), (298, y_)]), fill=F((122, 78, 42)), width=max(1, int(3 * s)))   # deszkák
            d.polygon(P([(-335, -52), (335, -52), (312, -84), (-312, -84)]), fill=F((44, 46, 54)), outline=KV, width=vw)  # tető
            for wx in (-215, 215):                                                         # ablak + fekete spaletták
                for sx_ in (-58, 34): d.rectangle(P([(wx + sx_, -34), (wx + sx_ + 24, 44)]), fill=F((26, 26, 30)))
                d.rectangle(P([(wx - 32, -30), (wx + 32, 40)]), fill=F((206, 222, 232)), outline=F((26, 26, 30)), width=vw)
            d.rectangle(P([(-70, -40), (70, 92)]), fill=F((255, 222, 160)), outline=F((26, 26, 30)), width=max(4, int(8 * s)))  # üveg tolóajtó
            d.line(P([(0, -40), (0, 92)]), fill=F((26, 26, 30)), width=max(3, int(6 * s)))
            for lx in (-100, 100): d.ellipse(P([(lx - 9, -30), (lx + 9, -12)]), fill=F((255, 200, 80)))       # fali lámpák
            pg = lin((tt - p.get("indul_ido", 1.3)) / 1.0)
            if pg > 0:
                for k in range(3):
                    y_ = -40 + 55 * k; d.line(P([(-430 - 50 * k, y_), (-350 - 50 * k + 30 * pg, y_)]), fill=DZ.ARANY + (int(255 * min(1, pg * 3)),), width=max(3, int(8 * s)))
            pt = lin((tt - p.get("alap_ido", 0.75)) / 0.25)
            if pt > 0:                                                                     # ELKELT pecsét: nagyból ráüt, ferdén
                ps = eb(pt); fn = BEBAS(int(80 * m * (1.6 - 0.6 * ps)))   # kisebb pecsét: a ház látszódjon mellette
                pec = Image.new("RGBA", (int(330 * m), int(135 * m)), (0, 0, 0, 0)); dp = ImageDraw.Draw(pec)
                dp.rounded_rectangle((8, 8, pec.width - 8, pec.height - 8), int(14 * m), fill=(255, 255, 255, int(150 * ps)), outline=DZ.VOROS + (int(255 * ps),), width=int(8 * m))
                szoveg(dp, (pec.width / 2, pec.height / 2), p.get("pecset", "ELKELT"), fn, DZ.VOROS + (int(255 * ps),), 0, DZ.VOROS)
                pec = pec.rotate(-12, expand=True, resample=Image.BICUBIC)
                r.alpha_composite(pec, (int(cx + dx + 140 * m - pec.width / 2), int(cy + 20 * m - pec.height / 2)))
        elif tema == "szallitas":                                                      # 2026-11-26 (INTV_26_11_09): nem kell fix alap, elszállítható
            V([(-330, -10), (-280, -110), (170, -110), (220, -10)], eo(lin(tt / 0.3)), 10, sd=1)          # tető
            V([(-300, -10), (-300, 95), (190, 95), (190, -10)], eo(lin((tt - 0.1) / 0.3)), 10, sd=2)    # falak
            for i, (x0, x1) in enumerate(((-260, -180), (-140, -60), (80, 160))):                       # ablakok
                V([(x0, 15), (x1, 15), (x1, 65), (x0, 65), (x0, 15)], lin((tt - 0.3 - 0.06 * i) / 0.2), 6, sd=5 + i)
            V([(-20, 95), (-20, 5), (30, 5), (30, 95)], lin((tt - 0.45) / 0.2), 7, DZ.ARANY, sd=9)       # arany ajtó
            pa = eo(lin((tt - 0.45) / 0.3))                                            # utánfutó alváz + vonórúd + kerekek
            V([(-310, 115), (200, 115), (300, 140), (330, 140)], pa, 9, DZ.ARANY, sd=10)
            for i, kx in enumerate((-180, -95)):
                V([(kx + 34 * math.cos(a), 150 + 34 * math.sin(a)) for a in (j / 16 * 2 * math.pi for j in range(17))], pa, 8, sd=12 + i)
            pt = lin((tt - p.get("alap_ido", 0.75)) / 0.25)                             # fix alap (betontömb) + piros X
            if pt > 0:
                V([(-150, 200), (150, 200), (150, 240), (-150, 240), (-150, 200)], pt, 8, DZ.KREM, sd=20)
                px_ = eb(lin((tt - p.get("alap_ido", 0.75) - 0.2) / 0.2))
                if px_ > 0:
                    s_ = 40 * px_; V([(-s_ * 2.2, 220 - s_), (s_ * 2.2, 220 + s_)], 1, 16, DZ.VOROS, sd=21); V([(s_ * 2.2, 220 - s_), (-s_ * 2.2, 220 + s_)], 1, 16, DZ.VOROS, sd=22)
            pg = lin((tt - p.get("indul_ido", 1.3)) / 1.0)                               # elgurul: a ház jobbra halad, mozgásvonalak
            if pg > 0:
                for k in range(3):
                    y_ = -60 + 55 * k; V([(-420 - 60 * k, y_), (-360 - 60 * k + 40 * pg, y_)], min(1, pg * 3), 6, DZ.ARANY, sd=30 + k)
        elif tema == "toloajto":                                                       # 2026-11-26 (INTV_26_11_09): háromtagú tolóajtó, fényár
            V([(-300, -200), (300, -200), (300, 200), (-300, 200), (-300, -200)], eo(lin(tt / 0.35)), 11, sd=1)   # tok
            ny = eo(lin((tt - p.get("nyit_ido", 0.55)) / 0.7))                           # a 3 tag egymásra csúszik balra
            for i in range(3):
                x0 = -300 + 200 * i - ny * 200 * i; x1 = x0 + 200
                V([(x0 + 12, -188), (x1 - 12, -188), (x1 - 12, 188), (x0 + 12, 188), (x0 + 12, -188)], lin((tt - 0.25 - 0.08 * i) / 0.2), 7, sd=3 + i)
                V([(x1 - 40, -20), (x1 - 40, 20)], lin((tt - 0.4) / 0.2), 7, DZ.ARANY, sd=8 + i)          # fogantyú
            if ny > 0.15:                                                              # nap + fénysugarak a nyílásból
                pn = lin((ny - 0.15) / 0.5); sx, sy = 120, -40
                V([(sx + 55 * math.cos(a), sy + 55 * math.sin(a)) for a in (j / 20 * 2 * math.pi for j in range(21))], pn, 9, DZ.ARANY, sd=15)
                for k in range(8):
                    a = k / 8 * 2 * math.pi + 0.2 * math.sin(t * 2); r0, r1 = 80, 80 + 70 * pn
                    V([(sx + r0 * math.cos(a), sy + r0 * math.sin(a)), (sx + r1 * math.cos(a), sy + r1 * math.sin(a))], pn, 8, DZ.ARANY, sd=16 + k)
        elif tema == "eltevedes":                                                      # 2026-11-18 (INTV_26_11_05): körbe-körbe kanyargó út, kérdőjelek
            pu = lin((tt - 0.1) / 1.6); N = 60
            ut = [(-260 + 520 * s - 70 * math.sin(6 * math.pi * s), 30 + 70 * math.cos(6 * math.pi * s) - 60 * s)
                  for s in (i / (N - 1) for i in range(N))]
            n = int(N * pu)
            for i in range(0, max(0, n - 1), 2):                                       # szaggatott arany út
                V([ut[i], ut[i + 1]], 1, 9, DZ.ARANY, sd=10 + i)
            if n > 0: V([(ut[n - 1][0] - 14, ut[n - 1][1]), (ut[n - 1][0] + 14, ut[n - 1][1])], 1, 16, DZ.FEHER, sd=5)   # vándor-pont
            for k, (qx, qy, qt) in enumerate(((-200, -130, 0.45), (20, -160, 0.95), (220, -120, 1.45))):
                pq = eb(lin((tt - qt) / 0.25), 2.0)
                if pq > 0:
                    szoveg(d, (cx + qx * m, cy + qy * m), "?", BEBAS(int((120 + 30 * k) * m * pq)), (DZ.VOROS if k == 2 else DZ.FEHER) + (255,), 7, DZ.KEK)
        elif tema == "korpalya":                                                       # 2026-12-12 (K1212_13): „ugyanaddig jutsz el, mint az elmúlt három évben”
            # zárt, szaggatott arany körpálya rajtvonallal; a vándor-pont `korok`-szor körbeér, minden beérkezéskor a számláló lép
            # (1×, 2×, …); az utolsó kör piros, és `kor_vege` (tt, s) a beérkezés ideje (a kimondott szóhoz igazítva)
            N = 72; pp_ = eo(lin(tt / 0.35))
            ut = [(250 * math.cos(2 * math.pi * s - math.pi / 2), 40 + 110 * math.sin(2 * math.pi * s - math.pi / 2)) for s in (i / N for i in range(N + 1))]
            for i in range(0, int(N * pp_) - 1, 2): V([ut[i], ut[i + 1]], 1, 9, DZ.ARANY, sd=10 + i)
            V([(0, -100), (0, -40)], lin((tt - 0.25) / 0.15), 10, DZ.FEHER, sd=3)                    # rajtvonal (a pálya tetején)
            korok = int(p.get("korok", 3)); kv = float(p.get("kor_vege", 2.0)); k0 = 0.35
            fut = lin((tt - k0) / max(0.3, kv - k0)) * korok                                          # hányadik körnél tart
            if tt > k0:
                s_ = fut % 1 if fut < korok else 0.0; a = 2 * math.pi * s_ - math.pi / 2
                px, py = 250 * math.cos(a), 40 + 110 * math.sin(a)
                V([(px - 16, py), (px + 16, py)], 1, 22, DZ.VOROS if fut >= korok - 1 else DZ.FEHER, sd=5)   # vándor-pont
            kesz = min(korok, int(fut + 1e-6)) if tt > k0 else 0
            if kesz > 0:
                pk = eb(lin((tt - (k0 + (kv - k0) * kesz / korok)) / 0.22), 2.0)
                szoveg(d, (cx, cy + 40 * m), f"{kesz}×", BEBAS(int(150 * m * max(.4, pk))),
                       (DZ.VOROS if kesz >= korok else DZ.ARANY) + (255,), 7, DZ.KEK)
        elif tema == "kave":                                                           # 2026-11-21 (MZA_26_11_26): „vaksötétben kevergetni a kávéd”
            V([(-150, -60), (-135, 150), (135, 150), (150, -60)], eo(lin(tt / 0.4)), 12, sd=1)             # bögre
            V([(150, -15), (215, -10), (225, 55), (205, 95), (142, 95)], eo(lin((tt - 0.2) / 0.3)), 11, sd=2)  # fül
            pf = eo(lin((tt - 0.3) / 0.3))                                             # kávé felszíne (ellipszis)
            if pf > 0:
                V([(150 * math.cos(a), -60 + 30 * math.sin(a)) for a in (i / 24 * 2 * math.pi for i in range(25))], pf, 8, DZ.ARANY, sd=3)
            pk = lin((tt - 0.5) / 0.2)                                                 # kanál, körbe kever
            if pk > 0:
                a = (tt - 0.5) * 7.0; kx, ky = 70 * math.cos(a), -60 + 16 * math.sin(a)
                V([(kx, ky), (kx + 60, ky - 190)], pk, 10, sd=4)
            for j, ox in enumerate((-70, 0, 70)):                                      # felszálló, hullámzó gőz
                pg = lin((tt - 0.6 - 0.15 * j) / 0.4)
                if pg > 0:
                    V([(ox + 22 * math.sin(tt * 3 + j + s * 5), -110 - 150 * s) for s in (i / 9 for i in range(10))], pg, 7, DZ.KREM, sd=6 + j)
        elif tema == "hocipo":                                                         # 2026-11-28 (MZA_26_12_01): „tele volt a hócipőm”
            # barna hócsizma oldalnézetben (orral, talppal, fűzővel); hópelyhek hullanak bele, a hó a perem fölé
            # kitüremkedik, két hócsomó legurul a csizma oldalán. Időzítés: kicsordulás .8 s-tól, gurulás 1,15 s-tól.
            csizma = [(-80, -170), (-85, 150), (-90, 200), (190, 200), (196, 165), (165, 128), (62, 92), (50, -170)]
            po = eo(lin(tt / 0.4))
            if po > 0.5:                                                               # barna bőr kitöltés + vastag talp
                aa = int(255 * min(1, (po - 0.5) * 2))
                d.polygon([(cx + x * m, cy + y * m) for x, y in csizma], fill=(128, 80, 47, aa))
                d.rectangle([cx - 95 * m, cy + 200 * m, cx + 200 * m, cy + 232 * m], fill=(52, 40, 34, aa))
                for k in range(7): d.line([(cx + (-80 + 40 * k) * m, cy + 232 * m), (cx + (-68 + 40 * k) * m, cy + 214 * m)], fill=(112, 187, 205, aa), width=max(2, int(4 * m)))
            V(csizma, po, 12, sd=1)
            V([(-88, -130), (55, -130)], eo(lin((tt - 0.25) / 0.25)), 16, DZ.KREM, sd=2)          # szőrmés perem
            for k in range(4):                                                         # fűző: keresztek a csizma elején
                pl = eo(lin((tt - 0.35 - 0.06 * k) / 0.15))
                if pl > 0:
                    y0 = -80 + 45 * k
                    V([(22, y0), (52, y0 + 28)], pl, 7, DZ.ARANY, sd=3 + k); V([(52, y0), (22, y0 + 28)], pl, 7, DZ.ARANY, sd=7 + k)
            for k in range(6):                                                         # hulló pelyhek a szár fölé
                pk = lin((tt - 0.3 - 0.13 * k) / 0.45)
                if 0 < pk < 1:
                    fx, fy = -40 + 25 * ((k * 37) % 5), -330 + 200 * pk
                    for a in (0, 60, 120):
                        dx, dy = 14 * math.cos(math.radians(a)), 14 * math.sin(math.radians(a))
                        d.line([(cx + (fx - dx) * m, cy + (fy - dy) * m), (cx + (fx + dx) * m, cy + (fy + dy) * m)], fill=DZ.FEHER + (255,), width=max(2, int(5 * m)))
            pk = eb(lin((tt - 0.8) / 0.45), 2.0)                                        # a hó kitüremkedik és kicsordul a peremen
            if pk > 0:
                for (ex, ey, rx, ry) in ((-15, -175, 95, 40), (-50, -205, 55, 38), (25, -215, 60, 42), (-10, -245, 45, 34)):
                    ry2 = ry * pk; ey2 = -170 + (ey + 170) * pk
                    d.ellipse([cx + (ex - rx) * m, cy + (ey2 - ry2) * m, cx + (ex + rx) * m, cy + (ey2 + ry2) * m], fill=DZ.KREM + (255,), outline=DZ.KEK + (255,), width=max(2, int(6 * m)))
                for j, (gx, irany) in enumerate(((-105, -1), (70, 1))):
                    pg = lin((tt - 1.15 - 0.12 * j) / 0.5)
                    if pg > 0:
                        x_, y_ = gx + irany * 45 * pg, -165 + 330 * pg * pg; r_ = 24
                        d.ellipse([cx + (x_ - r_) * m, cy + (y_ - r_) * m, cx + (x_ + r_) * m, cy + (y_ + r_) * m], fill=DZ.KREM + (255,), outline=DZ.KEK + (255,), width=max(2, int(5 * m)))
        elif tema == "penzkoteg":                                                      # 2026-11-21 (MZA_26_11_25): „egy millió forintot a munkahelyem mellett”
            for k in range(5):                                                         # bankjegyek egyenként rácsúsznak a kötegre
                pk = eo(lin((tt - 0.12 * k) / 0.25))
                if pk <= 0: continue
                oy = 120 - 34 * k - (1 - pk) * 160; ox = (8 if k % 2 else -8)
                if p.get("kitolt"):                                                    # 2026-12-19 K1219_02: kitöltött bankjegy, jobban látszik
                    d.polygon([(cx + x * m, cy + y * m * lap) for x, y in ((-190 + ox, oy - 45), (190 + ox, oy - 45), (190 + ox, oy + 45), (-190 + ox, oy + 45))],
                              fill=(DZ.ARANY if k == 4 else (214, 226, 196)) + (255,))
                V([(-190 + ox, oy - 45), (190 + ox, oy - 45), (190 + ox, oy + 45), (-190 + ox, oy + 45), (-190 + ox, oy - 45)], 1, 10,
                  DZ.ARANY if k == 4 else DZ.FEHER, sd=2 + k)
                if k == 4:
                    V([(ox + 46 * math.cos(math.radians(a)), oy + 28 * math.sin(math.radians(a))) for a in range(0, 361, 20)], 1, 8, DZ.ARANY, sd=9)
            pc = eb(lin((tt - 0.8) / 0.25), 2.0)
            if pc > 0:
                szoveg(d, (cx, cy + 230 * m), p.get("felirat", "1 MILLIÓ FT"), BEBAS(int(150 * m * (0.7 + 0.3 * pc))), DZ.ARANY + (255,), 7, DZ.KEK)
        elif tema == "zseb":                                                           # 2026-11-21 (MZA_26_11_26, 3. változat, a felhasználó: „oldalra, könyvszerűen
            # nyíló pénztárca, részletesebben; a pénzen látsszon, hogy pénz: forint”). Férfi kétrét bőrtárca elölnézetben:
            # a fedőlap a bal élén (gerinc) könyvszerűen kinyílik (cos-os rövidülés + enyhe perspektíva), belül balra
            # kártyatartók kilógó kártyákkal, jobbra varrott bankjegyzseb; felülről 4 forint-bankjegy csúszik a zsebbe, majd
            # a tárca visszacsukódik, a köteg teteje kilátszik. Időzítés: `nyit` (.3), `be` (.8), `csuk` (1,55) s.
            ny, be_, cs = p.get("nyit", 0.3), p.get("be", 0.8), p.get("csuk", 1.55)
            BOR, BOR_S, BOR_V, BELES, ZSEB = (128, 80, 47), (96, 58, 34), (156, 102, 62), (176, 128, 86), (146, 100, 64)
            BJ, BJ_S = (196, 220, 178), (70, 120, 80)
            pn = eo(lin((tt - ny) / 0.45)) * (1 - eo(lin((tt - cs) / 0.4)))            # 0 = csukva, 1 = teljesen nyitva
            th = math.pi * pn; ox = 150 * pn                                           # nyitáskor középen marad
            def T(x, y): return (cx + (x + ox) * m, cy + y * m)
            def F(pts, szin, a_=255): d.polygon([T(x, y) for x, y in pts], fill=szin + (a_,))
            def W_(pts, pp, w_=11, szin=None, sd=0): V([(x + ox, y) for x, y in pts], pp, w_, szin, sd)
            def kerek(x0, y0, x1, y1, r_=20):
                pts = []
                for (qx, qy, a0) in ((x1 - r_, y0 + r_, -90), (x1 - r_, y1 - r_, 0), (x0 + r_, y1 - r_, 90), (x0 + r_, y0 + r_, 180)):
                    pts += [(qx + r_ * math.cos(math.radians(a0 + 15 * k)), qy + r_ * math.sin(math.radians(a0 + 15 * k))) for k in range(7)]
                return pts + [pts[0]]
            def varras(x0, y0, x1, y1, pp, sd):                                       # szaggatott arany varrás téglalapon
                for xa in range(int(x0), int(x1) - 14, 30):
                    for yy in (y0, y1): W_([(xa, yy), (xa + 16, yy)], pp, 4, DZ.ARANY, sd=sd + xa + 400 + int(yy))
                for ya in range(int(y0) + 14, int(y1) - 14, 30):
                    for xx in (x0, x1): W_([(xx, ya), (xx, ya + 16)], pp, 4, DZ.ARANY, sd=sd + ya + 700 + int(xx) + 200)
            def bankjegy(bx, by, sd):
                bj = [(bx, by), (bx + 270, by), (bx + 270, by + 135), (bx, by + 135), (bx, by)]
                F(bj, BJ); W_(bj, 1, 6, sd=sd)
                W_([(bx + 14, by + 14), (bx + 256, by + 14), (bx + 256, by + 121), (bx + 14, by + 121), (bx + 14, by + 14)], 1, 3, BJ_S, sd=sd + 1)
                ov = [(bx + 75 + 38 * math.cos(a), by + 67 + 48 * math.sin(a)) for a in [k * math.pi / 10 for k in range(21)]]
                F(ov, (172, 200, 156)); W_(ov, 1, 4, BJ_S, sd=sd + 2)              # portré-ovális
                fej = [(bx + 75 + 14 * math.cos(a), by + 58 + 16 * math.sin(a)) for a in [k * math.pi / 8 for k in range(17)]]
                W_(fej, 1, 4, BJ_S, sd=sd + 3)                                         # portré: fej + váll
                W_([(bx + 50, by + 104), (bx + 58, by + 84), (bx + 75, by + 77), (bx + 92, by + 84), (bx + 100, by + 104)], 1, 4, BJ_S, sd=sd + 4)
                szoveg(d, T(bx + 192, by + 56), p.get("penznem", "Ft"), DZ.PLAY(int(84 * m)), BJ_S + (255,), 2, BJ)
                szoveg(d, T(bx + 192, by + 108), p.get("cimlet", "10 000"), BEBAS(int(34 * m)), BJ_S + (255,), 2, BJ)
            pr = eo(lin(tt / 0.3))
            if pr <= 0: return r
            # 1) jobb (hátsó) lap: kívül bőr; nyitva a bélése és a bankjegyzseb
            F(kerek(-150, -100, 150, 130), BOR, int(255 * pr))
            if pn > 0.02:
                F(kerek(-142, -92, 142, 122, 16), BELES)
                W_([(-142, -92), (142, -92)], 1, 4, BOR_S, sd=5)
            W_(kerek(-150, -100, 150, 130), pr, 11, sd=1)                             # a hátlap körvonala a bankjegyek ALATT (2026-11-21:
            # a felhasználó: a becsúszó jegyek a fehér körvonal előtt menjenek)
            # 2) bankjegyek felülről a zsebbe (a zseb eleje eltakarja az alját)
            for j in range(4):
                pj = eo(lin((tt - be_ - 0.14 * j) / 0.35))
                if pj > 0: bankjegy(-135 + 6 * j, -135 - 360 * (1 - pj) + 5 * j, 10 + 10 * j)
            if pn > 0.02:
                zs = kerek(-142, -35, 142, 122, 14); F(zs, ZSEB); W_(zs, 1, 6, BOR_S, sd=6)
                varras(-128, -22, 128, 108, 1, 50)
                also = [q for q in kerek(-150, -100, 150, 130) if q[1] >= -35]          # a hátlap körvonala a zseb mellett/alatt újra
                also = sorted(also, key=lambda q: math.atan2(q[1] - 15, q[0]))
                W_(also, 1, 11, sd=11)
            # 3) a fedőlap (gerinc: x = -150): th < 90° kívül bőr, fölötte; th > 90° a belseje balra, kártyatartókkal
            xr = -150 + 300 * math.cos(th); pers = 22 * math.sin(th)                  # a szabad él magasabb (felénk billen)
            fedo = [(-150, -100), (xr, -100 - pers), (xr, 130 + pers), (-150, 130), (-150, -100)]
            if th <= math.pi / 2 + 1e-6:
                F(fedo, BOR); W_(fedo, pr, 11, sd=7)
                if abs(xr + 150) > 60:                                                # varrás + fényes él a fedőlapon
                    varras(-136, -86, xr - 14, 116, pr, 80)
                    W_([(-140, -78), (xr - 22, -78 - pers * 0.8)], pr, 4, BOR_V, sd=8)
            else:
                F(fedo, BELES); W_(fedo, 1, 11, sd=9)
                w_ = abs(xr + 150)
                if w_ > 80:
                    for k, szin in enumerate(((212, 175, 90), (70, 110, 170), (200, 200, 205))):   # kilógó kártyák + zsebek
                        ky = -70 + 62 * k
                        F([(xr + 16, ky), (-166, ky), (-166, ky + 40), (xr + 16, ky + 40)], szin)
                        F([(xr + 10, ky + 22), (-160, ky + 22), (-160, ky + 70), (xr + 10, ky + 70)], ZSEB)
                        W_([(xr + 10, ky + 22), (-160, ky + 22)], 1, 5, BOR_S, sd=30 + k)
            pl = eb(lin((tt - cs - 0.45) / 0.3), 2.0)
            if pl > 0 and p.get("felirat"):
                szoveg(d, (cx, cy + 250 * m), p["felirat"], BEBAS(int(150 * m * (0.7 + 0.3 * pl))), DZ.ARANY + (int(255 * min(1, pl * 2)),), 7, DZ.KEK)
        elif tema == "melypont":                                                       # 2026-11-21 (MZA_26_11_25): „van-e pincéje a mélypontnak, vagy elindulunk fölfelé”
            fi = p.get("fel_ido", 1.2)                                                 # lefelé lépcső a sötétbe, „?”, majd arany nyíl felfelé
            lep = [(-280, -150)]
            for i in range(5): lep += [(lep[-1][0] + 50, lep[-1][1]), (lep[-1][0] + 50, lep[-1][1] + 60)]
            V(lep, eo(lin(tt / 0.6)), 11, sd=1)
            pq = eb(lin((tt - 0.6) / 0.25), 2.0)
            if pq > 0 and tt < fi + 0.2:
                szoveg(d, (cx - 30 * m, cy + 60 * m), "?", BEBAS(int(130 * m * pq)), DZ.VOROS + (255,), 7, DZ.KEK)
            pa = eo(lin((tt - fi) / 0.35))
            if pa > 0:
                x0, y0, x1, y1 = -20, 150, 250, -190
                xe, ye = x0 + (x1 - x0) * pa, y0 + (y1 - y0) * pa
                V([(x0, y0), (xe, ye)], 1, 16, DZ.ARANY, sd=20)
                if pa > 0.6:
                    ux, uy = (x1 - x0), (y1 - y0); n_ = math.hypot(ux, uy); ux, uy = ux / n_, uy / n_
                    for e in (-1, 1):
                        a_ = math.atan2(uy, ux) + math.pi + e * math.radians(30)
                        V([(xe, ye), (xe + 75 * math.cos(a_), ye + 75 * math.sin(a_))], 1, 16, DZ.ARANY, sd=22 + e)
        elif tema == "lakokocsi":                                                      # 2026-11-18 (INTV_26_11_05): kicsi, kopott használt lakókocsi, piros X
            xi = p.get("x_ido", 1.0)
            V([(-200, -70), (170, -70), (200, -40), (200, 90), (-200, 90), (-200, -70)], eo(lin(tt / 0.35)), 11, sd=1)  # doboz
            V([(-60 + 38 * math.cos(math.radians(a)), 110 + 38 * math.sin(math.radians(a))) for a in range(0, 361, 20)],
              lin((tt - 0.25) / 0.2), 9, sd=2)                                         # kerék
            V([(200, 70), (270, 95)], lin((tt - 0.3) / 0.15), 9, sd=3)                 # vonóhorog
            V([(-160, -40), (-70, -40), (-70, 20), (-160, 20), (-160, -40)], lin((tt - 0.35) / 0.2), 6, sd=4)   # ablak
            V([(70, -40), (130, -40), (130, 90)], lin((tt - 0.4) / 0.2), 6, sd=5)     # ajtó
            V([(-10, -70), (5, -35), (-15, 0), (10, 40)], lin((tt - 0.55) / 0.2), 5, DZ.KREM, sd=6)   # repedés
            px = eb(lin((tt - xi) / 0.2))
            if px > 0:
                s_ = 140 * px
                V([(-s_, 10 - s_), (s_, 10 + s_)], 1, 20, DZ.VOROS, sd=40); V([(s_, 10 - s_), (-s_, 10 + s_)], 1, 20, DZ.VOROS, sd=41)
                szoveg(d, (cx, cy + 230 * m), p.get("x_felirat", "NEM ELÉG"), BEBAS(int(130 * m * (0.7 + 0.3 * px))), DZ.VOROS + (255,), 7, DZ.KEK)
        elif tema == "arcedula":                                                       # 2026-11-18 (INTV_26_11_05): árcédula „80 MILLIÓ”, alatta ↓ „ALATT”
            ai = p.get("alatt_ido", 0.65); f1_, f2_ = p.get("felirat", ["80 MILLIÓ", "ALATT"])
            # 2026-11-26 (INTV_26_11_09, a felhasználó: „a 13 550 000 nem fér ki a címkére”): a cédula a felirathoz szélesedik
            tw = BEBAS(150).getlength(f1_) + 120; e_ = max(0.0, tw - 440) / 2        # a szöveg + ráhagyás a lyuk előtt
            V([(-280 - e_, -110), (160 + e_, -110), (270 + e_, 0), (160 + e_, 110), (-280 - e_, 110), (-280 - e_, -110)], eo(lin(tt / 0.35)), 11, sd=1)
            V([(185 + e_ + 20 * math.cos(math.radians(a)), 20 * math.sin(math.radians(a))) for a in range(0, 361, 30)], lin((tt - 0.25) / 0.15), 6, sd=2)
            V([(205 + e_, 0), (260 + e_, -60), (330 + e_, -90)], lin((tt - 0.3) / 0.2), 5, DZ.KREM, sd=3)   # zsinór
            pt = eb(lin((tt - 0.05) / 0.25), 2.0)
            if pt > 0:
                szoveg(d, (cx - 60 * m, cy + 5 * m), f1_, BEBAS(int(150 * m * (0.75 + 0.25 * pt))), DZ.ARANY + (int(255 * min(1, pt * 2)),), 7, DZ.KEK)
            pa = eo(lin((tt - ai) / 0.25))
            if pa > 0:
                V([(-150, 150), (-150, 150 + 110 * pa)], 1, 12, DZ.FEHER, sd=20)
                if pa > 0.6: V([(-190, 215), (-150, 262), (-110, 215)], 1, 12, DZ.FEHER, sd=21)
                szoveg(d, (cx + 40 * m, cy + 215 * m), f2_, BEBAS(int(130 * m)), DZ.FEHER + (int(255 * pa),), 7, DZ.KEK)
        elif tema == "kezfogas":                                                       # 2026-11-18 (INTV_26_11_05): kézfogás + arany csillanás (profizmus, bizalom)
            u = eo(lin(tt / 0.4)); dx = 160 * (1 - u)
            for sx in (-1, 1):                                                         # két kar (zakóujj) becsúszik oldalról
                V([(sx * (360 + dx), 40), (sx * (110 + dx), -10)], u, 11, sd=1 + sx)
                V([(sx * (360 + dx), 120), (sx * (110 + dx), 70)], u, 11, sd=3 + sx)
                V([(sx * (110 + dx), -10), (sx * (110 + dx), 70)], u, 8, DZ.ARANY, sd=5 + sx)    # arany mandzsetta
            ph = eo(lin((tt - 0.35) / 0.3))
            if ph > 0:
                V([(-110 + 220 * math.cos(math.radians(a)) * 0.5 + 0, 30 + 55 * math.sin(math.radians(a))) for a in range(0, 361, 20)], ph, 10, sd=8)
                for k in range(3):                                                     # ujjak
                    V([(-40 + 35 * k, -5), (-20 + 35 * k, 25), (-40 + 35 * k, 55)], ph, 6, sd=10 + k)
            pc = lin((tt - 0.65) / 0.35)
            if pc > 0:                                                                 # csillanás-sugarak
                for k in range(8):
                    a = math.radians(k * 45 - 90); r0, r1 = 120 + 40 * pc, 170 + 70 * pc
                    V([(r0 * math.cos(a), 25 + r0 * math.sin(a) * 0.8), (r1 * math.cos(a), 25 + r1 * math.sin(a) * 0.8)], 1, 8, DZ.ARANY, sd=20 + k)
        elif tema == "kezfogas2":                                                      # 2026-11-28 (MZA_26_12_02, a felhasználó: a vonalas kézfogás „így nem éri el”, részletes kell)
            # a Windows színes emoji-betű kézfogás-ábrája (U+1F91D), bőrszínre festve, sötétkék kontúrral; beugrik, megráz, arany csillanás
            if not hasattr(self, "_kf"):
                import numpy as np
                from PIL import ImageFont, ImageFilter
                fe = (ImageFont.truetype(r"C:\Windows\Fonts\seguiemj.ttf", 400) if __import__("os").name == "nt" else ImageFont.truetype("/System/Library/Fonts/Apple Color Emoji.ttc", 160))
                im = Image.new("RGBA", (600, 520), (0, 0, 0, 0)); ImageDraw.Draw(im).text((30, 20), "🤝", font=fe, embedded_color=True)
                im = im.crop(im.getbbox()); a_ = np.array(im).astype(np.float32)
                L = a_[..., :3].mean(-1, keepdims=True) / 255; lo, hi = np.array([158, 102, 74.]), np.array([242, 198, 164.])
                a_[..., :3] = lo + (hi - lo) * np.clip((L - 0.42) / 0.45, 0, 1)
                sp = Image.fromarray(a_.astype(np.uint8)); pad = 16
                kf = Image.new("RGBA", (sp.width + 2 * pad, sp.height + 2 * pad), (0, 0, 0, 0))
                al = Image.new("L", kf.size, 0); al.paste(sp.split()[3], (pad, pad)); al = al.filter(ImageFilter.MaxFilter(17))
                kf.paste(Image.new("RGBA", kf.size, DZ.KEK + (255,)), (0, 0), al); kf.alpha_composite(sp, (pad, pad)); self._kf = kf
            sk = m * 0.95 * eb(lin(tt / 0.35), 1.6)
            if sk > 0.02:
                szog = 7 * math.sin((tt - 0.4) * 2 * math.pi * 2.4) * (1 - lin((tt - 0.4) / 0.8)) if tt > 0.4 else 0.0
                im = self._kf.resize((max(1, int(self._kf.width * sk)), max(1, int(self._kf.height * sk))), Image.LANCZOS).rotate(szog, Image.BICUBIC, expand=True)
                r.alpha_composite(im, (int(cx - im.width / 2), int(cy - im.height / 2)))
            pc = lin((tt - 0.75) / 0.35)
            if pc > 0:                                                                 # arany csillanás
                for k in range(8):
                    a = math.radians(k * 45 - 90); r0, r1 = 230 + 40 * pc, 275 + 70 * pc
                    V([(r0 * math.cos(a) * 1.15, r0 * math.sin(a) * 0.9), (r1 * math.cos(a) * 1.15, r1 * math.sin(a) * 0.9)], 1, 8, DZ.ARANY, sd=20 + k)
        elif tema == "csillagok":                                                      # 2026-11-18 (INTV_26_11_05): 5 arany csillag egymás után (profizmus, értékelés)
            n = int(p.get("db", 5)); koz = 125
            for j in range(n):
                pj = eb(lin((tt - 0.1 - j * p.get("koz", 0.12)) / 0.25), 2.0)
                if pj <= 0: continue
                ox = (j - (n - 1) / 2) * koz; R_ = 55 * pj; r_ = 23 * pj
                cs = [(ox + (R_ if k % 2 == 0 else r_) * math.cos(math.radians(-90 + k * 36)),
                       (R_ if k % 2 == 0 else r_) * math.sin(math.radians(-90 + k * 36))) for k in range(10)]
                q = _boil([(cx + x * m, cy + y * m) for x, y in cs + cs[:1]], t, 1.5, seed + 30 + j)
                d.line(q, fill=DZ.KEK + (230,), width=18, joint="curve"); d.polygon(q, fill=DZ.ARANY + (255,))
            pc = lin((tt - 0.1 - n * p.get("koz", 0.12)) / 0.3)
            if pc > 0:                                                                 # csillanások a sor fölött
                for k, (sx, sy) in enumerate(((-300, -80), (0, -100), (300, -80))):
                    V([(sx - 22 * pc, sy), (sx + 22 * pc, sy)], 1, 6, DZ.FEHER, sd=60 + k); V([(sx, sy - 22 * pc), (sx, sy + 22 * pc)], 1, 6, DZ.FEHER, sd=70 + k)
        elif tema == "agy_befer":                                                      # 2026-11-18 (INTV_26_11_06): „átrendezés után befér az ágyad”, felülnézet
            pk = eo(lin(tt / 0.4))                                                     # a kis szoba fala, ajtónyílással
            V([(-120, -170), (-260, -170), (-260, 170), (260, 170), (260, -170), (-40, -170)], pk, 12, sd=1)
            pa = lin((tt - 0.3) / 0.3)                                                 # kanapé a bal falnál
            V([(-240, 40), (-160, 40), (-160, 150), (-240, 150), (-240, 40)], pa, 8, DZ.KREM, sd=2)
            V([(-240, 60), (-215, 60), (-215, 130), (-240, 130)], pa, 6, DZ.KREM, sd=3)
            pc = eo(lin((tt - 0.55) / 0.6))                                            # az ágy kívülről a helyére csúszik
            if pc > 0:
                dx = 420 * (1 - pc)
                V([(-10 + dx, -150), (230 + dx, -150), (230 + dx, 150), (-10 + dx, 150), (-10 + dx, -150)], 1, 10, DZ.ARANY, sd=4)
                V([(10 + dx, -125), (90 + dx, -125), (90 + dx, -60), (10 + dx, -60), (10 + dx, -125)], 1, 7, DZ.FEHER, sd=5)   # párna
                V([(110 + dx, -125), (210 + dx, -125), (210 + dx, -60), (110 + dx, -60), (110 + dx, -125)], 1, 7, DZ.FEHER, sd=6)
                V([(-10 + dx, -30), (230 + dx, -30)], 1, 6, DZ.FEHER, sd=7)                                                 # paplan széle
            pn = lin((tt - 0.5) / 0.3) * (1 - lin((tt - 1.1) / 0.2))                   # mozgásnyíl, amíg csúszik
            if pn > 0: V([(420, 0), (300, 0)], pn, 8, DZ.FEHER, sd=8); V([(330, -28), (300, 0), (330, 28)], pn, 8, DZ.FEHER, sd=9)
            pp = eb(lin((tt - 1.25) / 0.25))                                           # arany pipa: befért
            if pp > 0: V([(150, 210), (190, 250), (275, 160)], pp, 16, DZ.ARANY, sd=10)
        elif tema == "homokora":                                                       # 2026-11-18 (INTV_26_11_05, 2. kör: „kidolgozottabb”): kupakos, oszlopos homokóra
            fo = p.get("fordul", 1.5)                                                  # `fordul`-nál átfordul: „3 ÉV” → „+3 ÉV”
            pf = eb(lin((tt - fo) / 0.4), 1.2); a = math.pi * pf if tt < fo + 0.4 else 0.0;   # fordulás után újra álló helyzet, friss homok
            ca, sa = math.cos(a), math.sin(a); OX = -100
            def R(pts): return [(OX + x * ca - y * sa, x * sa + y * ca) for x, y in pts]
            def M(pts): return [(cx + x * m, cy + y * m) for x, y in R(pts)]
            def F(pts, szin): d.polygon(M(pts), fill=szin)
            def bx(y): return 17 + 103 * math.sin(min(1.0, abs(y) / 175) * math.pi / 2) ** 1.6   # az üveg félszélessége y-nál
            pr = eo(lin(tt / 0.45))
            uveg = [(bx(y), y) for y in range(-200, 201, 25)]                          # kevés pont: sima, nem töredezett vonal
            if pr > 0.05:                                                              # halvány üvegkitöltés
                F([(-x, y) for x, y in uveg] + [(x, y) for x, y in reversed(uveg)], DZ.FEHER + (int(38 * pr),))
            # homok: lefolyt arány az aktuális körben
            if tt < fo: hf = lin((tt - 0.35) / max(0.3, fo - 0.45))
            elif tt < fo + 0.4: hf = 1.0
            else: hf = lin((tt - fo - 0.4) / 1.3)
            fent = 1 - hf; ARANY_ = DZ.ARANY + (255,); SOT = tuple(int(c * 0.72) for c in DZ.ARANY) + (255,)
            if fent > 0.02:                                                            # felső homok, homorú felszínnel
                yt = -14 - 170 * fent
                felszin = [(x, yt + 22 * fent * (1 - (x / bx(yt)) ** 2)) for x in [bx(yt) * (k / 8 - 1) * 1 for k in range(17)]]
                also = [(bx(y), y) for y in range(int(yt), -13, 6)]
                F(felszin + also + [(-x, y) for x, y in reversed(also)], ARANY_)
            if hf > 0.02:                                                              # alsó kupac (kúp, árnyékolt bal fele)
                yb = 198 - 120 * hf; csucs = yb - 55 * min(1, hf * 3)
                alap = [(bx(y), y) for y in range(198, int(yb), -6)]
                F([(-bx(198), 198)] + [(-x, y) for x, y in alap] + [(0, csucs)] + list(reversed(alap)), ARANY_)
                F([(-bx(198) * 0.9, 196), (-bx(yb) * 0.9, yb), (0, csucs), (0, 196)], SOT)
                if fent > 0.02 and not (fo <= tt < fo + 0.4):                         # homoksugár + peregő szemcsék
                    V(R([(0, -10), (0, csucs)]), 1, 4, DZ.ARANY, sd=6)
                    for g in range(6):
                        gy = -10 + ((tt * 420 + g * 37) % max(1, csucs + 10))
                        q = M([(4 * math.sin(g * 2.1 + tt * 9), gy)])[0]; rr = 3.2 * m
                        d.ellipse((q[0] - rr, q[1] - rr, q[0] + rr, q[1] + rr), fill=ARANY_)
            V(R([(x, y) for x, y in uveg]), pr, 7, sd=3); V(R([(-x, y) for x, y in uveg]), pr, 7, sd=4)   # üvegbúra
            pcs = lin((tt - 0.4) / 0.2)                                                # csillanás: sima, kontúr nélküli fehér ív
            if pcs > 0:
                d.line(M([(-72 + 6 * math.sin(k / 6 * math.pi), -165 + 14 * k) for k in range(7)]), fill=(255, 255, 255, int(200 * pcs)), width=int(7 * m), joint="curve")
            for k, x_ in enumerate((-150, 150)):                                       # oszlopok gombokkal
                po = lin((tt - 0.15) / 0.35)
                V(R([(x_, -205), (x_, 205)]), po, 10, DZ.KREM, sd=10 + k)
                for y_ in (-110, 0, 110):
                    if po >= 1:
                        q = M([(x_, y_)])[0]; rr = 11 * m
                        d.ellipse((q[0] - rr, q[1] - rr, q[0] + rr, q[1] + rr), fill=DZ.KREM + (255,), outline=DZ.KEK + (230,), width=4)
            for k, y_ in enumerate((-222, 222)):                                       # kupakok: sötét fa, arany szegély
                kup = [(-178, y_ - 17), (178, y_ - 17), (178, y_ + 17), (-178, y_ + 17)]
                if pr > 0.05: F(kup, DZ.KEK + (int(235 * pr),))
                V(R(kup + kup[:1]), pr, 8, DZ.ARANY, sd=20 + k)
                for q_, x_ in enumerate((-120, 0, 120)):                               # díszszögek
                    pq = M([(x_, y_)])[0]; rr = 6 * m * pr
                    d.ellipse((pq[0] - rr, pq[1] - rr, pq[0] + rr, pq[1] + rr), fill=DZ.ARANY + (255,))
            pl = eb(lin((tt - 0.3) / 0.3), 2.0)                                        # felirat jobbra
            if pl > 0:
                f1_, f2_ = p.get("felirat", ["3 ÉV", "+3 ÉV"])
                if tt < fo + 0.2:
                    szoveg(d, (cx + 210 * m, cy - 20 * m), f1_, BEBAS(int(175 * m * (0.7 + 0.3 * pl))), DZ.ARANY + (255,), 7, DZ.KEK)
                    szoveg(d, (cx + 210 * m, cy + 85 * m), p.get("alsor", ["TELEK", "ÉPÍTKEZÉS"])[0], BEBAS(int(64 * m)), DZ.FEHER + (int(255 * pl),), 5, DZ.KEK)
                else:
                    q = eb(lin((tt - fo - 0.2) / 0.25), 2.0); rz = 6 * math.sin(tt * 40) * max(0, 1 - (tt - fo - 0.2) / 0.5)
                    szoveg(d, (cx + (215 + rz) * m, cy - 20 * m), f2_, BEBAS(int(195 * m * (0.6 + 0.4 * q))), DZ.VOROS + (255,), 8, DZ.KEK)
                    szoveg(d, (cx + 215 * m, cy + 90 * m), p.get("alsor", ["TELEK", "ÉPÍTKEZÉS"])[1], BEBAS(int(64 * m)), DZ.FEHER + (int(255 * q),), 5, DZ.KEK)
        elif tema == "ajandek":                                                        # 2026-11-18 (INTV_26_11_07): kinyíló ajándékdoboz, kirepülő csillagok/hópelyhek („újdonságokkal készülünk”)
            ny = p.get("nyit", 0.55); pd_ = lin(tt / 0.45); po = eb(lin((tt - ny) / 0.3), 2.0)
            test = [(-125, -10), (125, -10), (125, 150), (-125, 150), (-125, -10)]
            if pd_ > 0.05: d.polygon([(cx + x * m, cy + y * m) for x, y in test[:4]], fill=DZ.KEK + (int(230 * pd_),))
            V(test, pd_, 11); V([(0, -10), (0, 150)], pd_, 12, DZ.ARANY, sd=3)            # doboz + függőleges szalag
            V([(-125, 70), (125, 70)], pd_, 12, DZ.ARANY, sd=4)
            fy, fs = -10 - 120 * po, -18 * po                                          # a fedél felpattan és megbillen
            ca, sa = math.cos(math.radians(fs)), math.sin(math.radians(fs))
            def FR(pts): return [(x * ca - y * sa, fy + x * sa + y * ca) for x, y in pts]
            fed = FR([(-140, -45), (140, -45), (140, 0), (-140, 0), (-140, -45)])
            if pd_ > 0.05: d.polygon([(cx + x * m, cy + y * m) for x, y in fed[:4]], fill=DZ.KEK + (int(230 * pd_),))
            V(fed, pd_, 11, sd=5); V(FR([(0, -45), (0, 0)]), pd_, 12, DZ.ARANY, sd=6)
            V(FR([(0, -45), (-55, -95), (-70, -60), (0, -45), (55, -95), (70, -60), (0, -45)]), pd_, 10, DZ.ARANY, sd=7)   # masni
            if po > 0:                                                                 # kirepülő csillagok és hópelyhek
                for k in range(9):
                    an = math.radians(-90 + (k - 4) * 19); rr = (90 + 230 * eo(lin((tt - ny) / 0.7))) * (0.75 + 0.25 * (k % 3) / 2)
                    ox, oy = rr * math.cos(an), -20 + rr * math.sin(an) * 0.75
                    if k % 2: self._hopehely(d, t, cx + ox * m, cy + oy * m, 26 * m * po, seed + 80 + k)
                    else:
                        cs = [(ox + (30 if q % 2 == 0 else 12) * po * math.cos(math.radians(-90 + q * 36)),
                               oy + (30 if q % 2 == 0 else 12) * po * math.sin(math.radians(-90 + q * 36))) for q in range(10)]
                        d.polygon([(cx + x * m, cy + y * m) for x, y in cs], fill=DZ.ARANY + (255,))
        elif tema == "kovetok":                                                        # 2026-11-18 (INTV_26_11_07): felpörgő követőszám + egyenként felpattanó fejek
            n = 11; porg = p.get("porges", 0.9); pp = eo(lin((tt - 0.05) / porg))
            ert = int(round(p.get("szam", 50000) * pp)); sz = f"{ert:,}".replace(",", " ")
            szoveg(d, (cx, cy - 70 * m), sz, BEBAS(int(170 * m)), DZ.ARANY + (255,), 8, DZ.KEK)
            for j in range(n):
                pj = eb(lin((tt - 0.1 - 0.08 * j) / 0.25), 2.0)
                if pj <= 0: continue
                ox = (j - (n - 1) / 2) * 56; oy = 70 + (8 if j % 2 else 0); k = 0.62 * pj
                V([(ox + 30 * k * math.cos(math.radians(a_)), oy - 30 * k + 30 * k * math.sin(math.radians(a_))) for a_ in range(-90, 271, 20)],
                  1, 7, DZ.ARANY if j == n // 2 else None, sd=10 + j)
                V([(ox - 42 * k, oy + 62 * k), (ox - 30 * k, oy + 18 * k), (ox + 30 * k, oy + 18 * k), (ox + 42 * k, oy + 62 * k)], 1, 7,
                  DZ.ARANY if j == n // 2 else None, sd=30 + j)
        elif tema in ("alvaz", "vontatas", "kozmu", "tv_haz", "adatlap"):              # 2026-11-26 (INTV_26_11_12): mobilház műszaki rajzai
            def kor(x0, y0, rr, pp, w_=8, szin=None, sd=0, a0=0, a1=360, n_=20):
                V([(x0 + rr * math.cos(math.radians(a0 + (a1 - a0) * j / n_)), y0 + rr * math.sin(math.radians(a0 + (a1 - a0) * j / n_))) for j in range(n_ + 1)], pp, w_, szin, sd)
            def hazacska(ox, oy, k, pp, sd):                                          # kis mobilház oldalnézetben (k: méret)
                V([(ox - 150 * k, oy - 40 * k), (ox - 120 * k, oy - 100 * k), (ox + 120 * k, oy - 100 * k), (ox + 150 * k, oy - 40 * k)], pp, 8, sd=sd)
                V([(ox - 135 * k, oy - 40 * k), (ox - 135 * k, oy + 40 * k), (ox + 135 * k, oy + 40 * k), (ox + 135 * k, oy - 40 * k)], pp, 8, sd=sd + 1)
                for i_, x_ in enumerate((-95, 45)):
                    V([(ox + x_ * k, oy - 20 * k), (ox + (x_ + 50) * k, oy - 20 * k), (ox + (x_ + 50) * k, oy + 10 * k), (ox + x_ * k, oy + 10 * k), (ox + x_ * k, oy - 20 * k)], pp, 5, sd=sd + 2 + i_)
                V([(ox - 15 * k, oy + 40 * k), (ox - 15 * k, oy - 15 * k), (ox + 15 * k, oy - 15 * k), (ox + 15 * k, oy + 40 * k)], pp, 6, DZ.ARANY, sd=sd + 5)
            if tema == "alvaz":                                                        # horganyzott létraváz, `tengely_ido`-nál 2 tengely + 4 kerék, `alap_ido`-nál betonalap + piros X
                pv = eo(lin(tt / 0.4))
                V([(-300, -70), (300, -70)], pv, 13, sd=1); V([(-300, 70), (300, 70)], pv, 13, sd=2)
                for i_, x_ in enumerate((-300, -150, 0, 150, 300)):
                    V([(x_, -70), (x_, 70)], lin((tt - 0.2 - 0.05 * i_) / 0.2), 10, sd=3 + i_)
                V([(300, -70), (390, 0), (300, 70)], lin((tt - 0.45) / 0.2), 10, sd=9); V([(390, 0), (440, 0)], lin((tt - 0.55) / 0.15), 10, DZ.ARANY, sd=10)
                fs = lin((tt - 0.4) / 0.5)
                if 0 < fs < 1:
                    xs = -340 + 680 * fs
                    V([(xs - 30, 85), (xs + 30, -85)], 1, 9, DZ.ARANY, sd=11); V([(xs + 15, 85), (xs + 55, -30)], 1, 5, DZ.ARANY, sd=12)
                ti = p.get("tengely_ido", 0.75)
                for i_, ax in enumerate((-75, 75)):
                    pt_ = eb(lin((tt - ti - 0.12 * i_) / 0.3), 2.0)
                    if pt_ <= 0: continue
                    V([(ax, -125), (ax, 125)], pt_, 11, DZ.ARANY, sd=20 + i_)
                    for yy in (-150, 150):
                        kor(ax, yy, 38 * pt_, 1, 9, sd=24 + i_ * 2 + (yy > 0)); kor(ax, yy, 12 * pt_, 1, 6, DZ.ARANY, sd=30 + i_)
                ai = p.get("alap_ido", 1.5); pa = lin((tt - ai) / 0.3)
                if pa > 0:
                    V([(-230, 215), (230, 215), (230, 275), (-230, 275), (-230, 215)], pa, 8, DZ.KREM, sd=40)
                    for i_, x_ in enumerate((-150, -50, 50, 150)): V([(x_, 215), (x_ - 25, 275)], pa, 4, DZ.KREM, sd=41 + i_)
                    px_ = eb(lin((tt - ai - 0.25) / 0.2))
                    if px_ > 0:
                        s_ = 50 * px_; V([(-s_ * 2.6, 245 - s_), (s_ * 2.6, 245 + s_)], 1, 17, DZ.VOROS, sd=46); V([(s_ * 2.6, 245 - s_), (-s_ * 2.6, 245 + s_)], 1, 17, DZ.VOROS, sd=47)
            elif tema == "vontatas":                                                   # 2. változat (2026-11-26, a felhasználó: „a daru legyen részletesebb, normálisan megcsinálva”)
                def F(pts, szin, al=255):
                    d.polygon([(cx + x * m, cy + y * m) for x, y in pts], fill=tuple(szin) + (al,))
                di = p.get("daru_ido", 1.15); pd = eo(lin((tt - di) / 0.45))
                hu = eo(lin((tt - 0.35) / (di - 0.35))) if tt < di else 1.0
                emel = 170 * eo(lin((tt - di - 0.5) / 0.6)); leng = 6 * math.sin(tt * 5) * lin((tt - di - 0.5) / 0.3)
                ox = -120 + 130 * hu; oy = 40 - emel
                V([(-470, 150), (470, 150)], eo(lin(tt / 0.3)), 6, DZ.KREM, sd=1)                             # talaj
                if pd > 0:                                                             # toronydaru: rácsos torony, fülke, gém, ellensúly, kötél, horog
                    tx0, tx1, ty0, ty1 = 285, 335, 150, -300
                    hb = ty0 + (ty1 - ty0) * pd                                        # a torony alulról felépül
                    F([(255, 150), (365, 150), (365, 128), (255, 128)], DZ.KEK, int(255 * pd))                # betontalp
                    V([(tx0, ty0), (tx0, hb)], 1, 7, sd=30); V([(tx1, ty0), (tx1, hb)], 1, 7, sd=31)
                    n_ = 9
                    for j in range(n_):
                        y_a = ty0 + (ty1 - ty0) * j / n_; y_b = ty0 + (ty1 - ty0) * (j + 1) / n_
                        if y_b < hb - 1: break
                        V([(tx0, y_a), (tx1, y_b)] if j % 2 == 0 else [(tx1, y_a), (tx0, y_b)], 1, 4, sd=32 + j)
                        V([(tx0, y_b), (tx1, y_b)], 1, 4, sd=45 + j)
                    pg = eo(lin((tt - di - 0.2) / 0.35))                               # gém + ellengém + csúcs
                    if pg > 0:
                        gx0 = 310 - 470 * pg; jy0, jy1 = -330, -300
                        V([(310, jy0), (gx0, jy0)], 1, 7, DZ.ARANY, sd=60); V([(310, jy1), (gx0, jy1)], 1, 7, DZ.ARANY, sd=61)
                        k_ = 0
                        x_ = 310
                        while x_ - 30 > gx0:
                            V([(x_, jy1), (x_ - 30, jy0), (x_ - 60, jy1)], 1, 4, DZ.ARANY, sd=62 + k_); x_ -= 60; k_ += 1
                        V([(310, jy0), (450, jy0)], pg, 7, DZ.ARANY, sd=80); V([(310, jy1), (450, jy1)], pg, 7, DZ.ARANY, sd=81)
                        F([(405, -298), (452, -298), (452, -248), (405, -248)], (60, 60, 70), int(255 * pg))        # ellensúly
                        V([(310, jy0), (310, -420)], pg, 7, sd=82)                                                  # csúcs
                        V([(310, -420), (gx0 + 40, jy0)], pg, 4, sd=83); V([(310, -420), (450, jy0)], pg, 4, sd=84)  # kikötések
                        F([(262, -298), (306, -298), (306, -252), (262, -252)], DZ.ARANY, int(255 * pg))             # fülke
                        F([(268, -292), (300, -292), (300, -272), (268, -272)], DZ.KEK, int(200 * pg))               # fülke ablak
                    pk = eo(lin((tt - di - 0.45) / 0.3))                               # macska, kötél, horog, hevederek
                    if pk > 0:
                        hx = ox + leng
                        F([(hx - 22, -300), (hx + 22, -300), (hx + 22, -285), (hx - 22, -285)], DZ.KEK, 255)
                        hy = -285 + (oy - 100 - 60 + 285) * pk
                        V([(hx - 6, -285), (hx - 6, hy)], 1, 4, sd=90); V([(hx + 6, -285), (hx + 6, hy)], 1, 4, sd=91)
                        F([(hx - 20, hy), (hx + 20, hy), (hx + 14, hy + 30), (hx - 14, hy + 30)], DZ.ARANY, 255)   # horogblokk
                        V([(hx, hy + 30), (hx, hy + 42), (hx + 10, hy + 50), (hx + 4, hy + 58)], 1, 5, DZ.ARANY, sd=92)
                        if pk >= 1:
                            for k_, ex in enumerate((-125, 125)):
                                V([(hx, hy + 50), (ox + ex, oy - 100)], 1, 4, DZ.KREM, sd=93 + k_)
                hazacska(ox + leng, oy, 1.0, eo(lin(tt / 0.35)), 2)
                for i_, kx in enumerate((-40, 40)):
                    kor(ox + leng + kx, oy + 60, 34, eo(lin((tt - 0.15) / 0.3)), 8, sd=10 + i_); kor(ox + leng + kx, oy + 60, 10, 1, 5, DZ.ARANY, sd=12 + i_)
                pv = eo(lin((tt - 0.2) / 0.25)) * (1 - eo(lin((tt - di) / 0.25)))    # vonórúd + autó (a darunál kiúszik)
                if pv > 0.02:
                    V([(ox + 135, 70), (ox + 205, 92)], pv, 10, DZ.ARANY, sd=15)
                    ax_ = ox + 290; al_ = int(255 * pv)
                    F([(ax_ - 85, 112), (ax_ - 85, 62), (ax_ - 42, 60), (ax_ - 18, 26), (ax_ + 52, 26), (ax_ + 78, 60), (ax_ + 95, 64), (ax_ + 95, 112)], DZ.ARANY, al_)
                    F([(ax_ - 10, 34), (ax_ + 45, 34), (ax_ + 64, 58), (ax_ - 30, 58)], DZ.KEK, al_)
                    for i_, kx in enumerate((-45, 55)):
                        kor(ax_ + kx, 116, 22, pv, 8, sd=18 + i_)
                    if 0 < hu < 1:
                        for k_ in range(3): V([(ox - 240 - 50 * k_, -20 + 45 * k_), (ox - 185 - 50 * k_, -20 + 45 * k_)], 1, 6, DZ.ARANY, sd=22 + k_)
            elif tema == "kozmu":                                                      # 2. változat (a felhasználó: „a bekötés így nem felismerhető”): színes ikonjelvények + feliratok, vezetékek egy arany csatlakozódobozba a ház alatt
                def F(pts, szin, al=255):
                    d.polygon([(cx + x * m, cy + y * m) for x, y in pts], fill=tuple(szin) + (al,))
                def KF(x0, y0, rr, szin, al=255):
                    d.ellipse([cx + (x0 - rr) * m, cy + (y0 - rr) * m, cx + (x0 + rr) * m, cy + (y0 + rr) * m], fill=tuple(szin) + (al,))
                idok = p.get("idok", [0.3, 0.75, 1.2]); egy = p.get("egy_ido", 1.6)
                ph = eo(lin(tt / 0.35))                                                # a ház (kitöltve) a csatlakozóval
                F([(-170, -230), (0, -330), (170, -230)], (120, 84, 52), int(255 * ph)); F([(-150, -230), (150, -230), (150, -110), (-150, -110)], (176, 128, 84), int(255 * ph))
                V([(-170, -230), (0, -330), (170, -230)], ph, 8, sd=1); V([(-150, -230), (-150, -110), (150, -110), (150, -230)], ph, 8, sd=2)
                F([(-25, -180), (25, -180), (25, -110), (-25, -110)], DZ.ARANY, int(255 * ph))
                bx, by = 0, -40
                SZ = [((70, 140, 220), "VÍZ"), ((240, 200, 40), "VILLANY"), ((120, 95, 70), "CSATORNA")]
                xs_ = (-300, 0, 300); iy = 170
                for i_, (x_, ti_) in enumerate(zip(xs_, idok)):
                    k = eb(lin((tt - ti_) / 0.28), 2.0)
                    if k <= 0: continue
                    szin, nev = SZ[i_]
                    pl = eo(lin((tt - ti_ - 0.15) / 0.35))                             # vastag színes vezeték a doboz felé
                    if pl > 0:
                        pts = [(x_, iy - 75), (x_, 60), (x_ * 0.25, 20), (bx + (i_ - 1) * 22, by + 25)]
                        q = _boil([(cx + x * m, cy + y * m) for x, y in pts], t, 1.5, seed + 70 + i_)
                        _vonal(d, q, pl, DZ.KEK + (230,), int(26 * m)); _vonal(d, q, pl, tuple(szin) + (255,), int(16 * m))
                    KF(x_, iy, 72 * k, DZ.KEK); KF(x_, iy, 64 * k, szin)
                    if i_ == 0:                                                        # vízcsepp
                        d.polygon([(cx + (x_ + 30 * k * math.cos(math.radians(a))) * m, cy + (iy + 10 * k + 30 * k * math.sin(math.radians(a))) * m) for a in range(-20, 201, 10)] + [(cx + x_ * m, cy + (iy - 42 * k) * m)], fill=(255, 255, 255, 255))
                    elif i_ == 1:                                                      # villám
                        d.polygon([(cx + (x_ + dx * k) * m, cy + (iy + dy * k) * m) for dx, dy in ((10, -45), (-22, 6), (-2, 6), (-12, 45), (22, -8), (2, -8))], fill=(255, 255, 255, 255))
                    else:                                                              # cső könyökkel + lefolyó nyíl
                        for rr_ in ((-30, -22, 30, -8), (-30, -22, -16, 30), (-30, 16, 30, 30)):
                            pass
                        F([(x_ - 34 * k, iy - 30 * k), (x_ + 34 * k, iy - 30 * k), (x_ + 34 * k, iy - 12 * k), (x_ - 16 * k, iy - 12 * k), (x_ - 16 * k, iy + 34 * k), (x_ - 34 * k, iy + 34 * k)], (255, 255, 255))
                        F([(x_ + 2 * k, iy + 2 * k), (x_ + 34 * k, iy + 2 * k), (x_ + 18 * k, iy + 30 * k)], (255, 255, 255))
                    szoveg(d, (cx + x_ * m, cy + (iy + 118) * m), nev, BEBAS(int(92 * m)), DZ.FEHER + (int(255 * min(1, k)),), 6, DZ.KEK)
                pe = eb(lin((tt - egy) / 0.3), 2.2)                                    # a közös csatlakozódoboz
                if pe > 0 or tt > idok[0]:
                    s_ = 0.6 + 0.4 * pe
                    F([(bx - 60 * s_, by - 35 * s_), (bx + 60 * s_, by - 35 * s_), (bx + 60 * s_, by + 35 * s_), (bx - 60 * s_, by + 35 * s_)], DZ.KEK)
                    F([(bx - 52 * s_, by - 27 * s_), (bx + 52 * s_, by - 27 * s_), (bx + 52 * s_, by + 27 * s_), (bx - 52 * s_, by + 27 * s_)], DZ.ARANY)
                    V([(bx, by - 35 * s_), (0, -110)], 1, 9, DZ.ARANY, sd=80)
                if pe > 0:
                    szoveg(d, (cx + bx * m, cy + by * m), "1", BEBAS(int(62 * m)), DZ.KEK + (255,), 0, DZ.KEK)
                    g = (tt - egy) % 0.7 / 0.7
                    kor(bx, by, 70 + 60 * g, 1, max(1, int(8 * (1 - g))), DZ.ARANY, sd=72)
            elif tema == "tv_haz":                                                     # 2. változat (a felhasználó: „legyen kitöltve, a képernyőn amerikai zászló”)
                def F(pts, szin, al=255):
                    d.polygon([(cx + x * m, cy + y * m) for x, y in pts], fill=tuple(szin) + (al,))
                pt_ = eo(lin(tt / 0.35)); al = int(255 * pt_)
                V([(-80, -190), (-160, -300)], lin((tt - 0.2) / 0.2), 7, sd=3); V([(-40, -190), (50, -310)], lin((tt - 0.25) / 0.2), 7, sd=4)
                F([(-295, -200), (295, -200), (295, 180), (-295, 180)], (110, 72, 40), al)                    # fa doboz
                F([(-200, 180), (-235, 238), (-215, 238), (-180, 180)], (70, 46, 26), al); F([(200, 180), (235, 238), (215, 238), (180, 180)], (70, 46, 26), al)
                F([(-260, -165), (175, -165), (175, 145), (-260, 145)], (25, 25, 32), al)                       # keret
                for i_, yy in enumerate((-95, -20)):
                    d.ellipse([cx + (235 - 22) * m, cy + (yy - 22) * m, cx + (235 + 22) * m, cy + (yy + 22) * m], fill=DZ.ARANY + (al,))
                for i_ in range(4): F([(205, 50 + 18 * i_), (265, 50 + 18 * i_), (265, 58 + 18 * i_), (205, 58 + 18 * i_)], (60, 40, 22), al)  # hangszóró-rács
                pz = eo(lin((tt - 0.3) / 0.35))                                        # a képernyő bekapcsol: zászló
                if pz > 0:
                    sx0, sx1, sy0, sy1 = -242, 157, -147, 127
                    w_ = sx1 - sx0; h_ = sy1 - sy0; sh = h_ * pz; yc = (sy0 + sy1) / 2
                    ncol = 40
                    for c_ in range(ncol):                                             # 13 csík, enyhén lobogva
                        xa = sx0 + w_ * c_ / ncol; xb = sx0 + w_ * (c_ + 1) / ncol
                        hul = 5 * math.sin(c_ / ncol * 2 * math.pi * 1.3 - tt * 6) * (c_ / ncol)
                        for r_ in range(13):
                            ya = yc - sh / 2 + sh * r_ / 13 + hul; yb = yc - sh / 2 + sh * (r_ + 1) / 13 + hul
                            F([(xa, ya), (xb + 0.6, ya), (xb + 0.6, yb), (xa, yb)], (190, 30, 45) if r_ % 2 == 0 else (245, 245, 245), 255)
                        if c_ < ncol * 0.42:
                            F([(xa, yc - sh / 2 + hul), (xb + 0.6, yc - sh / 2 + hul), (xb + 0.6, yc - sh / 2 + sh * 7 / 13 + hul), (xa, yc - sh / 2 + sh * 7 / 13 + hul)], (40, 50, 120), 255)
                    if pz > 0.9:                                                       # csillagok a kék mezőben
                        for r_ in range(5):
                            for c_ in range(6):
                                xs = sx0 + 12 + c_ * 26 + (13 if r_ % 2 else 0); ys = yc - sh / 2 + 12 + r_ * 26
                                if xs > sx0 + w_ * 0.42 - 8: continue
                                d.ellipse([cx + (xs - 4) * m, cy + (ys - 4) * m, cx + (xs + 4) * m, cy + (ys + 4) * m], fill=(255, 255, 255, 255))
                V([(-295, -200), (295, -200), (295, 180), (-295, 180), (-295, -200)], pt_, 10, sd=1)
            else:                                                                      # adatlap: csiptetős tábla, sorok íródnak, forgó arany fogaskerék
                pa = eo(lin(tt / 0.35))
                V([(-190, -230), (190, -230), (190, 250), (-190, 250), (-190, -230)], pa, 11, sd=1)
                V([(-70, -260), (70, -260), (70, -205), (-70, -205), (-70, -260)], lin((tt - 0.15) / 0.2), 9, DZ.ARANY, sd=2)
                for i_ in range(5):
                    yy = -140 + 75 * i_; pl = eo(lin((tt - 0.3 - 0.12 * i_) / 0.25))
                    if pl <= 0: continue
                    V([(-140, yy), (-110, yy)], pl, 9, DZ.ARANY, sd=10 + i_)
                    V([(-80, yy), (-80 + (220 - 50 * (i_ % 2)) * pl, yy)], 1, 6, sd=20 + i_)
                pg = eo(lin((tt - 0.6) / 0.3))
                if pg > 0:
                    gx, gy = 250, -170; ro = tt * 2.0; pts = []
                    for j in range(41):
                        a = ro + j / 40 * 2 * math.pi; rr = 70 if (j // 2) % 2 == 0 else 52
                        pts.append((gx + rr * pg * math.cos(a), gy + rr * pg * math.sin(a)))
                    V(pts, 1, 7, DZ.ARANY, sd=30); kor(gx, gy, 20 * pg, 1, 6, DZ.ARANY, sd=31)
        elif tema == "bejgli":                                                         # 2026-11-26 (INTV_26_11_13): KITÖLTÖTT mákos bejgli tálon, `szelet_ido`-tól két szelet ledől, porcukor („bejglizések közepette”)
            BAR, VBAR, KRE, MAK, TAL = (139, 84, 40), (196, 132, 70), (246, 230, 196), (52, 38, 44), (250, 248, 242)
            pb = eb(lin(tt / 0.35), 1.6); kk = m * (0.6 + 0.4 * pb)
            def P(x, y): return (cx + x * kk, cy + y * kk)
            def ell(x0, y0, rx, ry, fill, w=6):
                d.ellipse([P(x0 - rx, y0 - ry), P(x0 + rx, y0 + ry)], fill=fill + (255,), outline=DZ.KEK + (255,), width=max(2, int(w * kk)))
            def csiga(x0, y0, rx, ry, w=5):                                            # mákos töltelék: archimédeszi csigavonal
                pts = [(x0 + rx * (j / 60) * math.cos(j * 0.42), y0 + ry * (j / 60) * math.sin(j * 0.42)) for j in range(61)]
                d.line([P(x, y) for x, y in pts], fill=MAK + (255,), width=max(2, int(w * kk)), joint="curve")
            if pb <= 0: return r
            ell(0, 105, 330, 48, TAL, 7); ell(0, 98, 270, 32, (236, 230, 218), 3)    # tál
            d.rounded_rectangle([P(-250, -70), P(110, 80)], radius=int(70 * kk), fill=BAR + (255,), outline=DZ.KEK + (255,), width=max(2, int(8 * kk)))
            d.rounded_rectangle([P(-215, -55), P(80, -25)], radius=int(15 * kk), fill=VBAR + (255,))   # tojásos fényes csík
            for j, x_ in enumerate((-170, -90, -10)):                                  # repedések a tetején
                d.line([P(x_, -66), P(x_ + 18, -40), P(x_ + 6, -22)], fill=(98, 58, 28, 255), width=max(2, int(5 * kk)))
            ell(110, 5, 42, 75, KRE, 7); csiga(110, 5, 36, 66, 5)                      # vágott vége
            szi = p.get("szelet_ido", 0.55)
            for j, (sx, sy) in enumerate(((215, 30), (305, 52))):                      # két szelet ledől oldalra
                ps = eb(lin((tt - szi - 0.22 * j) / 0.3), 2.0)
                if ps <= 0: continue
                x0 = 150 + (sx - 150) * ps; y0 = 5 + (sy - 5) * ps
                rx = 42 + (62 - 42) * ps
                d.ellipse([P(x0 - rx - 10, y0 - 66), P(x0 + rx - 10, y0 + 66)], fill=BAR + (255,), outline=DZ.KEK + (255,), width=max(2, int(6 * kk)))
                ell(x0, y0, rx, 66, KRE, 6); csiga(x0, y0, rx - 6, 58, 5)
            pc = lin((tt - 0.3) / 0.5)                                                  # porcukor
            for j in range(26):
                if j / 26 > pc: break
                x_ = -230 + (j * 137) % 330; y_ = -72 + ((j * 53) % 22) - 4
                rr = (5 + j % 3) * kk; q = P(x_, y_); d.ellipse([q[0] - rr, q[1] - rr, q[0] + rr, q[1] + rr], fill=(255, 255, 255, 235))
        elif tema == "agy":                                                            # 2026-12-05 (MZB_26_12_10): „az agynak szüksége van egy DHA nevű omega-3 zsírsavra”
            # KITÖLTÖTT agy oldalnézetben (rózsaszín lebenyek, tekervények, kisagy, agytörzs); `csepp_ido`-nál egy arany,
            # „DHA” feliratú csepp hull bele, az agy arany fényben felragyog, szikrák; `felirat_ido`-tól alatta `felirat` (OMEGA-3).
            ci, fi = p.get("csepp_ido", 0.55), p.get("felirat_ido", 1.3)
            RO, SRO, VRO = (238, 168, 178), (196, 112, 128), (250, 206, 212)
            pb = eb(lin(tt / 0.35), 1.6); kk = m * (0.6 + 0.4 * pb)
            if pb <= 0: return r
            def P(x, y): return (cx + x * kk, cy + y * kk)
            fel = lin((tt - ci - 0.25) / 0.25) * (1 - 0.5 * lin((tt - ci - 1.0) / 0.8))   # becsapódás utáni ragyogás
            if fel > 0:
                for g_ in range(5, 0, -1):
                    rr = 1 + 0.05 * g_
                    d.ellipse([P(-215 * rr, -150 * rr - 10), P(215 * rr, 130 * rr - 10)], fill=DZ.ARANY + (int(26 * fel),))
            d.polygon([P(10, 40), P(80, 40), P(95, 190), P(45, 195)], fill=SRO + (255,), outline=DZ.KEK + (255,), width=max(2, int(6 * kk)))   # agytörzs
            d.ellipse([P(50, 30), P(205, 140)], fill=SRO + (255,), outline=DZ.KEK + (255,), width=max(2, int(7 * kk)))   # kisagy
            for j in range(4): d.arc([P(65, 45 + j * 18), P(195, 100 + j * 18)], 200, 340, fill=DZ.KEK + (170,), width=max(2, int(4 * kk)))
            kont = [(-215 + 0, -10), (-205, -80), (-160, -140), (-80, -175), (10, -178), (100, -160), (170, -115), (210, -40),
                    (205, 30), (165, 70), (90, 85), (20, 110), (-60, 118), (-140, 100), (-195, 60)]
            kp = [P(*q) for q in kont]
            d.polygon(kp, fill=RO + (255,)); d.line(kp + kp[:1], fill=DZ.KEK + (255,), width=max(2, int(9 * kk)), joint="curve")
            pg = lin((tt - 0.15) / 0.5)                                                # sima, kanyargó tekervények
            def kanyar(x0, y0, x1, y1, amp, n):
                return [P(x0 + (x1 - x0) * i / 40, y0 + (y1 - y0) * i / 40 + amp * math.sin(i / 40 * n * math.pi)) for i in range(41)]
            tek = [kanyar(-180, -60, -40, -140, 22, 3), kanyar(-185, 10, -20, -60, 24, 4), kanyar(-150, 70, 30, 20, 20, 4),
                   kanyar(-20, -140, 150, -100, 22, 3), kanyar(10, -60, 185, -30, 24, 4), kanyar(40, 20, 160, 40, 18, 3)]
            for j, q in enumerate(tek):
                if pg > j / len(tek): d.line(q, fill=SRO + (255,), width=max(2, int(10 * kk)), joint="curve")
            d.line([P(-30, -175), P(-15, -120), P(-35, -60), P(-10, 0), P(-25, 60)], fill=DZ.KEK + (200,), width=max(2, int(7 * kk)), joint="curve")   # barázda
            d.ellipse([P(-130, -125), P(-70, -100)], fill=VRO + (220,))                # csillanás
            pc = lin((tt - ci) / 0.3)                                                  # arany DHA-csepp hull bele
            if 0 < pc < 1 or (pc >= 1 and tt < ci + 0.42):
                yc = -330 + 250 * eo(pc) if pc < 1 else -80
                sz_ = 1 if pc < 1 else max(0.0, 1 - (tt - ci - 0.3) / 0.12)
                if sz_ > 0:
                    rr = 95 * sz_
                    d.polygon([P(0, yc - rr * 1.9), P(rr * 0.75, yc - rr * 0.55), P(-rr * 0.75, yc - rr * 0.55)], fill=DZ.ARANY + (255,))
                    d.ellipse([P(-rr, yc - rr), P(rr, yc + rr)], fill=DZ.ARANY + (255,), outline=DZ.KEK + (255,), width=max(2, int(7 * kk)))
                    szoveg(d, P(0, yc + 6), "DHA", BEBAS(max(10, int(100 * kk * sz_))), DZ.KEK + (255,))
            if fel > 0:                                                                # arany körvonal + szikrák
                for (x0, y0, x1, y1) in ((-215, -150, 60, 90), (-60, -170, 210, 70)):
                    d.arc([P(x0, y0), P(x1, y1)], 190, 350, fill=DZ.ARANY + (int(255 * fel),), width=max(2, int(9 * kk)))
                for j in range(8):
                    a_ = math.radians(j * 45 + 20); rr0 = 250 + 60 * lin((tt - ci - 0.3) / 0.5)
                    x_, y_ = rr0 * math.cos(a_), -20 + rr0 * 0.8 * math.sin(a_)
                    V([(x_ * 0.9 / kk * kk, y_ * 0.9), (x_, y_)], 1, 7, DZ.ARANY, sd=60 + j) if lin((tt - ci - 0.3) / 0.5) < 1 else None
            pf = eb(lin((tt - fi) / 0.25), 2.0)
            if pf > 0 and p.get("felirat", "OMEGA-3"):
                szoveg(d, P(0, 260), p.get("felirat", "OMEGA-3"), BEBAS(int(130 * m * (0.75 + 0.25 * pf))), DZ.ARANY + (int(255 * min(1, pf * 2)),), 7, DZ.KEK)
        elif tema == "hal":                                                            # 2026-12-05 (MZB_26_12_10): „mélytengerit… nem halrudacskát”
            # KITÖLTÖTT mélytengeri hal (lazac: ezüstös-rózsaszín test, sötét hát, pettyek, uszonyok, farok), lassan úszik,
            # buborékok; `rud_ido`-nál alatta becsúszik egy panírozott halrudacska, és piros X csapódik rá.
            ri = p.get("rud_ido", 1.8)
            pb = eb(lin(tt / 0.35), 1.6); kk = m * (0.6 + 0.4 * pb)
            if pb <= 0: return r
            ux = 14 * math.sin(tt * 2.2); uy = 8 * math.sin(tt * 3.1)
            def P(x, y): return (cx + (x + ux) * kk, cy + (y + uy - 40) * kk)
            hull = 0.10 * math.sin(tt * 6)                                              # a farok csapkod
            HAT, OLD, HAS, USZ = (70, 92, 120), (226, 150, 132), (240, 214, 206), (205, 120, 104)
            d.polygon([P(175, 0), P(285, -85 + 40 * hull * 10), P(260, 0), P(285, 85 + 40 * hull * 10)], fill=USZ + (255,), outline=DZ.KEK + (255,), width=max(2, int(7 * kk)))  # farok
            d.polygon([P(-40, -78), P(30, -140), P(85, -72)], fill=USZ + (255,), outline=DZ.KEK + (255,), width=max(2, int(6 * kk)))   # hátúszó
            d.polygon([P(-10, 70), P(30, 120), P(60, 66)], fill=USZ + (255,), outline=DZ.KEK + (255,), width=max(2, int(6 * kk)))     # hasúszó
            test = [((-230 + 410 * j / 40), 0) for j in range(41)]
            felso = [(x, -88 * math.sin(math.pi * (j / 40) ** 0.8)) for j, (x, _) in enumerate(test)]
            also = [(x, 78 * math.sin(math.pi * (j / 40) ** 0.8)) for j, (x, _) in enumerate(test)]
            d.polygon([P(x, y) for x, y in felso + also[::-1]], fill=OLD + (255,))
            d.polygon([P(x, y) for x, y in felso + [(x, y * 0.25) for x, y in felso[::-1]]], fill=HAT + (255,))     # sötét hát
            d.polygon([P(x, y) for x, y in [(x, y * 0.35) for x, y in also] + also[::-1]], fill=HAS + (255,))      # világos has
            d.line([P(x, y) for x, y in felso + also[::-1] + felso[:1]], fill=DZ.KEK + (255,), width=max(2, int(8 * kk)), joint="curve")
            for j in range(9):                                                         # pettyek a háton
                x_, y_ = -120 + j * 32, -45 + (j % 2) * 14; rr = 5 * kk; q = P(x_, y_)
                d.ellipse([q[0] - rr, q[1] - rr, q[0] + rr, q[1] + rr], fill=(40, 52, 74, 255))
            d.arc([P(-175, -55), P(-95, 55)], 290, 70, fill=DZ.KEK + (255,), width=max(2, int(6 * kk)))          # kopoltyú
            q = P(-185, -18); rr = 17 * kk; d.ellipse([q[0] - rr, q[1] - rr, q[0] + rr, q[1] + rr], fill=(255, 255, 255, 255), outline=DZ.KEK + (255,), width=max(2, int(4 * kk)))
            rr2 = 8 * kk; d.ellipse([q[0] - rr2 + 3, q[1] - rr2, q[0] + rr2 + 3, q[1] + rr2], fill=DZ.KEK + (255,))
            d.line([P(-150, 18), P(-80, 10)], fill=(255, 255, 255, 150), width=max(2, int(5 * kk)))            # csillanás
            for j in range(4):                                                         # buborékok
                ph = (tt * 0.9 + j * 0.27) % 1.0
                bx_, by_ = -250 - 30 * j + 15 * math.sin(tt * 4 + j), -40 - 260 * ph; rr = (10 + 4 * j) * kk
                q = P(bx_, by_); d.ellipse([q[0] - rr, q[1] - rr, q[0] + rr, q[1] + rr], outline=(255, 255, 255, int(230 * (1 - ph))), width=max(2, int(4 * kk)))
            prd = eb(lin((tt - ri) / 0.25), 1.8)                                       # halrudacska + piros X
            if prd > 0:
                rx_, ry_ = 40 + 160 * (1 - prd), 210
                q0, q1 = (cx + (rx_ - 150) * m, cy + (ry_ - 42) * m), (cx + (rx_ + 150) * m, cy + (ry_ + 42) * m)
                d.rounded_rectangle([q0, q1], radius=int(30 * m), fill=(214, 150, 66, 255), outline=DZ.KEK + (255,), width=max(2, int(7 * m)))
                for j in range(22):                                                    # panír-morzsák
                    x_ = q0[0] + 20 * m + (j * 97) % int(260 * m); y_ = q0[1] + 14 * m + (j * 41) % int(56 * m); rr = (4 + j % 3) * m
                    d.ellipse([x_ - rr, y_ - rr, x_ + rr, y_ + rr], fill=(170, 104, 36, 255))
                px = eb(lin((tt - ri - 0.3) / 0.2))
                if px > 0:
                    s_ = 120 * px; mx, my = rx_, ry_
                    V([(mx - s_, my - s_ * 0.8 - 40), (mx + s_, my + s_ * 0.8 - 40)], 1, 20, DZ.VOROS, sd=40)
                    V([(mx + s_, my - s_ * 0.8 - 40), (mx - s_, my + s_ * 0.8 - 40)], 1, 20, DZ.VOROS, sd=41)
        elif tema == "lejto":                                                          # 2026-12-12 (K1212_11): „nem lesz annyira radikális a változás”
            # balra meredek szakadék (hirtelen, radikális) `x_ido`-nál piros X; jobbra szelíd, arany lejtő, rajta lefelé ballagó pont + arany pipa
            xi = p.get("x_ido", 0.55)
            V([(-330, -120), (-200, -120), (-195, 150), (-60, 150)], eo(lin(tt / 0.35)), 11, sd=1)        # szakadék
            lej = [(40 + 29 * i, -120 + 27 * i) for i in range(11)]                                          # szelíd lejtő
            n = int(len(lej) * lin((tt - 0.2) / 0.45))
            for i in range(0, max(0, n - 1), 2): V([lej[i], lej[i + 1]], 1, 11, DZ.ARANY, sd=10 + i)
            pp_ = lin((tt - 0.65) / 0.7)
            if pp_ > 0:
                bx, by = 40 + 290 * pp_, -120 + 270 * pp_ - 30; rr = 22
                d.ellipse([cx + (bx - rr) * m, cy + (by - rr) * m, cx + (bx + rr) * m, cy + (by + rr) * m], fill=DZ.ARANY + (255,), outline=DZ.KEK + (255,), width=max(2, int(6 * m)))
            px = eb(lin((tt - xi) / 0.2))
            if px > 0:
                s_ = 60 * px; hx, hy = -195, 10
                V([(hx - s_, hy - s_), (hx + s_, hy + s_)], 1, 18, DZ.VOROS, sd=40); V([(hx + s_, hy - s_), (hx - s_, hy + s_)], 1, 18, DZ.VOROS, sd=41)
            pk = lin((tt - 1.2) / 0.25)
            if pk > 0: V([(250, -60), (285, -25), (350, -110)], pk, 14, DZ.ARANY, sd=50)
        elif tema == "szamologep":                                                     # 2026-12-12 (K1212_05): „nem szeretsz kalóriát számolni”
            # KITÖLTÖTT zsebszámológép: a kijelzőn kcal-szám pörög (`tol` -> `ig`), a gombok egyenként lenyomódnak; `x_ido`-nál piros X
            xi = p.get("x_ido", 0.5)
            pb = eb(lin(tt / 0.3), 1.8); kk = m * (0.6 + 0.4 * pb)
            if pb <= 0: return r
            def P(x, y): return (cx + x * kk, cy + y * kk)
            KONT = DZ.KEK + (255,); w_ = max(2, int(7 * kk))
            d.rounded_rectangle([P(-150, -200), P(150, 200)], radius=int(34 * kk), fill=(70, 78, 96, 255), outline=KONT, width=w_)
            d.rounded_rectangle([P(-128, -180), P(128, 182)], radius=int(24 * kk), fill=(92, 101, 122, 255))
            d.rounded_rectangle([P(-112, -160), P(112, -78)], radius=int(12 * kk), fill=(186, 214, 168, 255), outline=KONT, width=max(2, int(5 * kk)))
            tol, ig = p.get("tol", 1250), p.get("ig", 1840)
            szam = int(tol + (ig - tol) * eo(lin((tt - 0.1) / max(0.2, xi - 0.1))))
            f_ = DZ.BEBAS(max(12, int(56 * kk))); d.text(P(0, -117), f"{szam} KCAL", font=f_, fill=(34, 52, 40, 255), anchor="mm")
            lenyom = int(tt * 9) % 16
            for j in range(4):
                for i in range(4):
                    x0, y0 = -112 + i * 58, -56 + j * 56
                    szin = (232, 120, 60) if i == 3 else (238, 236, 228)
                    dy = 4 if (j * 4 + i) == lenyom and tt < xi else 0
                    d.rounded_rectangle([P(x0, y0 + dy), P(x0 + 46, y0 + 42 + dy)], radius=int(9 * kk), fill=szin + (255,), outline=KONT, width=max(2, int(4 * kk)))
            px = eb(lin((tt - xi) / 0.2))
            if px > 0:
                s_ = 170 * px
                V([(-s_, -s_), (s_, s_)], 1, 22, DZ.VOROS, sd=40); V([(s_, -s_), (-s_, s_)], 1, 22, DZ.VOROS, sd=41)
        elif tema == "pirula":                                                         # 2026-12-05 (MZB_26_12_10): „mielőtt begyógyszereznénk a gyereket”
            # KITÖLTÖTT kapszula (fél piros, fél fehér) ferdén + két kerek tabletta + bliszter-sor; `x_ido`-nál piros X („előbb a természetes”)
            xi = p.get("x_ido", 0.7)
            pb = eb(lin(tt / 0.3), 1.8); kk = m * (0.6 + 0.4 * pb)
            if pb <= 0: return r
            def P(x, y): return (cx + x * kk, cy + y * kk)
            a_ = math.radians(-30); ca, sa = math.cos(a_), math.sin(a_)
            def R(x, y): return P(-40 + x * ca - y * sa, -10 + x * sa + y * ca)
            for fel, szin in ((-1, (200, 50, 60)), (1, (250, 248, 242))):              # kapszula két fele
                pts = [R(fel * x_, y_) for x_, y_ in [(0, -62)] + [(150 + 62 * math.cos(math.radians(t_)), 62 * math.sin(math.radians(t_))) for t_ in range(-90, 91, 15)] + [(0, 62)]]
                d.polygon(pts, fill=szin + (255,), outline=DZ.KEK + (255,), width=max(2, int(8 * kk)))
            d.line([R(-120, -30), R(-40, -40)], fill=(255, 255, 255, 170), width=max(2, int(8 * kk)))
            for j, (tx, ty) in enumerate(((150, 110), (240, 30))):                      # tabletták
                pj = eb(lin((tt - 0.15 - 0.12 * j) / 0.25), 2.0)
                if pj <= 0: continue
                rr = 55 * pj; q0, q1 = P(tx - rr, ty - rr * 0.9), P(tx + rr, ty + rr * 0.9)
                d.ellipse([q0, q1], fill=(226, 242, 246, 255), outline=DZ.KEK + (255,), width=max(2, int(7 * kk)))
                d.line([P(tx - rr * 0.6, ty), P(tx + rr * 0.6, ty)], fill=(190, 182, 168, 255), width=max(2, int(6 * kk)))
            px = eb(lin((tt - xi) / 0.2))
            if px > 0:
                s_ = 190 * px
                V([(-s_, 10 - s_ * 0.8), (s_, 10 + s_ * 0.8)], 1, 22, DZ.VOROS, sd=40); V([(s_, 10 - s_ * 0.8), (-s_, 10 + s_ * 0.8)], 1, 22, DZ.VOROS, sd=41)
        elif tema == "mutogatas":                                                      # 2026-12-19 (K1219_08): „mindenki azt mondja, hogy ez a te hibád”
            # 4 KIDOLGOZOTT, kitöltött kéz (más-más ruhaujj = más-más ember) egymás után becsúszik, mutatóujjal a fejre (TX, TY) bök.
            # 2026-12-19 újrarajzolva („legyenek jobban megrajzolva”): ízületes mutatóujj körömmel, ökölbe zárt 3 ujj ujjpercekkel,
            # körmös hüvelyk, bőr-gradiens, vastag sötét kontúr + vékony belső vonalak, mandzsettás, ráncos ruhaujj, lágy vetett árnyék.
            # A kéz egyszer, kanonikus helyzetben (hegy = helyi (0,0), +x felé; hüvelyk a -y oldalon) rajzolódik 2x élsimítással,
            # tárolódik; képkockánként csak forgatás + árnyék. Balra mutató kéznél tükrözött kép, így a hüvelyk mindig felül van.
            import numpy as np
            from PIL import ImageFilter
            ujjak = p.get("ujjak", [(77, 31, 73), (128, 128, 138), (64, 86, 150), (150, 62, 62)])
            TX, TY, R_ = 0, 250, 205; ko = p.get("koz", 0.13); szogek = (-150, -115, -65, -30)
            if p.get("oldalt"):                                                        # nagytotál: a kezek a fej MELLETT, két oldalról (y = a fej közepe)
                TY, R_, szogek = 0, 230, (-162, 162, -18, 18)
            sc = 0.78; S = sc * m; KX, FEL = -235, 300                                 # a kanonikus négyzet közepe (helyi x) és fél oldala
            BARNA = (150, 92, 70, 255)
            def lagy(pts, n=3):                                                        # Chaikin-simítás zárt sokszögre
                for _ in range(n):
                    q = []
                    for i in range(len(pts)):
                        (x0, y0), (x1, y1) = pts[i], pts[(i + 1) % len(pts)]
                        q += [(0.75 * x0 + 0.25 * x1, 0.75 * y0 + 0.25 * y1), (0.25 * x0 + 0.75 * x1, 0.25 * y0 + 0.75 * y1)]
                    pts = q
                return pts
            def kez_kep(szin):
                SS = 2; k_ = S * SS; N = max(8, int(2 * FEL * k_))
                Q = lambda pts: [((x - KX + FEL) * k_, (y + FEL) * k_) for x, y in pts]
                def grad(c0, c1, y0, y1):                                              # függőleges színátmenet (helyi y0 -> y1)
                    yy = np.clip(((np.arange(N) / k_ - FEL) - y0) / (y1 - y0), 0, 1)[:, None]
                    g = np.array(c0, float)[None, :] * (1 - yy) + np.array(c1, float)[None, :] * yy
                    g = np.repeat(g[:, None, :], N, axis=1).astype(np.uint8)
                    return Image.fromarray(np.dstack([g, np.full((N, N), 255, np.uint8)]), "RGBA")
                kev = lambda c, f, h=(255, 255, 255): tuple(int(c[i] + (h[i] - c[i]) * f) for i in range(3))
                BORG = grad((252, 220, 190), (214, 156, 120), -55, 90)
                UJJG = grad(kev(szin, 0.22), kev(szin, 0.35, (0, 0, 0)), -90, 115)
                MANG = grad(kev(szin, 0.45), kev(szin, 0.05), -70, 100)
                KOROM = grad((255, 236, 228), (238, 190, 178), -20, -2)
                img = Image.new("RGBA", (N, N), (0, 0, 0, 0)); dd = ImageDraw.Draw(img)
                ujj_ = lagy([(-262, -64), (-340, -76), (-490, -94), (-490, 120), (-340, 106), (-262, 96)], 2)
                mand = lagy([(-274, -68), (-228, -62), (-228, 94), (-274, 100)], 2)
                csuk = [(-242, -36), (-196, -42), (-196, 74), (-242, 78)]
                mut = lagy([(-165, -26), (-62, -22), (-16, -19), (-3, -13), (2, -4), (-2, 5), (-13, 9), (-62, 11), (-165, 16)], 3)
                okol = lagy([(-218, -46), (-150, -42), (-108, -32), (-94, 8), (-98, 72), (-128, 94), (-200, 90), (-226, 40)], 3)
                hajl = [lagy([(-182, y0), (xe - 9, y0), (xe, y0 + 7), (xe, y1 - 7), (xe - 9, y1), (-182, y1)], 3)
                        for y0, y1, xe in ((6, 35, -90), (33, 60, -94), (58, 84, -103))]
                huv = lagy([(-214, -34), (-160, -54), (-122, -56), (-102, -48), (-98, -37), (-108, -27), (-150, -24), (-204, -16)], 3)
                alakok = [(ujj_, UJJG), (csuk, BORG), (mand, MANG), (mut, BORG), (okol, BORG)] + [(h, BORG) for h in hajl] + [(huv, BORG)]
                for pts, _ in alakok:                                                  # 1. menet: vastag sötét külső kontúr
                    q = Q(pts); dd.polygon(q, fill=DZ.KEK + (255,)); dd.line(q + q[:1], fill=DZ.KEK + (255,), width=int(13 * k_), joint="curve")
                for pts, g in alakok:                                                  # 2. menet: gradiens kitöltés + vékony belső vonal
                    q = Q(pts); mk = Image.new("L", (N, N), 0); ImageDraw.Draw(mk).polygon(q, fill=255); img.paste(g, (0, 0), mk)
                    dd.line(q + q[:1], fill=(kev(szin, 0.5, (0, 0, 0)) + (255,)) if g is UJJG or g is MANG else BARNA, width=max(2, int(3.2 * k_)), joint="curve")
                L = lambda pts, sz=BARNA, w=3.2: dd.line(Q(pts), fill=sz, width=max(2, int(w * k_)), joint="curve")
                rnc = kev(szin, 0.45, (0, 0, 0)) + (255,)
                for x_ in (-322, -398):                                                # ruhaujj ráncai
                    L([(x_ + 8, -66), (x_ - 4, -30), (x_ + 3, 6)], rnc, 4.2); L([(x_ - 10, 44), (x_ - 2, 86)], rnc, 3.6)
                L([(-251, -60), (-251, 92)], kev(szin, 0.15, (0, 0, 0)) + (255,), 2.4)     # mandzsetta varrása
                gx, gy, gr = -242, 72, 7                                               # arany gomb
                dd.ellipse(Q([(gx - gr, gy - gr), (gx + gr, gy + gr)]), fill=DZ.ARANY + (255,), outline=DZ.KEK + (255,), width=max(2, int(2.4 * k_)))
                for x_ in (-96, -50):                                                  # mutatóujj ízületi ráncai (2 hajlat)
                    L([(x_ - 6, 10), (x_, 4), (x_ + 4, -1)]); L([(x_ + 6, 9), (x_ + 9, 4)], BARNA, 2.4); L([(x_ - 3, -21), (x_ + 1, -16)], BARNA, 2.4)
                for (y0, y1, xe) in ((6, 35, -90), (33, 60, -94), (58, 84, -103)):      # behajlított ujjak ujjpercei
                    L([(-140, y0 + 5), (-136, (y0 + y1) / 2), (-140, y1 - 5)]); L([(xe - 14, y0 + 9), (xe - 10, y1 - 9)], BARNA, 2.4)
                L([(-200, -4), (-176, 2), (-160, -2)], BARNA, 2.6)                     # kézhát-ín / ököl redő
                L([(-152, -50), (-147, -38), (-150, -28)])                             # hüvelyk ízülete
                L([(-206, -17), (-150, -23), (-108, -27)], DZ.KEK + (255,), 5.5)       # bírálat: a hüvelyk sötét éllel elválik az ökölről
                for pts in (lagy([(-31, -19), (-10, -18), (-3, -12), (-6, -6), (-31, -7)], 2),       # köröm a mutatóujj hegyén
                            lagy([(-130, -57), (-108, -53), (-101, -44), (-110, -39), (-130, -42)], 2)):  # köröm a hüvelyken
                    q = Q(pts); mk = Image.new("L", (N, N), 0); ImageDraw.Draw(mk).polygon(q, fill=255); img.paste(KOROM, (0, 0), mk)
                    dd.line(q + q[:1], fill=DZ.KEK + (255,), width=max(2, int(3.6 * k_)), joint="curve")   # bírálat: erősebb körömkontúr
                L([(-26, -15), (-12, -14)], (255, 255, 255, 220), 2.2); L([(-125, -52), (-112, -50)], (255, 255, 255, 220), 2.2)
                L([(-150, -20), (-60, -17), (-22, -16)], (255, 236, 214, 150), 3)      # fényél a mutatóujj tetején
                img = img.resize((N // SS, N // SS), Image.LANCZOS)
                return img                                                             # bírálat: a ruhaujj vége éles kontúrú (nincs elfogyó szél)
            tar = self.__dict__.setdefault("_kez_tar", {})
            def ra(im, x, y):                                                          # alpha_composite a képen kívülre lógás levágásával
                x, y = int(round(x)), int(round(y)); x0, y0 = max(0, -x), max(0, -y)
                x1, y1 = min(im.width, W - x), min(im.height, H - y)
                if x1 > x0 and y1 > y0: r.alpha_composite(im, (x + x0, y + y0), (x0, y0, x1, y1))
            for k, a in enumerate(szogek):
                pk = eb(lin((tt - 0.05 - ko * k) / 0.25), 1.6)
                if pk <= 0: continue
                ar = math.radians(a); bx, by = TX + R_ * math.cos(ar), TY + R_ * math.sin(ar)
                ty_ = TY - (90 if p.get("oldalt") and math.sin(ar) > 0 else 0)          # bírálat: oldalt az alsó kezek is a fejre (ne a mellkasra) bökjenek
                dl = math.hypot(TX - bx, ty_ - by) or 1; ux, uy = (TX - bx) / dl, (ty_ - by) / dl   # a kéz iránya: a cél felé
                bok = 12 * max(0.0, math.sin((tt - 0.4 - ko * k) * 11)) if tt > 0.4 + ko * k else 0
                hx = bx - ux * (170 * (1 - pk) - bok); hy = by - uy * (170 * (1 - pk) - bok)
                fl = 1 if ux >= 0 else -1                                              # balra mutató kéz: tükrözve, a hüvelyk így is felül
                kulcs = (k % len(ujjak), a, round(S, 4))                               # a szög kezenként állandó: a forgatott kép + árnyék is tárolható
                if kulcs not in tar:
                    kp = tar.get((kulcs[0], S)) or kez_kep(tuple(ujjak[kulcs[0]])); tar[(kulcs[0], S)] = kp
                    ki_ = (kp if fl > 0 else kp.transpose(Image.FLIP_TOP_BOTTOM)).rotate(math.degrees(math.atan2(-uy, ux)), resample=Image.BICUBIC)  # PIL: óramutatóval ellentétes; +x -> (ux, uy)
                    sh = Image.new("RGBA", ki_.size, (12, 16, 30, 0))
                    sh.putalpha(ki_.getchannel("A").filter(ImageFilter.GaussianBlur(max(1, 8 * m))).point(lambda v: v * 95 // 255))
                    tar[kulcs] = (ki_, sh)
                ki_, sh = tar[kulcs]
                kx_, ky_ = cx + (hx + KX * ux * sc) * m, cy + (hy + KX * uy * sc) * m   # a kanonikus négyzet közepe a képen
                ra(sh, kx_ - ki_.width / 2 + 10 * m, ky_ - ki_.height / 2 + 16 * m); ra(ki_, kx_ - ki_.width / 2, ky_ - ki_.height / 2)
        elif tema == "gancs":                                                          # 2026-12-19 (MZB_26_12_23): „ez az, ami elgáncsolja a fogyási céljaidat”
            # futó pálcikaember a kockás célzászló felé; útjában egy KITÖLTÖTT bejgliszelet (csiga-mintás metszet); `x_ido`-nál
            # belebotlik, előrebukik és hasra esik, a feje fölött arany csillagok köröznek; a zászló elérhetetlen marad
            xi = p.get("x_ido", 0.35); KONT = DZ.KEK + (255,)
            V([(-340, 170), (340, 170)], eo(lin(tt / 0.25)), 9, sd=1)                     # talaj
            pz = eo(lin((tt - 0.1) / 0.25))                                            # célzászló: rúd + kockás lap
            if pz > 0:
                V([(300, 170), (300, 170 - 300 * pz)], 1, 10, sd=2)
                if pz >= 1:
                    lob = 8 * math.sin(tt * 9)
                    for j in range(3):
                        for i in range(4):
                            x0, y0 = 300 + i * 26, -130 + j * 26 + lob * i / 4
                            d.polygon([(cx + x0 * m, cy + y0 * m), (cx + (x0 + 26) * m, cy + (y0 + lob / 4) * m),
                                       (cx + (x0 + 26) * m, cy + (y0 + 26 + lob / 4) * m), (cx + x0 * m, cy + (y0 + 26) * m)],
                                      fill=((246, 244, 238) if (i + j) % 2 == 0 else (30, 36, 52)) + (255,))
                    d.rectangle([cx + 300 * m, cy - 130 * m, cx + 404 * m, cy - 52 * m], outline=KONT, width=max(2, int(5 * m)))
            ps = eb(lin((tt - 0.05) / 0.25), 1.8)                                      # bejgliszelet (álló korong, csigavonal)
            if ps > 0:
                sx, sy, rs = -110, 170 - 46 * ps, 46 * ps
                d.ellipse([cx + (sx - rs) * m, cy + (sy - rs) * m, cx + (sx + rs) * m, cy + (sy + rs) * m], fill=(214, 160, 96, 255), outline=KONT, width=max(2, int(7 * m)))
                csiga = [(sx + rs * 0.82 * (q / 40) * math.cos(q * 0.42), sy + rs * 0.82 * (q / 40) * math.sin(q * 0.42)) for q in range(4, 41)]
                d.line([(cx + x * m, cy + y * m) for x, y in csiga], fill=(78, 48, 40, 255), width=max(2, int(9 * m * ps)), joint="curve")
                for k in range(5):                                                     # porcukor
                    a_ = k * 1.3 + 0.4; d.ellipse([cx + (sx + rs * 0.95 * math.cos(a_) - 4) * m, cy + (sy - rs * 0.9 * abs(math.sin(a_)) - 4) * m,
                                                    cx + (sx + rs * 0.95 * math.cos(a_) + 4) * m, cy + (sy - rs * 0.9 * abs(math.sin(a_)) + 4) * m], fill=(255, 255, 255, 230))
            pf = lin((tt - 0.12) / 0.2)                                                # a futó beér balról
            if pf > 0:
                hx = -330 + 180 * min(1.0, (tt - 0.12) / max(0.05, xi - 0.12)); fut = tt < xi
                fi = (tt - 0.12) * 15 if fut else (xi - 0.12) * 15
                bu = eo(lin((tt - xi) / 0.32))                                         # bukás: a láb tövénél előre fordul (~84°)
                pv = (hx + 18, 170); a_ = math.radians(84 * bu); ca, sa = math.cos(a_), math.sin(a_)
                def F(x, y):
                    x0, y0 = hx + x - pv[0], 50 + y - pv[1]
                    return (pv[0] + x0 * ca - y0 * sa, pv[1] + x0 * sa + y0 * ca + (-18 * math.sin(math.pi * min(1, bu * 1.4)) if 0 < bu < 1 else 0))
                lab = [(math.sin(fi) * 38, 58, math.sin(fi) * 52 + 14, 120), (-math.sin(fi) * 38, 58, -math.sin(fi) * 52 + 14, 120)]
                if not fut: lab = [(30, 55, 58, 112), (-28, 58, -40, 118)]
                for kx, ky, tx, ty in lab: V([F(0, 0), F(kx, ky), F(tx, ty)], 1, 11, sd=20)
                V([F(0, 0), F(18, -95)], 1, 12, sd=21)                                  # törzs (előredőlve)
                for e in (1, -1):
                    ka = math.sin(fi) * e if fut else (1.0 if e > 0 else 0.6)
                    V([F(14, -78), F(14 + 40 * ka, -48), F(14 + 70 * ka, -62 - 10 * e)], 1, 10, sd=22 + e)
                hc = F(30, -132); rh = 30 * m
                q = (cx + hc[0] * m, cy + hc[1] * m)
                d.ellipse([q[0] - rh, q[1] - rh, q[0] + rh, q[1] + rh], fill=DZ.FEHER + (255,), outline=KONT, width=max(2, int(9 * m)))
                if bu >= 1:                                                            # kábulat: arany csillagok körben
                    for k in range(3):
                        a2 = tt * 7 + k * 2.09; sx_, sy_ = q[0] + 70 * m * math.cos(a2), q[1] - 58 * m + 18 * m * math.sin(a2)
                        cs = [(sx_ + (26 if j % 2 == 0 else 11) * m * math.cos(math.radians(j * 36 - 90)), sy_ + (26 if j % 2 == 0 else 11) * m * math.sin(math.radians(j * 36 - 90))) for j in range(10)]
                        d.polygon(cs, fill=DZ.ARANY + (255,), outline=KONT)
        elif tema == "mentoov":                                                        # 2026-12-19 (MZB_26_12_27): „hoztam neked egy segítséget”
            # KITÖLTÖTT piros-fehér mentőöv (8 cikk) arany kötéllel: felülről bedobva leesik, megbillen, utána lassan ringatózik
            pb = eb(lin(tt / 0.4), 1.8)
            if pb <= 0: return r
            rot = math.radians(28 * (1 - pb) + 5 * math.sin(2.4 * tt)); ca, sa = math.cos(rot), math.sin(rot)
            dy = -320 * (1 - pb) + 8 * math.sin(2.4 * tt + 1)
            def P(x, y): return (cx + (x * ca - y * sa) * m, cy + (x * sa + y * ca + dy) * m)
            R0, R1 = 175, 92; KONT = DZ.KEK + (255,); w_ = max(2, int(8 * m))
            for k in range(8):                                                         # cikkek: piros / fehér
                a0, a1 = k * 45 - 22.5, k * 45 + 22.5
                kul = [(R0 * math.cos(math.radians(a)), R0 * math.sin(math.radians(a))) for a in range(int(a0), int(a1) + 1, 3)]
                bel = [(R1 * math.cos(math.radians(a)), R1 * math.sin(math.radians(a))) for a in range(int(a1), int(a0) - 1, -3)]
                d.polygon([P(x, y) for x, y in kul + bel], fill=((206, 44, 52) if k % 2 == 0 else (248, 246, 240)) + (255,))
            for rr in (R0, R1):                                                        # kontúr
                d.line([P(rr * math.cos(math.radians(a)), rr * math.sin(math.radians(a))) for a in range(0, 361, 4)], fill=KONT, width=w_)
            d.line([P(150 * math.cos(math.radians(a)), 150 * math.sin(math.radians(a))) for a in range(200, 251, 5)],
                   fill=(255, 255, 255, 150), width=max(2, int(10 * m)))              # csillanás
            for k in range(4):                                                         # arany kötél-hurkok a fehér cikkeken át
                ak = math.radians(k * 90 + 45)
                hur = [((R0 - 6 + 44 * math.sin(math.radians(q))) * math.cos(ak + math.radians(q - 90) * 0.40),
                        (R0 - 6 + 44 * math.sin(math.radians(q))) * math.sin(ak + math.radians(q - 90) * 0.40)) for q in range(0, 181, 10)]
                q_ = _boil([P(x, y) for x, y in hur], t, 1.6, seed + 60 + k)
                _vonal(d, q_, 1, DZ.KEK + (230,), int(16 * m)); _vonal(d, q_, 1, DZ.ARANY + (255,), int(8 * m))
        elif tema == "ingyen_cedula":                                                  # 2026-12-19 (K1219_07): „minden kalóriaszámláló 10 000 Ft/év … ingyen”
            # árcédula az árral; `x_ido`-nál piros áthúzás, `pecset_ido`-nál (a kimondott „ingyen” kezdete) ferde arany INGYEN pecsét csapódik rá
            xi, pi_ = p.get("x_ido", 1.0), p.get("pecset_ido", 1.2); f1_ = p.get("felirat", "10 000 FT/ÉV")
            tw = BEBAS(140).getlength(f1_); e_ = max(0.0, tw + 90 - 560) / 2
            V([(-300 - e_, -105), (260 + e_, -105), (360 + e_, 0), (260 + e_, 105), (-300 - e_, 105), (-300 - e_, -105)], eo(lin(tt / 0.35)), 11, sd=1)
            V([(285 + e_ + 18 * math.cos(math.radians(a)), 18 * math.sin(math.radians(a))) for a in range(0, 361, 30)], lin((tt - 0.25) / 0.15), 6, sd=2)
            V([(303 + e_, 0), (350 + e_, -55), (420 + e_, -80)], lin((tt - 0.3) / 0.2), 5, DZ.KREM, sd=3)   # zsinór
            pt = eb(lin((tt - 0.05) / 0.25), 2.0)
            if pt > 0:
                szoveg(d, (cx - 20 * m, cy + 4 * m), f1_, BEBAS(int(140 * m * (0.75 + 0.25 * pt))), DZ.ARANY + (int(255 * min(1, pt * 2)),), 7, DZ.KEK)
            px = lin((tt - xi) / 0.18)
            if px > 0:                                                                 # piros áthúzás az áron
                V([(-300 - e_ + 10, 55), (-300 - e_ + 10 + (560 + 2 * e_) * px, 55 - 110 * px)], 1, 18, DZ.VOROS, sd=40)
            ps = tt - pi_
            if ps > 0:                                                                 # pecsét: nagyból becsapódik, kicsit visszarúg
                k_ = 1.0 + 0.7 * (1 - eo(lin(ps / 0.16))) - 0.06 * math.sin(lin((ps - 0.16) / 0.2) * math.pi)
                pr = reteg(); pd_ = ImageDraw.Draw(pr); fp = BEBAS(int(170 * m)); sz_ = p.get("pecset", "INGYEN")
                bw, bh = fp.getlength(sz_) / 2 + 50 * m, 125 * m; px0, py0 = cx, cy + 10 * m
                pd_.rounded_rectangle((px0 - bw, py0 - bh, px0 + bw, py0 + bh), int(26 * m), fill=DZ.KEK + (235,), outline=DZ.ARANY + (255,), width=int(14 * m))
                pd_.rounded_rectangle((px0 - bw + 22 * m, py0 - bh + 22 * m, px0 + bw - 22 * m, py0 + bh - 22 * m), int(16 * m), outline=DZ.ARANY + (200,), width=int(5 * m))
                szoveg(pd_, (px0, py0 + 6 * m), sz_, fp, DZ.ARANY + (255,), 6, DZ.KEK)
                pr = pr.rotate(9, resample=Image.BICUBIC, center=(px0, py0))
                if abs(k_ - 1) > 0.005:
                    nw, nh = int(W * k_), int(H * k_); pr = pr.resize((nw, nh), Image.BICUBIC)
                    ox_, oy_ = int(px0 * k_ - px0), int(py0 * k_ - py0); pr = pr.crop((ox_, oy_, ox_ + W, oy_ + H))
                r.alpha_composite(pr)
        elif tema == "lufi_sulyzo":                                                   # 2026-12-19 (K1219_07): „hogy könnyebb legyen az életmódváltás”
            # kitöltött kettlebell a földön; három lufi egymás után felfúvódik a fogantyúján, `emel_ido`-tól a súlyzó felemelkedik és lebeg
            ei = p.get("emel_ido", 0.75)
            dy = -150 * eo(lin((tt - ei) / 0.9)) + (8 * math.sin((tt - ei) * 3.0) if tt > ei else 0)
            dx = 10 * math.sin(tt * 1.7) * lin((tt - ei) / 0.5)
            def P(x, y): return (cx + (x + dx) * m, cy + (y + dy) * m)
            pk = eb(lin(tt / 0.3), 1.6)
            if pk <= 0: return r
            K = DZ.KEK + (255,); kb = 95 * pk                                          # súlyzó: fogantyú + test
            # bíráló (Sonnet, 2026-12-19): a lebegő fogantyú + gömb „bomba/bowlinggolyó” -> a fogantyú íve a testbe fut, a testen KG, lapos talp
            for sz_, wd_ in ((K, 34), ((70, 76, 96, 255), 18)):
                d.arc([P(-66 * pk, 100 - 90 * pk), P(66 * pk, 100 + 70 * pk)], 155, 385, fill=sz_, width=max(2, int(wd_ * m)))
            d.ellipse([P(-kb, 190 - kb), P(kb, 190 + kb)], fill=(58, 62, 80, 255), outline=K, width=max(2, int(9 * m)))
            d.rectangle([P(-kb * 0.62, 190 + kb * 0.72), P(kb * 0.62, 190 + kb + 4)], fill=(58, 62, 80, 255), outline=K, width=max(2, int(9 * m)))
            d.ellipse([P(-kb * 0.55, 190 - kb * 0.62), P(-kb * 0.15, 190 - kb * 0.3)], fill=(255, 255, 255, 70))
            if pk > 0.6: szoveg(d, P(0, 200), "KG", BEBAS(max(8, int(70 * m * pk))), DZ.KREM + (255,), 0, DZ.KEK)
            if tt < ei + 0.4:                                                          # földvonal, felemelkedéskor eltűnik
                V([(-150, 290), (150, 290)], lin(tt / 0.3) * (1 - lin((tt - ei) / 0.4)), 8, sd=5)
            for j, (bx, by, szin) in enumerate(((-120, -260, DZ.ARANY), (0, -330, (236, 226, 204)), (120, -250, (214, 72, 66)))):
                pj = eb(lin((tt - 0.2 - 0.15 * j) / 0.3), 1.7)
                if pj <= 0: continue
                bx_ = bx + 6 * math.sin(tt * 2.1 + j * 1.3); rx, ry = 78 * pj, 96 * pj
                V([(dx, 20 + dy), (bx_ * 0.6 + dx, (by + 160) * 0.7 + 20 + dy), (bx_ + dx, by + ry + 18 + dy)], 1, 4, DZ.KREM, sd=10 + j)   # zsinór
                d.ellipse([P(bx_ - rx, by - ry), P(bx_ + rx, by + ry)], fill=szin + (255,), outline=K, width=max(2, int(8 * m)))
                d.polygon([P(bx_ - 14 * pj, by + ry + 16), P(bx_ + 14 * pj, by + ry + 16), P(bx_, by + ry - 2)], fill=szin + (255,), outline=K)
                d.ellipse([P(bx_ - rx * 0.55, by - ry * 0.6), P(bx_ - rx * 0.2, by - ry * 0.15)], fill=(255, 255, 255, 110))
        elif tema == "kulcs":                                                         # 2026-12-19 (K1219_03): „ennek az volt a kulcsa”
            # KITÖLTÖTT arany kulcs balról becsúszik a lakat kulcslyukába (`be_ido`), elfordul (a fej ellapul),
            # `nyit_ido`-nál a lakat kengyele felpattan, arany csillanás
            bi, ni = p.get("be_ido", 0.5), p.get("nyit_ido", 0.95)
            K = DZ.KEK + (255,); w_ = max(2, int(8 * m))
            def P(x, y): return (cx + x * m, cy + y * m)
            if tt < 0: return r
            kx = 330 - 300 * (1 - eo(lin(tt / bi)))                                    # a kulcs hegye: a tolla a kulcslyukban eltűnik, a fej elöl marad
            fs = math.cos(math.radians(50 * eo(lin((tt - bi) / 0.3))))              # elfordulás: a fej ellapul, de kulcsfej marad (75°-nál korongnak látszott, bíráló 2026-12-19)
            ka = min(1.0, tt / 0.15)
            pn = eb(lin((tt - ni) / 0.25), 1.8); ly = -70 * pn                       # kengyel: nyitáskor felpattan
            pl = eb(lin(tt / 0.3), 1.6)
            if pl > 0:
                for wv, cv in ((max(3, int(44 * m)), K), (max(2, int(26 * m)), (176, 182, 198, 255))):
                    d.arc([P(115, -170 + ly), P(285, 0 + ly)], 180, 360, fill=cv, width=wv)
                    d.line([P(115 + 0 * m, -85 + ly), P(115, -20 + ly * 0.2)], fill=cv, width=wv)
                    d.line([P(285, -85 + ly), P(285, -20)], fill=cv, width=wv)
                d.rounded_rectangle([P(80, -40), P(320, 175)], radius=int(30 * m), fill=(64, 70, 92, 255), outline=K, width=w_)
                d.rounded_rectangle([P(96, -24), P(304, 159)], radius=int(22 * m), outline=DZ.ARANY + (200,), width=max(2, int(5 * m)))
                d.ellipse([P(178, 28), P(222, 72)], fill=(14, 17, 30, 255))
                d.polygon([P(188, 60), P(212, 60), P(220, 118), P(180, 118)], fill=(14, 17, 30, 255))
            if ka > 0:                                                                 # 2026-12-19 javítás (K1219_03): a kulcs a lakat ELŐTT, a hegye a kulcslyukban tűnik el
                ky = 50; ve = min(kx, 186)                                             # a szár a kulcslyuk peremén ér véget (onnan „bent” van)
                d.rectangle([P(kx - 235, ky - 14), P(ve, ky + 14)], fill=DZ.ARANY + (255,), outline=K, width=w_)
                for a0, a1 in ((-118, -88), (-66, -30)):                               # fogak (a kulcslyukon túli rész nem látszik)
                    if kx + a0 < ve:
                        d.rectangle([P(kx + a0, ky + 14), P(min(kx + a1, ve), ky + 14 + 34 * fs)], fill=DZ.ARANY + (255,), outline=K, width=w_)
                if kx > 178:                                                           # a kulcslyuk sötét pereme a szár vége körül: belemegy
                    d.arc([P(176, 26), P(224, 74)], 280, 80, fill=(14, 17, 30, 255), width=max(2, int(9 * m)))
                d.ellipse([P(kx - 375, ky - 72 * fs), P(kx - 225, ky + 72 * fs)], outline=K, width=max(3, int(56 * m)))
                d.ellipse([P(kx - 369, ky - 66 * fs), P(kx - 231, ky + 66 * fs)], outline=DZ.ARANY + (255,), width=max(2, int(40 * m)))
                d.line([P(kx - 330, ky - 40 * fs), P(kx - 300, ky - 58 * fs)], fill=(255, 255, 255, 170), width=max(2, int(9 * m)))
            if pn > 0.01:                                                              # csillanás a kengyel fölött (eb(0) lebegőpontosan > 0)
                fa = 1 - lin((tt - ni - 0.35) / 0.4)
                for k in range(8):
                    a_ = math.radians(k * 45 + 22); r0, r1 = 120 + 30 * pn, 160 + 60 * pn
                    if fa > 0: V([(200 + r0 * math.cos(a_), -40 + ly + r0 * math.sin(a_)), (200 + r1 * math.cos(a_), -40 + ly + r1 * math.sin(a_))], fa, 8, DZ.ARANY, sd=80 + k)
        elif tema == "egyutt_no":                                                     # 2026-12-19 (K1219_03): „ameddig én nem kerestem pénzt, ők se kerestek”
            # két oszlop (ÉN arany, ŐK krém) alacsonyan; a feliratok a kimondáskor (`en_ido`, `ok_ido`); utána arany kötél köti össze
            # a tetejüket, és a két oszlop EGYÜTT nő fel, fölöttük felfelé nyíl (az ő sikerük az enyémhez kötve)
            ei, oi = p.get("en_ido", 0.8), p.get("ok_ido", 1.7)
            K = DZ.KEK + (255,); w_ = max(2, int(8 * m)); alap = 170
            def P(x, y): return (cx + x * m, cy + y * m)
            ni_, nh_ = p.get("no_ido", oi + 0.15), p.get("no_hossz", 0.7)            # 2026-12-19 javítás: a növekedés kezdete/hossza állítható (a mondattal együtt)
            h0_ = p.get("kezd_mag", 40)                                                # induló oszlopmagasság (nagyobb: az elején is oszlopként olvasható)
            nb = eo(lin((tt - ni_) / nh_)); h = h0_ + (330 - h0_) * nb + 6 * math.sin(tt * 3) * nb
            V([(-290, alap), (290, alap)], lin(tt / 0.3), 8, sd=3)
            for j, (sx, lab, li, szin) in enumerate(((-150, p.get("cimkek", ("ÉN", "ŐK"))[0], ei, DZ.ARANY), (150, p.get("cimkek", ("ÉN", "ŐK"))[1], oi, (236, 226, 204)))):
                pa = eb(lin((tt - 0.08 * j) / 0.3), 1.6)
                if pa <= 0: continue
                hh = h * pa
                d.rounded_rectangle([P(sx - 72, alap - hh), P(sx + 72, alap)], radius=int(14 * m), fill=szin + (255,), outline=K, width=w_)
                d.line([P(sx - 50, alap - hh + 18), P(sx - 50, alap - 14)], fill=(255, 255, 255, 120), width=max(2, int(10 * m)))
                pl_ = eo(lin((tt - li) / 0.25))
                if pl_ > 0:
                    szoveg(d, P(sx, alap + 72), lab, BEBAS(int(115 * m)), DZ.FEHER + (int(255 * pl_),), 6, DZ.KEK)
            pk = lin((tt - ni_ + 0.15) / 0.25)
            if pk > 0:                                                                 # összekötő kötél a két oszlop teteje közt
                V([(-78, alap - h + 22), (0, alap - h + 40), (78, alap - h + 22)], pk, 9, DZ.ARANY, sd=5)
            pn = eo(lin((tt - ni_ - min(0.35, nh_ - 0.2)) / 0.3))
            if pn > 0:                                                                 # felfelé nyíl a két oszlop között
                y0_ = alap - h - 10; y1_ = y0_ - 150 * pn
                V([(0, y0_), (0, y1_)], 1, 11, DZ.ARANY, sd=6); V([(-38, y1_ + 40), (0, y1_), (38, y1_ + 40)], 1, 11, DZ.ARANY, sd=7)
        elif tema == "tehetseg":                                                      # 2026-12-19 (K1219_03): „semmilyen különleges tehetségre nincs szükséged”
            # KITÖLTÖTT arany csillag csillanásokkal (a „különleges tehetség”) beugrik, `x_ido`-nál (a „nincs”) piros X csapódik rá,
            # a csillag elszürkül
            xi = p.get("x_ido", 0.8); K = DZ.KEK + (255,); w_ = max(2, int(8 * m))
            def P(x, y): return (cx + x * m, cy + y * m)
            ps = eb(lin(tt / 0.35), 1.7)
            if ps <= 0: return r
            px = eb(lin((tt - xi) / 0.2)); sz_ = lin((tt - xi - 0.1) / 0.3)
            szin = tuple(int(a + (b - a) * sz_) for a, b in zip(DZ.ARANY, (150, 150, 160)))
            R0, R1 = 175 * ps, 74 * ps; rot = math.radians(6 * math.sin(tt * 2.2))
            pts = [P((R0 if k % 2 == 0 else R1) * math.cos(-math.pi / 2 + k * math.pi / 5 + rot),
                     (R0 if k % 2 == 0 else R1) * math.sin(-math.pi / 2 + k * math.pi / 5 + rot)) for k in range(10)]
            d.polygon(pts, fill=szin + (255,)); d.line(pts + pts[:1], fill=K, width=w_, joint="curve")
            d.line([P(-40 * ps, -95 * ps), P(-18 * ps, -125 * ps)], fill=(255, 255, 255, int(170 * (1 - sz_))), width=max(2, int(10 * m)))
            fa = (1 - px) * lin((tt - 0.2) / 0.2)
            for k in range(6):                                                         # csillanások körben
                a_ = math.radians(k * 60 + 30 + 20 * tt); q = 0.5 + 0.5 * math.sin(tt * 7 + k)
                if fa > 0: V([(215 * math.cos(a_), 215 * math.sin(a_)), ((215 + 45 * q) * math.cos(a_), (215 + 45 * q) * math.sin(a_))], fa, 8, DZ.ARANY, sd=60 + k)
            if px > 0:
                s_ = 190 * px
                V([(-s_, -s_), (s_, s_)], 1, 22, DZ.VOROS, sd=40); V([(s_, -s_), (-s_, s_)], 1, 22, DZ.VOROS, sd=41)
        else:                                                                          # csapat
            n = int(p.get("letszam", 5)); koz = 125
            for j in range(n):
                pj = lin((tt - j * 0.12) / 0.4)
                if pj <= 0: continue
                ox = (j - (n - 1) / 2) * koz; oy = 18 * abs(j - (n - 1) / 2)        # enyhe ív, középen kiemelve
                sz = DZ.ARANY if j == n // 2 else None; k = 1.15 if j == n // 2 else 1.0
                V([(ox + 36 * k * math.cos(math.radians(a)), oy - 95 * k + 36 * k * math.sin(math.radians(a)))
                   for a in range(-90, 271, 15)], pj, 10, sz, sd=10 + j)                 # fej
                V([(ox, oy - 58 * k), (ox, oy + 30 * k)], pj, 10, sz, sd=20 + j)        # törzs
                V([(ox - 32 * k, oy + 105 * k), (ox, oy + 30 * k), (ox + 32 * k, oy + 105 * k)], pj, 10, sz, sd=30 + j)
            # 2026-12-05 (MZA_26_12_09, a felhasználó: a csapaton végighúzott arany vonal nem jó): minden figurának saját
            # karja van a vállától; a szomszédok keze a kettejük között fog össze (kis arany kézfogás-pont), a szélsők
            # külső karja lelóg. Így nem fut vonal a testeken át.
            pk = lin((tt - n * 0.12 - 0.1) / 0.35)
            if pk > 0:
                fx = lambda j: (j - (n - 1) / 2) * koz
                fy = lambda j: 18 * abs(j - (n - 1) / 2)
                kk_ = lambda j: 1.15 if j == n // 2 else 1.0
                vall = lambda j: (fx(j), fy(j) - 45 * kk_(j))
                for j in range(n):
                    sz = DZ.ARANY if j == n // 2 else None
                    bal = ((fx(j - 1) + fx(j)) / 2, (fy(j - 1) + fy(j)) / 2 + 10) if j > 0 else (fx(j) - 34, fy(j) + 20)
                    jobb = ((fx(j) + fx(j + 1)) / 2, (fy(j) + fy(j + 1)) / 2 + 10) if j < n - 1 else (fx(j) + 34, fy(j) + 20)
                    V([bal, vall(j), jobb], pk, 9, sz, sd=50 + j)
                for j in range(n - 1):                                                 # összefogott kezek
                    hx, hy = (fx(j) + fx(j + 1)) / 2, (fy(j) + fy(j + 1)) / 2 + 10
                    V([(hx + 11 * math.cos(math.radians(a)), hy + 11 * math.sin(math.radians(a))) for a in range(0, 361, 30)],
                      eo(lin((tt - n * 0.12 - 0.3) / 0.25)), 8, DZ.ARANY, sd=70 + j)
        if p.get("hopehely"):                                                          # 2026-11-18 (INTV_26_11_07): visszafogott, lassan hulló arany/fehér hópelyhek a rajz két oldalán
            ph = lin(tt / 0.4) * lin((self.t1 - t) / 0.3)
            for k, (sx, sy) in enumerate(((-330, -120), (-390, 40), (-300, 150), (330, -140), (395, 20), (310, 140))):
                yy = sy + 40 * tt + 10 * math.sin(tt * 2 + k); xx = sx + 12 * math.sin(tt * 1.5 + k * 2)
                self._hopehely(d, t, cx + xx * m, cy + yy * m, (20 + 6 * (k % 3)) * m * ph, seed + 100 + k, k % 2 == 0)
        if p.get("cimke"):
            pc = eo(lin((tt - p.get("cimke_ido", 0.6)) / 0.3))                    # cimke_ido: 2026-12-19 (alap 0,6 = a régi)
            if pc > 0:
                szoveg(d, (cx, cy + (190 + 30 * (1 - pc)) * m), p["cimke"], BEBAS(int(115 * m)), DZ.FEHER + (int(255 * pc),), 7, DZ.KEK)
        return r


DZ.ELEMEK["rajz_fent"] = RajzFent
