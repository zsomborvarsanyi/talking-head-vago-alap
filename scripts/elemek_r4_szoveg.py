"""Szöveges R4-elemek (2026-11-29, a „19 video effects” referenciából, R4 = <munkamappa>\\_referenciak\\tiktok_4\\v.mp4).
A felirat.py minden `elemek_*.py` modult importál; a végén a `diszitok.ELEMEK`-be regisztrál.

  T19 blackout       (kép-elem, RVM) a háttér (az alak mögött) erősen elsötétül, az alak világos marad; a fej mögött óriás,
                     izzó sárga szó élesedik ki elmosásból (nagyból kicsire), ragyogással; a végén a sötétség egy pillanat
                     alatt eltűnik (R4 18,5–20 s). A fej eltakarhatja a szó alját (a szó a maszk MÖGÖTT van, az arc szabad).
                     param: szoveg („vaksötét.”), szin [255, 222, 92], sotet (.30: a háttér fényereje), szel (.90: a szó
                     szélessége), y_also (a szó aljának helye 0..1; alap a fej teteje + .05), be_ido (.35), ki_ido (.10)
                     Az RVM hamis foltjai (asztal, ablak) nem maradnak világosak: csak a legnagyobb maszkfolt az alak.
  T20 jelenet_szoveg (kép-elem, RVM) a falra (az alak mögé) apró, ismétlődő szóminta kerül tapétaként (kör alakban nyílik a
                     fej mögül, a fej alja alatt elfogy), rá vastag, sárga, enyhén 3D-s (extrudált) szavak íródnak egymás
                     alá a kimondásukkor, a fej mögött (R4 22,9–24 s). param: sorok (["minden", "hajnalban"]), sor_idok
                     (relatív s; a kimondáshoz!), minta (a tapéta szava, alap az utolsó sor), minta_meret (34), minta_er
                     (.20), szel (.80), max_meret (200), x (.07), y (a felső sor teteje; alap: az alsó sor a fej tetejébe ér),
                     szin ("marka" = a márka kiemelő színe, MZA: arany | "kek" | "sarga" | [r, g, b]), oldal_szin
                     (alap: a szín fele), ki_ido (.12)
  T18 szohalom       (réteg, saját hely) szócímkék (sötét/sárga lekerekített dobozok) fentről forogva, mozgáselmosással
                     esnek, és egymásra halmozódnak egy vékony fehér „padló” vonalon a fej ALATT; ha a cél a fej alatt van,
                     a címke a fej mellett esik le az áll vonaláig, onnan csúszik be (a fejre/arcra soha; a pálya-ellenőrzés
                     hibát dob, ha nem lehet). Landoláskor kis pattanás, a ráeső címke megrezgeti az alatta lévőt; a végén
                     oldalra kisöpörve (R4 17,2–19 s). param: cimek (a szövegek), sarga (mely címkék sárgák), idok
                     (relatív esési idők, a kimondáshoz), meret (96 = a karaokénál nem kisebb), szel (.84), padlo (0..1),
                     x, sopres (relatív s), sopres_irany (jobb|bal), mag
"""
import math
import numpy as np, cv2
from PIL import Image, ImageDraw
import diszitok as DZ
from diszitok import Elem, W, H, eo, lin, F

MONT = lambda m: F("Montserrat-VF.ttf", m, 900)      # vastag groteszk, a referencia betűjéhez legközelebb álló meglévő font

def _szo_alfa(sz, m, korv=0):
    """A szó alfa-maszkja (float 0..1), szorosan kivágva."""
    f = MONT(m); bb = f.getbbox(sz, stroke_width=korv)
    im = Image.new("L", (bb[2] - bb[0] + 4, bb[3] - bb[1] + 4), 0)
    ImageDraw.Draw(im).text((2 - bb[0], 2 - bb[1]), sz, font=f, fill=255, stroke_width=korv, stroke_fill=255)
    return np.asarray(im, np.float32) / 255

