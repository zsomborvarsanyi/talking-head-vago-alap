"""Vágás a vagas.json alapján (J-vágással), és a javított szavak átszámolása a vágott idővonalra.

Használat:  python vag.py <videomappa>
<videomappa>/vagas.json:
  {"forras": "C:/.../nyers.mp4",
   "szegmensek": [{"be": 21.0, "ki": 24.45, "hang_elotte": 0.0, "be_cue": "...", "ki_cue": "..."}, ...]}
  be/ki = a KÉP vágáspontja a forrásban (a cue-kocka). hang_elotte / hang_utana = ennyivel korábban indul / később
  ér véget a szegmens hangja (J/L-vágás, átfedéssel keverve). Így egyetlen szó sem vágódik el, a kép mégis a cue-n vált.
Kimenet: vagott.mp4 (1080×1920, 30 fps), terkep.json (szegmensek a vágott időben), szavak_vagott.json
  (a javitott.json nem áthúzott szavai a vágott időben; ami kívül esik a hangtartományokon, kimarad és listázódik).
"""
import json, os, subprocess, sys
sys.stdout.reconfigure(encoding="utf-8"); sys.stderr.reconfigure(encoding="utf-8")
m = sys.argv[1]
v = json.load(open(os.path.join(m, "vagas.json"), encoding="utf-8"))
# 2026-11-09 (STB_26_11_11): statikus első futásnál a vagasterv.py "forras": null-t ír → tartalék: a mappa nyers.mp4-e
if not v.get("forras"): v["forras"] = os.path.abspath(os.path.join(m, "nyers.mp4")).replace("\\", "/")
sz = v["szegmensek"]
FPS = 30
for s in sz:
    s.setdefault("hang_elotte", 0.0); s.setdefault("hang_utana", 0.0)
    # 2026-11-14 (MZB_26_11_17, kép-hang csúszás): a képvágás a 30 fps-es rácsra kerül, a hang ugyanerre a pontra,
    # különben a telefon változó képkocka-ideje miatt szakaszonként ±1 kocka elcsúszás adódik össze.
    s["be"] = round(s["be"] * FPS) / FPS; s["ki"] = round(s["ki"] * FPS) / FPS
# Az első szakasz előtt nincs mire átlógni: a J-vágás hangja a 0 elé esne, és a régi max(0, …) levágta → az egész
# szakasz hangja hang_elotte-vel késett (+350 ms). Helyette a kép is korábban indul.
if sz and sz[0]["hang_elotte"] > 0:
    sz[0]["be"] = round((sz[0]["be"] - sz[0]["hang_elotte"]) * FPS) / FPS; sz[0]["hang_elotte"] = 0.0
for s in sz:
    s["hang_be"] = s["be"] - s["hang_elotte"]   # J-vágás: a hang a kép előtt indul
    s["hang_ki"] = s["ki"] + s["hang_utana"]    # L-vágás: a hang a kép után is szól
