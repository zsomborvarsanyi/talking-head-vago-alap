"""Gépenkénti erőforrás-elosztó: a nehéz lépések (render, whisper, ellenőrzők) ebből kérik a szálszámot, így bármennyi
session fut egy gépen, együtt is a lehető legtöbbet használják ki, kézi egyeztetés nélkül (2026-11-26, a felhasználó kérése).

Működés: minden nehéz lépés foglalást tesz le a gép SAJÁT mappájába (%LOCALAPPDATA%\\videovagas\\eroforras\\<pid>.json:
lépés, szálak, várt RAM). A szálszám = min(szabad magok, szabad RAM / szálankénti RAM), ahol
  - szabad magok = magok − max(a többiek foglalt szálai, a mért terhelés) − 1 tartalék (a gép kezelhető maradjon),
  - szabad RAM = a rendszer szerint szabad − a többiek friss (még fel nem töltött) foglalása − tartalék (1 GB).
Ha a minimum sem fér el, vár (alapból max. 20 percig), nem fut neki a lapozófájlnak. A foglalás a folyamat végén magától
törlődik; a halott folyamaté a következő lekérdezéskor. A mappa NEM szinkronizálódik: minden gép a saját vasára számol.

Kapcsoló (gépenkénti config): "eroforras": "auto". Nélküle minden szkript a régi, rögzített alapértékkel fut.
Kapcsoló: "eroforras_tanul": true (2026-12-07, a felhasználó: „igazítsuk a tényleges igényhez”):
  - a render minden sikeres futása feljegyzi a mért RAM-csúcsát (<MAPPA>_meres.jsonl, gépenként), és a következő becslés ebből
    számol; külön az első futás (maszk + RVM), a kész gyorsítótáras futás és a renderelő szál. Mérés nélkül a régi állandók.
    A fő folyamat CSÚCSA a szálak indulása ELŐTT van, közben már kevesebbet tart: a szálszám a „tart” mérésből jön,
    a csúcsnak önmagában kell elférnie (a kettő összeadva feleslegesen 1 szálra lassítana);
  - csak akkor vár, ha más élő foglalás van (annak a vége szabadít fel RAM-ot); különben azonnal indul a lehető legtöbb szálon.
Állapot:  python eroforras.py          (gép, szabad RAM/mag, élő foglalások, javasolt render-szálszám)
"""
import atexit, ctypes, json, os, sys, time

MAPPA = os.path.join(os.environ.get("LOCALAPPDATA") or os.path.expanduser("~/.cache"), "videovagas", "eroforras")
FRISS_S = 90          # ennyi ideig a foglalt RAM-ot még „fel nem töltöttnek” vesszük (a szabad RAM még nem mutatja)
WIN = os.name == "nt"
MERES = MAPPA + "_meres.jsonl"   # a MAPPA MELLETT: a foglalasok() a mappában lévő, pid nélküli fájlt halott foglalásnak venné
_AKT = None                      # a futó render mérési kulcsa: (fajta, videóhossz s)


def _ki(*x):   # 2026-11-26: -I módban cp1250-es fájl/pipe kimenetnél az ékezet/nyíl UnicodeEncodeError-t dobott, és a hívó lépés összeomlott
    m = " ".join(str(q) for q in x)
    try: print(m, flush=True)
    except UnicodeEncodeError: print(m.encode("ascii", "replace").decode(), flush=True)


def bekapcsolva():
    try:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from kozos import CFG
        return CFG.get("eroforras") == "auto"
    except Exception: return False


def _cfg(k, alap):
    try:
        from kozos import CFG; return float(CFG.get(k, alap))
    except Exception: return alap


def tanul():
    return bekapcsolva() and bool(_cfg("eroforras_tanul", 0))


