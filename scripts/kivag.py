"""Kivágásos gyorsjavítás (2026-11-09, STB_proba, a felhasználó kérésére: „miért kellett újrarenderelni, ahelyett hogy csak
kivágtuk volna az ismételt részekből az elsőt?”). A KÉSZ képből és a munkafájlokból kivágja a megadott szakaszokat, és csak a
vágások körüli pár másodpercet rendereli újra (felirat/díszítés a vágás két oldalán). A teljes újrarender ~20 perc volt
(a maszk-gyorsítótárak a vagott.mp4-hez kötődnek, vágás után mindent újraszámolt), így ~3-5 perc.

Használat:  python kivag.py <videomappa> <alap_kep.mp4> <ki_kep.mp4> 0.10-2.20 [61.0-62.3 ...] [--ujra 1.2] [--nem-render]
  Az időpontok a VÁGOTT (kész) videó idejében értendők: a kivágandó tartomány eleje-vége. Szünetben vágj (a szavak közti
  csendben); a szkript kockára kerekít, és kiírja, ha a vágás szóba esik.
  --ujra S: a vágások után ennyi másodpercet renderel újra mindkét oldalon (alap 1,2; a vágáson átnyúló díszítés teljes
            idejét is hozzáveszi). --nem-render: csak a fájlokat igazítja (próba).
Utána: python hang.py <mappa> <ki_kep.mp4> <név>_VEGLEGES.mp4 --zene … --elonezet --cel-lufs -10.5

Mit igazít: vagott.mp4 (kép + hang, 30 ms-os úsztatással a vágásnál), szavak_vagott.json, terkep.json, vagas.json (nyers
időben, a szegmensek a vágásnál kettéválnak), javitott.json (a kivágott szavak áthúzva, ok: „kivag.py”), diszites.json
(a `hanyadik` újraszámolva, ha a kivágás az elem szavának korábbi előfordulását vitte el), elemzes_cache.npz és rvm_cache.npy
(kockák törölve, az új vagott.mp4-hez kötve, így a felirat.py nem számol újra). Mentés: <mappa>/_kivag_mentes/<időbélyeg>/.
"""
import argparse, json, os, re, shutil, subprocess, sys, time
import numpy as np
sys.stdout.reconfigure(encoding="utf-8"); sys.stderr.reconfigure(encoding="utf-8")
ap = argparse.ArgumentParser(); ap.add_argument("mappa"); ap.add_argument("alap"); ap.add_argument("ki"); ap.add_argument("tart", nargs="+")
ap.add_argument("--ujra", type=float, default=1.2); ap.add_argument("--nem-render", action="store_true")
a = ap.parse_args(); M = os.path.abspath(a.mappa); FPS = 30; W, H = 1080, 1920
S = os.path.dirname(os.path.abspath(__file__))
P = lambda f: os.path.join(M, f)
_ut = lambda p: p if os.path.isabs(p) else P(p)
alap, ki = _ut(a.alap), _ut(a.ki)
def kockak(f):
    return int(subprocess.run(["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v", "-show_entries", "stream=nb_read_frames",
                               "-of", "csv=p=0", f], capture_output=True, text=True).stdout.strip())
N = kockak(P("vagott.mp4"))
if kockak(alap) != N: sys.exit(f"Az alap kép ({kockak(alap)}) és a vagott.mp4 ({N}) kockaszáma eltér.")
ki_k = sorted((int(round(float(x) * FPS)), int(round(float(y) * FPS))) for x, y in (t.split("-") for t in a.tart))
for i in range(1, len(ki_k)):
    if ki_k[i][0] < ki_k[i - 1][1]: sys.exit("A kivágott tartományok átfednek.")
torolt = np.zeros(N, bool)
for k0, k1 in ki_k: torolt[max(0, k0):min(N, k1)] = True
marad = np.nonzero(~torolt)[0]
def uj_ido(t):
    """Régi vágott idő -> új vágott idő (a kivágott részbe eső idő a kivágás elejére kerül)."""
    k = t * FPS; return (k - sum(min(max(k - k0, 0), k1 - k0) for k0, k1 in ki_k)) / FPS
