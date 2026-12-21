"""Adat- és UI-díszítőelemek (katalógus C szakasz): G01 grafikon, G04 idő-összevetés, G05 timer, G06 chat-sáv,
G07 chat-szál, G08 áthúzott app-ikonok, G09 szerkesztő-idővonal / ráhúzó-mező, G16 arc-gyűrű, G17 profil-CTA.

2026-11-09, 2. kör: minden elem a felhasználó referenciájának adott részét követi (R1 = tiktok_1, R2 = tiktok_2,
R3 = tiktok_3 „17 video effects”; a pontos időpontok az elemek leírásában). A referencia a mérvadó, a katalógus
leírása csak kiindulás. Márkaszínekkel: a referencia sötétzöld UI-ja = márka „sotet” (DZ.KEK), krém UI-ja = DZ.KREM,
a narancs/neon kiemelés = DZ.ARANY.

A felirat.py minden `scripts/elemek_*.py` modult importál; ez a fájl a végén a `diszitok.ELEMEK` szótárba regisztrál.
FONTOS: a márkaszínek futáskor állítódnak be (`DZ.marka_beallit`), ezért rajzoláskor mindig `DZ.ARANY`, `DZ.KEK`...
formában hivatkozunk rájuk (név szerinti import a régi, MZA színt fagyasztaná be).
Szabályok: az arcra semmi (a fej-dobozhoz igazodunk, az ütközésmegoldó tolja), platform-UI zónák (fent 11%, lent 18%,
jobb ikonsor 0,86 W fölött 0,42–0,82 H között), szöveg kb. 60 px fölött.
"""
import math
import numpy as np
from PIL import Image, ImageDraw
import diszitok as DZ
from diszitok import (Elem, reteg, szoveg, arnyek, ragyogas, atlatszo, skala, eo, eb, lin, F, ANTON, PLAY, JOS, KEZ, BEBAS,
                      W, H, ora_rajzol)

KX = W * 0.447            # a fej ALATTI széles kártyák közepe (860 px: 50 … 910 px, a jobb ikonsor előtt)
KW = 860                  # a fej alatti széles kártya szélessége
HALVANY = (185, 195, 215) # másodlagos szöveg sötét kártyán
SZURKE = (128, 120, 108)  # másodlagos szöveg krém kártyán (a referencia „— INPUT” címkéi)


# ================================================================ közös segédfüggvények
def _kartya(d, box, r=36, a=232, keret=True):
    """Sötét UI-kártya (márka „sotet”), opcionális vékony arany kerettel."""
    d.rounded_rectangle(box, r, fill=DZ.KEK + (a,), outline=(DZ.ARANY + (255,)) if keret else None, width=4)

def _kartya_vil(d, box, r=34):
    """Világos (krém) UI-kártya, ahogy az R1/R2 üzenet- és szál-paneljei."""
    d.rounded_rectangle(box, r, fill=DZ.KREM + (250,), outline=(214, 205, 186, 255), width=3)

def _felre(r, fv):
    """Áttetsző rajz külön rétegen: a PIL RGBA-n nem kever, felülírná a kártya alfáját (lyukat ütne)."""
    l = reteg(); fv(ImageDraw.Draw(l)); r.alpha_composite(l)

def _megjelen(el, t, lay, cx, cy, d=0.35, s0=0.72):
    """Belépő: rugós felpattanás (cx, cy) körül + gyors beúszás; kilépő: halványul és kicsit összemegy."""
    pp = eb(el.be(t, d)); k = el.ki(t)
    s = (s0 + (1 - s0) * pp) * (0.92 + 0.08 * k)
    return atlatszo(skala(lay, s, cx, cy), lin((t - el.t0) / 0.18) * k)

def _tordel(s, f, maxw):
    """Szöveg sorokra tördelése a font szerinti szélességre."""
    sorok, akt = [], ""
    for w in str(s).split():
        prob = (akt + " " + w).strip()
        if f.getlength(prob) <= maxw or not akt: akt = prob
        else: sorok.append(akt); akt = w
    if akt: sorok.append(akt)
    return sorok or [""]

def _illeszt(s, nev_fv, m, maxw, m_min=60):
    """Betűméret csökkentése, amíg a szöveg kifér (de nem a `m_min` alá)."""
    while m > m_min and nev_fv(m).getlength(s) > maxw: m -= 2
    return m

def _sima(pts, n=14):
    """Catmull-Rom simítás: a töréspontokon átmenő, lágy görbe."""
    if len(pts) < 3: return list(pts)
    P = [pts[0]] + list(pts) + [pts[-1]]; out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for k in range(n):
            u = k / n; u2, u3 = u * u, u * u * u
            out.append(tuple(0.5 * (2 * p1[j] + (-p0[j] + p2[j]) * u + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * u2
                                    + (-p0[j] + 3 * p1[j] - 3 * p2[j] + p3[j]) * u3) for j in (0, 1)))
    out.append(tuple(pts[-1])); return out

def _resz(pts, pp):
    """A töröttvonal első `pp` (0..1) hosszarányú része (kirajzolódáshoz)."""
    if pp >= 1: return list(pts)
    L = [math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1)]; cel = sum(L) * max(0.0, pp); out = [pts[0]]
    for i, l in enumerate(L):
        if cel >= l: out.append(pts[i + 1]); cel -= l
        else:
            f = cel / max(l, 1e-6)
            out.append((pts[i][0] + (pts[i + 1][0] - pts[i][0]) * f, pts[i][1] + (pts[i + 1][1] - pts[i][1]) * f)); break
    return out

def _pipa(d, cx, cy, s, szin, w):
    """Kézi pipa (a betűkészletekben nincs megbízható ✓ jel)."""
    d.line([(cx - s * 0.5, cy), (cx - s * 0.12, cy + s * 0.38), (cx + s * 0.55, cy - s * 0.42)], fill=szin, width=w, joint="curve")

def _kurzor(d, x, y, s=1.0):
    """Egérmutató (fehér nyíl sötét kontúrral), a hegye (x, y)."""
    pts = [(0, 0), (0, 64), (16, 50), (28, 76), (40, 70), (28, 46), (48, 46)]
    d.polygon([(x + px * s, y + py * s) for px, py in pts], fill=(255, 255, 255, 255), outline=DZ.KEK + (255,), width=4)

def _ido_ertek(s):
    """„3:17.4” -> 197.4 másodperc."""
    v = 0.0
    for x in str(s).split(":"): v = v * 60 + float(x)
    return v

