"""Interjú-ág (INTV, 2026-11-18, INTV_26_11_05): a kérdező kérdései Remy-hanggal (+45%) + teljes képes kérdéskártya.
A felvételen a kérdező (a felhasználó) hangja van, ezért a kérdést gépi hang mondja ki; a szöveg szavanként, a kimondás
pillanatában úszik be (éjkék háttér, arany kiemelés, „N. KÉRDÉS” címke, forgó kérdőjel, kirajzolódó ház-ikon, INTV-színek).

Használat:  python -I interju_kartya.py <videomappa>
Bemenet <videomappa>/kerdesek_be.json:
  {"kerdesek": [{"kiir": "És miért döntöttetek az MINTA Team mellett?",
                 "kimond": "És miért döntöttetek az Emhauz Tím mellett?",   # fonetikus márkanév; szószáma = a kiir szószáma
                 "kiemel": ["MINTA", "TEAM"]}]}
Kimenet <videomappa>/_kartya/: kartya<N>.mp4 (1080x1920, 30 fps, AAC; a hang 0,3 s-tól), kartya<N>_minta.jpg, kerdesek.json.
A vagas.json-ba szegmensként: {"be": 0, "ki": <hossz>, "forras": "<abszolút út>/_kartya/kartyaN.mp4", "jel_ok": true}.
"""
import asyncio, json, math, os, subprocess, sys
import edge_tts
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1080, 1920, 30
BETU = os.path.join(os.path.dirname(os.path.abspath(__file__)), "betuk")
VOICE, RATE = "fr-FR-RemyMultilingualNeural", "+45%"
ARANY, EJ, FEHER = (34, 133, 187), (28, 21, 15), (255, 255, 255)
ELO, UTO = 0.30, 0.60  # hang előtti / utáni idő (s)

def font(nev, m): return ImageFont.truetype(os.path.join(BETU, nev), m)
def ease(x): x = max(0.0, min(1.0, x)); return 1 - (1 - x) ** 3
def back(x):  # túllövős beúszás
    x = max(0.0, min(1.0, x)); c = 1.7; return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2

def tordel(szavak, f, maxw):
    sorok, sor = [], []
    for s in szavak:
        if sor and f.getlength(" ".join(sor + [s])) > maxw: sorok.append(sor); sor = []
        sor.append(s)
    return sorok + [sor]

def hatter(t, n):
    im = Image.new("RGB", (W, H), EJ); d = ImageDraw.Draw(im, "RGBA")
    for r in range(900, 0, -60):  # halvány radiális fény középen
        d.ellipse([W / 2 - r, H * .46 - r, W / 2 + r, H * .46 + r], fill=(40, 38, 70, 10))
    for k in range(7):  # átlós arany csíkok söpörnek át
        x = -600 + ((t * 900 + k * 260) % 2400)
        d.polygon([(x, 0), (x + 40, 0), (x - 1000, H), (x - 1040, H)], fill=ARANY + (14,))
    return im

