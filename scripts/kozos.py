"""Közös beállítások (2026-11-09): a gépenkénti utak és kulcsok helye EGY config fájlból, nincs beégetett út.

Config: $VIDEOVAGAS_CONFIG, különben ~/.config/videovagas/config.json (minta: <skill>/config.pelda.json; a telepit.py
megírja). Ami hiányzik belőle, az alapérték (a felhasználó saját mappájához képest). Titkos kulcs SOHA nincs a skillben:
a kulcsok a config "kulcsok" fájljában (alap: ~/.config/videovagas/kulcsok.json) vagy környezeti változóban vannak.

Használat a szkriptekben:  from kozos import CFG, ut, kulcs
    ut("hangeffektek")  -> abszolút út;  kulcs("pixabay_api_key")  -> str | None
"""
import json, os, subprocess

SKILL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG = os.environ.get("VIDEOVAGAS_CONFIG") or os.path.expanduser(os.path.join("~", ".config", "videovagas", "config.json"))

ALAP = {
    "munkamappa": "~/Videos/Videóvágás",            # videónként egy almappa + közös naplók (TANULSAGOK.md, <MÁRKA>_TANULSAGOK.md)
    "broll": "{munkamappa}/_broll",                  # B-roll könyvtár + katalogus.json (gépenként, nem szinkronizált)
    "kesz_videok": "{munkamappa}/Kész videók",       # jóváhagyott végleges másolatok <BRAND>\ almappákban
    "hangeffektek": os.path.join(SKILL, "media", "hangeffektek"),   # KATALOGUS.md, katalogus.json + kategória-almappák (közös tároló)
    "zene": os.path.join(SKILL, "media", "zene"),                   # mp3-ak + ZENEK_OPENVERSE.md (közös tároló)
    "modellek": "~/.cache/vagas-modellek",           # face_landmarker.task, selfie_*.tflite, rvm_mobilenetv3_fp32.onnx
    "whisper_modellek": "~/.cache/whisper-modellek", # large-v3-turbo (CTranslate2)
    "kulcsok": "~/.config/videovagas/kulcsok.json",  # szovegjavitas_api_key, szovegjavitas_url, pixabay_api_key
    "pixabay_kulcs_forras": "kulcsok",               # kulcsok | env
    "kozos_repo": "",                                # pl. https://github.com/<fiok>/talking-head-vago.git (szinkron.py)
    "kozos_media": {"hangeffektek": "media/hangeffektek", "zene": "media/zene"},   # config-kulcs -> a repón belüli mappa
}


def _betolt():
    c = dict(ALAP)
    if os.path.exists(CONFIG):
        try: c.update({k: v for k, v in json.load(open(CONFIG, encoding="utf-8")).items() if not k.startswith("_")})
        except Exception as e: print(f"[!] config hibás ({CONFIG}): {e}; alapértékek")
    return c


CFG = _betolt()


def ut(nev):
    """Kifejtett, abszolút út a configból ({munkamappa} hivatkozás és ~ feloldva)."""
    v = str(CFG[nev])
    for k, x in CFG.items():
        if isinstance(x, str): v = v.replace("{" + k + "}", x)
    return os.path.normpath(os.path.expanduser(v))


def kezelo_olvas(szolg, nev):
    """Windows Hitelesítőadat-kezelő (keyring). A hosszú érték részekben: <nev> = "__RESZEK__:n", <nev>#1 … #n."""
    try:
        import keyring
        v = keyring.get_password(szolg, nev)
        if v and v.startswith("__RESZEK__:"):
            v = "".join(keyring.get_password(szolg, f"{nev}#{i}") or "" for i in range(1, int(v.split(":")[1]) + 1))
        return v
    except Exception:
        return None


def kezelo_ir(szolg, nev, ertek, MAX=1200):
    import keyring
    if len(ertek) <= MAX: keyring.set_password(szolg, nev, ertek); return
    r = [ertek[i:i + MAX] for i in range(0, len(ertek), MAX)]
    for i, d in enumerate(r, 1): keyring.set_password(szolg, f"{nev}#{i}", d)
    keyring.set_password(szolg, nev, f"__RESZEK__:{len(r)}")


def kulcs(nev):
    """Kulcs: környezeti változó (NAGYBETŰS név) > Windows Hitelesítőadat-kezelő (keyring: "videovagas"/<nev>) > kulcsok.json (régi, átmeneti).
    A kulcs csak memóriában él, soha nem íródik ki. (2026-11-09: a hitelesítőadat-kezelő az elsődleges tár.)"""
    v = os.environ.get(nev.upper())
    if v: return v
    v = kezelo_olvas("videovagas", nev)
    if v: return v
    k = ut("kulcsok")
    if os.path.exists(k):
        try:
            v = json.load(open(k, encoding="utf-8")).get(nev)
            if v: return v
        except Exception: pass
    return None


if __name__ == "__main__":
    import sys; sys.stdout.reconfigure(encoding="utf-8"); sys.stderr.reconfigure(encoding="utf-8")
    print(f"config: {CONFIG} ({'van' if os.path.exists(CONFIG) else 'NINCS, alapértékek'})")
    for k in ALAP:
        if k in ("pixabay_kulcs_forras", "kozos_repo", "kozos_media"): print(f"  {k}: {CFG[k]}"); continue
        p = ut(k); print(f"  {k}: {p} {'✓' if os.path.exists(p) else '✗ nincs'}")
