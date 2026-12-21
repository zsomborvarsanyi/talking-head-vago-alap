"""Új márka felvétele laikusoknak (2026-11-09). A kérdéssor a references/uj_marka.md-ben van (az agent AskUserQuestion-nel
kérdez); a válaszokból EZ a szkript írja meg a markak.json bejegyzést, a márka-referenciát, és állóképes próbát készít.

Használat:
  python uj_marka.py beir <valaszok.json>            -> markak.json + references/marka/<kod>.md (előtte mentés _mentesek-be)
  python uj_marka.py proba <KOD> [--minta <videomappa>] -> <munkamappa>/_marka_proba_<KOD>/: cím + karaoke + 3 díszítés
                                                         állóképen (felirat.py --allokep), PNG-k → a felhasználó jóváhagyja
  python uj_marka.py torol <KOD>                      -> visszavonás (a próbamappa marad)
valaszok.json: lásd references/uj_marka.md („Válaszfájl”). Minden mezőnek van alapértéke; csak a "kod" és a "nev" kötelező.
"""
import argparse, datetime, glob, json, os, shutil, subprocess, sys
sys.stdout.reconfigure(encoding="utf-8")
S = os.path.dirname(os.path.abspath(__file__)); SKILL = os.path.dirname(S); sys.path.insert(0, S)
from kozos import ut
MARKAK = os.path.join(S, "markak.json")

SZINEK = {   # választható alap-paletták (a felhasználó „saját színek”-et is adhat: szinek: {...} vagy weboldalból kinyerve)
    "tenger": {"kiemeles": "#2EC4B6", "sotet": "#0B2A3C", "vilagos": "#FFFFFF", "figyelmeztet": "#E63946", "krem": "#E8F7F5"},
    "erdo": {"kiemeles": "#9BD46A", "sotet": "#16301F", "vilagos": "#FFFFFF", "figyelmeztet": "#D7263D", "krem": "#F1F7E9"},
    "korall": {"kiemeles": "#FF6B4A", "sotet": "#141414", "vilagos": "#FFFFFF", "figyelmeztet": "#D7263D", "krem": "#FFF4EC"},
    "levendula": {"kiemeles": "#B497FF", "sotet": "#1C1530", "vilagos": "#FFFFFF", "figyelmeztet": "#FF4D6D", "krem": "#F3EEFF"},
    "napsarga": {"kiemeles": "#FFC93C", "sotet": "#1E1E24", "vilagos": "#FFFFFF", "figyelmeztet": "#E63946", "krem": "#FFF8E1"},
}
BETUK = {"bebas": ("BebasNeue-Regular.ttf", None, 100), "montserrat": ("Montserrat-VF.ttf", 800, 78), "anton": ("Anton-Regular.ttf", None, 88)}
TEMPO = {"feszes": 0.30, "kozepes": 0.45, "laza": 0.70}            # statikus vágás szünethatára (s)
SURUSEG = {"suru": 9.0, "normal": 6.0, "ritka": 4.5}              # díszítés / perc
ZOOM = {"gyakori": 1, "normal": 2, "ritka": 4}                    # minden N. szakasz
ZENE_ALATT = {"halk": 25.0, "kozepes": 22.5, "hangos": 19.0}   # a zene ennyi dB-lel a beszéd alatt (hang.py: hangarany)
SAV = {"also": ["also", "kozep_also", "kozep_felso", "felso"], "kozep_also": ["kozep_also", "also", "kozep_felso", "felso"],
       "felso": ["felso", "kozep_felso", "kozep_also", "also"]}

ap = argparse.ArgumentParser(); ap.add_argument("mod", choices=["beir", "proba", "torol"]); ap.add_argument("arg")
ap.add_argument("--minta"); a = ap.parse_args()


def ment():
    d = os.path.join(SKILL, "_mentesek", datetime.date.today().isoformat() + "_uj_marka", "scripts")
    os.makedirs(d, exist_ok=True); shutil.copy2(MARKAK, d)


