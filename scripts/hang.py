"""Végső hangkeverés: beszéd (a vágott videóból) + hangeffektek (hang_esemenyek.json) + zene. Token nélkül fut.

Használat:  python hang.py <videomappa> <kep.mp4> <ki.mp4> [--zene <fájl>] [--zene-db -23] [--zene-kezdet 0]
  kep.mp4: a felirat.py kimenete (a képe kell; a hangját nem használjuk)
Keverés (a felhasználó szabálya: a zene VÉGIG hallatszódjon, az effektek is hallatszódjanak):
  beszéd: loudnorm -16 LUFS · zene: állandó alap (-19 dB, ~12 dB-lel a beszéd alatt), beszéd alatt enyhe lehajlás (sidechain, ~4-5 dB),
  be/ki úsztatás · effektek: a katalógus szerinti dB-vel · a végén limiter + loudnorm -14 LUFS (platform-szint).
CC BY zenénél a leírásba be kell írni a szerzőt (ZENEK_OPENVERSE.md vége) -> a szkript kiírja a sort.
"""
import argparse, json, os, subprocess, sys
sys.stdout.reconfigure(encoding="utf-8"); sys.stderr.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from kozos import ut, kulcs as _kulcs
HANG = ut("hangeffektek"); ZENE_MAPPA = ut("zene")   # 2026-11-09: a configból (kozos.py), nincs beégetett út


ap = argparse.ArgumentParser(); ap.add_argument("mappa"); ap.add_argument("kep"); ap.add_argument("ki")
ap.add_argument("--zene", default=None); ap.add_argument("--zene-db", type=float, default=-19.0)   # -23-nál a zene 16 dB-lel a beszéd alatt volt, alig hallatszott
ap.add_argument("--zene-kezdet", type=float, default=0.0)
ap.add_argument("--zene-emel", action="append", default=[], help="a-b:dB (vágott idő): a zene felhangosítva (pl. beszéd nélküli montázs alatt), 0,3 s-os úsztatással; többször is megadható")
ap.add_argument("--effekt-db", type=float, default=2.0, help="minden effekt közös emelése (2026-11-06: ~20%%-kal hangosabbat kért)")
ap.add_argument("--zene-lufs", type=float, default=-28.0, help="a zene célhangossága (beszéd -16 -> ~12 dB-lel alatta)")
ap.add_argument("--elonezet", action="store_true", help="720p előnézet is (<név>_elonezet.mp4, telefonra < 30 MB)")
ap.add_argument("--cel-lufs", type=float, default=-10.5, help="végső hangosság; 2026-11-06: a felhasználó +50%%-ot kért -> -10,5")
a = ap.parse_args()
M = a.mappa
# LEADÁSI KAPU (2026-11-18): a vágásjel-ellenőrzésnek (vagas_ellenor.py) az AKTUÁLIS vagott.mp4-re rendben kell lennie
_ve = os.path.join(M, "_vagasok", "ellenorzes.json")
if os.path.exists(os.path.join(M, "vagas.json")):
    _vk = json.load(open(_ve, encoding="utf-8")) if os.path.exists(_ve) else {}
    if not (_vk.get("ok") and abs(_vk.get("vagott_mtime", 0) - os.path.getmtime(os.path.join(M, "vagott.mp4"))) < 1):
        _r = subprocess.run([sys.executable, "-I", "-X", "utf8", os.path.join(os.path.dirname(os.path.abspath(__file__)), "vagas_ellenor.py"), M])
        if _r.returncode: sys.exit("hang.py: VÁGÁSJEL-HIBA, a videó így nem adható le (kontaktlapok: _vagasok mappa)")