def _ragaszt(A, al, x0, y0):
    """`al` beírása a teljes kockás A-ba (max), a kép szélén levágva."""
    h_, w_ = al.shape; ya, yb = max(0, y0), min(H, y0 + h_); xa, xb = max(0, x0), min(W, x0 + w_)
    if ya < yb and xa < xb: A[ya:yb, xa:xb] = np.maximum(A[ya:yb, xa:xb], al[ya - y0:yb - y0, xa - x0:xb - x0])

def _alak(mk):
    """Az RVM-maszkból csak a legnagyobb összefüggő folt (a beszélő) marad: a márványasztal, ablak hamis foltjai nem
    maradhatnak világosak a sötétített háttérben (2026-11-29, MZA_R4_PROBA: fehér „felhő” az asztalon). A szél lágy marad."""
    if mk is None: return None
    k = (cv2.resize(mk, (W // 4, H // 4), interpolation=cv2.INTER_AREA) > 0.5).astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats(k, connectivity=8)
    if n <= 2: return mk
    tart = (lab == 1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA]))).astype(np.uint8)
    tart = cv2.resize(cv2.dilate(tart, np.ones((5, 5), np.uint8)), (W, H), interpolation=cv2.INTER_LINEAR).astype(np.float32)
    return mk * tart