# 2026-11-18 (INTV, kint forgatott klipek): márkakapcsolóval (markak.json <márka>.hang_klipenkent) klipenként azonos beszédhangerő
# + automatikus zajszűrés a zajos klipeken. Kapcsoló nélkül a régi működés marad.
_mk = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "markak.json"), encoding="utf-8"))
_hk = _mk.get(os.path.basename(os.path.abspath(m)).split("_")[0], {}).get("hang_klipenkent")
if _hk:
    import numpy as np
    def _szintek(f, t0, t1):
        b = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t0:.3f}", "-t", f"{t1 - t0:.3f}", "-i", f, "-vn", "-ac", "1", "-ar", "16000",
                            "-f", "s16le", "-"], capture_output=True).stdout
        x = np.frombuffer(b, np.int16).astype(np.float32) / 32768
        w = x[:len(x) // 800 * 800].reshape(-1, 800)          # 50 ms-os ablakok
        db = 20 * np.log10(np.sqrt((w ** 2).mean(1)) + 1e-6)
        return float(np.percentile(db, 90)), float(np.percentile(db, 10))   # beszéd-szint, zajpadló
    # 2026-11-18 (INTV_26_11_01, a felhasználó: az afftdn bent „víz alatti” lett, a szoba visszhangját zajnak nézte):
    # "zajszures": "deepfilter" = DeepFilterNet (zaj + visszhang) a TELJES forráshangon, egyszer, gyorsítótárazva; ebből vágunk.
    # A program gépenként: <modellek>/deepfilter/deep-filter.exe (github.com/Rikorose/DeepFilterNet, v0.5.6); ha nincs, szűretlen.
    _dfx = None
    if _hk.get("zajszures") == "deepfilter":
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import kozos
        _dfx = os.path.join(os.path.expanduser(kozos.CFG["modellek"]), "deepfilter", "deep-filter.exe" if os.name == "nt" else "deep-filter")
        if not os.path.exists(_dfx):
            # 2026-11-26 (INTV_26_11_11): eddig csak figyelmeztetett, és a vágás szűretlenül készült el → most megáll
            # (kivétel: vagas.json "szuretlen_ok": true, a felhasználó kifejezett döntésére)
            if not v.get("szuretlen_ok"):
                sys.exit(f"HIBA: a márka DeepFilterNet-et ír elő, de nincs meg: {_dfx} -> python -I telepit.py --telepit (letölti a hivatalos v0.5.6-ot), vagy a felhasználó döntésére vagas.json szuretlen_ok: true")
            print(f"  [!] nincs DeepFilterNet ({_dfx}): szűretlen hang (szuretlen_ok)"); _dfx = None
    _dfw = {}
    for s in sz:
        f_ = s.get("forras", v["forras"])
        if _dfx and f_ not in _dfw:
            nev = f"_df{len(_dfw)}_{os.path.splitext(os.path.basename(f_))[0]}"; ki_ = os.path.join(m, "_df", nev + ".wav")
            if not os.path.exists(ki_) or os.path.getmtime(ki_) < os.path.getmtime(f_):
                os.makedirs(os.path.join(m, "_df"), exist_ok=True); be_ = os.path.join(m, "_df", nev + "_be.wav")
                subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", f_, "-vn", "-ac", "1", "-ar", "48000", be_], check=True)
                subprocess.run([_dfx, "-D", "-a", str(_hk.get("df_atten", 100)), "-o", os.path.join(m, "_df", "ki"), be_], check=True,
                               capture_output=True)
                os.replace(os.path.join(m, "_df", "ki", nev + "_be.wav"), ki_); os.remove(be_)
            _dfw[f_] = ki_
        if _dfx: s["_hf"] = _dfw[f_]
    for s in sz: s["_beszed"], s["_zaj"] = _szintek(s.get("_hf", s.get("forras", v["forras"])), s["hang_be"], s["hang_ki"])
    _ref = float(np.median([s["_beszed"] for s in sz]))
    for i, s in enumerate(sz):
        g = max(-10.0, min(10.0, _ref - s["_beszed"])) if _hk.get("kiegyenlit", True) else 0.0
        snr = s["_beszed"] - s["_zaj"]
        zajos = "_hf" not in s and _hk.get("zajszures", "auto") in ("auto", "mindig") and (_hk.get("zajszures") == "mindig" or snr < float(_hk.get("zaj_snr_db", 32)))
        # az afftdn 25 ms-ot késleltet (mérve 16 és 48 kHz-en) -> 25 ms-mal tovább olvasunk, és az elejéről levágjuk
        dn = (f"afftdn=nr={_hk.get('zaj_nr', 14)}:nf={max(-80, min(-20, round(s['_zaj']))):d}:tn=1,"
              "atrim=start=0.025,asetpts=PTS-STARTPTS,") if zajos else ""
        s["_plusz"] = 0.025 if zajos else 0.0
        s["_af"] = f"highpass=f=80,{dn}volume={g:.2f}dB,"
        print(f"  hang #{i}: beszéd {s['_beszed']:.1f} dB, zaj {s['_zaj']:.1f} dB (SNR {snr:.0f}) -> {g:+.1f} dB" + (" + zajszűrés" if zajos else "") + (" + DeepFilterNet" if "_hf" in s else ""))
eltol = 0.0
for s in sz:
    s["vagott_be"] = round(eltol, 3); eltol += s["ki"] - s["be"]; s["vagott_ki"] = round(eltol, 3)
# A hangokat átfedéssel keverjük (amix normalize=0): ha két klip hangja átlóg, a csendes végek összeadódnak,
# így a J/L-vágás nem vesz el a szomszéd klip szavából (2026-11-06: a „forintért” vége és az „ahelyett” eleje ütközött).
# több nyers fájl: szegmensenként "forras" (alap: a felső "forras"); minden fájl egy bemenet
forrasok = []
for s in sz:
    f_ = s.get("forras", v["forras"])
    if f_ not in forrasok: forrasok.append(f_)
    s["_bi"] = forrasok.index(f_)
_hf_lista = sorted({s["_hf"] for s in sz if "_hf" in s})   # DeepFilterNet-hangok: a videóforrások után következő bemenetek
for s in sz: s["_ai"] = len(forrasok) + _hf_lista.index(s["_hf"]) if "_hf" in s else s["_bi"]
# Kapcsoló (markak.json "_alap"."kockapontos_vagas": true, vagy vagas.json "kockapontos_vagas"): kockaszám alapú képvágás
try:
    _KOCKAPONTOS = bool(v.get("kockapontos_vagas", json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "markak.json"),
                                                                   encoding="utf-8")).get("_alap", {}).get("kockapontos_vagas")))