_ut = lambda p: p if os.path.isabs(p) or os.path.exists(p) else os.path.join(M, p)   # relatív út: a videómappához képest
a.kep = _ut(a.kep); a.ki = a.ki if os.path.isabs(a.ki) or os.path.dirname(a.ki) else os.path.join(M, a.ki)
cfg = json.load(open(os.path.join(M, "diszites.json"), encoding="utf-8")).get("beallitas", {}) if os.path.exists(os.path.join(M, "diszites.json")) else {}
zene = a.zene or cfg.get("zene")
if zene and not os.path.isabs(zene): zene = os.path.join(ZENE_MAPPA, zene)
# 2026-12-19 (K1219, MZA_26_12_25 ugyanazt a zenét kapta, amit a MZA_26_12_27 lefoglalt): köteg-mappán a zene is foglalás;
# a foglal() márkán belül egyszer engedi, a sajátot újra elfogadja, másét elutasítja (SystemExit).
if zene:
    import koteg_foglalas as _kf
    if _kf.koteg_info(M): print("ZENE-FOGLALÁS:", _kf.foglal(M, "grafika", "zene:" + os.path.basename(zene), "hang.py"))
esem = json.load(open(os.path.join(M, "hang_esemenyek.json"), encoding="utf-8"))
# 2026-11-26 (INTV_26_11_09): nagy-effekt kapu (effekt_ellenor.py): nagy effekt egy videóban egyszer, és nem ugyanaz a fájl, mint a
# márka előző 2 videójában. Kapcsoló: markak.json _alap.nagy_effekt_kapu (márkánként false kikapcsolja).
_mkn = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "markak.json"), encoding="utf-8"))
_mn = (json.load(open(os.path.join(M, "diszites.json"), encoding="utf-8")).get("beallitas", {}).get("marka") if os.path.exists(os.path.join(M, "diszites.json")) else None) or os.path.basename(os.path.abspath(M)).split("_")[0]
if _mkn.get(_mn, {}).get("nagy_effekt_kapu", _mkn.get("_alap", {}).get("nagy_effekt_kapu", False)):
    _rn = subprocess.run([sys.executable, "-I", os.path.join(os.path.dirname(os.path.abspath(__file__)), "effekt_ellenor.py"), M])
    if _rn.returncode: sys.exit("hang.py: NAGY EFFEKT ismétlődik (lásd fent), a videó így nem adható le")
# 2026-11-23 (STA_26_11_23): hangarány-szabály (markak.json "_alap.hangarany", márkánként felülírható "<márka>.hangarany").
# A zene a beszéd alatt `zene_alatt` dB-lel (integrált), minden effekt a SAJÁT mért csúcshangossága (pillanatnyi, 400 ms)
# szerint a beszéd alatt `effekt_alatt` dB-lel; az elem dB-je csak ±`effekt_elteres` hangsúly. Kulcs nélkül a régi működés.
_mkj = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "markak.json"), encoding="utf-8"))
_marka = cfg.get("marka") or os.path.basename(os.path.abspath(M)).split("_")[0]
HA = dict(_mkj.get("_alap", {}).get("hangarany", {})); HA.update(_mkj.get(_marka, {}).get("hangarany", {}))
if HA and "--zene-lufs" not in sys.argv: a.zene_lufs = -16.0 - HA["zene_alatt"]
if "zene_alatt" in cfg and "--zene-lufs" not in sys.argv: a.zene_lufs = -16.0 - cfg["zene_alatt"]
# 2026-12-13 (K1212_09, a felhasználó: „beszéd fel, háttérzaj le”): zaj-kapu. A beszédsáv hangos (85.) és alap (5.) 50 ms-os
# szintjének távolsága ZAJ_MIN alatt -> dönteni kell: beallitas.zajszures true (enyhe szűrés) vagy false (szándékosan marad).
ZAJ_MIN = 32.0
_ZAJSZ = ("highpass=f=90,afftdn=nr=12:nf=-35,atrim=start=0.025,asetpts=PTS-STARTPTS,apad=pad_dur=0.025,"   # az afftdn 25 ms-ot késleltet
          "agate=threshold=0.05:ratio=3:range=0.12:attack=5:release=200,equalizer=f=4500:t=q:w=1:g=2")
