"""Vágásterv-javaslat: a JAVÍTOTT szövegből (javitott.json: az áthúzott szavak kimaradnak) és a képi jelekből (kockak.json)
`vagas_javaslat.json`-t készít a vag.py formátumában + olvasható összesítőt. Az agent ellenőrzi (kockalap), átnevezi vagas.json-ra.

Használat:  python vagasterv.py <videomappa> [--forras <nyers.mp4>] [--res 1.0]
Szabályok (a felhasználó vágási jelei, references/lepesek/2_vagas.md):
  • Szakasz = egymás utáni megtartott szavak; új szakasz, ha köztük áthúzott szó van, vagy a szünet > --res (1,0 s).
    (Így a szakaszon BELÜL áthúzott szó is kimarad a vágásból: ott szóhatáron vágunk.)
  • Szakasz ELEJE: a szó előtti 3 s-ban a legkésőbbi jel: utolsó letakart kocka | rántás utolsó mozgó kockája | fejfordítás
    visszafelé a 45°-on; ha nincs: szóhatár − 0,15 s.
  • Szakasz VÉGE: a szó utáni 3 s-ban a legkorábbi jel: első teljesen letakart kocka | rántás: az első elmosódott kocka, amin a
    beszélő már nincs | fejfordítás kifelé a 45°-hoz legközelebbi kocka; ha nincs: utolsó szó + 0,2 s.
    A `ki` KIZÁRÓ (az utolsó benne maradó kocka = ki − 1/30 s), a jel kockája benne marad. Ellenőrzés: vagas_ellenor.py.
  • J/L-vágás: ha a kép a szó után kezd / előtt ér véget, a hang átlóg (hang_elotte / hang_utana), átfedéssel keverve.
  • --statikus (2026-11-07, STA/Dóra): statikus talking head, nincs vizuális jel és nem kell kockak.json. Vágás szóhatáron
    (első szó −0,10 s, utolsó szó +0,12 s), a szünetek feszesre húzva (alap --res 0,40 s: minden ennél hosszabb csend kimegy).
  • --utomunka (2026-11-18, INTV utómunka-ág): a felvétel MÁR VÁGOTT, nem vágunk bele. A teljes videó megmarad, a meglévő
    vágásokat jelenetváltás-kereséssel (ffmpeg scene > --kuszob 0,12, min. 0,2 s-os klipek; a hamis határt kockalapról kézzel töröld) egymáshoz illeszkedő szegmensekre
    bontjuk, hogy a vag.py klipenként kiegyenlítse a hangot, és a felirat.py a vágások körül 0,6 s-ot szabadon hagyjon.
    Nem kell kockak.json, és a javitott.json áthúzásai sem vágnak (az áthúzott szó csak a feliratból marad ki).
"""
import argparse, json, os, sys
sys.stdout.reconfigure(encoding="utf-8"); sys.stderr.reconfigure(encoding="utf-8")
ap = argparse.ArgumentParser(); ap.add_argument("mappa"); ap.add_argument("--forras", default=None); ap.add_argument("--res", type=float, default=None)
ap.add_argument("--statikus", action="store_true", help="statikus talking head (Dóra): szóhatáron vág, feszes szünetek")
ap.add_argument("--utomunka", action="store_true", help="már vágott felvétel: nincs vágás, a meglévő vágások szegmensekre bontva")
ap.add_argument("--kuszob", type=float, default=0.12, help="--utomunka: jelenetváltás-küszöb (ffmpeg scene)")
a = ap.parse_args(); M = a.mappa
if a.utomunka:
    import re, subprocess
    forras = a.forras or os.path.abspath(os.path.join(M, "nyers.mp4")).replace("\\", "/")
    hossz = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", forras],
                                 capture_output=True, text=True).stdout.strip())
    log = subprocess.run(["ffmpeg", "-v", "info", "-i", forras, "-vf", f"select='gt(scene,{a.kuszob})',showinfo", "-an", "-f", "null", "-"],
                         capture_output=True, text=True, encoding="utf-8", errors="replace").stderr
    hatar = [0.0]
    for t in (float(x) for x in re.findall(r"pts_time:([0-9.]+)", log)):
        # 2026-11-18 (INTV_26_11_02): 0,25-ös küszöbbel 3 valódi vágás kimaradt, köztük egy 0,5 s-os klip -> 0,12 és 0,2 s min.;
        # a kézmozdulatból adódó hamis határt (10,53) az agent kockalap alapján törli
        if t - hatar[-1] >= 0.2 and hossz - t >= 0.2: hatar.append(round(t, 3))
    hatar.append(round(hossz, 3))
    szeg = [{"be": b, "ki": k_, "hang_elotte": 0.0, "hang_utana": 0.0, "be_cue": "meglévő vágás (utómunka)", "ki_cue": "meglévő vágás (utómunka)"}
            for b, k_ in zip(hatar, hatar[1:])]
    assert all(x["ki"] > x["be"] for x in szeg) and abs(szeg[-1]["ki"] - hossz) < 0.01   # önellenőrzés: hézagmentes, a teljes videó
    json.dump({"forras": forras, "utomunka": True, "szegmensek": szeg}, open(os.path.join(M, "vagas_javaslat.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"utómunka: {len(szeg)} klip (meglévő vágások: {', '.join(f'{t:.2f}' for t in hatar[1:-1]) or 'nincs'}), {hossz:.2f} s, nincs kihúzás"
          " -> vagas_javaslat.json (kockalapon nézd meg, hogy a határok valódi vágások; ha jó, mentsd vagas.json néven)")
    sys.exit(0)
if a.res is None:   # 2026-11-09 (uj_marka.py): márkánkénti szünethatár (markak.json → <márka>.vagas.res), a mappanév előtagjából
    _mk = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "markak.json"), encoding="utf-8"))
    _el = os.path.basename(os.path.abspath(M)).split("_")[0].upper(); _el = "STA" if _el == "STA" else _el
    a.res = _mk.get(_el, {}).get("vagas", {}).get("res") or (0.40 if a.statikus else 1.0)
