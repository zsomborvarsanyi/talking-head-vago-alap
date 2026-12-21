"""szavak.json + szótár + döntések -> a szövegjavító feltöltési csomagja (feltoltes.json) és egy előnézet (elonezet.md).

Használat:  python javaslat.py <videomappa> --cim MZA_26_11_12
A <videomappa>/dontesek.json formája:
  {"kihuz": [{"t0": 0, "t1": 20.9, "ok": "előkészítés + 1. horog (később újra elhangzik)"}],
   "bekezdes": [4.9, 13.1, 21.0],          # új bekezdés az első szó előtt, amely >= t-0,15 s-kor kezdődik
   "bizonytalan_ido": [71.0],               # ezen időpontú szó bizonytalan
   "bizonytalan_p": 0.5,
   "veg": {"narracio": "...", "termek": "SolRoast"}}   # opcionális, MZB termékes vég: a felületen más színnel, szerkeszthetően
  további mezők: "csere": [{"t0": 12.3, "t1": 12.9, "helyes": "helyes szó"}] (szócsere a gépi átiratban),
  "atolvasva": true (CSAK miután a megtartott szöveget végigolvastad; enélkül a feltöltés/véglegesítés megtagadva)
Egy szó akkor áthúzott, ha a közepe valamelyik kihúzási tartományba esik.
"""
import argparse, json, os, re, sys
sys.stdout.reconfigure(encoding="utf-8"); sys.stderr.reconfigure(encoding="utf-8")

ap = argparse.ArgumentParser(); ap.add_argument("mappa"); ap.add_argument("--cim", default=None)
ap.add_argument("--szotar", default=os.path.join(os.path.dirname(__file__), "szotar.json"))
a = ap.parse_args()
szavak = json.load(open(os.path.join(a.mappa, "szavak.json"), encoding="utf-8"))
d = json.load(open(os.path.join(a.mappa, "dontesek.json"), encoding="utf-8"))
szotar = json.load(open(a.szotar, encoding="utf-8"))["javitasok"]
IRASJEL = ",.?!:;…"

def kulcs(w): return re.sub(r"[^\wáéíóöőúüű0-9-]", "", w.lower())

# 1) szótár: tokensor-csere (hosszabb minta előbb)
toks = [dict(w) for w in szavak]
for t in toks: t["unc"] = False
for j in sorted(szotar, key=lambda j: -len(j["hallott"].split())):
    minta = j["hallott"].split(); n = len(minta); i = 0
    while i + n <= len(toks):
        if [kulcs(t["w"]) for t in toks[i:i + n]] == minta:
            veg = toks[i + n - 1]["w"]; jel = veg[len(veg.rstrip(IRASJEL)):]
            uj = j["helyes"].split()
            if jel and not uj[-1][-1] in IRASJEL: uj[-1] += jel
            if toks[i]["w"][:1].isupper(): uj[0] = uj[0][:1].upper() + uj[0][1:]
            t0, t1 = toks[i]["start"], toks[i + n - 1]["end"]; L = len(uj)
            ujt = [{"w": w, "start": round(t0 + (t1 - t0) * k / L, 3), "end": round(t0 + (t1 - t0) * (k + 1) / L, 3),
                    "p": min(t["p"] for t in toks[i:i + n]), "unc": bool(j.get("bizonytalan")), "javitva": True} for k, w in enumerate(uj)]
            toks[i:i + n] = ujt; i += L
        else:
            i += 1

# 1b) kézi javítás a gyanús félrehallásokra (2026-11-07, a felhasználó kérése: a gyanús szavakat az agent javítsa ki, ne csak
#     jelölje; ha rosszul javítja, a felületen úgyis átírják). dontesek.json "csere": [{"t0", "t1", "helyes": "szó szó"}]:
#     a t0–t1 közé eső (szóközép) tokenek helyére a helyes szavak kerülnek, egyenletesen elosztott időkkel.
for c in sorted(d.get("csere", []), key=lambda c: -c["t0"]):
    ix = [i for i, t in enumerate(toks) if c["t0"] <= (t["start"] + t["end"]) / 2 < c["t1"]]
    if not ix: print(f"  [!] csere: nincs szó {c['t0']}–{c['t1']} között ('{c['helyes']}')"); continue
    i0, i1 = ix[0], ix[-1]; t0, t1 = toks[i0]["start"], toks[i1]["end"]; uj = c["helyes"].split(); L = len(uj)
    toks[i0:i1 + 1] = [{"w": w, "start": round(t0 + (t1 - t0) * k / L, 3), "end": round(t0 + (t1 - t0) * (k + 1) / L, 3),
                        "p": 1.0, "unc": False, "javitva": True} for k, w in enumerate(uj)]

