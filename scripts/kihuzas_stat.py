"""Kihúzási napló (STA/Dóra, 2026-11-07): a jóváhagyott szövegből statisztika és tanulság-alap a márka naplójába.

Használat:  python kihuzas_stat.py <mappa> [--naplo <md>] [--marka STA]
Bemenet:  feltoltes.json (a MI javaslatunk), javitott.json (a felhasználó véglegesített szövege), dontesek.json
          (kihuz[].ok / tipus / tema, felső szinten "tema" és "uzenet")
Kimenet:  a napló végére egy fejezet (alap: Videóvágás/STA_TANULSAGOK.md):
  • nyers beszéd vs. megtartott (s, %), kihúzás típusonként (ismétlés, újrakezdés, töltelék, kitérő, szünet…)
  • javaslat vs. végleges: amit visszaállított / amit pluszban kihúzott a felhasználó (kifejezésenként)
  • félrehallások (eredeti → javított) — ezekből bővül a szotar.json ("beszelo": "STA")
A „Tanulság” sort az agent írja hozzá kézzel (téma: hol beszél sokat feleslegesen, mit kell benne hagyni).
"""
import argparse, json, os, sys
from collections import defaultdict
sys.stdout.reconfigure(encoding="utf-8"); sys.stderr.reconfigure(encoding="utf-8")
ap = argparse.ArgumentParser(); ap.add_argument("mappa"); ap.add_argument("--naplo", default=None); ap.add_argument("--marka", default=None)
a = ap.parse_args(); M = os.path.abspath(a.mappa)
# 2026-11-09 (STB_proba): a márka a mappanév előtagjából (STB_/STA_), különben STA; korábban mindig STA_TANULSAGOK.md-be írt.
if not a.marka:
    _e = os.path.basename(M).split("_")[0].upper()
    a.marka = {"STA": "STA"}.get(_e, _e if _e in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "markak.json"), encoding="utf-8")) else "STA")
naplo = a.naplo or os.path.join(os.path.dirname(M), f"{a.marka}_TANULSAGOK.md")
fel = {w["i"]: w for w in json.load(open(os.path.join(M, "feltoltes.json"), encoding="utf-8"))["words"]}
jav = json.load(open(os.path.join(M, "javitott.json"), encoding="utf-8"))["data"]["corrected_words"]
d = json.load(open(os.path.join(M, "dontesek.json"), encoding="utf-8")) if os.path.exists(os.path.join(M, "dontesek.json")) else {}

def tipus(t):
    r = next((r for r in d.get("kihuz", []) if r["t0"] <= t < r["t1"]), None)
    return (r.get("tipus") or "egyéb (javaslat)") if r else "a felhasználó húzta ki"

osszevont = defaultdict(list)
for w in jav:
    if w.get("merged_into") is not None: osszevont[w["merged_into"]].append(w)
fo = [w for w in jav if w.get("merged_into") is None]
nyers = fo[-1]["end"] - fo[0]["start"] if fo else 0.0
beszed = sum(w["end"] - w["start"] for w in fo)
megtart = sum(w["end"] - w["start"] for w in fo if not w["struck"])
tip = defaultdict(float)
for w in fo:
    if w["struck"]: tip[tipus((w["start"] + w["end"]) / 2)] += w["end"] - w["start"]

def kifejezesek(felt):
    """Egymás utáni, feltételnek megfelelő szavak kifejezésekké fűzve."""
    ki, akt = [], []
    for w in fo:
        if felt(w): akt.append(w)
        elif akt: ki.append(akt); akt = []
    if akt: ki.append(akt)
    return [f"{x[0]['start']:.1f} s: „{' '.join(y['w'] for y in x)}”" for x in ki]
vissza = kifejezesek(lambda w: fel.get(w["i"], {}).get("struck") and not w["struck"])
plusz = kifejezesek(lambda w: w["struck"] and not fel.get(w["i"], {}).get("struck"))
felre = []
for w in fo:
    eredeti = " ".join([w.get("orig", w["w"])] + [x.get("orig", x["w"]) for x in osszevont.get(w["i"], [])])
    javasolt = fel.get(w["i"], {}).get("w", eredeti)
    if not w["struck"] and w["w"] != javasolt and w["w"].strip(",.?!:;…").lower() != javasolt.strip(",.?!:;…").lower():
        felre.append(f"„{eredeti}” → „{w['w']}”")

L = [f"\n## {os.path.basename(M)} — {d.get('tema', '(téma)')}", "",
     f"- Fő üzenet: {d.get('uzenet', '(—)')}",
     f"- Nyers: {nyers:.1f} s, ebből beszéd {beszed:.1f} s → megtartott beszéd {megtart:.1f} s "
     f"(**{100 * (1 - megtart / max(beszed, 0.01)):.0f}% kihúzva**; a szünetek feszesítése ezen felül)",
     "- Kihúzás típusonként: " + ", ".join(f"{k} {v:.1f} s" for k, v in sorted(tip.items(), key=lambda x: -x[1])),
     f"- Javaslat vs. végleges: {len(vissza)} kifejezést visszaállított, {len(plusz)} kifejezést pluszban kihúzott a felhasználó"]
L += [f"  - vissza: {x}" for x in vissza] + [f"  - plusz kihúzás: {x}" for x in plusz]
L += ["- Félrehallások (→ szotar.json, \"beszelo\": \"" + a.marka + "\"): " + ("; ".join(felre) if felre else "nincs")]
L += ["- Tanulság: _(az agent tölti ki: hol volt túl bátor / túl óvatos a kihúzás, melyik résztémánál mennyit lehet elvenni)_"]
uj = not os.path.exists(naplo)
with open(naplo, "a", encoding="utf-8") as f:
    if uj: f.write(f"# {a.marka} (STA) vágási napló\n\nVideónként: mennyi került ki és miért, mit bírált felül a felhasználó, "
                   "félrehallások, téma szerinti tanulság. Új videó kihúzási javaslata előtt OLVASD EL.\n")
    f.write("\n".join(L) + "\n")
print("\n".join(L)); print(f"\n-> {naplo}")
