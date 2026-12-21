"""Több részben érkezett nyers felvétel összefűzése EGY nyers.mp4-be (2026-11-26, INTV_26_11_11: a videó két fele két külön
fájlban jött, 30 és 29,92 fps-sel; a sorrendet és az illesztést kézzel kellett megcsinálni).

Használat:  python -I osszefuz.py <ki.mp4> <rész1.mp4> <rész2.mp4> [...]   (a sorrendet a szkript dönti el)
  - SORREND: a Samsung/Android fájlnév (ÉÉÉÉHHNN_ÓÓPPMM = a felvétel KEZDETE), ha mindegyiknél megvan; különben a konténer
    creation_time − hossz (a creation_time a felvétel VÉGE); végül a fájlnév ábécérendje. A döntést kiírja.
  - ILLESZTÉS: minden rész fps=30-ra (CFR), a hang a saját képhosszára kipótolva (apad whole_dur) → a második rész hangja
    nem csúszik előre (INTV_26_11_08: -82 ms), concat szűrő, libx264 crf 15, AAC 256k.
  - <ki>.json: a részek sorrendje, eredeti útja, kezdete az összefűzött idővonalon (a vágásnál a fájlhatár ott van).
"""
import json, os, re, subprocess, sys, datetime
sys.stdout.reconfigure(encoding="utf-8"); sys.stderr.reconfigure(encoding="utf-8")

def probe(f):
    o = json.loads(subprocess.run(["ffprobe", "-v", "error", "-print_format", "json", "-show_format", "-show_streams", f],
                                  capture_output=True, text=True).stdout)
    v = next(s for s in o["streams"] if s["codec_type"] == "video")
    return float(v.get("duration") or o["format"]["duration"]), o["format"].get("tags", {}).get("creation_time")

def kulcs(f):
    m = re.search(r"(20\d{6})_(\d{6})", os.path.basename(f))
    return datetime.datetime.strptime(m.group(1) + m.group(2), "%Y%m%d%H%M%S") if m else None

def main():
    ki, reszek = sys.argv[1], sys.argv[2:]
    if len(reszek) < 2: sys.exit("Legalább két rész kell.")
    info = {f: probe(f) for f in reszek}
    if all(kulcs(f) for f in reszek):
        sor = sorted(reszek, key=kulcs); ok = "a fájlnév (ÉÉÉÉHHNN_ÓÓPPMM = a felvétel kezdete)"
    elif all(info[f][1] for f in reszek):
        def kezd(f):
            t = datetime.datetime.fromisoformat(info[f][1].replace("Z", "+00:00")); return t - datetime.timedelta(seconds=info[f][0])
        sor = sorted(reszek, key=kezd); ok = "a creation_time − hossz (a felvétel kezdete)"
    else:
        sor = sorted(reszek); ok = "a fájlnév ábécérendje (nincs időbélyeg: ELLENŐRIZD az átiratból)"
    be, fc, t = [], [], 0.0; resz = []
    for i, f in enumerate(sor):
        d = info[f][0]; be += ["-i", f]
        fc.append(f"[{i}:v]fps=30,setpts=PTS-STARTPTS[v{i}];[{i}:a]asetpts=PTS-STARTPTS,apad=whole_dur={d:.6f}[a{i}]")
        resz.append({"fajl": os.path.abspath(f), "kezdet": round(t, 3), "hossz": round(d, 3)}); t += round(d * 30) / 30
    fc.append("".join(f"[v{i}][a{i}]" for i in range(len(sor))) + f"concat=n={len(sor)}:v=1:a=1[v][a]")
    subprocess.run(["ffmpeg", "-v", "error", "-y", *be, "-filter_complex", ";".join(fc), "-map", "[v]", "-map", "[a]", "-c:v", "libx264",
                    "-preset", "fast", "-crf", "15", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "256k", "-ar", "48000",
                    "-movflags", "+faststart", ki], check=True)
    json.dump({"sorrend_oka": ok, "reszek": resz}, open(os.path.splitext(ki)[0] + ".json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"összefűzve ({len(sor)} rész, sorrend: {ok}):")
    for r in resz: print(f"  {r['kezdet']:7.2f} s-tól  {os.path.basename(r['fajl'])}  ({r['hossz']:.2f} s)")
    print(f"→ {ki}  (a sorrendet az átirat elején/végén is ellenőrizd: köszönés elöl, CTA a végén)")

if __name__ == "__main__": main()