# 2) áthúzás, bekezdés, bizonytalanság
bek = sorted(d.get("bekezdes", [])); bp = d.get("bizonytalan_p", 0.5); kiv = []
for t in toks:
    k = (t["start"] + t["end"]) / 2
    ok = next((r["ok"] for r in d["kihuz"] if r["t0"] <= k < r["t1"]), None)
    kiv.append({"w": t["w"], "start": t["start"], "end": t["end"], "struck": ok is not None,
                **({"reason": ok} if ok else {}), "p": t["p"], "uncertain": t["unc"] or (t["p"] < bp and not t.get("javitva"))})
for b in bek:  # az első szó elé, amely legfeljebb 0,15 s-mal b előtt kezdődik
    j = next((i for i, w in enumerate(kiv) if w["start"] >= b - 0.15), None)
    if j is not None: kiv[j]["para"] = True
for b in d.get("bizonytalan_ido", []):  # kézzel jelölt bizonytalan szavak (hallgatással ellenőrizendő)
    for w in kiv:
        if w["start"] <= b < w["end"] + 0.05: w["uncertain"] = True
# 2026-11-23 (STA_26_11_23): az automatikus átirat-ellenőrzés (asr_ellenor.py: szótagszám + célzott újraátírás; igazit.py:
# kényszerített illesztés gyenge pontjai) bizonytalan időpontjai sárgára kerülnek a felületen. Márkakapcsoló:
# markak.json <márka>.asr_ellenor: true (a márka a mappanév előtagja, vagy a márka "elotag"-ja). Kapcsoló nélkül a régi működés.
_mk = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "markak.json"), encoding="utf-8"))
_elo = os.path.basename(os.path.abspath(a.mappa)).split("_")[0]
_mb = _mk.get(_elo) or next((v for v in _mk.values() if isinstance(v, dict) and v.get("elotag") == _elo), {})
if _mb.get("asr_ellenor"):
    _n = 0
    for _f in ("asr_ellenor.json", "igazit.json"):
        _p = os.path.join(a.mappa, _f)
        if not os.path.exists(_p): print(f"  [!] asr_ellenor bekapcsolva, de nincs {_f} (futtasd: {_f.replace('.json', '.py')} <mappa>)"); continue
        for b in json.load(open(_p, encoding="utf-8")).get("bizonytalan_ido", []):
            for w in kiv:
                if w["start"] - 0.05 <= b < w["end"] + 0.05 and not w["uncertain"]: w["uncertain"] = True; _n += 1
    print(f"  asr_ellenor: {_n} szó bizonytalanra jelölve (asr_ellenor.json, igazit.json)")
kiv[0]["para"] = True
for i, w in enumerate(kiv): w["i"] = i
kiv = [{k: w[k] for k in ["i", "w", "start", "end", "struck", "reason", "para", "uncertain", "p"] if k in w} for w in kiv]

cim = a.cim or os.path.basename(os.path.abspath(a.mappa))
# 2026-12-19 (K1219, 1b2): a termékes vég a felvétel szövege után, külön blokkban megy fel (szóidő nélkül, a vágást nem érinti)
csomag = {"title": cim, "words": kiv, **({"veg": d["veg"]} if d.get("veg") else {})}
json.dump(csomag, open(os.path.join(a.mappa, "feltoltes.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)

# 3) előnézet (folyószöveg, ahogy a felületen látszik)
sor, ki = [], [f"# Előnézet – {cim}", ""]
for w in kiv:
    if w.get("para") and sor: ki += [" ".join(sor), ""]; sor = []
    if w.get("para"): sor.append(f"`{w['start']:.1f}`")
    s = w["w"] + ("[?]" if w["uncertain"] else "")
    sor.append(f"~~{s}~~" if w["struck"] else s)
ki.append(" ".join(sor))
megmarad = sum(w["end"] - w["start"] for w in kiv if not w["struck"])
ki += ["", f"Szavak: {len(kiv)}, áthúzva: {sum(w['struck'] for w in kiv)}, bizonytalan: {sum(w['uncertain'] for w in kiv)}, megmaradó beszéd: {megmarad:.1f} s"]
open(os.path.join(a.mappa, "elonezet.md"), "w", encoding="utf-8").write("\n".join(ki).replace("~~ ~~", " ") + "\n")
print("\n".join(ki))
