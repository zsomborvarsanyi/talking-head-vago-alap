"""Az angol ág telepítése (egyszer): hangklónozó (OmniVoice, külön környezetben), angol betűidő-modell, kiejtési szótár.

  python -I angol_telepit.py                 -> megmutatja a licencet, és NEM telepít
  python -I angol_telepit.py --elfogadom     -> a felhasználó elfogadta a licencet (az ügynök csak az ő kifejezett igenjére adja meg)
Kb. 6 GB letöltés (a hangmodell és a Whisper az első hanggeneráláskor jön), 20–40 perc. Ismételhető: ami megvan, kimarad.
"""
import json, os, subprocess, sys, time, urllib.request
sys.stdout.reconfigure(encoding="utf-8", line_buffering=True); sys.stderr.reconfigure(encoding="utf-8")
ITT = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(ITT)), "scripts"))
import kozos

LICENC = """A HANGKLÓNOZÓ MODELL LICENCE (olvasd fel a felhasználónak, és kérd a kifejezett igenjét):
- OmniVoice (k2-fsa): a program Apache-2.0, de a betanított MODELL CC BY-NC 4.0: csak NEM ÜZLETI célra használható.
  A hozzá tartozó hangtokenizáló (Higgs Audio 2, Boson AI) saját közösségi licence alatt áll.
- Üzleti célú (pl. termék- vagy szolgáltatásreklám) videóhoz a felhasználónak magának kell gondoskodnia a jogszerű
  használatról (pl. a jogtulajdonostól kapott engedéllyel). A repó gazdája ezt nem adja meg, és felelősséget nem vállal.
- Csak a SAJÁT hangját klónozhatja (vagy akitől írásos engedélye van).
Forrás: https://huggingface.co/k2-fsa/OmniVoice (License fejezet)"""
VENV = os.path.join(os.path.dirname(kozos.CONFIG), "angol-venv")
VPY = os.path.join(VENV, "Scripts" if os.name == "nt" else "bin", "python.exe" if os.name == "nt" else "python")
MOD = os.path.expanduser(kozos.CFG.get("modellek", "~/.cache/vagas-modellek"))


def letolt(url, cel):
    if os.path.exists(cel): return
    os.makedirs(os.path.dirname(cel), exist_ok=True); part = cel + ".part"
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "videovago/1.0"}), timeout=120) as r, open(part, "wb") as f:
        while (b := r.read(1 << 20)): f.write(b)
    os.replace(part, cel)


if "--elfogadom" not in sys.argv:
    print(LICENC + "\n\nHa a felhasználó elfogadta: python -I angol_telepit.py --elfogadom"); sys.exit(2)
c = json.load(open(kozos.CONFIG, encoding="utf-8")); c["angol_licenc_elfogadva"] = time.strftime("%Y-%m-%d")
json.dump(c, open(kozos.CONFIG, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("1/4 kiejtési szótár"); letolt("https://raw.githubusercontent.com/cmusphinx/cmudict/master/cmudict.dict", os.path.join(MOD, "cmudict", "cmudict.dict"))
print("2/4 angol betűidő-modell (wav2vec2-base-960h, Apache-2.0)")
for f in ("config.json", "preprocessor_config.json", "special_tokens_map.json", "tokenizer_config.json", "vocab.json", "model.safetensors"):
    letolt(f"https://huggingface.co/facebook/wav2vec2-base-960h/resolve/main/{f}", os.path.join(MOD, "wav2vec2-en", f))
print("3/4 hangelemző a hangkeresőhöz (praat-parselmouth)")
subprocess.run([sys.executable, "-m", "pip", "install", "-q", "praat-parselmouth"], check=True)
print("4/4 hangklónozó külön környezetben (OmniVoice; az első hanggeneráláskor tölti le a ~3 GB-os modellt)")
if not os.path.exists(VPY): subprocess.run([sys.executable, "-m", "venv", VENV], check=True)
subprocess.run([VPY, "-m", "pip", "install", "-q", "omnivoice==0.2.1", "soundfile", "faster-whisper", "av<19"], check=True)
r = subprocess.run([VPY, "-c", "import omnivoice, faster_whisper; print('ok')"], capture_output=True, text=True)
print("KÉSZ, az angol ág használható." if r.stdout.strip() == "ok" else f"HIBA: {r.stderr[-400:]}"); sys.exit(0 if r.stdout.strip() == "ok" else 1)