if a.statikus: k, FPS = [], 30
else: k = json.load(open(os.path.join(M, "kockak.json"))); FPS = round(1 / (k[1]["t"] - k[0]["t"]))
w = json.load(open(os.path.join(M, "javitott.json"), encoding="utf-8"))["data"]["corrected_words"]
_ATHUZOTT = sorted((x["start"], x["end"]) for x in w if x.get("struck"))   # a megtartott szakasz hangja ezekbe nem lóghat bele (2026-12-21)
forras = a.forras or (json.load(open(os.path.join(M, "vagas.json"), encoding="utf-8"))["forras"] if os.path.exists(os.path.join(M, "vagas.json")) else None)
# 2026-11-07 (STA_26_11_09): első statikus futásnál nincs még vagas.json → a forrás null lett, a vag.py elhasalt.
# Tartalék: a mappa nyers.mp4-e (abszolút, perjeles út).
if not forras and os.path.exists(os.path.join(M, "nyers.mp4")): forras = os.path.abspath(os.path.join(M, "nyers.mp4")).replace("\\", "/")

# --- szakaszok
szak, akt, volt_athuzott = [], [], False
for x in w:
    if x.get("merged_into") is not None: continue
    if x["struck"]: volt_athuzott = True; continue
    if akt and (volt_athuzott or x["start"] - akt[-1]["end"] > a.res):
        szak.append(akt); akt = []
    akt.append(x); volt_athuzott = False
if akt: szak.append(akt)