def csucs_gb(most=False):
    """A saját folyamat RAM-csúcsa. Windowson a LEFOGLALT (commit) memória: a fizikai csúcs RAM-hiánynál hamisan kicsi
    (a rendszer lapoz: 6 GB-os szálakat 1 GB-nak mutatott), a memóriatérképezett maszkfájl lapjait viszont beleszámolná. most=True: a jelenlegi foglalás (Linuxon a csúcs)."""
    if not WIN:
        import resource; return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / (2**30 if sys.platform == "darwin" else 2**20)
    class PMC(ctypes.Structure):
        _fields_ = [("cb", ctypes.c_ulong), ("pf", ctypes.c_ulong)] + [(n, ctypes.c_size_t) for n in ("csucs_ws", "ws", "a", "b", "c", "d", "lefoglalt", "csucs_lef")]
    m = PMC(); m.cb = ctypes.sizeof(m); k = ctypes.windll.kernel32; k.GetCurrentProcess.restype = ctypes.c_void_p
    if not k.K32GetProcessMemoryInfo(ctypes.c_void_p(k.GetCurrentProcess()), ctypes.byref(m), m.cb): return 0.0
    return (m.lefoglalt if most else m.csucs_lef) / 2**30


def meres_ment(fajta=None):
    """A render SIKERES végén hívandó (félbeszakadt futás csúcsa hamisan kicsi lenne). fajta="szal": renderelő gyerekfolyamat;
    fajta="tart": a fő folyamat a szálak indításakor (ennyit foglal mellettük)."""
    if not tanul() or not (fajta or _AKT): return
    f, h = ("szal", 0.0) if fajta == "szal" else (_AKT[0] + ("_tart" if fajta else ""), _AKT[1])
    try:
        with open(MERES, "a", encoding="utf-8") as ki: ki.write(json.dumps({"fajta": f, "hossz": round(h, 1), "ram": round(csucs_gb(fajta == "tart"), 2), "ido": int(time.time())}) + "\n")
    except OSError as e: _ki(f"[erőforrás] a mérés nem menthető: {e}")


def mert_igeny(fajta, hossz, alap):
    """A 3 leghasonlóbb hosszú korábbi futás (az utolsó 20-ból) közül a legnagyobb, a hosszra arányosítva, +10%. Nincs mérés: alap."""
    if not tanul() or not os.path.exists(MERES): return alap
    L = []
    for s in open(MERES, encoding="utf-8"):
        try: d = json.loads(s)
        except ValueError: continue   # két folyamat egyszerre írt
        if d.get("fajta") == fajta and d.get("ram", 0) > 0: L.append(d)
    L = sorted(L[-20:], key=lambda d: abs(d["hossz"] - hossz))[:3]
    return round(1.1 * max(d["ram"] * (hossz / d["hossz"] if d["hossz"] else 1) for d in L), 2) if L else alap


def szabad_ram_gb():
    if WIN:
        class MS(ctypes.Structure):
            _fields_ = [("l", ctypes.c_ulong), ("m", ctypes.c_ulong), ("tot", ctypes.c_ulonglong), ("av", ctypes.c_ulonglong),
                        ("a", ctypes.c_ulonglong), ("b", ctypes.c_ulonglong), ("c", ctypes.c_ulonglong), ("d", ctypes.c_ulonglong),
                        ("e", ctypes.c_ulonglong)]
        s = MS(); s.l = ctypes.sizeof(MS); ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(s))
        return s.av / 2**30, s.tot / 2**30
    m = {l.split(":")[0]: int(l.split()[1]) for l in open("/proc/meminfo")}
    return m["MemAvailable"] / 2**20, m["MemTotal"] / 2**20


