"""Kép-hang szinkron mérése a vágott videón (2026-11-14, MZB_26_11_17: az első szakasz hangja 0,35 s-ot késett).

Használat:  python av_ellenor.py <mappa> [--kesz FÁJL ...]
  1. vagott.mp4 ↔ nyers: szakaszonként a vágott fájl HANGJÁT és KÉPÉT is a forráshoz illeszti (keresztkorreláció),
     és megméri, hány ms-mal tér el a kép eltolása a hang eltolásától. Ez a valódi kép-hang csúszás.
  2. --kesz: a későbbi fájlok (…_th.mp4, VEGLEGES) első talking head része: a hang a vagott.mp4 hangjához mérve
     és a kép a vagott.mp4 képéhez mérve (a díszítés miatt csak a kép széle/közepe összeg-mozgásából).
Hiba (kilépési kód 1), ha bármelyik csúszás > 1 képkocka (34 ms).
"""
import json, os, subprocess, sys
import numpy as np
sys.stdout.reconfigure(encoding="utf-8"); sys.stderr.reconfigure(encoding="utf-8")
M = sys.argv[1]; KESZ = sys.argv[sys.argv.index("--kesz") + 1:] if "--kesz" in sys.argv else []
SR, FPS, TUR = 8000, 30, 0.034


def hang(f, t0, d):
    b = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{max(0, t0):.3f}", "-t", f"{d:.3f}", "-i", f, "-vn", "-ac", "1",
                        "-ar", str(SR), "-f", "s16le", "-"], capture_output=True).stdout
    return np.frombuffer(b, np.int16).astype(np.float32)


def kep(f, t0, d):
    """Képkockák 32×56-os szürkén (kockánként egy sor).
    2026-11-26 (INTV_26_11_11): a tört t0 (pl. 4,333) a -ss + fps láncban fél kockát csúszott, és kockapontos vágáson is
    ±33 ms-os téves HIBA-t adott (kockánkénti összevetéssel 0 eltérés) -> t0 a 30 fps-es rácsra, a keresés fél kockával előtte."""
    t0 = round(t0 * FPS) / FPS - 0.25 / FPS
    b = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{max(0, t0):.4f}", "-t", f"{d:.3f}", "-i", f, "-an",
                        "-vf", f"fps={FPS},scale=32:56,format=gray", "-f", "rawvideo", "-"], capture_output=True).stdout
    return np.frombuffer(b, np.uint8).reshape(-1, 56 * 32).astype(np.float32)


def kep_eltolas(a, b, max_s):
    """Közvetlen kocka-összevetés (álló képen is működik): a legkisebb átlagos eltérésű eltolás; holtversenyben
    (a minimum +2%-án belül) a 0-hoz legközelebbi."""
    a = a - a.mean(1, keepdims=True); b = b - b.mean(1, keepdims=True); n = len(a)
    hib = np.array([np.abs(b[j:j + n] - a).mean() for j in range(len(b) - n + 1)])
    jo = np.where(hib <= hib.min() * 1.02 + 0.05)[0]
    return jo[np.argmin(np.abs(jo / FPS - max_s))] / FPS - max_s


def eltolas(a, b, rate, max_s):
    """Hány s-mal később van a minta `b`-ben, mint `a`-ban (a ⊂ b; b = a ± max_s ablak)."""
    a = (a - a.mean()) / (a.std() + 1e-6); b = (b - b.mean()) / (b.std() + 1e-6)
    c = np.correlate(b, a, "valid"); return (int(np.argmax(c)) / rate) - max_s, float(c.max() / len(a))


def meres(ref, ref_t, cel, cel_t, d=3.0, max_s=0.6):
    """ref fájl ref_t-jének d hosszú darabja hol van cel-ben (cel_t körül): (hang_eltolás, kép_eltolás) s-ban."""
    ha = eltolas(hang(cel, cel_t, d), hang(ref, ref_t - max_s, d + 2 * max_s), SR, max_s)[0]
    ka = kep_eltolas(kep(cel, cel_t, d), kep(ref, ref_t - max_s, d + 2 * max_s), max_s)
    return -ha, -ka


