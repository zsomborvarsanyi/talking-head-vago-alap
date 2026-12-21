"""Videómappa állapota + a következő lépés, tömören (2026-11-09, tokentakarékosság: ne `ls` + JSON-olvasgatás).

Használat:
  python allapot.py <videomappa>                    -> melyik lépés kész, mi a következő, melyik referenciát olvasd
  python allapot.py <videomappa> szoveg [--forras szavak_vagott.json] [--tol 10 --ig 40] [--sor 8]
        -> az átirat tömören, időbélyeggel (≈ 8 s-os sorok), hogy a diszites.json "szo"/"hanyadik" mezőit
           nagy JSON olvasása nélkül lehessen megírni; a többször előforduló szavaknál a sorszám (#2) is látszik
"""
import argparse, glob, json, os, re, sys
sys.stdout.reconfigure(encoding="utf-8"); sys.stderr.reconfigure(encoding="utf-8")

ap = argparse.ArgumentParser(); ap.add_argument("mappa"); ap.add_argument("mod", nargs="?", default="allapot")
ap.add_argument("--forras"); ap.add_argument("--tol", type=float, default=0); ap.add_argument("--ig", type=float, default=1e9)
ap.add_argument("--sor", type=float, default=8.0)
a = ap.parse_args(); M = os.path.abspath(a.mappa); NEV = os.path.basename(M)
van = lambda f: os.path.exists(os.path.join(M, f))
J = lambda f: json.load(open(os.path.join(M, f), encoding="utf-8"))


def norm(s): return "".join(c for c in s.lower() if c.isalnum() or c == "-")


if a.mod == "szoveg":
    f = a.forras or next(x for x in ("szavak_vagott.json", "javitott.json", "szavak.json") if van(x))
    d = J(f); d = d.get("data", d) if isinstance(d, dict) else d  # a letöltött javitott.json "data"-ba csomagolt
    w = d["corrected_words"] if isinstance(d, dict) and "corrected_words" in d else d
    if f == "javitott.json": w = [x for x in w if not x.get("struck")]
    hanyszor = {}
    sor, sor_t = [], None
    for x in w:
        szo = x.get("w") or x.get("word") or x.get("text", ""); t = x.get("start", x.get("s", 0))
        k = norm(szo); hanyszor[k] = hanyszor.get(k, 0) + 1
        if not (a.tol <= t <= a.ig): continue
        if sor_t is None or t - sor_t >= a.sor:
            if sor: print(f"{sor_t:6.1f}  " + " ".join(sor))
            sor, sor_t = [], t
        sor.append(szo + (f"#{hanyszor[k]}" if hanyszor[k] > 1 else ""))
    if sor: print(f"{sor_t:6.1f}  " + " ".join(sor))
    print(f"({f}; #n = a szó n. előfordulása → diszites.json \"hanyadik\": n)")
    sys.exit()

LEPES = [  # (kész-e, név, következő teendő, referencia)
    (van("nyers.mp4"), "0 nyers.mp4", "elokeszit.py <nyers.mp4> --nev <NÉV>", "lepesek/1_atirat.md"),
    (van("szavak.json"), "1 átirat", "elokeszit.py <mappa>", "lepesek/1_atirat.md"),
    (van("rejtett_ismetles.md"), "3a rejtett újrakezdés", "rejtett_ismetles.py <mappa> (vagy elokeszit.py)", "lepesek/1_atirat.md"),
    (van("dontesek.json") and van("feltoltes.json"), "3 kihúzási javaslat", "dontesek.json megírása → javaslat.py <mappa> --cim <NÉV>", "lepesek/1_atirat.md"),
    (van("szovegjavito.json"), "4a feltöltve a szövegjavítóra", "szovegjavito.py feltolt <mappa> → link a felhasználónak (JÓVÁHAGYÁS 1)", "lepesek/1_atirat.md"),
    (van("javitott.json"), "4 javított szöveg letöltve", "szovegjavito.py allapot|letolt <mappa>", "lepesek/1_atirat.md"),
    (van("vagas.json"), "5a vágásterv", "vagasterv.py <mappa> [--statikus] → vagas.json ellenőrzése", "lepesek/2_vagas.md"),
    (van("vagott.mp4") and van("szavak_vagott.json"), "5 vágás", "vag.py <mappa>", "lepesek/2_vagas.md"),
    (van("diszites.json") and bool(J("diszites.json").get("beallitas", {}).get("latvanyterv_jovahagyva")), "6-7 cím + díszítésterv (2. jóváhagyással)", "cim.json (ha a márkának van hook-címe) + diszites.json → felirat.py --allokep (JÓVÁHAGYÁS 2)", "lepesek/3_felirat_cim.md, lepesek/4_diszites.md"),
    (bool(glob.glob(os.path.join(M, "*_kep.mp4"))), "9 képrender", "felirat.py <mappa> --szalak N --ki <NÉV>_kep.mp4", "lepesek/6_render_javitas.md"),
    (bool(glob.glob(os.path.join(M, "*_VEGLEGES.mp4"))), "10 hang + végleges", "hang.py <mappa> <NÉV>_kep.mp4 <NÉV>_VEGLEGES.mp4 --elonezet --cel-lufs -10.5 (JÓVÁHAGYÁS 3)", "lepesek/5_hang_zene.md"),
]
kesz = [l for l in LEPES if l[0]]
_utolso = max([i for i, l in enumerate(LEPES) if l[0]], default=-1)   # a legkésőbbi kész lépés utáni az első teendő
kov = LEPES[_utolso + 1] if _utolso + 1 < len(LEPES) else None
print(f"{NEV}: kész → " + (", ".join(l[1] for l in kesz) or "semmi"))
if van("diszites.json"):
    d = J("diszites.json"); b = d.get("beallitas", {})
    print(f"  diszites.json: márka {b.get('marka', '?')}, szín {b.get('szinkorrekcio', '?')}, zene {b.get('zene', '–')}, "
          f"{len(d.get('elemek', []))} elem")
if van("vagott.mp4") and van("szavak_vagott.json"):
    w = J("szavak_vagott.json"); print(f"  vágott hossz ≈ {w[-1]['end']:.1f} s, {len(w)} szó")
pngek = sorted(glob.glob(os.path.join(M, "allokep_*.png")))
if pngek: print(f"  állóképek: {len(pngek)} db (utolsó: {os.path.basename(pngek[-1])})")
if kov: print(f"  KÖVETKEZŐ: {kov[1]} → {kov[2]}\n  olvasd: references/{kov[3]}")
else: print("  minden lépés kész → leadás: Kész videók másolat (lepesek/6_render_javitas.md), önfejlesztés (references/onfejlesztes.md)")
