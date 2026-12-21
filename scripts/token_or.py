"""Köteg token-őr (2026-12-19, K1219, a felhasználó: „scriptesítve monitorozd, mennyi tokent használnak a sessionök”).

A Claude Code átiratokból (~/.claude/projects/<projekt>/*.jsonl, alügynökökkel együtt) videónként összesít, tokenbe nem kerül.
Súlyozott egység (API-árarány): input + 1,25 × cache-írás + 0,1 × cache-olvasás + 5 × output.

Mérce (mérve 2026-12-19, a felhasználó kézzel vezetett, egyedi talking head sessionjei, 33 db): medián 5,8 M, p75 7,5 M egység,
medián 182 kör, medián max. kontextus 364 ezer. A K1212 kötegben ehhez jött a 750–1100 ezres Opus-orchestrator (egy átirata
egymagában ~40 M egység, ≈ 7 videó ára) és a várakozásra ébredő sessionök.

Küszöbök (videónként, minden sessionje + alügynöke együtt):
  FIGYELEM  ≥ 8 M egység   (a p75 fölött)      → az orchestrator megnézi, miért (egy sor a session ATADAS-ából)
  STOP      ≥ 11 M egység                       → az orchestrator leállítja a sessiont, és a felhasználó elé viszi
  KONTEXTUS ≥ 250 ezer a session utolsó körében  → ATADAS.md + friss session (references/szakaszvaltas.md)
  BERAGADÁS: friss napló vége ≥ 20 várakozó sor (≥ 20 perce fut) → a lépés áll, mire vár (2026-12-19)
  PÖRGÉS    ≥ 30 kör az utolsó 10 percben       → valószínű várakozás-figyelés tokenből (háttérszkript kell helyette)
  Orchestrator: kontextus ≥ 250 ezer → HANDOFF; összesen ≥ 25 M egység → jelzés a felhasználónak.

Használat:
  python token_or.py <köteg-id, pl. 1219> [--orch <az orchestrator átiratának első üzenetéből egy egyedi szövegrész>]
  python token_or.py 1219 --figyel 10 --orch "..."   (háttérben: 10 percenként mér, ÚJ riasztásnál kilép 2-vel → ébreszt)
Kimenet: <munkamappa>/_koteg_<id>/TOKEN_ALLAPOT.md (+ riasztas_lattam.json, hogy ugyanazért ne ébresszen kétszer).
"""
import argparse, glob, json, os, re, sys, time, datetime as dt

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kozos import ut

FIGY, STOP, CTX, PORG, ORCH_CTX, ORCH_OSSZ = 8e6, 11e6, 250_000, 30, 250_000, 25e6
PROJ = os.path.join(os.path.expanduser("~/.claude/projects"), __import__("re").sub(r"[^A-Za-z0-9]", "-", os.environ.get("CLAUDE_MUNKAMAPPA", ut("munkamappa"))))