terkep = json.load(open(os.path.join(M, "terkep.json"), encoding="utf-8"))
forras = json.load(open(os.path.join(M, "vagas.json"), encoding="utf-8")).get("forras") or os.path.join(M, "nyers.mp4")
vagott = os.path.join(M, "vagott.mp4"); hibas = 0
print("vagott.mp4 ↔ nyers (szakaszonként; + = a vágott fájlban később szól/látszik):")
for i, s in enumerate(terkep):
    hossz = s["vagott_ki"] - s["vagott_be"]
    if hossz < 1.2: print(f"  #{i}: rövid ({hossz:.2f} s), kihagyva"); continue
    d = min(3.0, hossz - 0.4); t = round((s["vagott_be"] + (hossz - d) / 2) * FPS) / FPS
    s = {**s, "vagott_be": round(s["vagott_be"] * FPS) / FPS}   # a terkep 3 tizedesre kerekít (4,333 ≠ 130/30)
    h, k = meres(s.get("forras", forras), s["be"] + (t - s["vagott_be"]), vagott, t, d)
    if s.get("nema"):   # 2026-11-26 (INTV_26_11_10): néma betét (montázs, kártya): a csendre a hang-korreláció értelmetlen, csak a kép számít
        rossz = abs(k) > TUR; hibas += rossz
        print(f"  #{i} {s['vagott_be']:6.2f}–{s['vagott_ki']:6.2f}: néma betét, kép {k*1000:+5.0f} ms {'HIBA' if rossz else 'ok'}"); continue
    rossz = abs(h - k) > TUR; hibas += rossz
    print(f"  #{i} {s['vagott_be']:6.2f}–{s['vagott_ki']:6.2f}: hang {h*1000:+5.0f} ms, kép {k*1000:+5.0f} ms → "
          f"csúszás {(h-k)*1000:+5.0f} ms {'HIBA' if rossz else 'ok'}")
th = terkep[-1]["vagott_ki"]
# 2026-11-26 (INTV_26_11_10, a felhasználó: „csak akkor van videó, amikor a Dóri mozog, képet nem lehet kimerevíteni”): a címkártya
# miatt a vagott.mp4 végére kimerevített kocka került. Kapu: a vagott.mp4 nem lehet hosszabb a vágástervnél (hozzáfűzött /
# kimerevített vég).
_vh = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", vagott], capture_output=True, text=True).stdout)
if _vh - th > 0.15:
    hibas += 1; print(f"  KIMEREVÍTÉS / HOZZÁFŰZÖTT VÉG: a vagott.mp4 {_vh:.2f} s, a vágásterv {th:.2f} s -> TILOS, a címkártya a mozgó képen álljon")
for f in KESZ:
    print(f"{os.path.basename(f)} ↔ vagott.mp4 (talking head rész):")
    _nema = [(x["vagott_be"] - 3.0, x["vagott_ki"]) for x in terkep if x.get("nema")]   # 2026-11-26: néma betétben nincs mit mérni
    for t in [min((u for u in np.linspace(0.5, max(0.5, th - 3.5), 25) if u >= t0 and not any(a_ < u < b_ for a_, b_ in _nema)), default=t0)
              for t0 in np.linspace(0.5, max(0.5, th - 3.5), 3)]:
        # 2026-11-18: a cover-kocka (cim_kocka.json, hang.py) 1 kockával mindent később indít a VEGLEGES-ben -> ennyivel arrébb mérünk
        _off = 1 / FPS if os.path.exists(os.path.join(M, "cim_kocka.json")) and "_kep" not in os.path.basename(f) else 0.0
        h, k = meres(vagott, t, f, t + _off, 3.0, 0.4)
        rossz = abs(h) > TUR or abs(h - k) > TUR; hibas += rossz
        print(f"  {t:5.2f} s: hang {h*1000:+5.0f} ms, kép {k*1000:+5.0f} ms {'HIBA' if rossz else 'ok'}")
print("SZINKRON: " + ("HIBA, javítsd a vágást, mielőtt továbbmész" if hibas else "rendben"))
sys.exit(1 if hibas else 0)