def terheles_magok(mp=0.4, minta=3):
    """A mért CPU-terhelés magokban, a HÍVÓ folyamat saját terhelése NÉLKÜL, `minta` rövid mérés mediánja.
    2026-11-26 (INTV_26_11_11): üres gépen 2 szálat adott a 6-ból: a felirat.py a saját 1. menete (RVM/arc, onnx-szálak) után
    kérdezett, és a saját terhelését „mások”-nak mérte; egy 0,5 s-os pillanatkép a tüskéket is felnagyította."""
    ert = []
    for _ in range(minta):
        o0 = os.times(); n0 = time.time(); m_ = _terheles_egy(mp); o1 = os.times(); dt = max(1e-3, time.time() - n0)
        sajat = ((o1.user - o0.user) + (o1.system - o0.system)) / dt
        ert.append(max(0.0, m_ - sajat))
    return sorted(ert)[len(ert) // 2]

def _terheles_egy(mp=0.4):
    """Egy mérés: a teljes CPU-terhelés magokban (mindenki)."""
    n = os.cpu_count() or 4
    if WIN:
        FT = ctypes.c_ulonglong
        def t():
            i, k, u = FT(), FT(), FT(); ctypes.windll.kernel32.GetSystemTimes(ctypes.byref(i), ctypes.byref(k), ctypes.byref(u))
            return i.value, k.value + u.value   # a kernelidő tartalmazza az üresjáratot
        i0, o0 = t(); time.sleep(mp); i1, o1 = t()
        return n * (1 - (i1 - i0) / max(1, o1 - o0))
    def t():
        v = [int(x) for x in open("/proc/stat").readline().split()[1:]]; return v[3] + v[4], sum(v)
    i0, o0 = t(); time.sleep(mp); i1, o1 = t()
    return n * (1 - (i1 - i0) / max(1, o1 - o0))


def _el(pid):
    if WIN:
        h = ctypes.windll.kernel32.OpenProcess(0x1000, False, pid)   # PROCESS_QUERY_LIMITED_INFORMATION
        if not h: return False
        kod = ctypes.c_ulong(); ctypes.windll.kernel32.GetExitCodeProcess(h, ctypes.byref(kod)); ctypes.windll.kernel32.CloseHandle(h)
        return kod.value == 259   # STILL_ACTIVE
    try: os.kill(pid, 0); return True
    except OSError: return False


def foglalasok():
    os.makedirs(MAPPA, exist_ok=True); el = []
    for f in os.listdir(MAPPA):
        p = os.path.join(MAPPA, f)
        try: d = json.load(open(p, encoding="utf-8"))
        except Exception: continue
        if d.get("pid") == os.getpid(): continue
        if _el(d.get("pid", -1)): el.append(d)
        else:
            try: os.remove(p)
            except OSError: pass
    return el


def javaslat(ram_szalankent, ram_alap=0.0, max_szal=None):
    magok = os.cpu_count() or 4; ram, _ = szabad_ram_gb(); most = time.time(); mas = foglalasok()
    mas_szal = sum(d["szal"] for d in mas)
    friss_ram = sum(d["ram"] for d in mas if most - d["ido"] < FRISS_S)
    cpu = magok - max(mas_szal, terheles_magok()) - 1
    r = ram - friss_ram - _cfg("eroforras_tartalek_gb", 1.0) - ram_alap
    n_ram = int(r // ram_szalankent) if ram_szalankent > 0 else magok
    n = max(0, min(int(cpu), n_ram, max_szal or magok))
    return n, {"magok": magok, "szabad_ram": round(ram, 1), "szabad_nekem": r + ram_alap, "mas_szal": mas_szal, "mas": mas}


def _vmmem_fut():
    import subprocess
    r = subprocess.run(["tasklist", "/FI", "IMAGENAME eq vmmemWSL"], capture_output=True, text=True, errors="replace")
    return "vmmemWSL" in r.stdout


def _zar_takarit(mappa):
    """2026-11-26 (INTV_26_11_09 jelzése): ha a foglaló folyamatot kívülről lelövik (TaskStop, timeout), az atexit nem fut, és az
    eroforras_<videó>_<pid>.lock bent marad → az őr soha nem indítja vissza a WSL-t. A halott pid-ű saját zárakat töröljük
    (más eszköz zárjához, pl. kézi <név>.lock, nem nyúlunk)."""
    for f_ in os.listdir(mappa):
        if not (f_.startswith("eroforras_") and f_.endswith(".lock")): continue
        try: pid = int(f_[:-5].rsplit("_", 1)[1])
        except ValueError: continue
        if not _el(pid):
            try: os.remove(os.path.join(mappa, f_)); _ki(f"[erőforrás] halott zár törölve: {f_}")
            except OSError: pass


def wsl_le(nev, var_s=120):
    """2026-11-26, a felhasználó: a WSL-t a szabad RAM MÉRÉSE ELŐTT kell bezárni, különben szűk keretet ad. A közös WSL-őr
    (config "wsl_or": a wsl_or.ps1 útja) zárat kap, elindul, és megvárjuk, hogy a vmmemWSL eltűnjön. Zár a folyamat végén törlődik."""
    import subprocess
    try:
        from kozos import CFG; ps = CFG.get("wsl_or")
    except Exception: ps = None
    if not (WIN and ps and os.path.exists(ps)): return
    if os.path.exists(os.path.join(os.path.dirname(ps), "WSL_KELL.flag")):   # 2026-11-29: a felhasználónak épp kell a WSL
        _ki("[erőforrás] WSL_KELL.flag: a WSL marad (kevesebb RAM a rendernek)"); return
    _zar_takarit(os.path.dirname(ps))
    subprocess.run(["taskkill", "/IM", "ChatGPT.exe", "/T", "/F"], capture_output=True)   # a Codex újraébreszti a WSL-t (felhasználói szabály)
    zar = os.path.join(os.path.dirname(ps), f"eroforras_{nev}_{os.getpid()}.lock"); open(zar, "w").write(str(os.getpid()))
    atexit.register(lambda: os.path.exists(zar) and os.remove(zar))
    subprocess.Popen(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-WindowStyle", "Hidden", "-File", ps],
                     creationflags=0x08000000 | 0x00000200, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                     close_fds=True)   # CREATE_NO_WINDOW (a DETACHED_PROCESS-szel a powershell azonnal kilépett); ha már fut őr, magától kilép
    t0 = time.time()
    while _vmmem_fut() and time.time() - t0 < var_s: time.sleep(3)
    time.sleep(3)   # a Windows a felszabadult lapokat kis késéssel adja vissza
    _ki(f"[erőforrás] WSL {'leállt' if not _vmmem_fut() else 'MÉG FUT'} ({int(time.time() - t0)} s), zár: {os.path.basename(zar)}")


def _bejegyez(lepes, n, ram, mappa=""):
    os.makedirs(MAPPA, exist_ok=True); p = os.path.join(MAPPA, f"{os.getpid()}.json")
    json.dump({"pid": os.getpid(), "lepes": lepes, "szal": n, "ram": round(ram, 2), "ido": time.time(),
               "mappa": os.path.basename(os.path.abspath(mappa)) if mappa else ""}, open(p, "w", encoding="utf-8"))
    atexit.register(lambda: os.path.exists(p) and os.remove(p))


def foglal(lepes, ram_szalankent, ram_alap=0.0, min_szal=1, max_szal=None, var_perc=20, mappa=""):
    """Visszaadja a szálszámot, és a folyamat végéig foglalva tartja. Ha a minimum sem fér el, vár."""
    if lepes == "render": wsl_le(os.path.basename(os.path.abspath(mappa)) or "render")
    t0 = time.time(); csucs = mert_igeny(*_AKT, 0.0) if lepes == "render" and _AKT else 0.0
    # 2026-12-12 (a felhasználó: a köteg 2,5 órára lefoglalta a gépet): config "eroforras_max_render" = egyszerre legfeljebb
    # ennyi render fut a gépen, időkorlát nélkül vár; "eroforras_var_perc" = a várakozás felső határa. Kapcsoló nélkül a régi működés.
    maxr = int(_cfg("eroforras_max_render", 0) or 0) if lepes == "render" else 0
    var_perc = float(_cfg("eroforras_var_perc", var_perc))
    while True:
        n, info = javaslat(ram_szalankent, ram_alap, max_szal)
        sok = maxr and sum(1 for d in info["mas"] if d.get("lepes") in ("render", "flow_ablak")) >= maxr
        if not sok and ((n >= min_szal and info["szabad_nekem"] >= csucs) or time.time() - t0 > var_perc * 60): break
        if not sok and tanul() and not info["mas"]:
            _ki(f"[erőforrás] {lepes}: kevés a szabad RAM vagy mag ({info['szabad_ram']} GB, becsült igény {max(csucs, ram_alap + min_szal * ram_szalankent):.1f} GB), de más munka nem fut → indul {max(min_szal, n)} szálon"); break
        _ki(f"[erőforrás] {lepes}: most nem fér el (szabad RAM {info['szabad_ram']} GB, mások {info['mas_szal']} szálon) → várok…")
        time.sleep(15)
    n = max(min_szal, n)
    _bejegyez(lepes, n, ram_alap + n * ram_szalankent, mappa)
    _ki(f"[erőforrás] {lepes}: {n} szál (magok {info['magok']}, szabad RAM {info['szabad_ram']} GB, mások {info['mas_szal']} szálon)")
    return n


# Lépésenkénti igény (mérve ezen a gépen, 2026-11-26; GB): (szálankénti RAM, alap RAM, max. szál)
IGENY = {"render": (1.2, 2.5, 6),   # gyerekenként 1,2 GB; a fő folyamatot a hívó adja (ram_alap): ~0,16 GB / vágott s (INTV_26_11_09: 49,7 s → 7,9 GB)
          "whisper": (0.05, 1.0, 8), "asr_ellenor": (0.05, 2.5, 8), "igazit": (0.05, 1.5, 8)}


def szal(lepes, kezi=None, regi=2, mappa="", min_szal=1, max_szal=None, ram_alap=None):
    """A szkriptek ezt hívják: kézi --szalak > auto (ha be van kapcsolva) > a régi alapérték. A kézi szám is foglal (auto mellett),
    hogy a többi session lássa; ilyenkor nem vár, csak bejegyzi."""
    if not bekapcsolva(): return kezi or regi
    rs, ra, mx = IGENY[lepes]; rs = mert_igeny("szal", 0.0, rs) if lepes == "render" else rs; ra = ra if ram_alap is None else ram_alap
    if kezi:
        if lepes == "render": wsl_le(os.path.basename(os.path.abspath(mappa)) or "render")
        _bejegyez(lepes, kezi, ra + kezi * rs, mappa); return kezi
    return foglal(lepes, rs, ra, min_szal=min_szal, max_szal=max_szal or mx, mappa=mappa)


def render_alap(mappa):
    """A render fő folyamatának RAM-igénye a vágott videó hosszából (GB)."""
    import subprocess
    try:
        d = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", os.path.join(mappa, "vagott.mp4")],
                                 capture_output=True, text=True).stdout)
    except Exception: d = 60.0
    global _AKT
    kesz = os.path.exists(os.path.join(mappa, "elemzes_cache.npz")); _AKT = ("kesz" if kesz else "elso", d)
    if tanul(): return mert_igeny(_AKT[0] + "_tart", d, max(2.5, (0.065 if kesz else 0.16) * d))
    if kesz: return max(2.5, 0.065 * d)   # kész gyorsítótárral (49,7 s → 3,1 GB mérve)
    return max(2.5, 0.16 * d)   # első futás: maszk + arc + RVM számolás