except Exception: _KOCKAPONTOS = False
fc = []
for i, s in enumerate(sz):
    # fps a TELJES forráson (rács a fájl 0-jától), utána kockapontos trim: a kép pontosan a be-nél indul, n kocka hosszú
    # (előtte durva trim ±1 s, hogy ne a teljes forrást dolgozza fel minden ág; a fps a forrás abszolút rácsán marad)
    # 2026-11-18 (INTV_26_11_01): a trim a kocka VÉGÉT is nézi (pts + időtartam), és az fps-szűrő duplikált kockájánál a
    # ki előtti utolsó kockát eldobta (a 45°-os fejfordítás-kocka kimaradt) -> felső határ ki + fél kocka, a darabszámot
    # a trim=end_frame=n tartja (a jel kockája = ki − 1 kocka benne marad; vagas_ellenor.py ellenőrzi)
    n = round((s["ki"] - s["be"]) * FPS); fel = 0.5 / FPS
    # 2026-11-23 (STA_26_11_23): az fps-szűrő a durva trim után a rácspont előtti 2. kockát is választotta (a forrás
    # kockafázisa vándorol; mérve: a kép 20–49 ms-mal korábbi kockát mutatott, 3/7 ponton 1 kockát késett a hanghoz).
    # Kapcsoló (gépenkénti config "vag_felkocka": true): fél kocka pts-eltolás az fps előtt → minden rácsponton az a kocka,
    # amit a lejátszó a forrásban AKKOR mutat (pts a megelőző 33 ms-on belül). Kapcsoló nélkül a régi működés.
    try:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import kozos as _kz
        _felk = f"setpts=PTS-{fel:.6f}/TB," if v.get("felkocka", _kz.CFG.get("vag_felkocka")) else ""  # vagas.json "felkocka": false = videónként ki (pontos CFR forrás, 2026-11-26)
    except Exception: _felk = ""
    if _KOCKAPONTOS:
        # 2026-11-26 (INTV_26_11_11): a régi lánc (durva trim → fps → IDŐALAPÚ trim) a be tört részétől függően ±1 kockát
        # ugrott (a fps rácsa az első bejövő kockához igazodik; szintetikus kockaszámláló-videón mérve, CFR-en és VFR-en is):
        # 18,2333 / 24,7667 / 95,4667 / 131,0333 → a kép 1 kockával előbbre járt, az av_ellenor −33/−67 ms-ot mért.
        # Új lánc: a durva trim fél kockával a (be − 1 s) rácspont ELŐTT indul (nincs döntetlen), fps, majd KOCKASZÁM szerinti
        # trim (start_frame) → minden be-re pontosan a round(be·30). kocka, CFR-en és VFR-en is (mérve: 17/17 pont, 0 eltérés).
        S_ = round(s["be"] * FPS); s0_ = max(0.0, (S_ - FPS - 0.5) / FPS); off_ = S_ - max(0, round(s0_ * FPS + 0.5))
        fc.append(f"[{s['_bi']}:v]trim=start={s0_:.6f}:end={s['ki'] + 1:.4f},fps={FPS},trim=start_frame={off_}:end_frame={off_ + n},"
                  f"setpts=PTS-STARTPTS,tpad=stop_mode=clone:stop=2,trim=end_frame={n},scale=1080:1920:flags=lanczos,setsar=1[v{i}]")
    else:
        fc.append(f"[{s['_bi']}:v]trim=start={max(0, s['be'] - 1):.4f}:end={s['ki'] + 1:.4f},{_felk}fps={FPS},"
              f"trim=start={s['be'] - fel:.4f}:end={s['ki'] + fel:.4f},setpts=PTS-STARTPTS,tpad=stop_mode=clone:stop=2,"
              f"trim=end_frame={n},scale=1080:1920:flags=lanczos,setsar=1[v{i}]")
    hossz = s["hang_ki"] - s["hang_be"]; kesl = int(round((s["vagott_be"] - s["hang_elotte"]) * 1000))
    assert kesl >= 0, f"#{i}: a hang a 0 elé kerülne (hang_elotte > vagott_be), ez kép-hang csúszást okozna"
    fc.append(f"[{s['_ai']}:a]atrim={s['hang_be']}:{s['hang_ki'] + s.get('_plusz', 0.0)},asetpts=PTS-STARTPTS,aresample=48000,{s.get('_af', '')}"
              f"afade=t=in:d=0.03,afade=t=out:st={max(0, hossz - 0.03):.3f}:d=0.03,adelay={kesl}|{kesl}[a{i}]")