if a.statikus:
    szeg, sorok, elozo_ki = [], [], -1.0
    for s_ in szak:
        ws, we = s_[0]["start"], s_[-1]["end"]
        # a ráhagyás nem lóghat bele a szomszédos (áthúzott) szóba (2026-11-07, STA_26_11_12: „hogy mi | Mi az”)
        _sz = [x for x in w if x.get("merged_into") is None]; _i0 = _sz.index(s_[0]); _i1 = _sz.index(s_[-1])
        _elo = _sz[_i0 - 1]["end"] + 0.01 if _i0 > 0 else 0.0
        _uto = _sz[_i1 + 1]["start"] - 0.01 if _i1 + 1 < len(_sz) else we + 0.5
        be = round(max(ws - 0.10, _elo, elozo_ki + 1 / FPS, 0.0), 3); ki = round(min(we + 0.12, max(_uto, we)), 3)
        cue = "szóhatár (statikus)"
        if s_[0]["end"] - ws > 0.8:   # a whisper a szókezdést néha korábbra teszi -> hallgatással / energiából ellenőrizd
            cue += f" (FIGYELEM: az első szó {s_[0]['end'] - ws:.2f} s hosszú, a kezdete gyanús)"
        szeg.append({"be": be, "ki": ki, "hang_elotte": 0.0, "hang_utana": 0.0, "be_cue": cue, "ki_cue": "szóhatár (statikus)"})
        sorok.append(f"{be:7.2f}–{ki:7.2f}  ({cue})  „{' '.join(x['w'] for x in s_)[:70]}…”"); elozo_ki = ki
    json.dump({"forras": forras, "statikus": True, "szegmensek": szeg}, open(os.path.join(M, "vagas_javaslat.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    hossz = sum(x["ki"] - x["be"] for x in szeg)
    print(f"{len(szeg)} szakasz, {hossz:.1f} s -> vagas_javaslat.json (statikus; a gyanús szókezdéseket hallgasd vissza, majd mentsd vagas.json néven)")
    print(chr(10).join(sorok)); sys.exit(0)

# --- jelek kockánként

# 2026-11-26 (INTV_26_11_11, a felhasználó: „az első letakarásos vágásnál nem a letakart állapotban van elvágva… hogy soha többet ne
# kelljen szólnom”): a közelről/fényben letakart kamera VILÁGOSSZÜRKE (fényerő 113–121, szórás 13–15), a régi feltétel (szórás < 12,
# fényerő < 140) nem látta, így a vágás a korábbi elrántásra került. Márkakapcsoló (markak.json <márka>."vilagos_letakaras": true,
# a mozgó márkáknál: INTV, MZA, MZB): letakarás az is, ami egyszínű (szórás < 18), teljesen életlen (élesség < 8), nem kiégett
# (fényerő < 160) és — ha van mozgásadat — mozdulatlan (mozgás < 3). Kapcsoló nélkül a régi működés.
def _vilagos_kapcsolo(mappa):
    try:
        _mk = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "markak.json"), encoding="utf-8"))
        _el = os.path.basename(os.path.abspath(mappa)).split("_")[0].upper(); _el = "STA" if _el == "STA" else _el
        return bool(_mk.get(_el, {}).get("vilagos_letakaras"))
    except Exception: return False
def _vilagos_fedett(k):
    return k["szoras"] < 18 and k["elesseg"] < 8 and k["fenyero"] < 160 and k.get("mozgas", 0) < 3
_VIL = _vilagos_kapcsolo(M)
def _takcs_kapcsolo(mappa):
    try:
        _mk = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "markak.json"), encoding="utf-8"))
        _el = os.path.basename(os.path.abspath(mappa)).split("_")[0].upper(); _el = "STA" if _el == "STA" else _el
        return bool(_mk.get(_el, {}).get("takaras_csucs"))
    except Exception: return False
_TAKCS = _takcs_kapcsolo(M)
fedett = [(kk["szoras"] < 12 and kk["fenyero"] < 140) or (_VIL and _vilagos_fedett(kk)) for kk in k]
mozog = [kk["mozgas"] > 15 for kk in k]
yaw = [(kk["t"], abs(kk["yaw"])) for kk in k if kk.get("yaw") is not None]
# 2026-11-18 (INTV_26_11_01): kockánkénti yaw (kepelemzes --arc-fps 30); a fordulás közben elvesző arc (profil) 90°-nak számít,
# ha előtte már fordult (≥ 30°), különben (pl. elrántásnál) nem fejfordítás
yaw_k = []
for kk in k:
    if "arc" not in kk: continue
    y_ = abs(kk["yaw"]) if kk.get("yaw") is not None else (90.0 if yaw_k and yaw_k[-1][1] >= 30 else None)
    if y_ is not None: yaw_k.append((kk["t"], y_))
    else: yaw_k.append((kk["t"], -1.0))   # nincs arc, nem fordulás: megszakítja a párosítást
KOCKA = 1 / FPS
def idx(t): return max(0, min(len(k) - 1, int(round(t * FPS))))
# 2026-11-26 (INTV_26_11_10, a felhasználó: „a szöveg elejénél vagy a végénél lévő visual cue-t vegye figyelembe”): kapcsoló a
# markak.json `_alap.jel_szovegkozel`-ben ({"vege": s, "eleje": s}). Vele: (1) a jelet csak a szöveg közvetlen közelében keressük
# (a mondat után 1,9 s-mal jövő fejfordítás 1,9 s csendet hagyott), (2) a nyers felvétel kemény klipváltásán túl SOHA (a szakasz
# átnyúlt a következő klipbe), (3) ha az arc a visszafordulás közben jelenik meg (előtte nem mérhető profil), a 45° az első mért
# arc előtti kocka. Kapcsoló nélkül a régi működés.
JK = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "markak.json"), encoding="utf-8")).get("_alap", {}).get("jel_szovegkozel")
# 2026-11-26 (INTV_26_11_11): a letakarás LEVÉTELE (a kép hirtelen kivilágosodik, élesedik) nem klipváltás, különben a klip eleji
# letakarás a keresési ablakon kívül esett, és a vágás a már felfedett képre került (64,57 a 64,47-es utolsó letakart kocka helyett)
KV = [k[i]["t"] for i in range(1, len(k)) if k[i]["mozgas"] > 45 and k[i - 1]["mozgas"] < 30 and k[i]["elesseg"] > 200 and k[i - 1]["elesseg"] > 200
      and not any(fedett[q] for q in range(max(0, i - 4), i))]
