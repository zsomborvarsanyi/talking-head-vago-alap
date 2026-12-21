# Telepítés kézzel (ha nincs ügynök, vagy elakadt)

Alapból az ügynök csinálja végig a `BEALLITAS.md` szerint. Ez ugyanaz, parancsokkal, ha kézzel kell.
Windowson a **PowerShellbe** írd, Macen a **Terminálba**; egyszerre egy sort, és várd meg a végét.
Macen a `python` helyett `python3`.

## 1. Programok
**Windows:**
```
winget install Python.Python.3.12
winget install Git.Git
winget install Gyan.FFmpeg
```
Utána zárd be és nyisd újra a PowerShellt.

**Mac** (ha nincs Homebrew: https://brew.sh, a telepítéskor a gép jelszavát kéri):
```
brew install python@3.12 python-tk@3.12 git ffmpeg
```

## 2. A skill letöltése
Claude Code / Claude app:
```
git clone https://github.com/zsomborvarsanyi/talking-head-vago-alap.git ~/.claude/skills/talking-head-vago
```
(Codexhez a cél `~/.codex/skills/talking-head-vago`.) A továbbiakban `S` = ez a mappa.

## 3. Munkamappa, telepítés, kulcsok, frissítés
```
python -I S/scripts/telepit.py --munkamappa "~/Videos/Videóvágás"
python -I S/scripts/telepit.py --telepit
python -I S/scripts/telepit.py --kulcs szovegjavitas_api_key
python -I S/scripts/telepit.py --kulcs postora_api_key
python -I S/scripts/telepit.py --kulcs pixabay_api_key
python -I S/scripts/telepit.py --utemezes
python -I S/scripts/telepit.py
```
A `--kulcs` ablakot nyit: illeszd be a kulcsot, Mentés. Honnan kapod: `BEALLITAS.md` 5. lépés, Postora:
`references/postora.md`. Az utolsó parancs ellenőriz: a végén „KÉSZ, minden megvan.” Ha nem, a ✗ soroknál a teendő.

## 4. Saját márka
Ezt az ügynökkel csináld: „Vegyük fel a saját márkámat” → `references/uj_marka.md`.