if a.mod == "beir":
    v = json.load(open(a.arg, encoding="utf-8")); kod = v["kod"].upper().strip()
    m = json.load(open(MARKAK, encoding="utf-8"))
    if not kod.isalnum() or kod in m and (m[kod].get("minta") or not isinstance(m[kod], dict)):
        sys.exit(f"{kod}: ez a kód foglalt (mintamárka) vagy érvénytelen; válassz másik 2–4 betűs kódot")
    if kod in m and not v.get("felulir"): sys.exit(f"{kod} már létezik a markak.json-ban (felülíráshoz: \"felulir\": true)")
    szin = v.get("szinek") if isinstance(v.get("szinek"), dict) else SZINEK[v.get("szinek", "tenger")]
    betu, suly, meret = BETUK[v.get("felirat_betu", "bebas")]
    blokk = v.get("felirat_stilus", "karaoke") == "blokk"
    kitolt = v.get("felirat_szin") or szin["kiemeles"]
    kar = {"betu": betu, "meret": meret if not blokk else 75, "korvonal": "#000000",
           "sav_sorrend": SAV[v.get("felirat_hely", "kozep_also")], "max_szo": 5 if blokk else int(v.get("max_szo", 3 if v.get("felirat_hely") == "also" else 4))}
    if suly: kar["suly"] = suly
    if blokk: kar.update({"stilus": "blokk", "max_sor": 2, "sor_max_szel": 0.6, "kitolt": kitolt, "korv_px": 0, "kozep_x": 0.5})
    else: kar["aktiv"] = kitolt
    if v.get("felirat_doboz"): kar["aktiv_hatter"] = szin["sotet"]; kar["aktiv"] = "#FFFFFF"
    m[kod] = {"_forras": f"{datetime.date.today()}: uj_marka.py ({v['nev']})", "nev": v["nev"], "szinek": szin, "karaoke": kar,
              "felvetel": v.get("felvetel", "statikus"), "kesz_mappa": v.get("kesz_mappa", kod),
              "nevsema": v.get("nevsema", kod + "_{EE}_{HH}_{NN}"),
              "vagas": {"res": TEMPO[v.get("vagas_tempo", "kozepes")]},
              "diszites": {"suruseg_percenkent": SURUSEG[v.get("diszites", "normal")], "ures_snit_s": 4.0,
                           "zoom_tavolsag": ZOOM[v.get("zoom", "normal")]},
              "hook_cim": bool(v.get("hook_cim", False)), "broll": bool(v.get("broll", False)),
              "szinkorrekcio": v.get("szinkorrekcio", "termeszetes"),
              "zene": {"alap": v.get("zene", "kerdezd")}, "hangarany": {"zene_alatt": ZENE_ALATT[v.get("zene_hangero", "kozepes")]},
              "cta": {"tipus": v.get("cta", "komment"), "szo": v.get("cta_szo", "")}, "megerositve": False,
              "referencia_elemek": bool(v.get("referencia_elemek", False))}
    # hogyan jelzi a beszélő a rossz felvételt (kérdéssor 2. kérdés kiegészítése, csak mozgónál): ezek a vágójel-kapcsolók
    jel = v.get("jelzes", ["letakaras", "fej"] if m[kod]["felvetel"] == "mozgo" else [])
    if "letakaras" in jel: m[kod].update({"vilagos_letakaras": True, "takaras_csucs": True})
    if "sotet_kez" in jel: m[kod]["sotet_kez_letakaras"] = True
    if "fej" in jel: m[kod]["fej_plato"] = True
    m[kod]["olvasasi_kapu"] = True   # a díszítés szövege elég ideig látsszon (mindenkinek jó)
    if v.get("hook_cim"): m[kod]["cim_feher"] = False
    ment(); json.dump(m, open(MARKAK, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    e = m[kod]; ref = os.path.join(SKILL, "references", "marka", kod.lower() + ".md")
    alap = "sta.md" if e["felvetel"] == "statikus" else "mza_mzb.md"
    L = [f"# {kod} ág: {v['nev']} ({datetime.date.today()}, uj_marka.py)", "",
         f"{v.get('leiras', '').strip()}", "",
         f"Alapfolyamat: `references/marka/{alap}` szerint ({'statikus: szóhatáros vágás, szerkesztői kihúzás' if e['felvetel'] == 'statikus' else 'mozgó: vizuális vágójelek'}); itt csak az eltérések.",
         "", "| Beállítás | Érték |", "|---|---|",
         f"| Név | `{e['nevsema']}`, kész másolat: `<kesz_videok>\\{e['kesz_mappa']}\\` |",
         f"| Vágás | szünethatár {e['vagas']['res']} s (`vagasterv.py` a markak.json-ból veszi) |",
         f"| Kihúzás | {dict(batran='bátor: töltelék, kitérő, ismétlés is mehet, ha a fő üzenet nem sérül', kozepes='közepes: ismétlés és újrakezdés ki, kitérő marad', ovatosan='óvatos: csak az egyértelmű újrakezdés és hiba megy ki')[v.get('kihuzas', 'kozepes')]} |",
         f"| Felirat | {'blokk (2 sor, max. 5 szó)' if blokk else 'karaoke (max. ' + str(kar['max_szo']) + ' szó)'}, {betu}, {kitolt}, hely: {kar['sav_sorrend'][0]} |",
         f"| Hook-cím | {'igen (`cim.json`)' if e['hook_cim'] else 'nincs'} |",
         f"| Díszítés | {e['diszites']['suruseg_percenkent']} / perc, a márka színeivel; rajz-arány ≥ 40% |",
         f"| Zoom | minden {e['diszites']['zoom_tavolsag']}. szakasz (`ugras_zoom.py`) |",
         f"| B-roll | {'mehet' if e['broll'] else 'nincs'} |",
         f"| Szín | `{e['szinkorrekcio']}` (nem kérdés) |",
         f"| Zene | {e['zene']['alap']}; a beszéd alatt {e['hangarany']['zene_alatt']} dB-lel (a `hang.py` magától veszi) |",
         f"| Zárás (CTA) | {dict(komment='a videó utolsó mondatához `komment_mezo_cim` elem (ÍRD KOMMENTBE + ' + (e['cta']['szo'] or '<videónként kérdezd>') + ')', kovetes='az utolsó mondathoz `profil_cta` elem (követés)', nincs='nincs külön zárás')[e['cta']['tipus']]} (a díszítéstervbe kerül, `4_diszites.md`) |",
         f"| Referencia-elemek | {'20 mp-enként legalább egy, nem ismétlődő (felirat.py jelzi)' if e['referencia_elemek'] else 'nincs kötelező ritmus'} |",
         "", "## Stílus és szabályok (a kérdéssorból; az ügynök minden videónál ezt követi)",
         *[f"- **{c}:** {v[k_]}" for k_, c in (("hangnem", "Hangnem, célközönség"), ("diszites_jelleg", "Díszítés jellege"),
            ("tilos", "Amit soha"), ("hangeffekt", "Hangeffektek"), ("posztolas", "Posztolás (fiókok, időpont, szöveg, hashtag)"),
            ("egyeb", "Egyéb")) if v.get(k_)],
         "", "## Napló", f"Saját napló: `<munkamappa>\\{kod}_TANULSAGOK.md` (`kihuzas_stat.py --marka {kod}`).",
         "Állapot: `megerositve: false`, amíg a felhasználó az állóképes próbát és az első videót jóvá nem hagyja."]
    open(ref, "w", encoding="utf-8").write("\n".join(L) + "\n")
    print(f"✓ {kod} a markak.json-ban · referencia: references/marka/{kod.lower()}.md\n  következő: python -I telepit.py --telepit; "
          f"próbaképek: ha már van feldolgozott videó, python -I uj_marka.py proba {kod}, különben az első videó látványterve a próba")

elif a.mod == "torol":
    m = json.load(open(MARKAK, encoding="utf-8")); kod = a.arg.upper()
    if kod not in m: sys.exit(f"nincs {kod}")
    ment(); del m[kod]; json.dump(m, open(MARKAK, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    r = os.path.join(SKILL, "references", "marka", kod.lower() + ".md")
    if os.path.exists(r): os.remove(r)
    print(f"✓ {kod} törölve (mentés: _mentesek)")

else:  # proba
    kod = a.arg.upper(); m = json.load(open(MARKAK, encoding="utf-8")); e = m[kod]
    jel = [a.minta] if a.minta else sorted(glob.glob(os.path.join(ut("munkamappa"), "*", "vagott.mp4")), key=os.path.getsize)
    jel = [os.path.dirname(x) if x.endswith(".mp4") else x for x in jel]
    minta = next((x for x in jel if os.path.exists(os.path.join(x, "szavak_vagott.json"))), None)
    if not minta: sys.exit("Még nincs feldolgozott videó a próbához. Ez rendben van: a márka állóképes próbája az első videó látványterve lesz "
             "(2. jóváhagyási pont). Ha előbb látni szeretné: vegyen fel 20–30 mp-es próbavideót, és vágd meg az első lépésekig.")
    P = os.path.join(ut("munkamappa"), f"_marka_proba_{kod}"); os.makedirs(P, exist_ok=True)
    for f in ("vagott.mp4", "szavak_vagott.json", "elemzes_cache.npz", "terkep.json"):
        if os.path.exists(os.path.join(minta, f)) and not os.path.exists(os.path.join(P, f)): shutil.copy2(os.path.join(minta, f), P)
    w = json.load(open(os.path.join(P, "szavak_vagott.json"), encoding="utf-8")); T = w[-1]["end"]
    def szo_kozel(t):   # a t-hez legközelebbi, legalább 4 betűs szó és a sorszáma
        jo = [(i, x) for i, x in enumerate(w) if len(x["w"].strip(",.?!")) >= 4]
        i, x = min(jo, key=lambda p: abs(p[1]["start"] - t)); n = sum(1 for y in w[:i + 1] if y["w"] == x["w"])
        return x, n, i
    elemek, idok = [], []
    for k, (t, el) in enumerate([(0.35, "cimsor"), (0.55, "rajz"), (0.8, "komment_mezo_cim")]):
        x, n, i = szo_kozel(T * t); szo = x["w"]
        par = {"cimsor": {"elo": w[i]["w"].strip(",.?!")[:14], "fo": " ".join(y["w"] for y in w[i + 1:i + 3]).strip(",.?!")[:14], "mod": "sima"},   # rövid sorok: a hosszú kilóg
               "rajz": {"tema": "sziv", "x": 0.78, "y": 0.42, "meret": 0.8},
               "komment_mezo_cim": {"cim": "ÍRD KOMMENTBE", "szoveg": (e.get("cta", {}).get("szo") or "INFO").upper()}}[el]
        elemek.append({"id": f"P{k + 1}", "elem": el, "szo": szo, "hanyadik": n, "eltol": 0.0, "hossz": 1.8, "param": par})
        idok.append(round(x["start"] + 0.9, 2))
    json.dump({"beallitas": {"marka": kod, "szinkorrekcio": e.get("szinkorrekcio", "termeszetes"), "szin_erosseg": 0.5},
               "elemek": elemek}, open(os.path.join(P, "diszites.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    if e.get("hook_cim") and len(w) > 4:
        json.dump({"kepernyok": [{"mogott": " ".join(y["w"] for y in w[:2]).upper().strip(",.?!"), "elott": " ".join(y["w"] for y in w[2:4]).strip(",.?!"),
                                  "mogott_szo": w[0]["w"], "elott_szo": w[2]["w"], "vege_szo": w[3]["w"]}]}, open(os.path.join(P, "cim.json"), "w", encoding="utf-8"), ensure_ascii=False)
        idok.insert(0, round(w[2]["start"] + 0.3, 2))
    idok.insert(1, round(T * 0.15, 2))   # karaoke-próba díszítés nélkül
    print(f"próba: {P} (minta: {os.path.basename(minta)}), állóképek: {idok}; futás (az alak-maszk miatt percekig tarthat)…", flush=True)
    with open(os.path.join(P, "proba.log"), "w", encoding="utf-8") as lg:
        r = subprocess.run([sys.executable, "-I", os.path.join(S, "felirat.py"), P, "--allokep", ",".join(map(str, idok))], stdout=lg, stderr=subprocess.STDOUT)
    png = sorted(glob.glob(os.path.join(P, "allokep_*.png")))
    print(("✓ " if r.returncode == 0 else "✗ hiba, lásd proba.log; ") + f"{len(png)} állókép: " + ", ".join(os.path.basename(p) for p in png))
    print("  → küldd el a felhasználónak (SendUserFile), jóváhagyás után a markak.json-ban \"megerositve\": true")