def kv_utan(t): return next((x for x in KV if x > t), 1e9)
def kv_elott(t): return max([x for x in KV if x <= t] or [-1e9])
def _kozep(a, b, irany):
    """2026-12-13: a fordulat közepe = a leggyorsabb yaw-változás kockája [a, b]-ben (irany 1: kifelé, -1: vissza)."""
    d = [((y1 - y0) * irany, t1) for (t0, y0), (t1, y1) in zip(yaw_k, yaw_k[1:]) if a <= t1 <= b and y0 >= 0 and y1 >= 0 and t1 - t0 < 0.1]
    return max(d)[1] if d else b

ELSO = {"letakarás": 0, "fejfordítás": 1, "rántás": 2}     # prioritás: a szándékos jel (letakarás) előbb, a mozgás utoljára
def _valaszt(jel, legkesobb):
    if not jel: return None
    p = min(ELSO[j[2]] for j in jel); jj = [j for j in jel if ELSO[j[2]] == p]
    return (max if legkesobb else min)(jj)[:2]
def eleje_jel(ws, we0):
    # a felső határ a szó vége (legfeljebb +1,5 s): a whisper a szókezdést néha 1 s-mal korábbra teszi („ahelyett” 25,27 vs ~26,5)
    hatar = min(we0, ws + 1.5); jel = []
    lo = max(ws - 3.0, kv_elott(ws)) if JK else ws - 3.0
    if JK:   # az arc a visszafordulás közben jelenik meg: előtte ≥ 0,3 s nem mérhető (profil), utána a szög gyorsan csökken
        for i in range(max(idx(lo), 10), idx(hatar)):
            y_ = k[i].get("yaw")
            if y_ is None or abs(y_) >= 45 or any(k[q].get("arc") for q in range(i - 9, i)): continue
            nx = [abs(k[q]["yaw"]) for q in range(i, min(i + 4, len(k))) if k[q].get("yaw") is not None]
            if len(nx) >= 3 and nx[0] >= 15 and nx[0] - nx[-1] > 8 and k[i]["t"] >= ws - JK.get("eleje", 0.8):
                jel.append((k[i - 1]["t"], "fejfordítás 45° (vissza; az arc a fordulás közben jelent meg)", "fejfordítás")); break
    for i in range(idx(lo), idx(hatar)):
        if fedett[i] and not fedett[i + 1]: jel.append((k[i]["t"], "utolsó letakart kocka", "letakarás"))
    # rántás: az utolsó mozgás-sorozat LEGELMOSÓDOTTABB kockája (a klip elején a blur közepén vágunk)
    i = idx(hatar)
    while i > idx(lo) and not mozog[i]: i -= 1
    if mozog[i]:
        j = i
        while j - 1 > 0 and mozog[j - 1]: j -= 1
        m = min(range(j, i + 1), key=lambda q: k[q]["elesseg"])
        # 2026-12-21 (2. átvételi próba, a felhasználó a videón nézte: „2,2-től kezdeném”): a lassú pásztázás / klipváltás 2,4 s-mal
        # a beszéd előtt nem rántás, üres mező lett az eleje. A rántás csak a beszéd előtti 1,0 s-ban számít; különben szóhatár.
        if k[m]["t"] >= ws - 1.0: jel.append((k[m]["t"], "rántás, legelmosódottabb kocka", "rántás"))
    for (t0, y0), (t1, y1) in zip(yaw_k, yaw_k[1:]):
        if (max(lo, ws - JK.get("eleje", 0.8)) if JK else ws - 3.0) <= t1 <= hatar and y0 > 45 >= y1 >= 0 and t1 - t0 < 0.1:
            # 2026-11-18: kockánkénti mérés -> a 45°-hoz legközelebbi kocka az első (a fordulás 45°-tól látszik, se több, se kevesebb)
            jel.append((round(_kozep(t0 - 0.1, t0 + 0.3, -1), 3), "fejfordítás 45° (vissza)", "fejfordítás"))
    return _valaszt(jel, True) or (round(ws - 0.15, 3), "szóhatár (NINCS JEL — ellenőrizd)")
