"""A saját hang mintája a klónozáshoz, a felhasználó egy kész MAGYAR videójából (egyszer kell, utána minden angol videó ezt használja).

  python -I -X utf8 hangminta.py <kész magyar videómappa>       -> javaslat: 6–11 s-os, egybefüggő, tiszta mondat
  python -I -X utf8 hangminta.py <mappa> --kezd 12.4 --veg 21.0  -> másik szakasz (vágott idő, másodperc)
Kimenet: <config mappa>/hangminta/ref.wav + ref.json (a szöveg). Nem a skill mappájába kerül, és a beküldés sem viszi.
Mutasd meg a felhasználónak a kiírt szöveget, és ha bármi elírás van benne, javítsd a ref.json "szoveg" mezőjében.
"""
import json, os, subprocess, sys
sys.stdout.reconfigure(encoding="utf-8")
ITT = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(ITT)), "scripts"))
import kozos

M = os.path.abspath(sys.argv[1]); CEL = os.path.join(os.path.dirname(kozos.CONFIG), "hangminta")
w = json.load(open(os.path.join(M, "szavak_vagott.json"), encoding="utf-8"))
video = os.path.join(M, "vagott.mp4")
if not os.path.exists(video): sys.exit("HIBA: nincs vagott.mp4 a mappában (kész magyar videó mappáját add meg)")
if "--kezd" in sys.argv:
    k, v = float(sys.argv[sys.argv.index("--kezd") + 1]), float(sys.argv[sys.argv.index("--veg") + 1])
    jo = [(k, v, [x for x in w if x["start"] >= k - 0.02 and x["end"] <= v + 0.02])]
else:   # mondatkezdettől mondatvégig, egy klipen belül, belső szünet legfeljebb 0,5 s, 6–11 s
    jo = []
    for i in range(len(w)):
        if i and not w[i - 1]["w"].rstrip().endswith((".", "!", "?")): continue
        for j in range(i, len(w)):
            if j > i and (w[j]["start"] - w[j - 1]["end"] > 0.5 or w[j].get("seg") != w[i].get("seg")): break   # egy vágáson belül
            h = w[j]["end"] - w[i]["start"]
            if h > 11: break
            if h >= 6 and w[j]["w"].rstrip().endswith((".", "!", "?")): jo.append((w[i]["start"], w[j]["end"], w[i:j + 1]))
    jo.sort(key=lambda x: abs((x[1] - x[0]) - 8.5))
if not jo: sys.exit("Nincs 6–11 s-os, vágás nélküli mondat: adj meg kézzel egy szakaszt (--kezd, --veg), vagy válassz hosszabb videót")
k, v, sz = jo[0]
os.makedirs(CEL, exist_ok=True)
subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{max(0, k - 0.08):.3f}", "-to", f"{v + 0.12:.3f}", "-i", video, "-vn", "-ac", "1", "-ar", "24000",
                os.path.join(CEL, "ref.wav")], check=True)
szoveg = " ".join(x["w"].strip() for x in sz)
json.dump({"szoveg": szoveg, "forras": M, "kezd": k, "veg": v}, open(os.path.join(CEL, "ref.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(f"Hangminta: {v - k:.1f} s ({k:.2f}–{v:.2f}) → {CEL}\nSzöveg: {szoveg}\nHa elírás van benne, javítsd a ref.json-ban; ha zajos vagy zenés a rész, válassz másikat (--kezd/--veg).")