if v.get("utomunka"):
    # 2026-11-18 (INTV_26_11_02, utómunka-ág): a kép NEM darabolódik (szegmensenként 3 klipnél 1 kockával elcsúszott, az előző
    # snitt utolsó kockája bevillant); a teljes forráskép egyben megy, csak a hang klipenkénti. Kapcsoló: vagas.json "utomunka".
    fc = [x for x in fc if not x.startswith(f"[{sz[0]['_bi']}:v]")]
    fc.append(f"[0:v]fps={FPS},trim=end_frame={round(eltol * FPS)},setpts=PTS-STARTPTS,scale=1080:1920:flags=lanczos,setsar=1[v]")
else:
    fc.append("".join(f"[v{i}]" for i in range(len(sz))) + f"concat=n={len(sz)}:v=1:a=0[v]")
fc.append("".join(f"[a{i}]" for i in range(len(sz))) + f"amix=inputs={len(sz)}:normalize=0:duration=longest,atrim=0:{eltol:.3f}[a]")
ki = os.path.join(m, "vagott.mp4")
subprocess.run(["ffmpeg", "-v", "error", "-y", *[x for f_ in forrasok + _hf_lista for x in ("-i", f_)], "-filter_complex", ";".join(fc), "-map", "[v]", "-map", "[a]",
                "-c:v", "libx264", "-crf", "16", "-preset", "medium", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", ki], check=True)
json.dump(sz, open(os.path.join(m, "terkep.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

# szavak a vágott időben (a hang szerint időzítve: a karaoke a hanghoz igazodik)
j = json.load(open(os.path.join(m, "javitott.json"), encoding="utf-8"))["data"]["corrected_words"]
ki_sz, kimaradt = [], []
for w in j:
    if w["struck"] or w.get("merged_into") is not None or not w["w"]:
        continue
    # a legnagyobb átfedésű hangtartomány (a whisper a szókezdést gyakran túl korán teszi, pl. „ahelyett” 25,27 a valós ~26,5 helyett)
    # 2026-11-26 (INTV_26_11_10): csak a fő forrás szakaszai; a más fájlból jövő betét (montázs, kártya) is 0-ról indul, és a
    # „Hogyan” (1,24 s) a montázshoz került (27,47 s) -> a hook-cím 27 s-ig kint maradt
    sz_f = [s for s in sz if s.get("forras", v["forras"]) == v["forras"]]
    atf = [(min(w["end"], s["hang_ki"]) - max(w["start"], s["hang_be"]), s) for s in sz_f]
    o, s = max(atf, key=lambda x: x[0])
    if o <= 0:  # nulla hosszú szó (a whispernél előfordul): időpont szerint
        s = next((s for s in sz_f if s["hang_be"] <= w["start"] < s["hang_ki"]), None)
    if s is None:
        kimaradt.append(f"{w['w']}@{w['start']}"); continue
    d = s["vagott_be"] - s["be"]
    ki_sz.append({"w": w["w"], "start": round(max(s["vagott_be"], w["start"] + d), 3),
                  "end": round(min(s["vagott_ki"], w["end"] + d), 3), "seg": sz.index(s)})
ki_sz.sort(key=lambda x: x["start"])
json.dump(ki_sz, open(os.path.join(m, "szavak_vagott.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)
# kötelező szinkron-mérés (av_ellenor.py): ha csúszik, a vágás hibás → kilépés hibával
r = subprocess.run([sys.executable, "-I", "-X", "utf8", os.path.join(os.path.dirname(os.path.abspath(__file__)), "av_ellenor.py"), m])
if r.returncode: sys.exit("vag.py: KÉP-HANG CSÚSZÁS a vagott.mp4-ben, ne menj tovább")
# kötelező vágásjel-ellenőrzés (2026-11-18, vagas_ellenor.py): minden dinamikus vágásnál benne van-e a jel (elrántás, 45°-os
# fejfordítás, letakarás) a vágott kockákon; kontaktlapok: <mappa>\_vagasok\. Hibánál kilépés.
r = subprocess.run([sys.executable, "-I", "-X", "utf8", os.path.join(os.path.dirname(os.path.abspath(__file__)), "vagas_ellenor.py"), m])
# 2026-12-06 (MZA_26_12_08): a fejfordítás-csúcs javaslatát (vagas_ellenor "javaslat", fej_plato kapcsoló) EGYSZER automatikusan
# alkalmazzuk: a vagas.json ki-je a helyes kockára kerül, és a vágás újrafut (--auto-javitva: nincs végtelen kör)
if r.returncode and "--auto-javitva" not in sys.argv:
    _ej = json.load(open(os.path.join(m, "_vagasok", "ellenorzes.json"), encoding="utf-8"))
    if _ej.get("javaslat"):
        _vj = os.path.join(m, "vagas.json"); _vv = json.load(open(_vj, encoding="utf-8"))
        for _j in _ej["javaslat"]:
            _s = _vv["szegmensek"][_j["szegmens"]]
            print(f"vag.py: automatikus javítás ({_j['ok']}): {_j['szegmens'] + 1}. szegmens ki {_s['ki']} → {_j['ki']}")
            _s["ki"] = _j["ki"]; _s["ki_cue"] = f"fejfordítás kifelé, a csúcsot elérő kocka (automatikus javítás, korábban {_s.get('ki_cue', '')})"
        json.dump(_vv, open(_vj, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        sys.exit(subprocess.run([sys.executable, "-I", "-X", "utf8", os.path.abspath(__file__)] + sys.argv[1:] + ["--auto-javitva"]).returncode)
if r.returncode: sys.exit("vag.py: VÁGÁSJEL-HIBA (a jel nem látszik a vágásnál), ne menj tovább; kontaktlapok: _vagasok mappa")
print(f"vagott.mp4: {eltol:.2f} s, {len(sz)} szegmens, {len(ki_sz)} szó; kimaradt (hangtartományon kívül): {kimaradt or 'nincs'}")
