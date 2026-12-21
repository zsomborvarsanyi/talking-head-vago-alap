"""Automatikus színkorrekció (color grading) klipenként, egységesítve. Token nélkül fut.

Működés (klipenként):
  1. mintavétel a klip néhány kockájából (kicsiben),
  2. korrekció: fehéregyensúly (szürke-világ, csak a középtónusokból, mérsékelve), expozíció + kontraszt (0,5–99,5%
     percentilis nyújtás a fényességen, a kiégett ég/nap nem számít bele), enyhe S-görbe, csúcsfény-tömörítés,
  3. „look” (opcionális): csatornánkénti görbék = split toning (meleg/arany csúcsfények, mélykék árnyékok) + telítettség.
  Minden lépés 1D LUT (csatornánként 256 elem) + egy telítettség-keverés, ezért kockánként gyors.

Használat (próba):  python szinkorrekcio.py <video.mp4> <ki.jpg> t1 t2 ...   (eredeti + változatok egymás mellett)
Könyvtárként:       from szinkorrekcio import klip_lut, alkalmaz;  lut = klip_lut(kockak, look="marka"); kep = alkalmaz(kep, lut)
"""
import subprocess, sys
import numpy as np, cv2

LOOKOK = {
    "nincs":    dict(meleg=0.0, hideg=0.0, telit=1.00, kontraszt=0.00),
    "termeszetes": dict(meleg=0.0, hideg=0.0, telit=1.04, kontraszt=0.10),
    "marka":    dict(meleg=1.0, hideg=0.8, telit=1.08, kontraszt=0.18),   # arany fények, mélykék árnyék
    "filmes":   dict(meleg=1.6, hideg=1.6, telit=0.88, kontraszt=0.34),
    # 2026-11-13 MZA_26_11_19: „a táj élettel telibb, az arc ne színeződjön el” -> vibrance bőrtónus-védelemmel
    "elenk":    dict(meleg=0.0, hideg=0.0, telit=1.00, kontraszt=0.14, vibrance=0.75),
    # 2026-11-27 MZA_26_12_02: csak a HÁTTÉRRE (felirat.py beallitas.hatter_szin, RVM-maszkon kívül), az alak a rendes lookot kapja
    "hatter":   dict(meleg=0.5, hideg=0.0, telit=1.28, kontraszt=0.18, vibrance=0.7),
    # 2026-11-28 MZB_26_12_01: „a háttér élénk, a zöldek jöjjenek ki, a bőrszín ne változzon” -> csak a háttérre (PROFILOK)
    "hatter_zold": dict(meleg=0.2, hideg=0.0, telit=1.18, kontraszt=0.16, vibrance=0.6, zold=0.55),
}

# Elnevezett színprofilok: diszites.json beallitas.szin_profil = "<név>" -> kitölti a szinkorrekcio/szin_erosseg/hatter_szin kulcsokat
# (a kézzel megadott kulcs felülírja). A felhasználó a nevet mondja a kérésben („élénk zöld” = elenk_zold).
PROFILOK = {
    "elenk_zold": {"szinkorrekcio": "termeszetes", "szin_erosseg": 0.5, "hatter_szin": {"look": "hatter_zold", "erosseg": 1.0}},
}

def _gorbe(x, kontraszt):
    """S-görbe (x 0..1) + csúcsfény-tömörítés (a felső 15%-ot lágyan összenyomja: kiégett ég/nap)."""
    s = x + kontraszt * (x - 0.5) * (1 - np.abs(2 * x - 1)) * 2 * 0.5
    t = 0.85
    s = np.where(s > t, t + (1 - t) * np.tanh((s - t) / (1 - t)), s)
    return np.clip(s, 0, 1)