def zaj_tav(f, af="anull"):
    import numpy as np
    b = subprocess.run(["ffmpeg", "-v", "error", "-i", f, "-vn", "-af", "aresample=48000," + af, "-ac", "1", "-ar", "16000", "-f", "f32le", "-"], capture_output=True, check=True).stdout
    x = np.frombuffer(b, np.float32); r = 20 * np.log10(np.sqrt((x[:len(x) // 800 * 800].reshape(-1, 800) ** 2).mean(1)) + 1e-9)
    return float(np.percentile(r, 85) - np.percentile(r, 5))
_zsz = cfg.get("zajszures")
_td = zaj_tav(os.path.join(M, "vagott.mp4"), _ZAJSZ if _zsz else "anull")
print(f"  zaj-kapu: beszéd-alapzaj távolság {_td:.1f} dB (min. {ZAJ_MIN:.0f}), zajszűrés: {_zsz}")
if _td < ZAJ_MIN and _zsz is not False:
    sys.exit('hang.py: ZAJ-KAPU: hangos háttérzaj. diszites.json beallitas.zajszures: true (szűrés), vagy false, ha szándékosan marad.')
hossz = float(json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "json", a.kep],
                                         capture_output=True, text=True).stdout)["format"]["duration"])

def lufs(f):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", f, "-vn", "-af", "ebur128=framelog=quiet", "-f", "null", "-"], capture_output=True, text=True)
    return float([l for l in r.stderr.splitlines() if l.strip().startswith("I:")][-1].split()[1])
_csucs_cache = {}
def effekt_csucs(f):
    """Az effekt pillanatnyi (400 ms) csúcshangossága LUFS-ben (rövid hangnál az integrált érték félrevezet)."""
    if f not in _csucs_cache:
        r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-v", "verbose", "-i", f, "-af", "apad=pad_dur=0.5,ebur128",
                            "-f", "null", "-"], capture_output=True, text=True)
        m = [float(l.split("M:")[1].split()[0]) for l in r.stderr.splitlines() if "Parsed_ebur128" in l and " M:" in l]
        _csucs_cache[f] = max([x for x in m if x > -70] or [-30.0])
    return _csucs_cache[f]
be = ["-i", a.kep, "-i", os.path.join(M, "vagott.mp4")]
# a beszéd is ÁLLANDÓ erősítéssel -16 LUFS-re (a dinamikus loudnorm a szünetekben a szél/háttérzajt is felhúzta)
_bg = -16.0 - lufs(os.path.join(M, "vagott.mp4"))
# 2026-11-09 (STB): a levego.py szajhang módja a szavak közti szájhangokat/zajt nemit.json-ba írja (vágott idő) -> itt némítva
_nm = json.load(open(os.path.join(M, "nemit.json"), encoding="utf-8")) if os.path.exists(os.path.join(M, "nemit.json")) else []
_nemit = (",volume=volume=0:enable='" + "+".join(f"between(t,{x:.3f},{y:.3f})" for x, y in _nm) + "'") if _nm else ""
fc = [f"[1:a]aresample=48000,{_ZAJSZ + ',' if _zsz else ''}volume={_bg:.2f}dB{_nemit},asplit=2[beszed][kulcs]"]
kev = ["[beszed]"]; n = 2
if zene:
    _zh = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", zene], capture_output=True, text=True).stdout)
    # 2026-11-13: a videónál rövidebb zene (pl. 45 s-os Hype Loop) ismétlődik, különben a végén elhallgat
    be += (["-stream_loop", "-1"] if _zh - a.zene_kezdet < hossz else []) + ["-ss", str(a.zene_kezdet), "-i", zene]
    zg = a.zene_lufs - lufs(zene)            # a zene saját hangosságához mérve (a fix dB hangos/halk zenénél félrement)
    fc.append(f"[{n}:a]aresample=48000,atrim=0:{hossz:.3f},asetpts=PTS-STARTPTS,volume={zg:.2f}dB,"
              f"afade=t=in:d=0.6,afade=t=out:st={max(0, hossz - 1.8):.3f}:d=1.8[z0]")
    _em = ""   # 2026-11-26 (INTV_26_11_10, a felhasználó: „felhangosított videómontázs”): --zene-emel a-b:dB
    for x in a.zene_emel:
        _t, _db = x.split(":"); _a, _b = (float(q) for q in _t.split("-")); _g = 10 ** (float(_db) / 20)
        _em += f",volume='1+({_g:.4f}-1)*max(0,min(1,min((t-{_a:.3f})/0.3,({_b:.3f}-t)/0.3)))':eval=frame"
    fc.append(f"[z0][kulcs]sidechaincompress=threshold=0.05:ratio=3:attack=40:release=450:makeup=1{_em}[zene]")
    kev.append("[zene]"); n += 1