def atirat(f):
    """(első user-üzenet, súlyozott egység, körök, utolsó kontextus, körök az utolsó 10 percben, utolsó idő)"""
    first, w, n, utolso, latott, idok = None, 0.0, 0, 0, set(), []
    for line in open(f, encoding="utf-8", errors="ignore"):
        try: e = json.loads(line)
        except Exception: continue
        if first is None and e.get("type") == "user":
            c = e.get("message", {}).get("content")
            first = c if isinstance(c, str) else json.dumps(c, ensure_ascii=False)
        m = e.get("message") or {}; u = m.get("usage")
        if e.get("type") != "assistant" or not u or m.get("id") in latott: continue
        latott.add(m.get("id")); n += 1
        a, cr, cc, o = (u.get(k, 0) for k in ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens", "output_tokens"))
        w += a + 1.25 * cc + 0.1 * cr + 5 * o; utolso = a + cr + cc
        try: idok.append(dt.datetime.fromisoformat(e["timestamp"].replace("Z", "+00:00")))
        except Exception: pass
    most = dt.datetime.now(dt.timezone.utc)
    return first or "", w, n, utolso, sum(1 for t in idok if (most - t).total_seconds() < 600), (idok[-1] if idok else None)


def meres(kid, orch):
    re_k = re.compile(rf"K{kid}_(\d\d)")
    vid, orch_s = {}, None
    hatar = time.time() - 10 * 86400
    for f in glob.glob(os.path.join(PROJ, "*.jsonl")):
        if os.path.getmtime(f) < hatar: continue
        first, w, n, ctx, friss, ido = atirat(f)
        sid = os.path.basename(f)[:-6]
        sub = [atirat(s) for s in glob.glob(os.path.join(PROJ, sid, "subagents", "*.jsonl"))]
        w_sub = sum(s[1] for s in sub)
        if orch and (orch in first or sid.startswith(orch)):   # /clear után az első üzenet a caveat, ezért átirat-id is jó (2026-12-20)
            orch_s = {"w": w + w_sub, "ctx": ctx, "n": n}; continue
        m = re_k.search(first)
        if not m: continue
        v = vid.setdefault(m.group(1), {"w": 0.0, "sessionok": []})
        v["w"] += w + w_sub
        v["sessionok"].append({"id": sid[:8], "w": w + w_sub, "n": n, "ctx": ctx, "friss": friss, "ido": ido})
    return vid, orch_s


def riasztasok(vid, orch_s):
    r = []
    for k, v in sorted(vid.items()):
        if v["w"] >= STOP: r.append(f"STOP K{k}: {v['w'] / 1e6:.1f} M egység (≥ {STOP / 1e6:.0f} M)")
        elif v["w"] >= FIGY: r.append(f"FIGYELEM K{k}: {v['w'] / 1e6:.1f} M egység (≥ {FIGY / 1e6:.0f} M)")
        for s in v["sessionok"]:
            utolso = s["ido"] and (dt.datetime.now(dt.timezone.utc) - s["ido"]).total_seconds() < 3600
            if s["ctx"] >= CTX and utolso: r.append(f"KONTEXTUS K{k} ({s['id']}): {s['ctx'] / 1e3:.0f} ezer → ATADAS + friss session")
            if s["friss"] >= PORG: r.append(f"PÖRGÉS K{k} ({s['id']}): {s['friss']} kör 10 perc alatt → háttérszkriptes várakozás")
    if orch_s:
        if orch_s["ctx"] >= ORCH_CTX: r.append(f"ORCHESTRATOR kontextus {orch_s['ctx'] / 1e3:.0f} ezer → HANDOFF")
        if orch_s["w"] >= ORCH_OSSZ: r.append(f"ORCHESTRATOR összesen {orch_s['w'] / 1e6:.1f} M egység")
    return r


def beragadas(gyoker, perc=20):
    """2026-12-19 (K1219, a felhasználó: „ne nekem kelljen két óra után észrevennem, hogy valami beragadt”): a K11 hangja
    2 órán át „várok RAM-ra” sorokat írt, és senki nem vette észre. Friss (15 percen belül írt) napló, amelynek az utolsó
    sorai mind várakozást írnak, és a várakozó szakasz ≥ perc percnyi (a sorok időköze a fájl mtime-jából becsülve) → riasztás."""
    r, most = [], time.time()
    for f in glob.glob(os.path.join(gyoker, "*", "**", "*.log"), recursive=True):
        try:
            if most - os.path.getmtime(f) > 900 or most - os.path.getctime(f) < perc * 60: continue
            sorok = open(f, encoding="utf-8", errors="replace").read().splitlines()[-400:]
        except OSError: continue
        n = 0
        for x in reversed(sorok):
            if not re.search(r"\bv[áa]r(ok|akoz|ok RAM|unk)", x, re.I): break
            n += 1
        if n >= 20 and most - os.path.getctime(f) >= perc * 60:
            r.append(f"BERAGADÁS {os.path.relpath(f, gyoker)}: {n} várakozó sor a végén → mire vár? (RAM: WSL-zár / más folyamat)")
    return r


def kiir(kid, vid, orch_s, r):
    d = os.path.join(ut("munkamappa"), f"_koteg_{kid}"); os.makedirs(d, exist_ok=True)
    L = [f"# Token-állapot K{kid} ({time.strftime('%Y-%m-%d %H:%M')}; token_or.py írja)", "",
         f"Mérce: egy kézzel vezetett videó medián 5,8 M, p75 7,5 M egység. Figyelem {FIGY / 1e6:.0f} M, stop {STOP / 1e6:.0f} M / videó.", "",
         "| Videó | Összesen (M) | Sessionök (id: M, kör, utolsó ctx ezer) |", "|---|---|---|"]
    for k, v in sorted(vid.items()):
        L.append(f"| K{k} | {v['w'] / 1e6:.1f} | " + "; ".join(f"{s['id']}: {s['w'] / 1e6:.1f}, {s['n']}, {s['ctx'] / 1e3:.0f}" for s in v["sessionok"]) + " |")
    L.append(f"| összes videó | {sum(v['w'] for v in vid.values()) / 1e6:.1f} | |")
    if orch_s: L.append(f"| orchestrator | {orch_s['w'] / 1e6:.1f} | kör {orch_s['n']}, ctx {orch_s['ctx'] / 1e3:.0f} ezer |")
    L += ["", "## Riasztások", *([f"- {x}" for x in r] or ["- nincs"])]
    open(os.path.join(d, "TOKEN_ALLAPOT.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
    return d


def _teszt():
    vid = {"01": {"w": 12e6, "sessionok": [{"id": "a", "w": 12e6, "n": 9, "ctx": 300_000, "friss": 35,
                                             "ido": dt.datetime.now(dt.timezone.utc)}]},
           "02": {"w": 1e6, "sessionok": []}}
    r = riasztasok(vid, {"w": 30e6, "ctx": 260_000, "n": 5})
    assert any(x.startswith("STOP K01") for x in r) and any("KONTEXTUS" in x for x in r) and any("PÖRGÉS" in x for x in r)
    assert sum("ORCHESTRATOR" in x for x in r) == 2 and not any("K02" in x for x in r)
    import tempfile; t = tempfile.mkdtemp(); os.makedirs(os.path.join(t, "V", "x")); f = os.path.join(t, "V", "x", "a.log")
    open(f, "w", encoding="utf-8").write("indul\n" + "[hang] várok RAM-ra: szabad 1.2 GB\n" * 30)
    assert beragadas(t, perc=0) and not beragadas(t, perc=60)
    open(f, "a", encoding="utf-8").write("kész\n"); assert not beragadas(t, perc=0)
    print("teszt: OK")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(); ap.add_argument("koteg"); ap.add_argument("--orch"); ap.add_argument("--figyel", type=float)
    ap.add_argument("--figy", type=float); ap.add_argument("--stop", type=float)   # 2026-12-20: angol köteg 3e6 / 4e6
    a = ap.parse_args()
    if a.figy: FIGY = a.figy
    if a.stop: STOP = a.stop
    if a.koteg == "teszt": _teszt(); sys.exit(0)
    while True:
        vid, orch_s = meres(a.koteg, a.orch); r = riasztasok(vid, orch_s) + beragadas(ut("munkamappa")); d = kiir(a.koteg, vid, orch_s, r)
        if not a.figyel:
            print(open(os.path.join(d, "TOKEN_ALLAPOT.md"), encoding="utf-8").read()); break
        lp = os.path.join(d, "riasztas_lattam.json")
        latott = set(json.load(open(lp, encoding="utf-8"))) if os.path.exists(lp) else set()
        kulcs = lambda x: re.sub(r"[\d.,]+", "#", x.split(":")[0])   # a mért szám nélkül: ugyanaz a riasztás ne ébresszen újra
        uj = [x for x in r if kulcs(x) not in latott]
        if uj:
            json.dump(sorted(latott | {kulcs(x) for x in uj}), open(lp, "w", encoding="utf-8"), ensure_ascii=False)
            print("TOKEN-RIASZTÁS:\n" + "\n".join(uj)); sys.exit(2)
        time.sleep(a.figyel * 60)