def klip_lut(kockak, look="termeszetes", erosseg=0.5):
    """kockak: RGB uint8 képek listája ugyanabból a klipből -> (lut[3,256], telitettség).
    erosseg: 0 = eredeti, 1 = teljes korrekció; a felhasználónak mindegyik változat erős volt (2026-11-06) -> alap 0,5."""
    if look == "eredeti" or erosseg <= 0:
        return np.stack([np.arange(256, dtype=np.uint8)] * 3), 1.0, 0.0
    p = LOOKOK[look]
    minta = np.concatenate([cv2.resize(k, (180, 320), interpolation=cv2.INTER_AREA).reshape(-1, 3) for k in kockak]).astype(np.float32)
    lum = minta @ np.array([0.299, 0.587, 0.114], np.float32)
    # fehéregyensúly: csak középtónusok (se árnyék, se kiégett), mérsékelt (50%) korrekció
    kozep = (lum > 40) & (lum < 215)
    atl = minta[kozep].mean(0) if kozep.sum() > 100 else minta.mean(0)
    erosit = atl.mean() / np.maximum(atl, 1); erosit = 1 + (erosit - 1) * 0.5
    # expozíció/kontraszt: percentilis nyújtás (a 99,5% fölötti fény = ég/nap, kimarad)
    lo, hi = np.percentile(lum, 0.5), np.percentile(lum, 99.5)
    lo = min(lo, 30.0); hi = max(hi, 200.0)          # ne nyújtsuk túl a már jó képet
    x = np.arange(256, dtype=np.float32)
    luts = []
    for c in range(3):
        v = np.clip((x * erosit[c] - lo) / (hi - lo), 0, 1)
        v = _gorbe(v, p["kontraszt"])
        # split toning: árnyék (v<.5) kék felé, csúcsfény (v>.5) arany felé
        arny = np.clip(1 - v * 2, 0, 1) ** 1.5; feny = np.clip(v * 2 - 1, 0, 1) ** 1.2
        hid = {0: -0.020, 1: 0.004, 2: 0.035}[c] * p["hideg"]
        mel = {0: 0.030, 1: 0.012, 2: -0.035}[c] * p["meleg"]
        v = np.clip(v + arny * hid + feny * mel, 0, 1)
        v = x / 255 * (1 - erosseg) + v * erosseg          # erősség: keverés az eredetivel
        luts.append(np.clip(v * 255, 0, 255).astype(np.uint8))
    return np.stack(luts), 1 + (p["telit"] - 1) * erosseg, p.get("vibrance", 0.0), p.get("zold", 0.0) * erosseg

def _vibrance(ki, mennyi):
    """A fakó színeket erősíti jobban (táj, ég, növényzet); a bőrtónus-árnyalat (narancs-vörös) érintetlen marad."""
    hsv = cv2.cvtColor(ki, cv2.COLOR_RGB2HSV).astype(np.float32)
    h, s = hsv[..., 0], hsv[..., 1] / 255
    tav = np.abs(h - 12); tav = np.minimum(tav, 180 - tav)      # OpenCV H 0..180, bőr ≈ 12 (24°)
    bor = np.clip((18 - tav) / 8, 0, 1)                          # ±10 teljes védelem, ±18-ig lágy átmenet
    semleges = np.clip((s - 0.06) / 0.10, 0, 1)                   # fehér/szürke (pulóver, felhő) se kékülön el
    hsv[..., 1] = np.clip(s * (1 + mennyi * (1 - s) * (1 - bor) * semleges), 0, 1) * 255
    return cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2RGB)

def _zold(ki, mennyi):
    """Növényzet: a sárgászöld-zöld árnyalatok (H 28-90) telítettebbek, a sárgászöld a dúsabb zöld felé fordul, kicsit világosabb.
    A bőr (H ~12) kívül esik; a felirat.py ezt amúgy is csak az alak-maszkon kívül használja."""
    hsv = cv2.cvtColor(ki, cv2.COLOR_RGB2HSV).astype(np.float32)
    h, s, v = hsv[..., 0], hsv[..., 1] / 255, hsv[..., 2] / 255
    suly = np.clip((h - 22) / 10, 0, 1) * np.clip((96 - h) / 10, 0, 1) * np.clip((s - 0.08) / 0.12, 0, 1)
    hsv[..., 1] = np.clip(s * (1 + mennyi * 0.9 * suly), 0, 1) * 255
    hsv[..., 0] = h + suly * np.clip((48 - h) / 20, 0, 1) * 5 * mennyi          # sárgászöld -> zöld
    hsv[..., 2] = np.clip(v * (1 + 0.10 * mennyi * suly), 0, 1) * 255
    return cv2.cvtColor(np.clip(hsv, 0, 255).astype(np.uint8), cv2.COLOR_HSV2RGB)