ki_t = [(k0 / FPS, k1 / FPS) for k0, k1 in ki_k]
bent = lambda t: any(x <= t < y for x, y in ki_t)

# ---- mentés ----
mentes = P(os.path.join("_kivag_mentes", time.strftime("%Y%m%d_%H%M%S"))); os.makedirs(mentes)
for f in ["vagott.mp4", "szavak_vagott.json", "terkep.json", "vagas.json", "javitott.json", "diszites.json", "elemzes_cache.npz", "rvm_cache.json"]:
    if os.path.exists(P(f)): shutil.copy2(P(f), os.path.join(mentes, f))
print(f"mentés: {mentes} (az rvm_cache.npy nincs mentve: újraszámolható)")

# ---- szavak ----
szavak = json.load(open(P("szavak_vagott.json"), encoding="utf-8"))
n_ = lambda s: re.sub(r"[^\wáéíóöőúüű0-9-]", "", s.lower())
for w in szavak:
    if any(x < w["end"] - 0.02 and w["start"] + 0.02 < y for x, y in ki_t) and not bent((w["start"] + w["end"]) / 2):
        print(f"  [!] a vágás belevág a(z) „{w['w']}” szóba ({w['start']:.2f}–{w['end']:.2f}): nézd meg, szünetben van-e")
uj_szavak = [dict(w, start=round(uj_ido(w["start"]), 3), end=round(uj_ido(w["end"]), 3)) for w in szavak if not bent((w["start"] + w["end"]) / 2)]
print("kivágott szavak: " + " ".join(w["w"] for w in szavak if bent((w["start"] + w["end"]) / 2)))

