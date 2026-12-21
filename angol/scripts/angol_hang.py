"""Angol narráció a felhasználó klónozott hangján, bekezdésenként, kért hosszra.
python -I -X utf8 angol_hang.py <videómappa> [--seed N] [bekezdésnév ...]
Bemenet: <mappa>/angol.json. Hangminta: <config mappa>/hangminta/ref.wav + ref.json (hangminta.py). Előtte: angol_telepit.py --elfogadom.
Kimenet: <mappa>/angol_hang/<név>.wav + .whisper.json (angol szóidők), egyezés a szöveggel (0,95 alatt: NÉZD MEG)."""
import json, os, subprocess, sys, time
sys.stdout.reconfigure(encoding="utf-8")
ITT = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(ITT)), "scripts"))

GEN = r'''
import sys, json, os, time, re, difflib
import numpy as np, soundfile as sf, torch
from omnivoice import OmniVoice, OmniVoiceGenerationConfig
specs, out = json.load(open(sys.argv[1], encoding="utf-8")), sys.argv[2]
eszk = "cuda" if torch.cuda.is_available() else "cpu"   # Mac MPS-en a tokenizáló nem fut: ott CPU
if any(s["gen"] for s in specs):
    m = OmniVoice.from_pretrained("k2-fsa/OmniVoice", device_map=eszk, dtype=torch.float32, load_asr=False)
    p = m.create_voice_clone_prompt(ref_audio=specs[0]["ref"], ref_text=specs[0]["ref_text"], preprocess_prompt=True)
    cfg = OmniVoiceGenerationConfig(num_step=24, guidance_scale=1.5, class_temperature=0.8, denoise=True, preprocess_prompt=True, postprocess_output=True)
for s in [s for s in specs if s["gen"]]:
    dst = os.path.join(out, s["nev"] + ".wav"); t = time.time()
    torch.manual_seed(s["seed"]); np.random.seed(s["seed"])
    y = np.asarray(m.generate(text=s["szoveg"], language="en", voice_clone_prompt=p, duration=s["duration"], generation_config=cfg)[0]).squeeze()
    sf.write(dst, y / max(1e-6, float(np.abs(y).max())) * 10 ** (-2 / 20), 24000)
    print(f"{s['nev']}: {time.time() - t:.0f} s, hossz {len(y) / 24000:.2f} (kért {s['duration']})", flush=True)
from faster_whisper import WhisperModel
w = WhisperModel("large-v3-turbo", device="cpu", compute_type="int8"); norm = lambda t: re.sub(r"[^a-z0-9 ]", "", t.lower()).split(); rossz = 0
for s in specs:
    f = os.path.join(out, s["nev"] + ".wav"); segs, _ = w.transcribe(f, language="en", word_timestamps=True, condition_on_previous_text=False, beam_size=5)
    sz = [dict(w=x.word.strip(), s=round(float(x.start), 3), e=round(float(x.end), 3), p=round(float(x.probability), 3)) for g in segs for x in g.words]
    json.dump(sz, open(f + ".whisper.json", "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    h = " ".join(x["w"] for x in sz); r = difflib.SequenceMatcher(None, norm(s["szoveg"]), norm(h)).ratio(); rossz += r < 0.95
    print(f"{s['nev']}: egyezés {r:.2f}{'  <- NÉZD MEG' if r < 0.95 else ''}\n  {h}", flush=True)
sys.exit(1 if rossz else 0)
'''

import kozos
if not kozos.CFG.get("angol_licenc_elfogadva"): sys.exit("Előbb: angol_telepit.py (a licenc elfogadása a felhasználó dönt)")
VENV = os.path.join(os.path.dirname(kozos.CONFIG), "angol-venv"); VPY = os.path.join(VENV, "Scripts" if os.name == "nt" else "bin", "python.exe" if os.name == "nt" else "python")
HM = os.path.join(os.path.dirname(kozos.CONFIG), "hangminta")
if not os.path.exists(os.path.join(HM, "ref.wav")): sys.exit("Nincs hangminta: hangminta.py <egy kész magyar videó mappája>")
ref_text = json.load(open(os.path.join(HM, "ref.json"), encoding="utf-8"))["szoveg"]
arg = sys.argv[1:]; m = os.path.abspath(arg.pop(0)); cfg = json.load(open(os.path.join(m, "angol.json"), encoding="utf-8"))
seed = cfg.get("seed", 7)
if "--seed" in arg: i = arg.index("--seed"); seed = int(arg[i + 1]); del arg[i:i + 2]
out = os.path.join(m, "angol_hang"); os.makedirs(out, exist_ok=True)
bek = [b for b in cfg["bekezdesek"] if (b["nev"] in arg if arg else "forras" not in b)]   # forras: fel_valaszt.py-ból összerakott felvétel
for b in bek:   # név szerint kért bekezdés: a régi félre, új készül; név nélkül a meglévő kimarad
    for f in (b["nev"] + ".wav", b["nev"] + ".wav.whisper.json"):
        p = os.path.join(out, f)
        if arg and os.path.exists(p): os.replace(p, os.path.join(out, f"regi_{int(time.time())}_{f}"))
specs = [dict(nev=b["nev"], szoveg=b["szoveg"], ref=os.path.join(HM, "ref.wav"), ref_text=ref_text, seed=b.get("seed", seed), duration=b["hossz"], gen=not os.path.exists(os.path.join(out, b["nev"] + ".wav"))) for b in bek]   # a meglévőt nem generálja újra, de az egyezést mindig méri
sp = os.path.join(out, "specs.json"); json.dump(specs, open(sp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
t = time.time(); r = subprocess.run([VPY, "-X", "utf8", "-c", GEN, sp, out]); print(f"összesen: {time.time() - t:.0f} s", flush=True)
sys.exit(r.returncode)