def alkalmaz(kep, lut):
    tabla, telit, *vib = lut
    ki = np.dstack([cv2.LUT(kep[..., c], tabla[c]) for c in range(3)])
    if abs(telit - 1) > 0.005:
        sz = cv2.cvtColor(ki, cv2.COLOR_RGB2GRAY)[..., None].astype(np.float32)
        ki = np.clip(sz + (ki.astype(np.float32) - sz) * telit, 0, 255).astype(np.uint8)
    if vib and vib[0] > 0:
        ki = _vibrance(ki, vib[0])
    if len(vib) > 1 and vib[1] > 0:
        ki = _zold(ki, vib[1])
    return ki

# 2026-12-12 (K1212, a felhasználó jóváhagyta a „D” változatot): olcsó háttér-színezés teljes videós RVM nélkül.
# Gépenkénti kapcsoló: config "elenk_zold_olcso": true (felirat.py). A hatter_szin LUT-jából csak a görbe (kontraszt + melegítés)
# megy, utána erős zöld–kék (H 35..125 = 70..250°) telítés; az alak a kis (288x512) multiclass-maszkon belül a rendes lookot kapja.
# Mérés és összevetés: Videóvágás/_koteg_1212/elenk_zold_proba (proba2.py D, JEGYZET.md).
def _zold_kek(kep):
    hsv = cv2.cvtColor(kep, cv2.COLOR_RGB2HSV).astype(np.float32)
    h, s, v = hsv[..., 0], hsv[..., 1] / 255, hsv[..., 2] / 255
    w = np.clip((h - 27) / 8, 0, 1) * np.clip((133 - h) / 8, 0, 1) * np.clip((s - 0.06) / 0.10, 0, 1)   # szürke/fehér kimarad
    hsv[..., 1] = np.clip(s * (1 + w * (0.30 + 0.80 * (1 - s))), 0, 1) * 255
    zw = w * np.clip((96 - h) / 10, 0, 1)                         # növényzet-zöld: dúsabb és kicsit világosabb
    hsv[..., 1] = np.clip(hsv[..., 1] * (1 + 0.70 * zw), 0, 255)
    hsv[..., 2] = np.clip(v * (1 + 0.08 * zw), 0, 1) * 255
    return cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2RGB)

def hatter_olcso(kep, lut, lut_h, kis_maszk):
    """kep: RGB uint8 (H, W); kis_maszk: uint8 alakmaszk (pl. 512x288, 255 = alak) vagy None -> RGB uint8."""
    base = alkalmaz(kep, lut)
    if kis_maszk is None: return base   # nincs alakmaszk: a bőr biztonsága előbbre való, csak a rendes look
    hz = _zold_kek(alkalmaz(kep, (lut_h[0], 1.0, 0.0, 0.0)))
    k = cv2.dilate(np.asarray(kis_maszk).astype(np.float32) / 255, np.ones((5, 5), np.uint8))
    k = cv2.GaussianBlur(cv2.resize(k, (kep.shape[1], kep.shape[0]), interpolation=cv2.INTER_LINEAR), (0, 0), 14)
    m = np.clip((k - 0.25) / 0.4, 0, 1)[..., None]
    return (hz * (1 - m) + base * m).astype(np.uint8)