# ---- díszítés: hanyadik újraszámolása ----
if os.path.exists(P("diszites.json")):
    d = json.load(open(P("diszites.json"), encoding="utf-8"))
    for e in d.get("elemek", []):
        elo = [w for w in szavak if n_(w["w"]) == n_(e["szo"])]; h = e.get("hanyadik", 1)
        if len(elo) < h: continue
        cel = elo[h - 1]
        if bent((cel["start"] + cel["end"]) / 2): print(f"  [!] {e.get('id')}: a horgony-szó („{e['szo']}”) kivágva -> az elem kimarad"); continue
        uj_h = sum(1 for w in elo[:h] if not bent((w["start"] + w["end"]) / 2))
        if uj_h != h: print(f"  {e.get('id')}: hanyadik {h} -> {uj_h}"); e["hanyadik"] = uj_h
        # a vágáson átnyúló elem hossza a kivágott idővel rövidül (különben a következő elemre lóg)
        e0 = cel["start"] + e.get("eltol", 0.0); e1 = e0 + e.get("hossz", 1.8)
        lev = sum(max(0.0, min(e1, y) - max(e0, x)) for x, y in ki_t if x > cel["start"])
        if lev > 0.01: e["hossz"] = round(max(0.5, e.get("hossz", 1.8) - lev), 3); print(f"  {e.get('id')}: hossz -{lev:.2f} s -> {e['hossz']}")
    json.dump(d, open(P("diszites.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

# ---- térkép, vágásterv (nyers idő), javított szöveg ----
terkep = json.load(open(P("terkep.json"), encoding="utf-8")); uj_t = []
for s in terkep:
    d0 = s["vagott_ki"] - s["vagott_be"]; resz, t = [], s["vagott_be"]
    hatar = sorted({s["vagott_be"], s["vagott_ki"]} | {x for xy in ki_t for x in xy if s["vagott_be"] < x < s["vagott_ki"]})
    for x, y in zip(hatar, hatar[1:]):
        if y - x > 1e-3 and not bent((x + y) / 2):
            r = dict(s); off0, off1 = x - s["vagott_be"], s["vagott_ki"] - y
            r["be"], r["ki"] = round(s["be"] + off0, 3), round(s["ki"] - off1, 3)
            if "hang_be" in r: r["hang_be"], r["hang_ki"] = round(s["hang_be"] + off0, 3), round(s["hang_ki"] - off1, 3)
            if off0 > 1e-3: r["be_cue"], r["hang_elotte"] = "kivag.py", 0.0
            if off1 > 1e-3: r["ki_cue"], r["hang_utana"] = "kivag.py", 0.0
            r["vagott_be"], r["vagott_ki"] = round(uj_ido(x), 3), round(uj_ido(y), 3); uj_t.append(r)
nyers_ki = []   # a kivágott részek nyers időben (a javitott.json-hoz)
for s in terkep:
    for x, y in ki_t:
        x_, y_ = max(x, s["vagott_be"]), min(y, s["vagott_ki"])
        if y_ > x_: nyers_ki.append((s["be"] + x_ - s["vagott_be"], s["be"] + y_ - s["vagott_be"]))
if os.path.exists(P("vagas.json")):
    v = json.load(open(P("vagas.json"), encoding="utf-8"))
    v["szegmensek"] = [{k: r[k] for k in r if not k.startswith("vagott_") and k not in ("hang_be", "hang_ki", "_bi")} for r in uj_t]
    json.dump(v, open(P("vagas.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
if os.path.exists(P("javitott.json")):
    j = json.load(open(P("javitott.json"), encoding="utf-8")); db = 0
    for w in j["data"]["corrected_words"]:
        k = (w["start"] + w["end"]) / 2
        if not w["struck"] and any(x <= k < y for x, y in nyers_ki): w["struck"] = True; w["reason"] = "kivag.py"; db += 1
    json.dump(j, open(P("javitott.json"), "w", encoding="utf-8"), ensure_ascii=False); print(f"javitott.json: {db} szó áthúzva")

# ---- vagott.mp4 (kép + hang) és az alap kép: a megmaradó darabok kockapontos összefűzése ----
darabok = []; k = 0
for k0, k1 in ki_k:
    if k0 > k: darabok.append((k, k0))
    k = max(k, k1)
if k < N: darabok.append((k, N))
def osszefuz(be, kimenet, hanggal, crf):
    fc, c = [], []
    for i, (x, y) in enumerate(darabok):
        fc.append(f"[0:v]trim=start_frame={x}:end_frame={y},setpts=PTS-STARTPTS[v{i}]"); c.append(f"[v{i}]")
        if hanggal:
            hossz = (y - x) / FPS
            fc.append(f"[0:a]atrim=start={x / FPS:.6f}:end={y / FPS:.6f},asetpts=PTS-STARTPTS,"
                      f"afade=t=in:d=0.03,afade=t=out:st={max(0, hossz - 0.03):.3f}:d=0.03[a{i}]"); c.append(f"[a{i}]")
    fc.append("".join(c) + f"concat=n={len(darabok)}:v=1:a={1 if hanggal else 0}" + ("[v][a]" if hanggal else "[v]"))
    cmd = ["ffmpeg", "-v", "error", "-y", "-i", be, "-filter_complex", ";".join(fc), "-map", "[v]"]
    if hanggal: cmd += ["-map", "[a]", "-c:a", "aac", "-b:a", "192k"]
    subprocess.run(cmd + ["-c:v", "libx264", "-crf", str(crf), "-preset", "medium", "-pix_fmt", "yuv420p", kimenet], check=True)
# a kész kép kivágása párhuzamosan fut a vagott.mp4-ével (mindkettő ~1 perc)
import concurrent.futures as _cf
tmp = P("_kep_kivagott.mp4"); _pool = _cf.ThreadPoolExecutor(1); _kep_fut = _pool.submit(osszefuz, alap, tmp, False, 17)
uj_vag = P("_vagott_uj.mp4"); osszefuz(P("vagott.mp4"), uj_vag, True, 16)
os.replace(uj_vag, P("vagott.mp4")); _vm = os.path.getmtime(P("vagott.mp4"))
json.dump(uj_szavak, open(P("szavak_vagott.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
json.dump(uj_t, open(P("terkep.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(f"vagott.mp4: {N} -> {len(marad)} kocka ({len(marad) / FPS:.2f} s)")

# ---- gyorsítótárak: kockák törlése, az új vagott.mp4-hez kötve ----
if os.path.exists(P("elemzes_cache.npz")):
    c = np.load(P("elemzes_cache.npz"), allow_pickle=True)
    if c["maszk"].shape[0] == N:
        np.savez_compressed(P("elemzes_cache.npz"), mtime=_vm, ver=c["ver"], maszk=c["maszk"][marad], fej=c["fej"][marad])
        print("elemzes_cache.npz: igazítva")
if os.path.exists(P("rvm_cache.npy")) and os.path.exists(P("rvm_cache.json")):
    meta = json.load(open(P("rvm_cache.json"))); r = np.load(P("rvm_cache.npy"), mmap_mode="r"); n_r = r.shape[0]
    tart_ = [i for i in marad if i < n_r]
    uj = np.lib.format.open_memmap(P("_rvm_uj.npy"), mode="w+", dtype=np.uint8, shape=(len(tart_), r.shape[1], r.shape[2]))
    for j_, i in enumerate(tart_): uj[j_] = r[i]
    uj.flush(); del uj, r
    os.replace(P("_rvm_uj.npy"), P("rvm_cache.npy"))
    json.dump({"mtime": _vm, "t_vege": round((len(tart_) - 1) / FPS, 3), "arany": meta.get("arany")}, open(P("rvm_cache.json"), "w"))
    print(f"rvm_cache.npy: {n_r} -> {len(tart_)} kocka")

# ---- alap kép kivágva, majd a varratok környéke újrarenderelve ----
_kep_fut.result(); _pool.shutdown()
varrat = [uj_ido(x) for x, _ in ki_t]
ujra = []
for t in varrat:
    x, y = max(0, t - a.ujra), min(len(marad) / FPS, t + a.ujra)
    for e in (json.load(open(P("diszites.json"), encoding="utf-8")).get("elemek", []) if os.path.exists(P("diszites.json")) else []):
        hely = [w for w in uj_szavak if n_(w["w"]) == n_(e["szo"])]
        if len(hely) >= e.get("hanyadik", 1):
            e0 = hely[e.get("hanyadik", 1) - 1]["start"] + e.get("eltol", 0.0); e1 = e0 + e.get("hossz", 1.8)
            if e0 - 0.3 < t < e1 + 0.3: x, y = min(x, max(0, e0 - 0.3)), max(y, min(len(marad) / FPS, e1 + 0.3))
    ujra.append((x, y))
ujra.sort(); ossze = []
for x, y in ujra:
    if ossze and x <= ossze[-1][1]: ossze[-1] = (ossze[-1][0], max(ossze[-1][1], y))
    else: ossze.append((x, y))
if a.nem_render:
    os.replace(tmp, ki); print(f"KÉSZ (render nélkül): {ki}; újrarenderelendő: " + " ".join(f"{x:.2f}-{y:.2f}" for x, y in ossze)); sys.exit(0)
# párhuzamosítás: a reszleges.py tartományonként egy folyamatot indít -> a 3 s-nál hosszabbakat felezzük (max. 3 folyamat; ~0,5 GB/db)
while len(ossze) < 3 and max(y - x for x, y in ossze) > 3.0:
    i_ = max(range(len(ossze)), key=lambda q: ossze[q][1] - ossze[q][0]); x, y = ossze[i_]; f_ = round((x + y) / 2 * FPS) / FPS
    ossze[i_:i_ + 1] = [(x, f_), (f_, y)]
print("újrarenderelés: " + " ".join(f"{x:.2f}-{y:.2f}" for x, y in ossze), flush=True)
subprocess.run([sys.executable, "-I", os.path.join(S, "reszleges.py"), M, tmp, ki] + [f"{x:.3f}-{y:.3f}" for x, y in ossze], check=True)
os.remove(tmp)
n_ki = kockak(ki)
print(f"KÉSZ: {ki} ({n_ki}/{len(marad)} kocka)" + ("" if n_ki == len(marad) else "  <-- ELTÉR!"))
print("Utána: hang.py (a hang_esemenyek.json-t a részleges render már az új idővonalra írta).")