else:
    fc.append("[kulcs]anullsink")
for i, e in enumerate(esem):
    f = os.path.join(HANG, e["fajl"])
    if not os.path.exists(f) or e["t"] >= hossz: continue
    be += ["-i", f]; ms = max(0, int(e["t"] * 1000))
    fh = e.get("felhang", 0)   # 2026-11-14: hangmagasság félhangban (checklist-pipák mélytől felfelé); asetrate: mélyebb + lassabb
    ps = f"asetrate={round(48000 * 2 ** (fh / 12))},aresample=48000," if fh else ""
    if HA:   # a fájl saját hangossága szerint (a halk effekt nem tűnik el, a hangos nem robban)
        _eg = (-16.0 - HA["effekt_alatt"]) - effekt_csucs(f) + max(-HA["effekt_elteres"], min(HA["effekt_elteres"], e["db"] - HA["elem_ref_db"])) + float(e.get("emel", 0))   # 2026-11-26 (INTV_26_11_14): történet-hang (telefoncsörgés, liftzene beszéd nélkül) kifejezett emelése
        if "--effekt-db" in sys.argv: _eg += a.effekt_db
    else:
        _eg = e['db'] + a.effekt_db
    # 2026-12-19 (K1219): `kezd` = honnan a fájlban (hosszú háttérhang releváns része), `hossz` = meddig; hosszabb vágásnál lágyabb kiúszás
    if e.get("kezd"): ps += f"atrim=start={float(e['kezd']):.3f},asetpts=PTS-STARTPTS,"
    if e.get("hossz"):
        _ku = 0.08 if e["hossz"] < 1.5 else 0.3
        ps += f"atrim=0:{e['hossz']:.3f},afade=t=out:st={max(0, e['hossz'] - _ku):.3f}:d={_ku},"
    fc.append(f"[{n}:a]aresample=48000,{ps}aformat=channel_layouts=stereo,volume={_eg:.2f}dB,adelay={ms}|{ms}[e{i}]")
    kev.append(f"[e{i}]"); n += 1