def vege_jel(we, utolso):
    if utolso: return (round(we + 0.2, 3), "utolsó szó után (videó vége)")
    jel = []; kv = kv_utan(we) if JK else 1e9; vf = min(we + JK.get("vege", 0.6), kv - KOCKA) if JK else we + 3.0
    for i in range(idx(we - 0.25), idx(min(we + 3.0, kv - KOCKA))):
        # 2026-11-26 (INTV_26_11_11): a ki a vag.py-ban KIZÁRÓ határ, így az első letakart kocka kimaradt (az utolsó kocka a
        # letakarás előtti volt, a vagas_ellenor hibát adott) -> a világos-letakarás kapcsolóval a ki = első letakart kocka + 1 kocka
        if fedett[i] and not fedett[i - 1]: jel.append((round(k[i]["t"] + (KOCKA if _VIL else 0), 3), "teljes letakarás", "letakarás")); break
    # 2026-11-26 (INTV_26_11_11, a felhasználó: „akkor kell elvágni, amikor a legnagyobb a kéz, amikor a legtöbb része ki van
    # takarva a képnek, ha nem is a 100%-a”; „van olyan, amikor kitakarja teljesen a mosógép, és mégis ott van elvágva, ahol
    # látszik a lábam”): a kézzel / közeli tárggyal takarás nem egyszínű (bőr: szórás 50) és mozog, a letakarás-feltétel
    # nem látta; a vágás a takarás UTÁN (kéz elhúzva, láb a képen) lett. Márkakapcsoló (markak.json "takaras_csucs": true):
    # a mondat vége után 1,5 s-on belül az élesség-összeomlás (< 0,12 × a mondat előtti 1 s mediánja, arc nélkül) első
    # 0,5 s-os csomójában a LEGJOBBAN kitakart (legkisebb élességű) kocka a vége (ki = + 1 kocka), letakarás-prioritással.
    if _TAKCS:
        _ref = sorted(k[q]["elesseg"] for q in range(idx(we - 1.0), idx(we - 0.1)))
        _ref = _ref[len(_ref) // 2] if _ref else 0
        _c = [q for q in range(idx(we), idx(min(we + 1.5, kv - KOCKA))) if _ref and k[q]["elesseg"] < 0.12 * _ref and k[q].get("arc") == 0]
        if _c:
            _m = min((q for q in _c if k[q]["t"] - k[_c[0]]["t"] <= 0.5), key=lambda q: (k[q]["elesseg"], k[q]["szoras"]))
            jel.append((round(k[_m]["t"] + KOCKA, 3), "letakarás csúcsa (a legjobban kitakart kocka)", "letakarás"))
    i = idx(we - 0.25)
    while i < idx(min(we + 1.2, kv - KOCKA)):                                  # rántás csak közvetlenül a mondat után
        if not mozog[i]: i += 1; continue
        # 2026-11-18 (INTV_26_11_01, a felhasználó: „nem jó helyen vannak a vágások… mintha rángatnánk a kamerát”): a régi
        # „utolsó mozgó kocka, mozgás < 45” a mozdulat ELEJÉN állt meg. Most a mozgássorozatban (max. 2 kocka megtorpanás
        # megengedett) az ELSŐ kocka, ahol a beszélő már nincs a képen ÉS a kép elmosódott; ez a kocka még benne marad
        # (ki = t + 1 kocka). Ha a sorozatban nincs ilyen (kézmozdulat, nem elrántás), keres tovább. Kemény klipváltásnál megáll.
        j = i; sor = [i]; szunet = 0
        while j + 1 < len(k) and k[j + 1]["t"] - k[i]["t"] < 0.8:
            if k[j + 1]["mozgas"] > 45 and k[j + 1]["elesseg"] > 200 and k[j]["elesseg"] > 200: break
            szunet = 0 if mozog[j + 1] else szunet + 1
            if szunet > 2: break
            j += 1; sor.append(j)
        # első kocka, ahol a beszélő eltűnt ÉS erősen elmosódott (< 25); ha nincs, a kevésbé elmosódott (< 60) is jó
        cel = next((q for q in sor if k[q].get("arc") == 0 and k[q]["elesseg"] < 25), None)
        if cel is None: cel = next((q for q in sor if k[q].get("arc") == 0 and k[q]["elesseg"] < 60), None)
        if cel is not None:
            jel.append((round(k[cel]["t"] + KOCKA, 3), "rántás, elmosódott kocka, a beszélő már nincs a képen", "rántás")); break
        i = j + 1
    for (t0, y0), (t1, y1) in zip(yaw_k, yaw_k[1:]):
        if we - 0.25 <= t0 <= vf and 0 <= y0 < 45 <= y1 and t1 - t0 < 0.1:
            # 2026-11-18: kockánkénti mérés -> a 45°-hoz legközelebbi kocka az UTOLSÓ, ami még benne van (ki = t + 1 kocka)
            jel.append((round(_kozep(t1 - 0.4, t1, 1) + KOCKA, 3), "fejfordítás 45° (kifelé)", "fejfordítás")); break
    v = _valaszt(jel, False)
    if v: return v
    if JK:   # nincs jel a szöveg végénél: a szó után 0,2 s-mal, de a klipváltás előtt
        return (round(min(we + 0.2, kv - KOCKA), 3), "utolsó szó után (nincs jel a szöveg végénél; ellenőrizd)")
    for i in range(idx(we), idx(we + 3.0)):                  # kemény klipváltás (egy kockás mozgás-tüske)
        if k[i]["mozgas"] > 45 and k[i - 1]["mozgas"] < 30:
            return (k[i - 1]["t"], "klipváltás előtti kocka (NAGYTOTÁL? fejfordítást teljes felbontáson ellenőrizd)")
    return (round(we + 0.2, 3), "utolsó szó után (NINCS JEL — ellenőrizd)")

szeg, sorok, elozo_ki = [], [], -1.0
for s in szak:
    ws, we = s[0]["start"], s[-1]["end"]
    be, be_cue = eleje_jel(ws, s[0]["end"]); ki, ki_cue = vege_jel(we, s is szak[-1])
    be = max(be, elozo_ki + 1 / FPS)
    # 2026-12-21 (2. átvételi próba, a felhasználó meghallgatta: „b-átírhatsz”): mondat közepén áthúzott szónál a hangfarok és a
    # következő szakasz szóhatáros eleje belelógott az áthúzott szóba. A hang soha nem ér bele; jel nélküli kép-vágópont sem.
    _elo = max((e for a_, e in _ATHUZOTT if e <= ws + 0.01), default=None)
    _kov = min((a_ for a_, e in _ATHUZOTT if a_ >= we - 0.01), default=None)
    if _elo is not None and be < _elo + 0.03 and be_cue.startswith("szóhatár"): be = round(_elo + 0.03, 3); be_cue += " (az előző áthúzott szó után)"
    if _kov is not None and ki > _kov - 0.03 and ki_cue.startswith("utolsó szó után"): ki = round(_kov - 0.03, 3); ki_cue += " (a következő áthúzott szó előtt megállítva)"
    he = round(max(0.0, be - (ws - 0.12)), 3); hu = round(max(0.0, (we + 0.10) - ki), 3)
    if _kov is not None and ki_cue.startswith("utolsó szó után"): hu = round(max(0.0, min(hu, _kov - 0.03 - ki)), 3)   # vizuális jelnél a jóváhagyott videók 0,08 s-os farka marad
    if he > 0.35:   # a whisper szókezdése gyanús (pl. 1 s-mal korábbi) -> max. 0,35 s J-vágás, és szólunk
        be_cue += f" (FIGYELEM: a szó a whisper szerint {he:.2f} s-mal a kép előtt kezdődik — energiából ellenőrizd)"; he = 0.35
    hu = min(hu, 0.35)
    szeg.append({"be": round(be, 3), "ki": round(ki, 3), "hang_elotte": he, "hang_utana": hu, "be_cue": be_cue, "ki_cue": ki_cue})
    sorok.append(f"{be:7.2f}–{ki:7.2f}  ({be_cue} → {ki_cue}; hang ±{he}/{hu})  „{' '.join(x['w'] for x in s)[:70]}…”")
    elozo_ki = ki
json.dump({"forras": forras, "szegmensek": szeg}, open(os.path.join(M, "vagas_javaslat.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(f"{len(szeg)} szakasz -> vagas_javaslat.json (ellenőrizd kockalapon a be/ki pontokat ±0,1 s, majd mentsd vagas.json néven)")
print("\n".join(sorok))