def _lyuk_tolt(mk):
    """A maszk belső lyukainak betömése (2026-12-05, MZA_26_12_10: a sötétített háttér foltokban átütött a kabáton).
    Csak a külső körvonal számít; a szél a lágy eredeti marad (a kitöltés kissé szűkítve)."""
    k = (cv2.resize(mk, (W // 4, H // 4), interpolation=cv2.INTER_AREA) > 0.5).astype(np.uint8)
    cs, _ = cv2.findContours(k, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    t = np.zeros_like(k); cv2.drawContours(t, cs, -1, 1, -1)
    t = cv2.resize(cv2.erode(t, np.ones((3, 3), np.uint8)), (W, H), interpolation=cv2.INTER_LINEAR).astype(np.float32)
    return np.maximum(mk, t)

# ================================================================ T19 blackout
class Blackout(Elem):
    tipus = "kep"; hely = None; kell_maszk = True; kiirja = False
    betoltes = staticmethod(lambda p: p.get("be_ido", 0.35))
    hangok = [("08_penz_vasarlas/villanykapcsolo_02.wav", -0.02, -16), ("01_atmenetek/boom_03.wav", 0.0, -18)]
    def doboz(self): return None
    def elhelyez(self, ctx):
        super().elhelyez(ctx)
        p = self.p; sz = p.get("szoveg", "vaksötét.")
        szel = p.get("szel", 0.90) * W
        m = int(300 * szel / _szo_alfa(sz, 300).shape[1]); al = _szo_alfa(sz, m)
        y_also = p.get("y_also", self.fej_teto + 0.05) * H
        y0 = int(y_also - al.shape[0])
        if y0 < 0.115 * H and "y_also" not in p:   # a felső UI-sávba érne: kisebb szó (min. .62 W), a maradékkal lejjebb
            m2 = max(int(m * 0.62 / p.get("szel", 0.90)), int(m * (y_also - 0.115 * H) / al.shape[0]))
            if m2 < m: m = m2; al = _szo_alfa(sz, m)
            y0 = max(int(0.115 * H), int(y_also - al.shape[0]))
        self.A = np.zeros((H, W), np.float32); _ragaszt(self.A, al, int((W - al.shape[1]) / 2), y0)
        self.kozep = (W / 2, y0 + al.shape[0] / 2)
        self.szin = np.array(p.get("szin", [255, 222, 92]), np.float32)
        print(f"  blackout {getattr(self, 'id', '')}: „{sz}” {m}px, y {y0 / H:.2f}–{(y0 + al.shape[0]) / H:.2f} (fej teteje {self.fej_teto:.2f})", flush=True)
    def kep(self, f, t, ctx):
        p = self.p; tt = t - self.t0; d = p.get("be_ido", 0.35)
        ki = lin((self.t1 - t) / p.get("ki_ido", 0.10))
        sot = eo(lin(tt / 0.12)) * ki                                        # a sötétedés gyors (R4: ~2 kocka)
        q = eo(lin(tt / d)); s = 1.45 - 0.45 * q                              # nagyból kicsire, elmosásból élesre
        cx, cy = self.kozep
        M = np.array([[s, 0, cx * (1 - s)], [0, s, cy * (1 - s)]], np.float32)
        A = cv2.warpAffine(self.A, M, (W, H), flags=cv2.INTER_LINEAR)
        sig = 22 * (1 - q)
        if sig > 0.6: A = cv2.GaussianBlur(A, (0, 0), sig)
        A = A * lin(tt / 0.1) * ki
        g = cv2.GaussianBlur(A, (0, 0), 34) * 0.85 + cv2.GaussianBlur(A, (0, 0), 9) * 0.55   # ragyogás
        sz = f.mean(axis=2, keepdims=True)
        hat = (f * 0.75 + sz * 0.25) * (1 - (1 - p.get("sotet", 0.30)) * sot)  # sötétebb, kissé fakóbb háttér
        hat = np.minimum(255, hat + g[..., None] * self.szin * 0.6)
        hat = hat * (1 - A[..., None]) + self.szin * A[..., None]
        mk = _alak(ctx.maszk(ctx.gi))
        if mk is None: return hat
        if p.get("lyuk_tolt"): mk = _lyuk_tolt(mk)   # param: a maszk belső lyukai ne sötétedjenek
        mk = mk[..., None]; return hat * (1 - mk) + f * mk

# ================================================================ T20 jelenet_szoveg
class JelenetSzoveg(Elem):
    tipus = "kep"; hely = None; kell_maszk = True; kiirja = False
    betoltes = staticmethod(lambda p: (p.get("sor_idok") or [0, 0.6])[-1] + 0.3)
    def doboz(self): return None
    def _idok(self):
        n = len(self.p.get("sorok", ["minden reggel", "hajnalban"]))
        return self.p.get("sor_idok") or [i * 0.6 for i in range(n)]
    def hang_esemenyek(self):
        if "hangok" in self.p: return super().hang_esemenyek()
        nev = getattr(self, "id", "jelenet_szoveg")
        return ([{"fajl": "01_atmenetek/whoosh_rovid_02.wav", "t": round(self.t0 - 0.03, 3), "db": -19, "elem": nev}] +
                [{"fajl": "02_ui_app/pop_0%d.wav" % (1 + i % 3), "t": round(self.t0 + x, 3), "db": -22, "elem": nev}
                 for i, x in enumerate(self._idok())])
    def elhelyez(self, ctx):
        super().elhelyez(ctx)
        p = self.p; sorok = p.get("sorok", ["minden reggel", "hajnalban"])
        szel = p.get("szel", 0.80) * W
        m = min(int(p.get("max_meret", 200)), int(300 * szel / max(_szo_alfa(s, 300).shape[1] for s in sorok)))
        als = [_szo_alfa(s, m) for s in sorok]
        sorkoz = int(m * 0.80)                                     # a sorok szorosan egymás alatt (R4)
        tel = sorkoz * (len(sorok) - 1) + als[-1].shape[0]
        y0 = int(p["y"] * H) if "y" in p else int(max(0.12 * H, (self.fej_teto + 0.06) * H - tel))
        x0 = int(p.get("x", 0.07) * W)
        hely = [(x0, y0 + i * sorkoz) for i in range(len(als))]
        # 2026-12-06 (MZB_26_12_07, a felhasználó: „vigyük följebb, hogy még az alsó is olvasható legyen, … egymásra csúsznak”):
        # "racs": n → a szavak n oszlopos rácsban, átfedés nélkül (alsó élre igazítva), hogy a blokk a fej FÖLÉ férjen
        if p.get("racs"):
            n = int(p["racs"]); gap = 0.35
            sorcs = [list(range(i, min(i + n, len(sorok)))) for i in range(0, len(sorok), n)]
            m = min(int(p.get("max_meret", 200)), int(300 * szel / max(sum(_szo_alfa(sorok[j], 300).shape[1] for j in r) + gap * 300 * (len(r) - 1) for r in sorcs)))
            als = [_szo_alfa(s, m) for s in sorok]
            mag = max(a.shape[0] for a in als); sorkoz = int(mag + 0.12 * m)
            tel = sorkoz * (len(sorcs) - 1) + mag
            y0 = int(p["y"] * H) if "y" in p else int(max(0.12 * H, (self.fej_teto - 0.02) * H - tel))
            hely = [None] * len(als)
            for ri, r in enumerate(sorcs):
                x = x0
                for j in r: hely[j] = (x, y0 + ri * sorkoz + mag - als[j].shape[0]); x += als[j].shape[1] + int(gap * m)
        # sorok: (alfa, 3D-oldal, x, y); a 3D-oldal = a betű lefelé-jobbra kihúzva (enyhe extrudálás)
        self.sorok = []; mely = max(4, m // 22)
        for i, al in enumerate(als):
            ext = np.zeros((al.shape[0] + mely, al.shape[1] + mely), np.float32)
            for k in range(1, mely + 1): ext[k:k + al.shape[0], k:k + al.shape[1]] = np.maximum(ext[k:k + al.shape[0], k:k + al.shape[1]], al)
            self.sorok.append((al, ext) + hely[i])
        # tapéta: apró, ismétlődő szó soronként eltolva (téglakötés), a fal színét sötétíti
        mf = _szo_alfa(p.get("minta", sorok[-1]), int(p.get("minta_meret", 34)))
        tw, th = mf.shape[1] + int(p.get("minta_meret", 34) * 0.9), int(p.get("minta_meret", 34) * 1.55)
        self.T = np.zeros((H, W), np.float32)
        for r, y in enumerate(range(-th, H, th)):
            for x in range(-tw + (r % 2) * tw // 2, W, tw): _ragaszt(self.T, mf, x, y)
        # a minta a falon marad: a fej alja alatt (bútor, asztal) lágyan elfogy (R4: csak a fal mintás)
        ya = (self.fej_also + 0.04) * H; self.T *= np.clip(1 - (np.arange(H, dtype=np.float32)[:, None] - ya) / (0.12 * H), 0, 1)
        self.fej_k = ((self.fej_x) * W, (self.fej_teto + 0.08) * H)
        # 2026-11-29 (a felhasználó: „ez mondjuk kékkel vagy arannyal mehet”): alap a márka kiemelő színe (MZA: arany),
        # "kek" = élénk kék (a falon jól olvasható), "sarga" = a referencia sárgája, vagy [r, g, b]; a 3D-oldal ennek sötétebb árnyalata
        sz = p.get("szin", "marka")
        self.szin = np.array({"marka": DZ.ARANY, "arany": DZ.ARANY, "kek": (38, 104, 226), "sarga": (250, 226, 96)}.get(sz, sz) if isinstance(sz, str) else sz, np.float32)
        self.oldal = np.array(p.get("oldal_szin", self.szin * 0.5), np.float32)
        print(f"  jelenet_szoveg {getattr(self, 'id', '')}: {sorok} {m}px, y {y0 / H:.2f}–{(y0 + tel) / H:.2f} (fej teteje {self.fej_teto:.2f})", flush=True)
    def kep(self, f, t, ctx):
        p = self.p; tt = t - self.t0; ki = lin((self.t1 - t) / p.get("ki_ido", 0.12))
        # tapéta: kör alakban nyílik a fej mögül (R4: ~0,2 s alatt borítja a falat)
        R = eo(lin(tt / 0.25)) * math.hypot(W, H)
        if R < math.hypot(W, H) * 0.999:
            yy, xx = np.ogrid[:H, :W]; nyit = np.clip((R - np.sqrt((xx - self.fej_k[0]) ** 2 + (yy - self.fej_k[1]) ** 2)) / 40 + 0.5, 0, 1)
        else: nyit = 1.0
        out = f * (1 - (self.T * nyit * p.get("minta_er", 0.20) * ki)[..., None])
        A = np.zeros((H, W), np.float32); E = np.zeros((H, W), np.float32)
        for i, (al, ext, x0, y0) in enumerate(self.sorok):
            q = lin((tt - self._idok()[i]) / 0.22)
            if q <= 0: continue
            a = eo(q) * ki; dy = int((1 - eo(q)) * 30)                       # beúszik alulról, átlátszóból
            _ragaszt(E, ext * a, x0, y0 + dy); _ragaszt(A, al * a, x0, y0 + dy)
        if A.any():
            # 2026-12-05 (MZB_26_12_07, a felhasználó: „kapjon egy zöld árnyékot, hogy olvasható legyen”): `arnyek_szin` [r,g,b]
            # (pl. a MZB mélyzöld [31,77,58]) + `arnyek_er` (.45) + `arnyek_blur` (10); kapcsoló nélkül a régi fekete árnyék
            S = np.clip(cv2.GaussianBlur(np.maximum(A, E), (0, 0), p.get("arnyek_blur", 10)) * p.get("arnyek_er", 0.45), 0, 1)
            out = out * (1 - S[..., None]) + np.array(p.get("arnyek_szin", (0, 0, 0)), np.float32) * S[..., None]
            out = out * (1 - E[..., None]) + self.oldal * E[..., None]
            out = out * (1 - A[..., None]) + self.szin * A[..., None]
        mk = _alak(ctx.maszk(ctx.gi))
        if mk is None: return out
        mk = mk[..., None]; return out * (1 - mk) + f * mk

# ================================================================ T18 szóhalom
ESES = 0.36            # egy címke esése (s)

def _cimke_kep(sz, m, sarga):
    """Lekerekített címkedoboz (sötét: fehér betű, sárga: sötét betű), RGBA numpy (prémultiplikálatlan)."""
    f = MONT(m); bb = f.getbbox(sz); px, py = int(m * 0.38), int(m * 0.26)
    w_, h_ = bb[2] - bb[0] + 2 * px, int(m * 0.78) + 2 * py
    im = Image.new("RGBA", (w_, h_), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, w_ - 1, h_ - 1), int(m * 0.28), fill=(246, 226, 74, 255) if sarga else (24, 24, 28, 245))
    d.text((w_ / 2, h_ / 2), sz, font=f, fill=(22, 22, 26) if sarga else (255, 255, 255), anchor="mm")
    return im

class Szohalom(Elem):
    tipus = "reteg"; sajat_hely = True; kiirja = False
    betoltes = staticmethod(lambda p: max(p.get("idok") or [0.0]) + ESES)
    def _idok(self):
        n = len(self.p.get("cimek", [])); return self.p.get("idok") or [i * 0.3 for i in range(n)]
    def _sopres(self): return self.p.get("sopres", (self.t1 - self.t0) - 0.24)
    def hang_esemenyek(self):
        if "hangok" in self.p: return super().hang_esemenyek()
        nev = getattr(self, "id", "szohalom")
        h = [{"fajl": "02_ui_app/pop_0%d.wav" % (1 + i % 3), "t": round(self.t0 + x + ESES, 3), "db": -20, "elem": nev}
             for i, x in enumerate(self._idok())]
        return h + [{"fajl": "01_atmenetek/swipe_01.wav", "t": round(self.t0 + self._sopres(), 3), "db": -16, "elem": nev}]
    def doboz(self): return getattr(self, "foglalt", None)
    def elhelyez(self, ctx):
        super().elhelyez(ctx)
        p = self.p; cimek = p.get("cimek", []); sarga = set(p.get("sarga", cimek[1::3]))
        m = int(p.get("meret", 96)); self.kepek = [_cimke_kep(c, m, c in sarga) for c in cimek]
        fejek = [ctx.fej(i) for i in range(int(self.t0 * ctx.fps), int(self.t1 * ctx.fps)) if ctx.fej(i)]
        # a fej-doboz a szakasz BURKOLÓJA (+3%): az eső címke sehol nem érhet bele
        self.fej = ((min(f[0] for f in fejek) - .03) * W, (min(f[1] for f in fejek) - .03) * H,
                    (max(f[2] for f in fejek) + .03) * W, (max(f[3] for f in fejek) + .03) * H) if fejek else (.35 * W, .2 * H, .65 * W, .5 * H)
        # halmozás: alsó sor balról jobbra a szélességig, a következő sor ráül, kissé eltolva (téglakötés)
        hk = max(k.height for k in self.kepek); szel = p.get("szel", 0.84) * W; koz = int(m * 0.12)
        sorok = [[]]; sw = 0
        for i, k in enumerate(self.kepek):
            if sorok[-1] and sw + koz + k.width > szel: sorok.append([]); sw = 0
            sorok[-1].append(i); sw += k.width + (koz if sw else 0)
        # 2026-11-29 (a felhasználó: „legyen egy kicsit összevisszább a halom… egymásra is csúszhatnak, nem kell mindegyiknek
        # vízszintesnek lennie”, R4 17,8–18,5 s): a címke ferdén áll meg (±`ferde` [8, 20]°, véletlen előjel), a sorok
        # egymásba csúsznak (`atfedes` .25 a címke magasságából), és oldalra is elcsúsznak egymáshoz képest
        fmin, fmax = p.get("ferde", [8, 20]); atf = float(p.get("atfedes", 0.25))
        rng = np.random.RandomState(int(p.get("mag", 3)))
        def _hh(k, sz): return (k.width * abs(math.sin(math.radians(sz))) + k.height * abs(math.cos(math.radians(sz)))) / 2
        cx = p.get("x", min(0.83 - szel / 2 / W, max(0.06 + szel / 2 / W, self.fej_x))) * W
        self.cel = [None] * len(cimek); y_alj = 0.0                         # y_alj: az előző sor teteje (relatív, felfelé negatív)
        for r, sor in enumerate(sorok):
            sw = sum(self.kepek[i].width for i in sor) + koz * (len(sor) - 1)
            x = cx - sw / 2 + float(rng.uniform(-0.45, 0.45)) * m
            szogek = {i: float(rng.uniform(fmin, fmax)) * (1 if rng.rand() < .5 else -1) for i in sor}
            for i in sor:
                k = self.kepek[i]; hh = _hh(k, szogek[i])
                # a ferde címke sarka az alatta lévő sor tetejére ér, kicsit belecsúszva (átfedés)
                self.cel[i] = [x + k.width / 2, y_alj - hh + (atf * k.height if r else 0), szogek[i]]
                x += k.width + koz
            y_alj = min(self.cel[i][1] - _hh(self.kepek[i], self.cel[i][2]) * 0.55 for i in sor)
        teto = min(c[1] - _hh(self.kepek[i], c[2]) for i, c in enumerate(self.cel))   # relatív a padlóhoz
        padlo = p.get("padlo", min(0.80, self.fej[3] / H + 0.04 - teto / H)) * H
        for i, c in enumerate(self.cel):
            c[1] += padlo
            k = self.kepek[i]; hw = (k.width * abs(math.cos(math.radians(c[2]))) + k.height * abs(math.sin(math.radians(c[2])))) / 2
            c[0] = min(0.85 * W - hw, max(0.03 * W + hw, c[0]))           # a ferde címke se lógjon ki / az ikonsávba
        self.cel = [tuple(c) for c in self.cel]
        self.padlo, self.vonal = padlo, (cx - szel / 2 - 20, cx + szel / 2 + 20)
        self.foglalt = ((padlo + teto) / H - 0.01, padlo / H + 0.01)
        # indulás: a képen kívül fentről. Ha a cél a fej alatt van, a címke a fej MELLETT (oldalsávban) esik le az áll
        # vonaláig, onnan csúszik be a helyére (mint a vállról lecsúszva); így az arcot/fejet sosem érinti.
        self.indul = []
        for i, (tx, ty, sz) in enumerate(self.cel):
            kw, kh = self.kepek[i].size; forg = float(rng.uniform(150, 320)) * (1 if rng.rand() < .5 else -1)
            sy = -math.hypot(kw, kh) / 2 - 40; yb = self.fej[3] + _hh(self.kepek[i], sz) + 24
            jelolt = [(tx, ty)]                                               # egyenes esés, ha szabad
            for irany in ((-1, 1) if tx < (self.fej[0] + self.fej[2]) / 2 else (1, -1)):
                jelolt.append(((self.fej[0] - kw / 2 - 30) if irany < 0 else (self.fej[2] + kw / 2 + 30), yb))
            for sx, yb_ in jelolt:
                self.indul.append((sx, sy, yb_, forg))
                if not any(self._utkozik(*self._palya(i, u), kw, kh) for u in np.linspace(0, 1, 80)): break
                self.indul.pop()
            else: raise ValueError(f"szohalom: a(z) {cimek[i]} címke nem tud a fej mellett leesni (padlo/x/szel)")
        print(f"  szohalom {getattr(self, 'id', '')}: {len(cimek)} címke, {len(sorok)} sor, padló y {padlo / H:.2f}, "
              f"fej alja {self.fej[3] / H:.2f}", flush=True)
    def _palya(self, i, u):
        """(x, y, szög) az esés `u` (0..1) pontjában: gyorsuló esés az oldalsávban yb-ig, aztán lassuló becsúszás."""
        tx, ty, sz = self.cel[i]; sx, sy, yb, forg = self.indul[i]; rot = sz + forg * (1 - u) ** 1.5
        if (sx, yb) == (tx, ty): return tx, sy + (ty - sy) * u * u, rot
        if u < 0.72: v = u / 0.72; return sx, sy + (yb - sy) * v * v, sz + forg * (1 - v) ** 1.5   # a forgás az áll vonaláig kifut
        e = eo((u - 0.72) / 0.28); return sx + (tx - sx) * e, yb + (ty - yb) * e, sz
    def _utkozik(self, x, y, szog, kw, kh):
        """A forgatott címke burkoló téglalapja (+ 12 px a mozgáselmosásnak) belemetsz-e a fej-dobozba."""
        c, s_ = abs(math.cos(math.radians(szog))), abs(math.sin(math.radians(szog)))
        hw, hh = (kw * c + kh * s_) / 2 + 12, (kw * s_ + kh * c) / 2 + 12; x0, y0, x1, y1 = self.fej
        return x0 - hw < x < x1 + hw and y0 - hh < y < y1 + hh
    def _allapot(self, i, tt):
        """(x, y, szög, látszik) a címkére a szakasz `tt` idejében."""
        tx, ty, sz = self.cel[i]; u = (tt - self._idok()[i]) / ESES
        if u <= 0: return None
        if u < 1: return self._palya(i, u)
        ut = tt - self._idok()[i] - ESES                                         # landolás: kis visszapattanás
        y = ty - 26 * math.exp(-ut * 14) * abs(math.sin(ut * 22))
        # a később ráeső címkék kicsit lenyomják (rezgés)
        for j, x_ in enumerate(self._idok()):
            dj = tt - x_ - ESES
            if j != i and 0 < dj < 0.2 and self.cel[j][1] < ty: y += 7 * math.sin(dj * 30) * math.exp(-dj * 15)
        x = tx
        so = tt - self._sopres()
        if so > 0: x += (W * 1.3) * (so / 0.22) ** 2 * self.sopr_irany          # kisöprés oldalra (gyorsul)
        return x, y, sz
    def rajzol(self, t, ctx):
        tt = t - self.t0; r = reteg_f = np.zeros((H, W, 4), np.float32)
        self.sopr_irany = 1 if self.p.get("sopres_irany", "jobb") == "jobb" else -1
        N = 7
        for i, k in enumerate(self.kepek):
            for s in range(N):                                                  # mozgáselmosás: 7 al-minta 1,3 kockányi időn
                st = self._allapot(i, tt - (N - 1 - s) / (N - 1) * 1.3 / 30)
                if st is None: continue
                x, y, sz = st
                kr = k.rotate(sz, resample=Image.BICUBIC, expand=True)
                a = np.asarray(kr, np.float32); a[..., :3] *= a[..., 3:4] / 255     # prémultiplikált
                x0, y0 = int(x - kr.width / 2), int(y - kr.height / 2)
                ya, yb = max(0, y0), min(H, y0 + kr.height); xa, xb = max(0, x0), min(W, x0 + kr.width)
                if ya < yb and xa < xb: r[ya:yb, xa:xb] += a[ya - y0:yb - y0, xa - x0:xb - x0] / N
        # a „padló”: vékony fehér vonal (R4), a kisöpréssel eltűnik
        va = lin(tt / 0.15) * lin((self._sopres() + 0.1 - tt) / 0.1) * 200
        if va > 0:
            cv2.line(r, (int(self.vonal[0]), int(self.padlo + 3)), (int(self.vonal[1]), int(self.padlo + 3)), (va, va, va, va), 4, cv2.LINE_AA)
        al = np.clip(r[..., 3], 0, 255); rgb = np.where(al[..., None] > 0, r[..., :3] * 255 / np.maximum(al[..., None], 1e-3), 0)
        out = Image.fromarray(np.dstack([np.clip(rgb, 0, 255), al]).astype(np.uint8), "RGBA")
        return DZ.arnyek(out, 8, 120, (0, 5)) if out.getbbox() else None

DZ.ELEMEK.update({"blackout": Blackout, "jelenet_szoveg": JelenetSzoveg, "szohalom": Szohalom})

if __name__ == "__main__":   # önellenőrzés: a szó kifér, a háttér sötétedik, az alak (maszk = 1) változatlan
    class _C:
        fps = 30; mappa = ""; gi = 0
        @staticmethod
        def fej(i): return (0.4, 0.3, 0.6, 0.5)
        @staticmethod
        def maszk(i): m = np.zeros((H, W), np.float32); m[960:, :] = 1; return m
    b = Blackout(0, 1.4); b.elhelyez(_C())
    f = np.full((H, W, 3), 200, np.float32); o = b.kep(f, 0.8, _C())
    assert o[1500, 500].tolist() == [200, 200, 200], "az alak megváltozott"
    assert o[100, 20].mean() < 100, "a háttér nem sötétedett"
    assert b.A.any() and b.A[:int(0.11 * H)].max() == 0, "a szó a felső UI-sávba lóg"
    j = JelenetSzoveg(0, 2.0); j.elhelyez(_C()); o = j.kep(f, 1.5, _C())
    assert o[1500, 500].tolist() == [200, 200, 200] and o[:900].min() < 150, "jelenet_szoveg: alak változott / nincs szöveg"
    _C.fej = staticmethod(lambda i: (0.4, 0.22, 0.6, 0.40))   # a halomnak a fej alatt hely kell (közeli/félközeli)
    s = Szohalom(0, 3.0, cimek=["REGGEL", "KÁVÉ", "VAKSÖTÉT", "KÉTSÉGBEESÉS"], idok=[0, .4, .8, 1.2]); s.elhelyez(_C())
    for tt in np.arange(0, 3.0, 1 / 30):   # az arcra (fej-doboz) soha nem ér címke
        im = s.rajzol(tt, _C())
        if im is None: continue
        a = np.asarray(im)[..., 3]; x0, y0, x1, y1 = (int(v) for v in s.fej)
        assert a[max(0, y0):y1, x0:x1].max() < 60, f"szohalom: a fejre ér @{tt:.2f}"
    assert s.rajzol(1.9, _C()).getbbox()[3] <= s.padlo + 40, "szohalom: a padló alá lóg"
    print("elemek_r4_szoveg: önellenőrzés rendben")