if __name__ == "__main__" and sys.argv[1:2] == ["wsl"]:
    # 2026-12-19 (K1219, a felhasználó: „minden render tegyen WSL-zárat”): a K11 vég-renderje (kocka.py) 2 órán át zár nélkül
    # futott, a WSL végig ment. Bármely nehéz parancs így: python eroforras.py wsl <név> -- <parancs ...>
    # (WSL le a közös őrrel, a parancs fut, a zár a végén törlődik; a parancs kilépési kódjával lép ki).
    import subprocess
    sys.stdout.reconfigure(encoding="utf-8"); sys.stderr.reconfigure(encoding="utf-8")
    if "--" not in sys.argv or len(sys.argv) < 5: sys.exit("használat: python eroforras.py wsl <név> -- <parancs ...>")
    i = sys.argv.index("--"); wsl_le(sys.argv[2])
    sys.exit(subprocess.run(sys.argv[i + 1:]).returncode)

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8"); sys.stderr.reconfigure(encoding="utf-8")
    ram, tot = szabad_ram_gb(); mas = foglalasok()
    print(f"gép: {os.cpu_count()} szál, RAM szabad {ram:.1f} / {tot:.1f} GB, mért terhelés {terheles_magok():.1f} mag, kapcsoló: "
          f"{'auto' if bekapcsolva() else 'KI (config: \"eroforras\": \"auto\")'}")
    for d in mas: print(f"  foglalás: pid {d['pid']} {d['lepes']} {d['mappa']} · {d['szal']} szál · {d['ram']} GB · {int(time.time() - d['ido'])} s")
    for k, (rs, ra, mx) in IGENY.items(): print(f"  most javasolt {k}: {javaslat(rs, ra, mx)[0]} szál")