# KÉTLÉPÉSES normalizálás: az egymenetes (dinamikus) loudnorm a szüneteket felhúzta -> a zene alig volt halkabb a
# beszédnél (2026-11-06: szünet -20 dB, beszéd -17,6 dB). Előbb keverék WAV-ba, mérés, majd ÁLLANDÓ erősítés + limiter.
fc.append("".join(kev) + f"amix=inputs={len(kev)}:normalize=0:duration=first,atrim=0:{hossz:.3f}[a]")
tmp = os.path.splitext(a.ki)[0] + "_keverek.wav"
subprocess.run(["ffmpeg", "-v", "error", "-y", *be, "-filter_complex", ";".join(fc), "-map", "[a]", "-c:a", "pcm_s16le", tmp], check=True)
r = subprocess.run(["ffmpeg", "-hide_banner", "-i", tmp, "-af", "ebur128=framelog=quiet", "-f", "null", "-"], capture_output=True, text=True)
I = float([l for l in r.stderr.splitlines() if l.strip().startswith("I:")][-1].split()[1])
erosit = a.cel_lufs - I
# 2026-11-18: címes márkánál (cim_kocka.json a felirat.py-ból) a teljes cím egy kockája a videó ELÉ kerül (cover-kocka,
# +1 kocka), a hang 1 kockával (1600 minta @48k, 30 fps) késleltetve, hogy a szinkron maradjon. Ehhez újrakódolás kell.
_ckf = os.path.join(M, "cim_kocka.json")
_ck = round(json.load(open(_ckf))["t"] * 30) if os.path.exists(_ckf) else None
_vf = (["-filter_complex", f"[0:v]split[v1][v2];[v1]trim=start_frame={_ck}:end_frame={_ck + 1},setpts=PTS-STARTPTS[c];"
        f"[v2]setpts=PTS-STARTPTS[v];[c][v]concat=n=2:v=1:a=0[vo];"
        f"[1:a]adelay=1600S|1600S,volume={erosit:.2f}dB,alimiter=limit=0.75:attack=3:release=60:level=false,apad[a]",
        "-map", "[vo]", "-map", "[a]", "-c:v", "libx264", "-crf", "17", "-preset", "medium", "-pix_fmt", "yuv420p"]
       if _ck is not None else
       ["-filter_complex", f"[1:a]volume={erosit:.2f}dB,alimiter=limit=0.75:attack=3:release=60:level=false,apad[a]",
        "-map", "0:v", "-map", "[a]", "-c:v", "copy"])
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", a.kep, "-i", tmp, *_vf,
# 2026-11-07 (STA_26_11_12): limit 0,89 (-1 dB) mellett az AAC-kódolás után a VALÓDI csúcs +0,9 dBFS lett -10,5 LUFS-nél ->
# limit 0,75 (-2,5 dB). Leadás előtt ebur128=peak=true -val mérd (a valódi csúcs számít, nem a mintacsúcs).
                # NEM -shortest: az a hang (AAC) hosszára vágta a képet -> 3 kocka elveszett (2026-11-06); a kép hossza a mérvadó
                "-c:a", "aac", "-b:a", "192k", "-t", f"{hossz + (1 / 30 if _ck is not None else 0):.3f}", a.ki], check=True)
if _ck is not None: print(f"  cover-kocka: a {_ck}. kocka ({_ck / 30:.2f} s, teljes cím) a videó elé fűzve")
os.remove(tmp)
print(f"  keverék: {I:.1f} LUFS -> erősítés {erosit:+.1f} dB")
# 2026-11-26 (INTV_26_11_11): a -2,5 dBFS-es limiter a +5 dB körüli erősítésnél a csúcsokat lenyomta, a kész fájl ~2 dB-lel a cél
# ALATT maradt (-12,6 a -10,5 helyett, valódi csúcs -2,2). Kapcsoló (markak.json "_alap"."hang_utoerosites": true): a kódolt
# fájlon mérés, a hiányzó erősítés a hangsávra, rögtön TÚLMINTAVÉTELEZETT (192 kHz) limiterrel -1,2 dBFS-re (így a valódi csúcs
# a INTV_26_11_10-es -1,0 dBFS-es szabály alatt marad), a kép érintetlen (-c:v copy).
def _ebur(f_):
    r_ = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", f_, "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
    i_ = float([l for l in r_.splitlines() if l.strip().startswith("I:")][-1].split()[1])
    p_ = float([l for l in r_.splitlines() if l.strip().startswith("Peak:")][-1].split()[1]); return i_, p_
try:
    _UTO = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "markak.json"), encoding="utf-8")).get("_alap", {}).get("hang_utoerosites")
except Exception: _UTO = False
if _UTO:
    _i, _p = _ebur(a.ki); _g = round(min(6.0, a.cel_lufs - _i), 2)
    if _g > 0.3:
        _ideig = os.path.splitext(a.ki)[0] + "_uto.mp4"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", a.ki, "-map", "0", "-c:v", "copy", "-af",
                        f"volume={_g}dB,aresample=192000,alimiter=limit=0.87:attack=1:release=60:level=false,aresample=48000",
                        "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", _ideig], check=True)
        os.replace(_ideig, a.ki); _i2, _p2 = _ebur(a.ki)
        print(f"  utóerősítés: {_i:.1f} LUFS / {_p:+.1f} dBFS -> +{_g:.2f} dB (túlmintavételezett limiter) -> {_i2:.1f} LUFS / {_p2:+.1f} dBFS (cél {a.cel_lufs})")