def kiegyenlito_meres(video, fps=30, w=108, klipek=None):
    """2026-12-05 (MZA_26_12_08): a telefon a snit KÖZEPÉN (ráközelítéskor) átállította a fehéregyensúlyt, a kép fele olyan
    telített és hidegebb lett; a klipenkénti LUT ezt nem éri utol. Kockánként mér (telítettség, R-B melegség), és a videó
    mediánjához képest LEMARADÓ kockákra ad emelést (csak felfelé, kis tűréssel, 0,3 s-os simítással).
    -> (telitettseg_szorzo[n], melegseg_eltolas[n]) kockánként. Kapcsoló: diszites.json beallitas.szin_kiegyenlites."""
    h = int(round(w * 16 / 9 / 2)) * 2
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", video, "-vf", f"fps={fps},scale={w}:{h}", "-f", "rawvideo",
                        "-pix_fmt", "rgb24", "-"], capture_output=True)
    a = np.frombuffer(r.stdout, np.uint8).reshape(-1, h, w, 3).astype(np.float32)
    mx, mn = a.max(3), a.min(3)
    sat = ((mx - mn) / (mx + 1)).mean((1, 2)); meleg = (a[..., 0] - a[..., 2]).mean((1, 2))
    kieg = (a.mean(3) > 245).mean((1, 2)) > 0.3              # kiégett kocka: nincs mit visszahozni, színt sem húzunk rá
    # viszonyítás klipenként (a snit beállt állapota = 75. percentilis), hogy a más tartalmú snit (szürke fakéreg) ne kapjon emelést
    ref_s, ref_m = np.full(len(sat), np.median(sat)), np.full(len(sat), np.median(meleg))
    for be, ki in (klipek or []):
        i0, i1 = int(round(be * fps)), min(len(sat), int(round(ki * fps)))
        jo = ~kieg[i0:i1]
        if jo.sum() > 5: ref_s[i0:i1], ref_m[i0:i1] = np.percentile(sat[i0:i1][jo], 75), np.percentile(meleg[i0:i1][jo], 75)
    g = np.clip(ref_s / np.maximum(sat, 1e-3), 1, 2.2) - 1
    g = 1 + np.maximum(0, g - 0.10)                                  # 10% alatti eltérés: érintetlen (nem ugrik, csak indul)
    dw = np.clip(np.maximum(0, ref_m - meleg - 4), 0, 30)
    g[kieg], dw[kieg] = 1, 0
    k = np.ones(9) / 9
    sim = lambda x: np.convolve(np.pad(x, 4, mode="edge"), k, "valid")
    return sim(g), sim(dw)

def kiegyenlit(kep, g, dw):
    if g <= 1.005 and dw < 0.5: return kep
    f = kep.astype(np.float32)
    sz = (f @ np.array([0.299, 0.587, 0.114], np.float32))[..., None]
    f = sz + (f - sz) * g
    f[..., 0] += dw / 2; f[..., 2] -= dw / 2
    return np.clip(f, 0, 255).astype(np.uint8)

def kocka(video, t, w=540):
    r = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(t), "-i", video, "-frames:v", "1", "-vf", f"scale={w}:-2",
                        "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True)
    h = len(r.stdout) // (w * 3); return np.frombuffer(r.stdout, np.uint8).reshape(h, w, 3)

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8"); sys.stderr.reconfigure(encoding="utf-8")
    video, ki, idok = sys.argv[1], sys.argv[2], [float(x) for x in sys.argv[3:]]
    sorok = []
    for t in idok:
        k = kocka(video, t); minta = [kocka(video, t + d) for d in (-0.6, 0, 0.6)]
        cella = [k] + [alkalmaz(k, klip_lut(minta, l)) for l in ("termeszetes", "elenk", "marka")]
        sorok.append(np.hstack(cella))
    lap = np.vstack(sorok)[..., ::-1].copy()
    for i, n in enumerate(["eredeti", "A termeszetes", "B elenk", "C marka-look"]):
        cv2.rectangle(lap, (i * 540, 0), (i * 540 + 300, 44), (0, 0, 0), -1)
        cv2.putText(lap, n, (i * 540 + 10, 32), cv2.FONT_HERSHEY_SIMPLEX, 0.95, (0, 255, 255), 2)
    open(ki, "wb").write(cv2.imencode(".jpg", lap, [cv2.IMWRITE_JPEG_QUALITY, 85])[1].tobytes())   # 2026-11-09: ékezetes út; print(ki)