def kocka(t, q, n):
    im = hatter(t, n); d = ImageDraw.Draw(im, "RGBA"); L = q["hossz"] + ELO + UTO
    # óriás, lassan forgó kérdőjel a háttérben
    qf = font("Anton-Regular.ttf", 1100); qm = Image.new("L", (900, 1300), 0)
    ImageDraw.Draw(qm).text((450, 650), "?", font=qf, fill=int(34 * ease(t / .5)), anchor="mm")
    qm = qm.rotate(-8 + 6 * math.sin(t * 1.3), resample=Image.BICUBIC)
    im.paste(Image.new("RGB", qm.size, ARANY), (int(W / 2 - 450 + 120), int(H * .44 - 650)), qm)
    # szavak
    szo = [s["w"] for s in q["kiir_szavak"]]; f = font("Anton-Regular.ttf", q["meret"])
    sorok = tordel(szo, f, W * .84); lh = q["meret"] * 1.12; y = H * .47 - lh * len(sorok) / 2; i = 0
    # címke
    a = ease((t - .05) / .3); lf = font("Montserrat-VF.ttf", 46); lf.set_variation_by_name("Bold")
    cimke = f"{n}. KÉRDÉS"; tw = lf.getlength(cimke) + 70; y0 = y - 150 - 40 * (1 - a)
    d.rounded_rectangle([W / 2 - tw / 2, y0, W / 2 + tw / 2, y0 + 86], 43, outline=ARANY + (int(255 * a),), width=4)
    d.text((W / 2, y0 + 43), cimke, font=lf, fill=ARANY + (int(255 * a),), anchor="mm")
    for sor in sorok:
        x = W / 2 - f.getlength(" ".join(sor)) / 2
        for s in sor:
            t0 = q["kiir_szavak"][i]["t"] + ELO - .06; p = (t - t0) / .28; i += 1
            sw = f.getlength(s)
            if p > 0:
                sc = back(p); al = int(255 * ease(p * 1.6))
                szin = ARANY if s.strip("?,.!").upper() in q["kiemel"] else FEHER
                tmp = Image.new("RGBA", (int(sw) + 40, int(lh) + 40), (0, 0, 0, 0))
                ImageDraw.Draw(tmp).text((20, 20), s, font=f, fill=szin + (al,))
                if abs(sc - 1) > .01: tmp = tmp.resize((max(1, int(tmp.width * sc)), max(1, int(tmp.height * sc))))
                im.paste(tmp, (int(x + sw / 2 - tmp.width / 2), int(y + lh / 2 - tmp.height / 2 + 30 * (1 - ease(p)))), tmp)
            x += sw + f.getlength(" ")
        y += lh
    # arany aláhúzás a kimondással nő
    pr = ease((t - ELO) / q["hossz"]); bw = W * .62 * pr
    d.rounded_rectangle([W / 2 - bw / 2, y + 30, W / 2 + bw / 2, y + 42], 6, fill=ARANY)
    # kis ház-ikon rajzolódik ki
    hp = ease((t - .2) / 1.2); cx, cy = W / 2, y + 190
    pts = [(cx - 80, cy + 60), (cx - 80, cy - 10), (cx, cy - 75), (cx + 80, cy - 10), (cx + 80, cy + 60), (cx - 80, cy + 60)]
    hossz = sum(math.dist(pts[k], pts[k + 1]) for k in range(5)); maradt = hossz * hp
    for k in range(5):
        sg = math.dist(pts[k], pts[k + 1])
        if maradt <= 0: break
        r = min(1, maradt / sg); maradt -= sg
        d.line([pts[k], (pts[k][0] + (pts[k + 1][0] - pts[k][0]) * r, pts[k][1] + (pts[k + 1][1] - pts[k][1]) * r)], fill=ARANY, width=8)
    if hp >= 1: d.rectangle([cx - 20, cy + 10, cx + 20, cy + 60], outline=ARANY, width=6)
    # kilépés: gyors ráközelítés + elhalványulás az utolsó 0,2 s-ban
    k = (t - (L - .2)) / .2
    if k > 0:
        z = 1 + .25 * ease(k); im2 = im.resize((int(W * z), int(H * z)))
        im = im2.crop(((im2.width - W) // 2, (im2.height - H) // 2, (im2.width - W) // 2 + W, (im2.height - H) // 2 + H))
        im = Image.blend(im, Image.new("RGB", (W, H), EJ), min(1, k) * .6)
    return im, L

async def tts(kimond, ut):
    c = edge_tts.Communicate(kimond, VOICE, rate=RATE, boundary="WordBoundary"); sz, hang = [], bytearray()
    async for ch in c.stream():
        if ch["type"] == "audio": hang += ch["data"]
        elif ch["type"] == "WordBoundary":
            sz.append({"w": ch["text"], "start": ch["offset"] / 1e7, "end": (ch["offset"] + ch["duration"]) / 1e7})
    open(ut, "wb").write(hang); return sz

def main(mappa):
    be = json.load(open(os.path.join(mappa, "kerdesek_be.json"), encoding="utf-8"))["kerdesek"]
    ki = os.path.join(mappa, "_kartya"); os.makedirs(ki, exist_ok=True); Q = []
    for n, kb in enumerate(be, 1):
        tts_sz = asyncio.run(tts(kb.get("kimond", kb["kiir"]), os.path.join(ki, f"kerdes{n}.mp3")))
        kiir = kb["kiir"].split()
        assert tts_sz and len(kiir) == len(tts_sz), (kiir, [s["w"] for s in tts_sz])  # kiírt és kimondott szavak párban
        q = {"kiir": kb["kiir"], "hang": f"kerdes{n}.mp3", "szavak": tts_sz, "hossz": tts_sz[-1]["end"],
             "kiemel": sorted(w.upper() for w in kb.get("kiemel", [])),
             "kiir_szavak": [{"w": w.upper(), "t": s["start"]} for w, s in zip(kiir, tts_sz)],
             "meret": 150 if len(kiir) <= 7 else 128}
        Q.append(q)
        L = q["hossz"] + ELO + UTO; N = int(round(L * FPS)); out = os.path.join(ki, f"kartya{n}.mp4")
        p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                              "-i", "-", "-i", os.path.join(ki, q["hang"]), "-filter_complex", f"[1:a]adelay={int(ELO*1000)}:all=1,apad,aresample=48000[a]",
                              "-map", "0:v", "-map", "[a]", "-t", f"{N/FPS:.3f}", "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p",
                              "-c:a", "aac", "-b:a", "192k", "-ac", "2", out], stdin=subprocess.PIPE)
        for i in range(N): p.stdin.write(kocka(i / FPS, q, n)[0].tobytes())
        p.stdin.close(); p.wait(); print(out, f"{N/FPS:.3f} s  (vagas.json ki = ennyi)")
        kocka(q["hossz"] + ELO + .1, q, n)[0].resize((540, 960)).save(os.path.join(ki, f"kartya{n}_minta.jpg"))
    json.dump(Q, open(os.path.join(ki, "kerdesek.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

main(sys.argv[1])