# 2026-11-26 (INTV_26_11_10): felhangosított zenénél (--zene-emel) a limiter után a VALÓDI csúcs +1,8 dBFS lett (az AAC és a
# mintacsúcs-limiter túllövése). Automatikus utójavítás: ha a valódi csúcs > -1,0 dBFS, túlmintavételezett (192 kHz) limiter a
# hangsávon, a kép másolva (-c:v copy). Mérés + kiírás minden futásnál (a leadás előtti ebur128 így megvan).
_I, _P = _ebur(a.ki)
if _P > -1.0:
    _t = os.path.splitext(a.ki)[0] + "_csucs.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", a.ki, "-c:v", "copy", "-af",
                    "aresample=192000,alimiter=limit=0.79:attack=1:release=60:level=false,aresample=48000", "-c:a", "aac", "-b:a", "192k", _t], check=True)
    os.replace(_t, a.ki); _I2, _P2 = _ebur(a.ki)
    print(f"  valódi csúcs {_P:+.1f} dBFS -> túlmintavételezett limiter: {_I2:.1f} LUFS, csúcs {_P2:+.1f} dBFS"); _I, _P = _I2, _P2
print(f"  leadás: {_I:.1f} LUFS, valódi csúcs {_P:+.1f} dBFS")
if _I < a.cel_lufs - 2.0: sys.exit(f"hang.py: HANGERŐ-KAPU: a kész videó halk ({_I:.1f} LUFS, cél {a.cel_lufs}); ne add le.")
print(f"KÉSZ: {a.ki} ({len(kev) - (2 if zene else 1)} effekt, zene: {os.path.basename(zene) if zene else 'nincs'})")
if zene and "openverse" in os.path.basename(zene):
    sor = [l for l in open(os.path.join(ZENE_MAPPA, "ZENEK_OPENVERSE.md"), encoding="utf-8") if os.path.basename(zene) in l and "licensed" in l]
    if sor: print("LEÍRÁSBA (CC BY):", sor[0].split(":", 1)[1].strip())
if a.elonezet:
    el = os.path.splitext(a.ki)[0] + "_elonezet.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", a.ki, "-vf", "scale=720:1280", "-c:v", "libx264", "-crf", "27", "-preset", "medium",
                    "-c:a", "aac", "-b:a", "160k", el], check=True)
    # 2026-11-08 (STA_26_11_09, 153 s): a CRF 27 35 MB lett -> a Remote Control 30 MB-os korlátja fölött. Ha nagyobb,
    # kétmenetes kódolás a hosszból számolt bitrátával (cél 28 MB, 128k hang).
    if os.path.getsize(el) > 29e6:
        hossz = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", a.ki],
                                     capture_output=True, text=True).stdout.strip())
        vb = int(28e6 * 8 / hossz / 1000) - 128; pl = os.path.splitext(el)[0] + "_2pass"
        for menet in (1, 2):
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", a.ki, "-vf", "scale=720:1280", "-c:v", "libx264", "-b:v", f"{vb}k",
                            "-preset", "medium", "-pass", str(menet), "-passlogfile", pl]
                           + (["-an", "-f", "mp4", os.devnull] if menet == 1 else ["-c:a", "aac", "-b:a", "128k", el]), check=True)
        for x in os.listdir(os.path.dirname(os.path.abspath(el))):
            if x.startswith(os.path.basename(pl)): os.remove(os.path.join(os.path.dirname(os.path.abspath(el)), x))
    print(f"előnézet: {el} ({os.path.getsize(el) / 1e6:.1f} MB)")