def _ido_szoveg(v, tized):
    if tized:
        v = round(v, 1); m = int(v // 60); return f"{m}:{v - 60 * m:04.1f}"
    m, s = divmod(int(round(v)), 60); return f"{m}:{s:02d}"

def _auto_y(el, mag):
    """A kártya függőleges KÖZEPE (H-arány): a referenciákban a fej FÖLÖTT van; ha ott nem fér el (közeli kép: a fej
    teteje és a platform-UI között kevés a hely), akkor a fej ALATT, a mellkas előtt kezd, így az ütközésmegoldónak nem
    kell kicsinyítenie (2026-11-09, 2. kör: kicsinyítve a 60 px-es szövegek olvashatatlanok lettek). `y` param felülírja."""
    if "y" in el.p: return float(el.p["y"])
    m = mag / H; teto = getattr(el, "fej_teto", 0.35); also = getattr(el, "fej_also", 0.5)
    if m <= teto - 0.03 - 0.115: return max(0.115 + m / 2 + 0.005, min(getattr(el, "y_fent", 0.22), teto - 0.03 - m / 2))
    return min(0.81 - m / 2, also + 0.045 + m / 2)

def _xr(cy, mag):
    """Vízszintes tartomány (px): ha a kártya a jobb oldali platform-ikonsor magasságába ér (0,42–0,82 H), akkor 0,85 W-ig,
    különben (a fej fölött) majdnem teljes szélesség, ahogy a referenciákban."""
    return (W * 0.05, W * 0.85) if cy + mag / 2 > H * 0.42 else (W * 0.06, W * 0.94)

def _kuld_gomb(d, sx, sy, R, hatter, nyil):
    """Kerek küldés-gomb felfelé mutató nyíllal (R1/R2 chat-mező)."""
    d.ellipse((sx - R, sy - R, sx + R, sy + R), fill=hatter + (255,))
    d.line((sx, sy + R * 0.45, sx, sy - R * 0.4), fill=nyil, width=max(4, int(R * 0.16)))
    d.line((sx - R * 0.38, sy - R * 0.02, sx, sy - R * 0.45, sx + R * 0.38, sy - R * 0.02), fill=nyil, width=max(4, int(R * 0.16)), joint="curve")


# ================================================================ G01 grafikon („chart grow”)
class Grafikon(Elem):
    """G01 (ref: R3 10/17 „chart grow”, 9,5–11 s): KÁRTYA NÉLKÜL, közvetlenül a háttérre rajzolt vonaldiagram: halvány
    rácsvonalak a háttéren, a görbe eleje fehér (fehér pöttyökkel), az emelkedő vége neon-kiemelésű (márka-arany),
    ragyogó pöttyökkel; a fordulópontnál gyűrű, a végponton ragyogó pötty + táguló gyűrű. A fej FÖLÖTT (a referenciában a
    beszélő mögött/fölött fut; nálunk az arcra nem mehet). Param: `pontok`, `kiemel_tol` (ettől a ponttól kiemelt, alap:
    az utolsó harmad), `ertek` (opcionális címke a végpontnál), `cimke` (opcionális, bal felül), `lefele` (csökkenő:
    a kiemelés piros), `y` (a sáv közepe; alap: a fej fölötti sáv), `magas` (a sáv magassága H-ban, alap 0,16)."""
    rajzos = True
    min_skala = 0.7
    max_skala = 1.1
    hangok = [("03_grafika_rajz/ceruza_02.wav", 0.15, -19), ("01_atmenetek/whoosh_rovid_03.wav", 0.55, -18),
              ("03_grafika_rajz/csillogas_01.wav", 1.15, -15)]
    def rajzol(self, t, ctx):
        p = self.p; tt = t - self.t0; pts = [float(v) for v in p.get("pontok", [2, 2.3, 2.2, 2.6, 3.4, 5.6, 8.8])]
        intv = H * p.get("magas", 0.16); cy = H * _auto_y(self, intv + 110); y0, y1 = cy - intv / 2, cy + intv / 2
        x0, x1 = W * 0.06, W * 0.84
        r = reteg(); d = ImageDraw.Draw(r)
        racs = eo(lin(tt / 0.3))
        def _racs(dd):   # halvány rács a háttéren (vízszintes + függőleges)
            for k in range(5): dd.line((x0, y0 + intv * k / 4, x0 + (x1 - x0) * racs, y0 + intv * k / 4), fill=(255, 255, 255, 60), width=3)
            for k in range(7):
                xx = x0 + (x1 - x0) * k / 6; dd.line((xx, y0, xx, y0 + intv * racs), fill=(255, 255, 255, 40), width=2)
        _felre(r, _racs)
        lo, hi = min(pts), max(pts); hi = hi if hi > lo else lo + 1
        xy = [(x0 + 30 + (x1 - x0 - 60) * i / max(1, len(pts) - 1), y1 - 20 - (intv - 40) * (v - lo) / (hi - lo)) for i, v in enumerate(pts)]
        kt = int(p.get("kiemel_tol", max(1, round(len(pts) * 0.6)) - 1))
        kiem = DZ.VOROS if p.get("lefele") else DZ.ARANY
        rajz = eo(lin((tt - 0.15) / 1.0)); gorbe = _sima(xy); kesz = _resz(gorbe, rajz)
        hatar_x = xy[kt][0]
        feher = [q for q in kesz if q[0] <= hatar_x + 0.5]; neon = [q for q in kesz if q[0] >= hatar_x - 0.5]
        if len(feher) >= 2: d.line(feher, fill=(255, 255, 255, 255), width=9, joint="curve")
        neon_l = reteg(); nd = ImageDraw.Draw(neon_l)
        if len(neon) >= 2: nd.line(neon, fill=kiem + (255,), width=12, joint="curve")
        for i, (x, y) in enumerate(xy):   # pöttyök a már kirajzolt részen
            if x > kesz[-1][0] + 1: continue
            if i < kt: d.ellipse((x - 11, y - 11, x + 11, y + 11), fill=DZ.FEHER)
            else: nd.ellipse((x - 13, y - 13, x + 13, y + 13), fill=DZ.KEK + (255,), outline=kiem + (255,), width=6)
        if kesz[-1][0] >= hatar_x:   # gyűrű a fordulópontnál
            gx, gy = xy[kt]; nd.ellipse((gx - 30, gy - 30, gx + 30, gy + 30), outline=kiem + (255,), width=5)
        hx, hy = kesz[-1]
        if rajz >= 0.999:   # végpont: ragyogó pötty + táguló, halványuló gyűrű (ismétlődik)
            nd.ellipse((hx - 18, hy - 18, hx + 18, hy + 18), fill=(255, 255, 230, 255))
            u = ((tt - 1.15) % 0.8) / 0.8; Rg = 22 + 50 * u
            nd.ellipse((hx - Rg, hy - Rg, hx + Rg, hy + Rg), outline=kiem + (int(255 * (1 - u)),), width=5)
        elif len(neon) >= 2:
            nd.ellipse((hx - 12, hy - 12, hx + 12, hy + 12), fill=(255, 255, 230, 255))
        r = arnyek(r, 8, 110)
        r.alpha_composite(ragyogas(neon_l, tuple(min(255, c + 60) for c in kiem), 18, 150))
        d = ImageDraw.Draw(r)
        if p.get("cimke"): szoveg(d, (x0, y0 - 10), p["cimke"], BEBAS(70), DZ.FEHER, 5, DZ.KEK, anchor="lb")
        if p.get("ertek") and tt > 1.1:
            pe = eb(lin((tt - 1.1) / 0.3)); c = reteg(); cd = ImageDraw.Draw(c); s_ = str(p["ertek"]); f = ANTON(88)
            ex = min(hx, x1 - f.getlength(s_) / 2 - 10); ey = hy - 80 if hy - 80 > y0 else hy + 80
            szoveg(cd, (ex, ey), s_, f, kiem, 6, DZ.KEK)
            r.alpha_composite(skala(arnyek(c), max(0.01, pe), ex, ey))
        return atlatszo(r, lin(tt / 0.15) * self.ki(t))


# ================================================================ G04 idő-összevetés
class IdoOsszevetes(Elem):
    """G04 (ref: R2 15–18 s): VILÁGOS (krém) panel: kis szürke „— BEMENET” címke, alatta nagy sötét időkód („3:17.4”),
    alatta vágás-sáv: sok vékony piros csík (rossz felvétel), sötét blokkok (megtartott), bézs szakaszok (szünet), a sáv
    alatt kis jelmagyarázat. Utána a rossz és szünet szakaszok kiesnek, a megtartottak összecsúsznak tömör, rövid
    sötét blokká; a címke „— KIMENET”-re, az időkód a rövid időre vált (kiemelt színnel), a jelmagyarázatban csak a
    „megtartva” marad. Param: `tol`, `ig`, `szakaszok` ([["m"|"r"|"s", hossz], ...]; ha nincs: sűrű, véletlenszerű
    minta), `jelmagyarazat`, `cimke_be`, `cimke_ki`, `y` (alap 0,66)."""
    rajzos = True
    hely = "also"
    min_skala = 0.8
    max_skala = 1.1
    hangok = [("01_atmenetek/swipe_02.wav", 0.0, -16), ("01_atmenetek/whoosh_rovid_03.wav", 0.6, -17),
              ("03_grafika_rajz/csillogas_01.wav", 1.25, -15)]
    def _szakaszok(self):
        """[(tipus, hossz)], tipus: m (megtartott), r (rossz), s (szünet), | (klip-határ). Alap: 3 klip, sűrű mintával."""
        if "szakaszok" in self.p: return [(str(s[0])[:1].lower(), float(s[1]) if len(s) > 1 else 0.0) for s in self.p["szakaszok"]]
        rng = np.random.default_rng(17); out = []   # a referencia mintája: klipenként sok vékony piros csík, bézs szünetek
        for c, n in enumerate((14, 5, 9)):
            if c: out.append(("|", 0.0))
            for i in range(n):
                out.append(("m", rng.uniform(0.25, 0.9)))
                out.append(("r" if rng.random() < 0.6 else "s", rng.uniform(0.2, 0.8) if rng.random() < 0.7 else rng.uniform(1.5, 3.5)))
        return out
    def rajzol(self, t, ctx):
        p = self.p; tt = t - self.t0
        tol_s, ig_s = str(p.get("tol", "3:17.4")), str(p.get("ig", "0:33.6")); tized = "." in tol_s or "." in ig_s
        cw, ch = KW, 470; cx, cy = KX, H * p.get("y", 0.66); x0, y0 = cx - cw / 2, cy - ch / 2; x1, y1 = x0 + cw, y0 + ch
        r = reteg(); d = ImageDraw.Draw(r); _kartya_vil(d, (x0, y0, x1, y1))
        k = eo(lin((tt - 0.55) / 0.6)); kesz = k >= 0.999
        szoveg(d, (x0 + 50, y0 + 62), p.get("cimke_ki", "— KIMENET") if kesz else p.get("cimke_be", "— BEMENET"), BEBAS(60), SZURKE, 0, DZ.KEK, anchor="lm")
        # nagy időkód: a bemeneti hossz, a zsugorodás alatt pörög, a végén kiemelt színnel a kimeneti hossz
        most = _ido_ertek(tol_s) + (_ido_ertek(ig_s) - _ido_ertek(tol_s)) * k
        s_ = tol_s if k <= 0 else (ig_s if kesz else _ido_szoveg(most, tized))
        szam = reteg(); sd = ImageDraw.Draw(szam)
        if kesz: szoveg(sd, (x0 + 46, y0 + 160), s_, ANTON(150), DZ.ARANY, 5, DZ.KEK, anchor="lm")
        else: szoveg(sd, (x0 + 46, y0 + 160), s_, ANTON(150), DZ.KEK, 0, DZ.KEK, anchor="lm")
        pk = eb(lin((tt - 1.15) / 0.25)) if kesz else 1.0
        r.alpha_composite(skala(szam, 0.85 + 0.15 * pk, x0 + 46, y0 + 160))
        # vágás-sáv: a rossz/szünet szakaszok kiesnek, a megtartottak klipenként tömör, lekerekített blokká olvadnak;
        # a végső hossz a bemeneti sávhoz képest ig/tol arányú (mint a referencia rövid „kimenet” sávja)
        szak = self._szakaszok(); bx0, bx1, by, bh = x0 + 50, x1 - 50, y0 + 270, 78; bw = bx1 - bx0
        tel = sum(h for _, h in szak); tart = sum(h for tp, h in szak if tp == "m")
        cel = max(0.08, _ido_ertek(ig_s) / max(1e-6, _ido_ertek(tol_s))) * tel / max(1e-6, tart)
        km = 1 + (cel - 1) * k                       # a megtartott szakaszok skálája
        sa = eo(lin((tt - 0.05) / 0.4)); hez = 14 * k   # klipek közti rés
        if not kesz:
            _felre(r, lambda dd: dd.rectangle((bx0, by, bx0 + bw * sa, by + bh), fill=(222, 212, 192, 255)))
        x = bx0; klip0 = bx0
        def _klip(a_, b_):
            if b_ - a_ > 1 and k > 0.6: d.rounded_rectangle((a_, by, b_, by + bh), int(18 * k), fill=DZ.KEK + (255,))
        for tp, h in szak:
            if x - bx0 > bw * sa: break
            if tp == "|":
                _klip(klip0, x); x += hez; klip0 = x; continue
            w = bw * h / tel * (km if tp == "m" else (1 - k))
            if tp == "m": d.rectangle((x, by, x + w, by + bh), fill=DZ.KEK + (255,))
            elif tp == "r" and w > 1.0: d.rectangle((x, by, x + w, by + bh), fill=DZ.VOROS + (255,))
            x += w
        _klip(klip0, x)
        # jelmagyarázat (a végén csak „megtartva”)
        jm = p.get("jelmagyarazat", ["MEGTARTVA", "ROSSZ", "SZÜNET"]); f = BEBAS(60)
        elemek = list(zip(jm[:3], [DZ.KEK, DZ.VOROS, (205, 192, 168)]))[:1 if kesz else 3]
        x = bx0; ly = y0 + 410
        for s, sz in elemek:
            d.rounded_rectangle((x, ly - 15, x + 30, ly + 15), 6, fill=sz + (255,))
            szoveg(d, (x + 42, ly + 2), s, f, DZ.KEK, 0, DZ.KEK, anchor="lm"); x += 42 + f.getlength(s) + 46
        return _megjelen(self, t, arnyek(r, 16, 120), cx, cy)


# ================================================================ G05 timer (lapozós számlap)
_CSEMPE = {}
def _csempe(ch, w, h):
    """Egy lapozós-óra számjegy-csempe (világosabb sötét lap, nagy fehér számjegy, középen vízszintes vágás)."""
    k = (ch, w, h, DZ.KEK)
    if k not in _CSEMPE:
        im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        lap = tuple(min(255, c + 22) for c in DZ.KEK)
        d.rounded_rectangle((0, 0, w - 1, h - 1), 14, fill=lap + (255,))
        szoveg(d, (w / 2, h / 2 + 4), ch, BEBAS(int(h * 0.92)), DZ.FEHER, 0, DZ.KEK)
        d.line((0, h / 2, w, h / 2), fill=DZ.KEK + (255,), width=5)
        _CSEMPE[k] = im
    return _CSEMPE[k]

def _flip(r, x, y, regi, uj, f, w, h):
    """Lapozás: f 0..0,5 a régi felső fele lecsapódik, 0,5..1 az új alsó fele kinyílik."""
    ui, ri = _csempe(uj, w, h), _csempe(regi, w, h)
    if regi == uj or f >= 1: r.alpha_composite(ui, (int(x), int(y))); return
    alap = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    alap.alpha_composite(ui.crop((0, 0, w, h // 2)), (0, 0)); alap.alpha_composite(ri.crop((0, h // 2, w, h)), (0, h // 2))
    if f < 0.5:
        fh = max(1, int(h / 2 * (1 - 2 * f))); lap = ri.crop((0, 0, w, h // 2)).resize((w, fh)); alap.alpha_composite(lap, (0, h // 2 - fh))
    else:
        fh = max(1, int(h / 2 * (2 * f - 1))); lap = ui.crop((0, h // 2, w, h)).resize((w, fh)); alap.alpha_composite(lap, (0, h // 2))
    r.alpha_composite(alap, (int(x), int(y)))

class Timer(Elem):
    """G05 (ref: R1 19,5–21 s): sötét, lekerekített téglalap-kártya a fej FÖLÖTT, benne lapozós (split-flap) óra: minden
    számjegy külön csempén, a változó jegyek lecsapódnak; fölötte kis, ritkított arany címke („NYERS FELVÉTEL” ->
    „EZ A VIDEÓ”). Az idő `mp`-ből `ig`-be lép (le vagy fel), `porges` s alatt. Param: `mp`, `ig`, `porges`, `felirat`,
    `felirat_vege`, `y`."""
    rajzos = True
    min_skala = 0.75
    max_skala = 1.15
    hangok = [("02_ui_app/pop_03.wav", 0.0, -16), ("02_ui_app/szamlalo_kattogas_02.wav", 0.3, -17)]
    def __init__(self, t0, t1, **p):
        super().__init__(t0, t1, **p)
        self.porg = float(p.get("porges", max(0.6, (t1 - t0) - 0.8)))
        if "hangok" not in p: self.hangok = list(self.hangok) + [("03_grafika_rajz/csillogas_01.wav", 0.3 + self.porg, -16)]
    def rajzol(self, t, ctx):
        p = self.p; tt = t - self.t0; mp, ig = int(round(float(p.get("mp", 76)))), int(round(float(p.get("ig", 54))))
        lepes = max(1, abs(ig - mp)); sg = 1 if ig >= mp else -1; dt = self.porg / lepes
        # k: hányadik lépésnél tartunk; f: az aktuális lap lecsapódásának állása (0..1)
        u = min(float(lepes), max(0.0, (tt - 0.3) / dt)); k = int(u); most = mp + sg * k; regi = most - sg
        f = 1.0 if k == 0 else min(1.0, ((tt - 0.3) - k * dt) / min(0.12, dt * 0.8))
        s_uj, s_regi = _ido_szoveg(max(0, most), False), _ido_szoveg(max(0, regi), False)
        if p.get("szam"):   # 2026-11-26 (INTV_26_11_14): darabszám-kijelző (15 → 13 ház), óraformátum nélkül
            s_uj, s_regi = str(max(0, most)), str(max(0, regi))
        if len(s_regi) != len(s_uj): s_regi = s_uj
        cw_, ch_, kpt, gap = 128, 190, 46, 12
        szel = sum(kpt if c == ":" else cw_ for c in s_uj) + gap * (len(s_uj) - 1)
        kw = szel + 80; kh = ch_ + 140; cx = W / 2; cy = H * _auto_y(self, kh); x0, y0 = cx - kw / 2, cy - kh / 2
        r = reteg(); d = ImageDraw.Draw(r); _kartya(d, (x0, y0, x0 + kw, y0 + kh), 26, 240, keret=False)
        cim = p.get("felirat_vege", p.get("felirat")) if k >= lepes and f >= 1 else p.get("felirat")
        if cim:   # ritkított, kis arany címke (a referencia „RAW TAKE” / „THIS REEL” sora)
            szoveg(d, (cx, y0 + 52), " ".join(str(cim).upper()), BEBAS(_illeszt(" ".join(str(cim).upper()), BEBAS, 60, kw - 60, 46)), DZ.ARANY, 0, DZ.KEK)
        x = cx - szel / 2; y = y0 + 100
        for cu, cr in zip(s_uj, s_regi):
            if cu == ":":
                for dy in (-32, 32): d.ellipse((x + kpt / 2 - 9, y + ch_ / 2 + dy - 9, x + kpt / 2 + 9, y + ch_ / 2 + dy + 9), fill=DZ.FEHER)
                x += kpt + gap; continue
            _flip(r, x, y, cr, cu, f, cw_, ch_); x += cw_ + gap
        return _megjelen(self, t, arnyek(r, 16, 130), cx, cy)


# ================================================================ G06 chat-sáv
class ChatSav(Elem):
    """G06 (ref: R1 6–10 s, R2 23,5–25,5 s): VILÁGOS (krém) beviteli mező a fej FÖLÖTT, szinte teljes szélességben: bal
    felül kis szürke címke („— ÜZENET”), alatta a begépelődő sötét szöveg villogó kurzorral (hosszú szövegnél a mező
    balra görget), jobb oldalt kerek SÖTÉT küldés-gomb felfelé nyíllal. Küldéskor a gomb kiemelt színre vált és
    benyomódik, a mező kiürül, az üzenet sötét buborékként felugrik a mező jobb felső sarkához; opcionálisan pipás
    állapotsor a mező alatt (`allapot`, pl. „KÉSZ · ELKÜLDVE”). Param: `szoveg`, `cimke`, `helyorzo`, `allapot`, `y`."""
    min_skala = 0.75
    max_skala = 1.1
    kiirja = True
    def __init__(self, t0, t1, **p):
        super().__init__(t0, t1, **p)
        n = len(str(p.get("szoveg", "Segíts, mit egyek ma?")))
        self.gep = min(1.1, max(0.45, 0.045 * n)); self.kuld = 0.3 + self.gep + 0.2
        if "hangok" not in p:
            self.hangok = [("02_ui_app/pop_02.wav", 0.0, -16), ("02_ui_app/gepeles_telefon_01.wav", 0.28, -16),
                           ("02_ui_app/kattintas_02.wav", self.kuld, -14), ("02_ui_app/uzenet_kuldes_02.wav", self.kuld + 0.08, -16)]
    def rajzol(self, t, ctx):
        p = self.p; tt = t - self.t0; s = str(p.get("szoveg", "Segíts, mit egyek ma?"))
        h = 190; cy = H * _auto_y(self, h + 2 * (90 if p.get("allapot") else 70)); x0, x1 = _xr(cy, h); y0, y1 = cy - h / 2, cy + h / 2
        r = reteg(); d = ImageDraw.Draw(r); _kartya_vil(d, (x0, y0, x1, y1), 30)
        szoveg(d, (x0 + 40, y0 + 42), p.get("cimke", "— ÜZENET"), BEBAS(60), SZURKE, 0, DZ.KEK, anchor="lm")
        elkuldve = tt >= self.kuld + 0.1
        n = 0 if elkuldve else int(round(len(s) * lin((tt - 0.3) / self.gep)))
        f = JOS(68); tx0, maxw, ty = x0 + 40, x1 - x0 - 200, y0 + 122
        if n == 0:
            szoveg(d, (tx0, ty), p.get("helyorzo", "Írj üzenetet..."), f, (165, 158, 145), 0, DZ.KEK, anchor="lm"); kx = tx0
        else:
            lat = s[:n]
            while f.getlength(lat) > maxw and len(lat) > 1: lat = lat[1:]   # a mező görget: a vége látszik
            if lat != s[:n]: lat = "…" + lat[1:]
            szoveg(d, (tx0, ty), lat, f, DZ.KEK, 0, DZ.KEK, anchor="lm"); kx = tx0 + f.getlength(lat) + 6
        if not elkuldve and (n < len(s) or int(tt * 4) % 2 == 0): d.rectangle((kx, ty - 36, kx + 6, ty + 36), fill=DZ.KEK)
        sx, sy = x1 - 85, y0 + h / 2; kesz = n == len(s) or elkuldve
        pr = lin((tt - self.kuld) / 0.08) * (1 - lin((tt - self.kuld - 0.1) / 0.14))
        _kuld_gomb(d, sx, sy, 56 * (1 - 0.15 * pr), DZ.ARANY if (kesz and tt >= self.kuld) else DZ.KEK, DZ.FEHER)
        out = arnyek(r, 14, 110)
        if elkuldve:   # elküldött üzenet: sötét buborék a mező jobb felső sarkánál
            pb = eb(lin((tt - self.kuld - 0.1) / 0.3)); b = reteg(); bd = ImageDraw.Draw(b)
            fb = JOS(62); bs = _tordel(s, fb, (x1 - x0) * 0.8)[:2]; bw = max(fb.getlength(x) for x in bs) + 70; bh = 30 + 72 * len(bs)
            bx1, by1 = x1 - 30, y0 + 22; bx0, by0 = bx1 - bw, by1 - bh
            bd.rounded_rectangle((bx0, by0, bx1, by1), 22, fill=(22, 22, 24, 255))
            for i, sor in enumerate(bs): szoveg(bd, (bx0 + 35, by0 + 15 + 72 * i + 36), sor, fb, DZ.FEHER, 0, DZ.KEK, anchor="lm")
            out.alpha_composite(skala(arnyek(b, 12, 120), max(0.01, 0.5 + 0.5 * pb), bx1 - 60, by1))
            if p.get("allapot"):
                c = reteg(); cd = ImageDraw.Draw(c); pa = lin((tt - self.kuld - 0.35) / 0.25)
                _pipa(cd, x0 + 52, y1 + 52, 34, DZ.ARANY + (255,), 9)
                szoveg(cd, (x0 + 90, y1 + 54), str(p["allapot"]), BEBAS(62), DZ.FEHER, 5, DZ.KEK, anchor="lm")
                out.alpha_composite(atlatszo(c, pa))
        return _megjelen(self, t, out, W / 2, cy)


# ================================================================ G07 chat-szál
class ChatBuborekok(Elem):
    """G07 (ref: R1 37–38,5 s): VILÁGOS (krém) hozzászólás-szál panel a fej FÖLÖTT, szinte teljes szélességben (nem
    buborékok!): soronként kis kerek avatar (monogram) + félkövér név, alatta a szöveg BEGÉPELŐDIK; a válasz-sor a
    korábbi alá csúszik be, a panel lefelé nő. A szöveg előtt a név mellett „gépel…” pöttyök ugrálnak.
    „o” = a másik fél (sötét avatar), „en” = saját (arany avatar). Max. 3 üzenet.
    Param: `uzenetek` ([["en"|"o", "szöveg"], ...]), `nev` (a másik fél), `en_nev` (alap „Én”), `koz` (alap 0,8), `y`."""
    min_skala = 0.75
    max_skala = 1.05
    kiirja = False
    ALAP = [["o", "Megint hétfőtől?"], ["en", "Most más lesz, megígérem."]]
    def __init__(self, t0, t1, **p):
        super().__init__(t0, t1, **p)
        self.koz = float(p.get("koz", 0.8)); self.uz = [[str(a), str(b)] for a, b in p.get("uzenetek", self.ALAP)][:3]
        if "hangok" not in p:
            self.hangok = [("01_atmenetek/whoosh_rovid_03.wav", 0.0, -19)] + [
                (("02_ui_app/gepeles_telefon_01.wav"), 0.15 + i * self.koz + 0.3, -18) for i in range(len(self.uz))] + [
                ("02_ui_app/ertesites_02.wav", 0.15 + i * self.koz, -18) for i in range(1, len(self.uz))]
    def rajzol(self, t, ctx):
        p = self.p; tt = t - self.t0; f = JOS(62)
        x0, x1 = W * 0.05, W * 0.85     # a tördeléshez a szűkebb szélesség (mindkét helyen jó)
        sorok = []
        for ki, s in self.uz:
            sl = _tordel(s, f, x1 - x0 - 150)[:2]; sorok.append((ki, s, sl, 88 + 70 * len(sl) + 18))
        teljes = 30 + sum(x[3] for x in sorok); ytop = H * _auto_y(self, teljes) - teljes / 2
        x0, x1 = _xr(ytop + teljes / 2, teljes)
        vis_h = 30
        for i, (_, _, _, rh) in enumerate(sorok):
            s0 = 0.15 + i * self.koz
            if tt >= s0: vis_h += rh * (eo(lin((tt - s0) / 0.25)) if i > 0 else 1)
        r = reteg(); d = ImageDraw.Draw(r); _kartya_vil(d, (x0, ytop, x1, ytop + vis_h), 26)
        y = ytop + 22
        for i, (ki, s, sl, rh) in enumerate(sorok):
            s0 = 0.15 + i * self.koz
            if tt < s0: break
            a_ = eo(lin((tt - s0) / 0.25)); sor = reteg(); sd = ImageDraw.Draw(sor)
            if i > 0: sd.line((x0 + 30, y - 6, x1 - 30, y - 6), fill=(214, 205, 186, 255), width=3)
            nev = str(p.get("en_nev", "Én")) if ki == "en" else str(p.get("nev", "Barátnőm"))
            av = DZ.ARANY if ki == "en" else DZ.KEK
            sd.ellipse((x0 + 32, y + 12, x0 + 92, y + 72), fill=av + (255,))
            szoveg(sd, (x0 + 62, y + 44), nev[:1].upper(), ANTON(36), DZ.KREM if ki != "en" else DZ.KEK, 0, DZ.KEK)
            fn = BEBAS(62); szoveg(sd, (x0 + 112, y + 46), nev, fn, DZ.KEK, 0, DZ.KEK, anchor="lm")
            gep0 = s0 + 0.3; gep = min(0.7, 0.035 * len(s))
            if s0 + 0.05 < tt < gep0:   # „gépel…” pöttyök a név mellett
                px0 = x0 + 112 + fn.getlength(nev) + 34
                for k in range(3):
                    dy = -8 * max(0, math.sin((tt - s0) * 14 - k * 0.9)); sd.ellipse((px0 + k * 30 - 9, y + 46 + dy - 9, px0 + k * 30 + 9, y + 46 + dy + 9), fill=SZURKE + (255,))
            n = int(round(len(s) * lin((tt - gep0) / gep))) if tt >= gep0 else 0; maradt = n
            for j, sr in enumerate(sl):
                db = min(len(sr), maradt); maradt -= db + 1
                if db > 0: szoveg(sd, (x0 + 112, y + 88 + 70 * j + 30), sr[:db], f, (40, 40, 44), 0, DZ.KEK, anchor="lm")
                if db < len(sr) and db > 0 and n < len(s):
                    kx = x0 + 112 + f.getlength(sr[:db]) + 4; sd.rectangle((kx, y + 88 + 70 * j + 2, kx + 5, y + 88 + 70 * j + 58), fill=DZ.KEK + (255,))
                if maradt <= 0: break
            r.alpha_composite(atlatszo(sor, a_), (0, int((1 - a_) * -20)))
            y += rh
        return _megjelen(self, t, arnyek(r, 16, 110), W / 2, ytop, s0=0.85)


# ================================================================ G08 áthúzott app-ikonok
def _ikon(d, nev, cx, cy, s, szin, w=9):
    """Egyszerű vonalrajzos ikonok (saját rajz, nem márkalogó). s: fél-méret."""
    if nev == "kaloria":      # kalória-táblázat: keret, fejléc-sáv, sorok, oszlop
        d.rounded_rectangle((cx - s, cy - s * 0.85, cx + s, cy + s * 0.85), 10, outline=szin, width=w)
        d.rectangle((cx - s, cy - s * 0.85, cx + s, cy - s * 0.42), fill=szin)
        for k in (0.0, 0.42): d.line((cx - s, cy + s * k, cx + s, cy + s * k), fill=szin, width=w - 3)
        d.line((cx + s * 0.25, cy - s * 0.42, cx + s * 0.25, cy + s * 0.85), fill=szin, width=w - 3)
    elif nev == "merleg":     # fürdőszobai mérleg: lekerekített lap, kijelző, mutató
        d.rounded_rectangle((cx - s, cy - s, cx + s, cy + s), s * 0.35, outline=szin, width=w)
        d.arc((cx - s * 0.55, cy - s * 0.75, cx + s * 0.55, cy + s * 0.35), 200, 340, fill=szin, width=w - 2)
        d.line((cx, cy - s * 0.2, cx + s * 0.22, cy - s * 0.5), fill=szin, width=w - 2)
        for k in (-0.4, 0.4): d.ellipse((cx + s * k - 6, cy + s * 0.55 - 6, cx + s * k + 6, cy + s * 0.55 + 6), fill=szin)
    elif nev == "naptar":     # naptár: keret, fejléc, karikák, pöttyrács
        d.rounded_rectangle((cx - s, cy - s * 0.8, cx + s, cy + s), 10, outline=szin, width=w)
        d.line((cx - s, cy - s * 0.35, cx + s, cy - s * 0.35), fill=szin, width=w)
        for k in (-0.5, 0.5): d.line((cx + s * k, cy - s * 1.05, cx + s * k, cy - s * 0.6), fill=szin, width=w)
        for i in range(3):
            for j in range(2):
                x, y = cx + s * (-0.55 + 0.55 * i), cy + s * (0.05 + 0.5 * j); d.ellipse((x - 8, y - 8, x + 8, y + 8), fill=szin)
    elif nev == "lista":      # lista: jelölőnégyzetek + vonalak
        for k in (-0.6, 0.0, 0.6):
            y = cy + s * k; d.rectangle((cx - s, y - s * 0.2, cx - s * 0.6, y + s * 0.2), outline=szin, width=w - 3)
            d.line((cx - s * 0.4, y, cx + s, y), fill=szin, width=w - 1)
    elif nev == "ora":        # óra / stopper
        d.ellipse((cx - s, cy - s * 0.85, cx + s, cy + s * 1.15), outline=szin, width=w)
        d.line((cx, cy + s * 0.15, cx, cy - s * 0.5), fill=szin, width=w); d.line((cx, cy + s * 0.15, cx + s * 0.45, cy + s * 0.15), fill=szin, width=w)
        d.line((cx - s * 0.25, cy - s * 1.05, cx + s * 0.25, cy - s * 1.05), fill=szin, width=w)
    elif nev == "pohar":      # pohár víz
        d.polygon([(cx - s * 0.8, cy - s), (cx + s * 0.8, cy - s), (cx + s * 0.55, cy + s), (cx - s * 0.55, cy + s)], outline=szin, width=w)
        d.line((cx - s * 0.7, cy - s * 0.2, cx + s * 0.7, cy - s * 0.2), fill=szin, width=w - 3)
    elif nev == "sulyzo":     # súlyzó
        d.line((cx - s, cy, cx + s, cy), fill=szin, width=w)
        for k in (-1, 1):
            d.rounded_rectangle((cx + k * s * 0.75 - s * 0.16, cy - s * 0.6, cx + k * s * 0.75 + s * 0.16, cy + s * 0.6), 6, fill=szin)
            d.rounded_rectangle((cx + k * s * 0.45 - s * 0.12, cy - s * 0.4, cx + k * s * 0.45 + s * 0.12, cy + s * 0.4), 6, fill=szin)
    elif nev == "fazek":      # 2026-11-28 (MZB_26_12_01, „négyszer főzni”): lábas fedővel, két füllel, gőzzel
        d.rounded_rectangle((cx - s * 0.8, cy - s * 0.25, cx + s * 0.8, cy + s * 0.85), 12, outline=szin, width=w)
        d.line((cx - s * 0.95, cy - s * 0.32, cx + s * 0.95, cy - s * 0.32), fill=szin, width=w)
        d.ellipse((cx - s * 0.12, cy - s * 0.55, cx + s * 0.12, cy - s * 0.35), fill=szin)
        for k in (-1, 1): d.line((cx + k * s * 0.8, cy + s * 0.05, cx + k * s * 1.05, cy + s * 0.05), fill=szin, width=w)
        for k in (-0.35, 0.35): d.arc((cx + s * k - s * 0.15, cy - s * 1.05, cx + s * k + s * 0.15, cy - s * 0.65), 100, 260, fill=szin, width=w - 3)
    elif nev == "pirula":     # 2026-12-05 (MZB_26_12_10, „mielőtt begyógyszereznénk”): kapszula ferdén + kerek tabletta
        k = [(-0.85, 0.35), (0.35, -0.85)]; v = 0.32
        d.line((cx + s * -0.6, cy + s * 0.6, cx + s * 0.35, cy - s * 0.35), fill=szin, width=int(s * 0.62))
        for (x, y) in ((-0.6, 0.6), (0.35, -0.35)): d.ellipse((cx + s * (x - 0.31), cy + s * (y - 0.31), cx + s * (x + 0.31), cy + s * (y + 0.31)), fill=szin)
        d.ellipse((cx + s * 0.25, cy + s * 0.25, cx + s * 0.95, cy + s * 0.95), outline=szin, width=w)
        d.line((cx + s * 0.35, cy + s * 0.85, cx + s * 0.85, cy + s * 0.35), fill=szin, width=w - 3)
    elif nev == "tanyer":     # 2026-12-12 (K1212_13, „koplalás”): üres tányér villával és késsel
        for r_ in (0.62, 0.34): d.ellipse((cx - s * r_, cy - s * r_, cx + s * r_, cy + s * r_), outline=szin, width=w - (0 if r_ > 0.5 else 3))
        for k in (-1, 1): d.line((cx + k * s * 0.92, cy - s * 0.75, cx + k * s * 0.92, cy + s * 0.75), fill=szin, width=w)
        d.arc((cx - s * 1.08, cy - s * 0.95, cx - s * 0.76, cy - s * 0.35), 0, 180, fill=szin, width=w - 3)
    else:                     # alma (alapértelmezett)
        d.ellipse((cx - s * 0.9, cy - s * 0.6, cx + s * 0.9, cy + s), outline=szin, width=w)
        d.line((cx, cy - s * 0.6, cx + s * 0.15, cy - s), fill=szin, width=w)
        d.ellipse((cx + s * 0.15, cy - s * 1.05, cx + s * 0.6, cy - s * 0.75), fill=szin)

IKON_NEV = {"kaloria": "Kalória", "merleg": "Mérleg", "naptar": "Naptár", "lista": "Lista", "ora": "Időzítő",
            "pohar": "Víz", "sulyzo": "Edzés", "tanyer": "Koplalás", "alma": "Diéta", "pirula": "Gyógyszer"}

class IkonokAthuzva(Elem):
    """G08 (ref: R1 3,8–5,3 s): valódi app-ikon kinézetű csempék (fényes, lekerekített négyzet; felváltva világos és sötét
    lap, saját vonalrajzos ikon, NEM márkalogó), alattuk az app neve; EGYENKÉNT jelennek meg a fej fölött, és mindegyiket
    röviddel a megjelenése után áthúzza egy piros vonal. A végén az ikonok eltűnnek, a helyükön dőlt serif szó
    (`utana`, pl. „semmi.”) jelenik meg. Param: `ikonok`, `nevek` (feliratok), `utana`, `koz` (ikonok közti idő, 0,32 s)."""
    rajzos = True
    min_skala = 0.65
    max_skala = 1.15
    def __init__(self, t0, t1, **p):
        super().__init__(t0, t1, **p)
        n = len(p.get("ikonok", ["kaloria", "merleg", "naptar"])[:4]); koz = float(p.get("koz", 0.32))
        if "hangok" not in p:
            self.hangok = ([("02_ui_app/pop_02.wav", i * koz, -17) for i in range(n)] +
                           [("03_grafika_rajz/ceruza_01.wav", i * koz + 0.18, -19) for i in range(n)] +
                           ([("01_atmenetek/whoosh_rovid_02.wav", n * koz + 0.3, -17)] if p.get("utana", p.get("cimke")) else []))
    def _csempe(self, nev, i, cs):
        """Fényes app-ikon csempe: páros: krém lap sötét ikonnal, páratlan: sötét lap arany ikonnal; felül fényes sáv."""
        im = Image.new("RGBA", (cs + 4, cs + 4), (0, 0, 0, 0)); d = ImageDraw.Draw(im); vil = i % 2 == 0
        d.rounded_rectangle((2, 2, cs + 1, cs + 1), int(cs * 0.23), fill=(DZ.KREM if vil else DZ.KEK) + (255,),
                            outline=(200, 192, 176, 255) if vil else (DZ.ARANY + (255,)), width=3)
        feny = Image.new("RGBA", im.size, (0, 0, 0, 0)); fd = ImageDraw.Draw(feny)   # üveges fény a felső felén
        fd.rounded_rectangle((8, 8, cs - 5, cs * 0.48), int(cs * 0.2), fill=(255, 255, 255, 45 if vil else 30))
        im.alpha_composite(feny)
        _ikon(d, nev, cs / 2 + 2, cs / 2 + 2, cs * 0.26, (DZ.KEK if vil else DZ.ARANY) + (255,), max(6, int(cs * 0.045)))
        return im
    def rajzol(self, t, ctx):
        p = self.p; tt = t - self.t0; nevek = list(p.get("ikonok", ["kaloria", "merleg", "naptar"]))[:4]; n = len(nevek)
        cimkek = p.get("nevek") or [IKON_NEV.get(x, x.capitalize()) for x in nevek]; koz = float(p.get("koz", 0.32))
        cs, g = (210, 60) if n <= 3 else (180, 46); ossz = n * cs + (n - 1) * g; x0 = W / 2 - ossz / 2
        cy = H * _auto_y(self, cs + 110) - 30
        xa, xb = _xr(cy, cs + 110); x0 = (xa + xb) / 2 - ossz / 2; utana = p.get("utana", p.get("cimke")); tv = n * koz + 0.3   # tv: csere a szóra
        r = reteg()
        kifele = eo(lin((tt - tv) / 0.2)) if utana else 0.0
        for i, nev in enumerate(nevek):
            pp = eb(lin((tt - i * koz) / 0.25))
            if pp <= 0: continue
            cx = x0 + i * (cs + g) + cs / 2; c = reteg(); d = ImageDraw.Draw(c)
            ci = self._csempe(nev, i, cs); c.alpha_composite(ci, (int(cx - ci.width / 2), int(cy - ci.height / 2)))
            szoveg(d, (cx, cy + cs / 2 + 50), str(cimkek[i]), BEBAS(_illeszt(str(cimkek[i]), BEBAS, 60, cs + g - 10, 48)), DZ.FEHER, 4, DZ.KEK)
            q = eo(lin((tt - i * koz - 0.18) / 0.16))
            if q > 0:   # piros áthúzás bal alsóból jobb felsőbe (a referencia iránya)
                a_ = (cx - cs * 0.62, cy + cs * 0.42); b_ = (a_[0] + cs * 1.24 * q, a_[1] - cs * 0.84 * q)
                d.line((a_, b_), fill=(255, 255, 255, 255), width=24); d.line((a_, b_), fill=DZ.VOROS + (255,), width=13)
            r.alpha_composite(atlatszo(skala(c, max(0.01, pp * (1 - 0.3 * kifele)), cx, cy), 1 - kifele))
        if utana and tt > tv:   # dőlt serif szó a helyükön, elmosásból élesedik
            pc = eo(lin((tt - tv) / 0.35)); c = reteg(); cd = ImageDraw.Draw(c)
            szoveg(cd, ((xa + xb) / 2, cy + 20), str(utana), PLAY(_illeszt(str(utana), PLAY, 170, W * 0.8, 90)), DZ.KREM, 6, DZ.KEK)
            from PIL import ImageFilter
            if pc < 0.98: c = c.filter(ImageFilter.GaussianBlur((1 - pc) * 12))
            r.alpha_composite(atlatszo(skala(c, 1.06 - 0.06 * pc, (xa + xb) / 2, cy), pc))
        return atlatszo(arnyek(r, 12, 130), self.ki(t))


# ================================================================ G09 szerkesztő-idővonal / ráhúzó-mező
class Idovonal(Elem):
    """G09 (ref: R1 16–17,5 s), két változat, mindkettő SÖTÉT kártyán a fej FÖLÖTT:
    • `szoveg` NÉLKÜL: szerkesztő-idővonal: fejléc („IDŐVONAL”, középen arany időkód, jobbra eszköz-ikonok), vonalzó,
      sok vékony sáv (piros vágásjelek, kis klip-blokkok, bélyegkép-csík, két hullámforma, ütemjelek), piros lejátszófej
      halad; a sávok szerkesztés közben sűrűsödnek (több vágásjel).
    • `szoveg`-gel: ráhúzó-mező: szaggatott belső keret, középen letöltés-ikon (tálca + nyíl) és a szöveg („Húzd ide a
      nyers felvételt”); egy fehér fájl-chip (bélyegkép + `fajlnev` + méret) pattan be a közepére, az ikon és a szöveg eltűnik.
    Param: `szoveg`, `fajlnev`, `meret` (pl. „1:16 · 90 MB”), `ido` (időkód vége s), `y`."""
    rajzos = True
    min_skala = 0.7
    max_skala = 1.05
    def __init__(self, t0, t1, **p):
        super().__init__(t0, t1, **p)
        if "hangok" not in p:
            self.hangok = ([("01_atmenetek/swipe_01.wav", 0.0, -16), ("02_ui_app/pop_02.wav", 0.6, -15)] if p.get("szoveg") else
                           [("01_atmenetek/swipe_01.wav", 0.0, -16), ("02_ui_app/szamlalo_kattogas_03.wav", 0.4, -20)])
    def rajzol(self, t, ctx):
        return self._mezo(t) if self.p.get("szoveg") else self._idovonal(t)
    def _mezo(self, t):
        p = self.p; tt = t - self.t0; ch = 360; cy = H * _auto_y(self, ch); xa, xb = _xr(cy, ch); cx = (xa + xb) / 2; cw = min(W * 0.82, xb - xa)
        x0, y0, x1, y1 = cx - cw / 2, cy - ch / 2, cx + cw / 2, cy + ch / 2
        r = reteg(); d = ImageDraw.Draw(r); _kartya(d, (x0, y0, x1, y1), 30, 240, keret=False)
        bx0, by0, bx1, by1 = x0 + 26, y0 + 26, x1 - 26, y1 - 26
        kk = [(bx0, by0), (bx1, by0), (bx1, by1), (bx0, by1), (bx0, by0)]
        for k in range(4):   # szaggatott belső keret
            (ax, ay), (bx, by_) = kk[k], kk[k + 1]; m = int(math.dist(kk[k], kk[k + 1]) // 30)
            for j in range(m):
                u0, u1 = j / m, (j + 0.5) / m
                d.line((ax + (bx - ax) * u0, ay + (by_ - ay) * u0, ax + (bx - ax) * u1, ay + (by_ - ay) * u1), fill=(200, 205, 215, 255), width=4)
        erk = 0.6; tunik = 1 - eo(lin((tt - erk) / 0.2))
        if tunik > 0:   # letöltés-ikon + szöveg
            c = reteg(); cd = ImageDraw.Draw(c); ix, iy = cx, y0 + 120 + 5 * math.sin(tt * 6)
            cd.line((ix, iy - 40, ix, iy + 14), fill=DZ.ARANY, width=8); cd.line((ix - 22, iy - 8, ix, iy + 16, ix + 22, iy - 8), fill=DZ.ARANY, width=8, joint="curve")
            cd.line((ix - 40, iy + 16, ix - 40, iy + 36, ix + 40, iy + 36, ix + 40, iy + 16), fill=DZ.ARANY, width=8, joint="curve")
            s_ = str(p["szoveg"]); f = JOS(_illeszt(s_, JOS, 64, cw - 120, 56))
            szoveg(cd, (cx, y0 + 235), s_, f, DZ.FEHER, 0, DZ.KEK)
            r.alpha_composite(atlatszo(c, tunik))
        pc = eb(lin((tt - erk) / 0.3))
        if pc > 0:   # fájl-chip
            c = reteg(); cd = ImageDraw.Draw(c); fw, fh = cw * 0.72, 150; fx0, fy0 = cx - fw / 2, cy - fh / 2
            cd.rounded_rectangle((fx0, fy0, fx0 + fw, fy0 + fh), 22, fill=(255, 255, 255, 255))
            cd.rounded_rectangle((fx0 + 22, fy0 + 20, fx0 + 102, fy0 + fh - 20), 10, fill=DZ.KEK + (255,))
            cd.ellipse((fx0 + 46, fy0 + 40, fx0 + 78, fy0 + 72), fill=DZ.KREM + (255,)); cd.rounded_rectangle((fx0 + 38, fy0 + 78, fx0 + 86, fy0 + 125), 12, fill=DZ.KREM + (255,))
            nev = str(p.get("fajlnev", "NYERS_FELVETEL.MP4")); fn = BEBAS(_illeszt(nev, BEBAS, 64, fw - 150, 52))
            szoveg(cd, (fx0 + 128, fy0 + 55), nev, fn, DZ.KEK, 0, DZ.KEK, anchor="lm")
            mt = str(p.get("meret", "3:17 · 412 MB · 1080×1920"))
            szoveg(cd, (fx0 + 128, fy0 + 108), mt, JOS(_illeszt(mt, JOS, 46, fw - 160, 30)), SZURKE, 0, DZ.KEK, anchor="lm")
            r.alpha_composite(skala(arnyek(c, 12, 140), max(0.01, 0.5 + 0.5 * pc), cx, cy))
        return _megjelen(self, t, arnyek(r, 16, 130), cx, cy)
    def _idovonal(self, t):
        p = self.p; tt = t - self.t0; cw = W * 0.9; cx = W / 2
        sav_h, sav_g, n_sav = 32, 9, 7; ch = 92 + 40 + n_sav * (sav_h + sav_g) + 20
        cy = H * _auto_y(self, ch); xa, xb = _xr(cy, ch); cx = (xa + xb) / 2; cw = xb - xa
        x0, y0, x1, y1 = cx - cw / 2, cy - ch / 2, cx + cw / 2, cy + ch / 2
        r = reteg(); d = ImageDraw.Draw(r); _kartya(d, (x0, y0, x1, y1), 22, 242, keret=False)
        hlad = lin((tt - 0.2) / max(0.6, self.t1 - self.t0 - 0.5)); mp = p.get("ido", 54) * hlad
        szoveg(d, (x0 + 34, y0 + 48), p.get("cim", "IDŐVONAL"), BEBAS(60), DZ.FEHER, 0, DZ.KEK, anchor="lm")
        szoveg(d, (cx + 40, y0 + 48), f"00:00:{int(mp):02d}:{int((mp % 1) * 30):02d}", BEBAS(60), DZ.ARANY, 0, DZ.KEK)
        ix = x1 - 190   # eszköz-ikonok: mutató, olló, csúszka
        d.polygon([(ix, y0 + 30), (ix, y0 + 66), (ix + 10, y0 + 56), (ix + 22, y0 + 64)], fill=HALVANY)
        d.ellipse((ix + 44, y0 + 50, ix + 58, y0 + 64), outline=HALVANY, width=3); d.ellipse((ix + 62, y0 + 50, ix + 76, y0 + 64), outline=HALVANY, width=3)
        d.line((ix + 52, y0 + 50, ix + 70, y0 + 30), fill=HALVANY, width=3); d.line((ix + 68, y0 + 50, ix + 50, y0 + 30), fill=HALVANY, width=3)
        d.line((ix + 100, y0 + 48, ix + 160, y0 + 48), fill=HALVANY, width=4); d.ellipse((ix + 136, y0 + 40, ix + 152, y0 + 56), fill=DZ.FEHER)
        tl0, tl1 = x0 + 34, x1 - 34; ry = y0 + 92
        for k in range(41):   # vonalzó
            xx = tl0 + (tl1 - tl0) * k / 40; d.line((xx, ry + (0 if k % 5 == 0 else 10), xx, ry + 22), fill=(150, 160, 185, 255), width=2)
        y = ry + 40; rng = np.random.default_rng(3); ter = tl1 - tl0
        surit = eo(lin((tt - 0.2) / 1.0))      # szerkesztés: a vágásjelek sűrűsödnek
        for s_i in range(n_sav):
            yy = y + s_i * (sav_h + sav_g)
            _felre(r, lambda dd: dd.rectangle((tl0, yy, tl1, yy + sav_h), fill=(255, 255, 255, 18)))
            if s_i == 0:     # vágásjelek (piros)
                for j in range(int(70 * (0.25 + 0.75 * surit))):
                    xx = tl0 + ter * ((j * 0.6180339) % 1); d.rectangle((xx, yy + 4, xx + 7, yy + sav_h - 4), fill=DZ.VOROS + (255,))
            elif s_i in (1, 2):   # kis klip-blokkok
                for j in range(9 if s_i == 2 else 4):
                    a_ = rng.uniform(0.05, 0.9); w_ = rng.uniform(0.025, 0.06)
                    d.rounded_rectangle((tl0 + ter * a_, yy + 3, tl0 + ter * (a_ + w_), yy + sav_h - 3), 6, fill=(DZ.KREM if s_i == 2 else DZ.ARANY) + (255,))
            elif s_i == 3:   # bélyegkép-csík
                for j in range(int(ter // 44)):
                    sz = DZ.ARANY if j % 3 == 0 else (DZ.KREM if j % 3 == 1 else (150, 120, 90))
                    d.rectangle((tl0 + j * 44 + 2, yy + 2, tl0 + j * 44 + 41, yy + sav_h - 2), fill=sz + (255,))
            elif s_i in (4, 5):   # hullámformák
                szin = (150, 190, 160) if s_i == 4 else DZ.ARANY
                for j in range(int(ter // 7)):
                    a = 3 + (sav_h / 2 - 4) * abs(math.sin(j * (0.31 if s_i == 4 else 0.53))) * rng.uniform(0.4, 1.0)
                    d.line((tl0 + j * 7, yy + sav_h / 2 - a, tl0 + j * 7, yy + sav_h / 2 + a), fill=szin + (255,), width=3)
            else:            # ütemjelek
                for j in range(int(ter // 26)):
                    if (j * 7) % 5 < 3: d.rectangle((tl0 + j * 26, yy + 4, tl0 + j * 26 + 6, yy + sav_h - 4), fill=DZ.FEHER + (255,))
        hx = tl0 + ter * hlad   # lejátszófej
        d.line((hx, ry, hx, y + n_sav * (sav_h + sav_g)), fill=DZ.VOROS, width=4)
        d.ellipse((hx - 11, ry - 6, hx + 11, ry + 16), fill=DZ.VOROS)
        return _megjelen(self, t, arnyek(r, 16, 130), cx, cy)


# ================================================================ G16 arc-gyűrű
class ArcKeret(Elem):
    """G16 (ref: R2 12–13,5 s): áttetsző fehér ELLIPSZIS-GYŰRŰ a fej körül (a fej-dobozt követi, ±5 kocka medián), a belső
    peremén forgó kiemelt (arany) ív; belépéskor a gyűrű körbe-rajzolódik. Fölötte (ha nem fér: alatta) kis sötét
    kapszula ritkított, nagybetűs státusz-szöveggel (`statusz`, pl. „APPOK MEGNYITVA: 0”). A gyűrű a fej-dobozon KÍVÜL
    fut (a doboz sarkai is belül vannak), az arcra nem lóg. Saját hely: az ütközésmegoldó nem tolja.
    Param: `statusz`, `rahagy` (px, alap 26)."""
    rajzos = True
    sajat_hely = True
    hely = "teljes"
    hangok = [("01_atmenetek/whoosh_rovid_02.wav", 0.0, -18), ("02_ui_app/beep_01.wav", 0.3, -17)]
    K = 1.38   # az ellipszis féltengelye / a fej-doboz fél-mérete: >1,414 kell, hogy a sarkok is belül legyenek -> + ráhagyás
    def elhelyez(self, ctx):
        super().elhelyez(ctx)
        fejek = [ctx.fej(i) for i in range(int(self.t0 * ctx.fps), int(self.t1 * ctx.fps)) if ctx.fej(i)]
        if fejek:   # a karaoke-sávválasztásnak: a gyűrű + címke függőleges sávja foglalt
            cx, cy, a, b = self._gyuru(tuple(np.median(np.array(fejek), axis=0)))
            ly0, ly1 = self._cimke_y(cy - b, cy + b)
            self.foglalt = (min(cy - b, ly0) / H, max(cy + b, ly1) / H)
    def _fej(self, ctx):
        i0 = ctx.gi; bx = [ctx.fej(i) for i in range(i0 - 5, i0 + 6) if ctx.fej(i)]
        return tuple(float(v) for v in np.median(np.array(bx), axis=0)) if bx else None
    def _gyuru(self, b):
        m = self.p.get("rahagy", 26); cx, cy = (b[0] + b[2]) / 2 * W, (b[1] + b[3]) / 2 * H
        return cx, cy, (b[2] - b[0]) / 2 * W * self.K + m, (b[3] - b[1]) / 2 * H * self.K + m
    def _cimke_y(self, gy0, gy1):
        lh = 92
        if gy0 - 24 - lh >= H * 0.115: return gy0 - 24 - lh, gy0 - 24
        return gy1 + 24, gy1 + 24 + lh
    def rajzol(self, t, ctx):
        b = self._fej(ctx)
        if b is None: return None
        tt = t - self.t0; cx, cy, a, bb = self._gyuru(b); box = (cx - a, cy - bb, cx + a, cy + bb)
        rajz = eo(lin(tt / 0.45)); r = reteg()
        def _gy(dd):
            if rajz > 0.01: dd.arc(box, -90, -90 + 360 * rajz, fill=(255, 255, 255, 170), width=16)
        _felre(r, _gy)
        d = ImageDraw.Draw(r)
        if tt > 0.2:   # forgó arany ív a belső peremen
            kezd = (tt * 140) % 360; ib = (box[0] + 10, box[1] + 10, box[2] - 10, box[3] - 10)
            d.arc(ib, kezd, kezd + 110 * eo(lin((tt - 0.2) / 0.3)), fill=DZ.ARANY + (255,), width=6)
        out = atlatszo(arnyek(r, 6, 90), lin(tt / 0.15) * self.ki(t))
        pc = eb(lin((tt - 0.3) / 0.3))
        if pc > 0:
            s_ = " ".join(str(self.p.get("statusz", "FÓKUSZBAN")).upper()); f = BEBAS(_illeszt(s_, BEBAS, 62, W * 0.75, 50)); bw = f.getlength(s_) + 60
            ly0, ly1 = self._cimke_y(box[1], box[3]); lx = min(W * 0.84 - bw / 2, max(30 + bw / 2, cx)); lyc = (ly0 + ly1) / 2
            c = reteg(); cd = ImageDraw.Draw(c)
            cd.rounded_rectangle((lx - bw / 2, ly0, lx + bw / 2, ly1), 14, fill=(18, 18, 20, 235))
            szoveg(cd, (lx, lyc + 3), s_, f, DZ.FEHER, 0, DZ.KEK)
            out.alpha_composite(atlatszo(skala(c, max(0.01, 0.6 + 0.4 * pc), lx, lyc), lin((tt - 0.3) / 0.12) * self.ki(t)))
        return out


# ================================================================ G17 profil-CTA
class ProfilCta(Elem):
    """G17 (ref: R1 48–54 s, R3 24–28 s, R2 30–31 s): a fej ALATT, a mellkas előtt:
    1) kompakt FEHÉR profil-kapszula (R1): kerek avatar (`monogram`), `nev` + kis alsor (`felhasznalo`), jobb oldalt
       arany „KÖVETÉS” gomb; egy egérmutató megnyomja (R3) -> „✓ KÖVETED” (fehér, vékony keretes) állapot;
    2) alatta „Írd kommentbe:” felirat és nagy, kiemelt színű BESZÉDBUBORÉK (R2), benne a `kulcsszo`, betűnként
       potyog be. Param: `nev`, `monogram`, `felhasznalo`, `kulcsszo`, `elotag`, `gomb`, `gomb_kesz`, `y` (alap 0,67)."""
    hely = "also"
    min_skala = 0.8
    max_skala = 1.05
    betoltes = staticmethod(lambda p: 1.3 + 0.07 * len(p.get("kulcsszo", "")))   # olvasási idő: a buborék betűi után
    hangok = [("02_ui_app/pop_02.wav", 0.0, -16), ("02_ui_app/kattintas_02.wav", 0.75, -14), ("02_ui_app/ertesites_02.wav", 1.0, -15)]
    def rajzol(self, t, ctx):
        p = self.p; tt = t - self.t0
        pw, ph = 840, 140; cx = KX; teljes = ph + 40 + 80 + 190; cy = H * p.get("y", 0.67); y0 = cy - teljes / 2
        x0, x1 = cx - pw / 2, cx + pw / 2
        # 1) profil-kapszula
        r = reteg(); d = ImageDraw.Draw(r)
        d.rounded_rectangle((x0, y0, x1, y0 + ph), ph / 2, fill=(255, 255, 255, 250))
        ax, ay, R = x0 + 75, y0 + ph / 2, 50
        d.ellipse((ax - R, ay - R, ax + R, ay + R), fill=DZ.KEK + (255,), outline=DZ.ARANY + (255,), width=5)
        mono = str(p.get("monogram", "MZA"))[:3]; szoveg(d, (ax, ay + 2), mono, ANTON(_illeszt(mono, ANTON, 44, 2 * R - 22, 24)), DZ.KREM, 0, DZ.KEK)
        gw, gh = 270, 86; gx1 = x1 - 26; gx0 = gx1 - gw; gy0 = ay - gh / 2; gcx = (gx0 + gx1) / 2
        nev = str(p.get("nev", "Minta Tibor")); nx = ax + R + 26; fn = BEBAS(_illeszt(nev, BEBAS, 64, gx0 - nx - 20, 48))
        if p.get("felhasznalo"):
            szoveg(d, (nx, ay - 22), nev, fn, DZ.KEK, 0, DZ.KEK, anchor="lm")
            szoveg(d, (nx, ay + 32), str(p["felhasznalo"]), JOS(_illeszt(str(p["felhasznalo"]), JOS, 44, gx0 - nx - 20, 30)), SZURKE, 0, DZ.KEK, anchor="lm")
        else:
            szoveg(d, (nx, ay + 3), nev, fn, DZ.KEK, 0, DZ.KEK, anchor="lm")
        nyom = 0.75; kesz = tt >= nyom + 0.06
        pr = lin((tt - nyom) / 0.07) * (1 - lin((tt - nyom - 0.08) / 0.15))
        g = reteg(); gd = ImageDraw.Draw(g)
        if kesz:
            gd.rounded_rectangle((gx0, gy0, gx1, gy0 + gh), gh / 2, fill=(255, 255, 255, 255), outline=(200, 200, 205, 255), width=3)
            s_ = str(p.get("gomb_kesz", "KÖVETED")); f = BEBAS(60); wv = f.getlength(s_) + 50
            _pipa(gd, gcx - wv / 2 + 14, gy0 + gh / 2 + 2, 32, DZ.KEK + (255,), 8)
            szoveg(gd, (gcx + 25, gy0 + gh / 2 + 3), s_, f, DZ.KEK, 0, DZ.KEK)
        else:
            gd.rounded_rectangle((gx0, gy0, gx1, gy0 + gh), gh / 2, fill=DZ.ARANY + (255,))
            szoveg(gd, (gcx, gy0 + gh / 2 + 3), str(p.get("gomb", "KÖVETÉS")), BEBAS(60), DZ.KEK, 0, DZ.KEK)
        r.alpha_composite(skala(g, 1 - 0.07 * pr, gcx, gy0 + gh / 2))
        if 0.2 < tt < nyom + 0.5:   # kurzor jobb alulról a gombhoz, megnyom, elhúzódik
            u = eo(lin((tt - 0.2) / 0.5)); el_ = eo(lin((tt - nyom - 0.15) / 0.3))
            kx = gx1 + 60 + (gcx + 30 - gx1 - 60) * u + 50 * el_; ky = y0 + ph + 160 + (gy0 + gh / 2 - y0 - ph - 160) * u + 40 * el_
            _kurzor(d, kx, ky, 1.1 * (1 - 0.12 * pr))
        out = _megjelen(self, t, arnyek(r, 14, 120), cx, y0 + ph / 2)
        # 2) „Írd kommentbe:” + beszédbuborék a kulcsszóval
        k0 = 1.0
        if tt > k0:
            b = reteg(); bd = ImageDraw.Draw(b); elo = str(p.get("elotag", "Írd kommentbe:")); kw_ = str(p.get("kulcsszo", "PROMO")).upper()
            ly = y0 + ph + 40 + 40; pe = eo(lin((tt - k0) / 0.25))
            szoveg(bd, (cx, ly), elo, BEBAS(80), DZ.FEHER, 6, DZ.KEK)
            fk = ANTON(_illeszt(kw_, ANTON, 120, W * 0.62, 70)); bw = fk.getlength(kw_) + 110; bh = 170
            bx0, by0 = cx - bw / 2, ly + 55
            bub = reteg(); bbd = ImageDraw.Draw(bub)
            bbd.rounded_rectangle((bx0, by0, bx0 + bw, by0 + bh), 34, fill=DZ.ARANY + (255,), outline=DZ.KEK + (255,), width=5)
            bbd.polygon([(bx0 + 50, by0 + bh - 3), (bx0 + 40, by0 + bh + 42), (bx0 + 100, by0 + bh - 3)], fill=DZ.ARANY + (255,))
            bbd.line([(bx0 + 50, by0 + bh), (bx0 + 40, by0 + bh + 42), (bx0 + 100, by0 + bh)], fill=DZ.KEK + (255,), width=5)
            bb_ = eb(lin((tt - k0 - 0.1) / 0.3))
            b.alpha_composite(skala(bub, max(0.01, 0.4 + 0.6 * bb_), bx0 + 60, by0 + bh))
            x = cx - fk.getlength(kw_) / 2
            for i, ch in enumerate(kw_):   # betűnként bepotyogó kulcsszó
                q = lin((tt - k0 - 0.3 - i * 0.07) / 0.2)
                if q > 0: szoveg(bd, (x, by0 + bh / 2 + 6 - 60 * (1 - eb(q))), ch, fk, DZ.KEK, 0, DZ.KEK, anchor="lm")
                x += fk.getlength(ch)
            out.alpha_composite(atlatszo(arnyek(b, 14, 120), pe * self.ki(t)))
        return out


DZ.ELEMEK.update({"grafikon": Grafikon, "ido_osszevetes": IdoOsszevetes, "timer": Timer, "chat_sav": ChatSav,
                  "chat_buborekok": ChatBuborekok, "ikonok_athuzva": IkonokAthuzva, "idovonal": Idovonal,
                  "arc_keret": ArcKeret, "profil_cta": ProfilCta})
