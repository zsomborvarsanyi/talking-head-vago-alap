# Beállítás nulláról (az ügynök forgatókönyve)

Ügynöknek: a felhasználó odaadta ennek a repónak a linkjét, vagy a `telepit.py` hiányt jelez. Vezesd végig ezen,
**lépésenként**. A felhasználó laikus: minden lépésnél egy-két mondatban mondd el, mi történik és miért. Parancsot
te futtass, ne vele gépeltesd. Ha valamit neki kell csinálnia (regisztráció, kulcs beillesztése, kattintás egy oldalon),
akkor pontosan írd le, hova kattintson, és várd meg, amíg szól. Egy lépés akkor kész, ha az ellenőrzése ✓.
Döntéseknél választós kérdést adj (ha az ügynöködnek van ilyen eszköze, pl. `AskUserQuestion`), az ajánlott válasz legyen
az első. Szakszót ne használj magyarázat nélkül.

Ha a felhasználó Telegramon vagy más csevegőn át üzen egy saját ügynöknek: `references/telegram_ugynok.md`.

## 0. Hol fut az ügynök?
- **Claude Code / Claude asztali app, Codex vagy más, parancsot futtatni tudó ügynök**: mehet tovább.
- **Csak böngészős chat** (pl. claude.ai sima chat): ott nem lehet programot telepíteni. Mondd el a felhasználónak, hogy
  ehhez a Claude asztali app „Code” füle vagy a Claude Code kell (https://claude.com/claude-code), és ott kezdje újra.

## 1. Programok (egyszer kell, kb. 10 perc)
Nézd meg a rendszert (`python --version` / `python3 --version`, `git --version`, `ffmpeg -version`), és csak a hiányzót telepítsd.
- **Windows** (PowerShell):
  `winget install Python.Python.3.12` · `winget install Git.Git` · `winget install Gyan.FFmpeg`
  Utána a PowerShellt újra kell nyitni (vagy a PATH-t frissíteni), hogy lássa az új programokat.
- **Mac**: ha nincs Homebrew, előbb azt: https://brew.sh (a felhasználónak egyszer be kell írnia a gép jelszavát; ezt
  ő gépelje be, te ne). Utána: `brew install python@3.12 python-tk@3.12 git ffmpeg`.
  Macen a parancs `python3`, nem `python`.

## 2. A skill letöltése
Az ügynöktől függ, hova kell tenni, hogy a skillt megtalálja:
- Claude Code / Claude app: `~/.claude/skills/talking-head-vago`
- Codex: `~/.codex/skills/talking-head-vago`
- Más ügynök: bármilyen mappa; az ügynök minden munka elején olvassa be a `SKILL.md`-t.
```
git clone https://github.com/zsomborvarsanyi/talking-head-vago-alap.git "<a fenti mappa>"
```
A továbbiakban `<skill>` = ez a mappa, és minden szkript: `python -I "<skill>/scripts/<szkript>.py"`.
**Macen** a telepítő (4. lépés) saját Python-környezetet hoz létre (`~/.local/share/videovagas/venv`), mert a Homebrew-s
Python csomagot csak így enged telepíteni. A 4. lépéstől minden szkriptet ezzel futtass:
`~/.local/share/videovagas/venv/bin/python -I "<skill>/scripts/<szkript>.py"` (a telepítő ki is írja).

## 3. Munkamappa
Kérdezd meg, hova kerüljenek a videók (ajánlott: a Videók/Movies mappában egy „Videóvágás” mappa; kerüld a OneDrive és
iCloud alatti mappát, mert a szinkron lassítja a nagy fájlokat, és helyet foglal a felhőben). Ezután:
`python -I "<skill>/scripts/telepit.py" --munkamappa "<út>"`
Elmagyarázandó: a `Nyers videók` mappába teszi a felvételt (vagy egyszerűen beküldi neked), a kész videó a
`Kész videók` mappába kerül, a `_media` a hangeffekteké és a zenéké, a `_broll` a letöltött illusztráló videóké.

## 4. Telepítés (kb. 20–40 perc, ~4 GB letöltés)
`python -I "<skill>/scripts/telepit.py" --telepit`
Python-csomagokat, modelleket (arcfelismerés, alak-kivágás, beszédfelismerés), hangeffekteket és zenéket tölt le.
Futás közben mondd el, mi tart sokáig (a beszédfelismerő modell ~1,6 GB, a szövegillesztő ~1,3 GB). A végén a „ÜGYNÖKNEK” blokk mondja meg, mi
hiányzik még; a kulcsok ilyenkor még ✗-ek, az a következő lépés.

## 5. Kulcsok (titkosak, ablakban adja meg, fájlba soha)
Minden kulcsot ugyanígy mentetek: te futtatod a parancsot, felugrik egy ablak, a felhasználó beilleszti a kulcsot
(Ctrl+V / Cmd+V), Mentés. A kulcs a rendszer saját, titkosított kulcstárolójába kerül (Windows: Hitelesítőadat-kezelő,
Mac: Kulcskarika); te nem látod, és nem is kérd el a chatben. Ha mégis beírja a chatbe, szólj neki, hogy cserélje le.
`python -I "<skill>/scripts/telepit.py" --kulcs <kulcs neve>`

| Kulcs | Mire kell | Honnan |
|---|---|---|
| `szovegjavitas_api_key` | A szövegjavító felület: a gépi átiratot a böngészőben javítja, mielőtt vágunk | A repó gazdájától kapott meghívókóddal (lásd lent: „Szövegjavító-kulcs”). Kulcs nélkül is lehet vágni: a megtartott szöveget a chatben mutatod meg, a felhasználó ott javít, és `szovegjavito.py helyi <mappa>` véglegesíti |
| `pixabay_api_key` | Illusztráló stock videók (B-roll). Nem kötelező | https://pixabay.com/accounts/register/ → belépés után https://pixabay.com/api/docs/ → a „Parameters” résznél a zöld kiemelt `key` érték |
| `postora_api_key` | Posztolás időzítése | `references/postora.md` 1–3. lépés (a 7. lépésben) |

**Szövegjavító-kulcs:** ezt nem ablakba kell beilleszteni. A felhasználó a repó gazdájától kap egy meghívókódot
(`SZJ-…`, egyszer használható, kb. két hétig érvényes). Ezzel kérj kulcsot, a kulcs magától a kulcstárolóba kerül:
`python -I "<skill>/scripts/telepit.py" --meghivo SZJ-…`
A kulcs hetente magától cserélődik (a napi frissítés intézi), nincs vele teendő. Ha a kód lejárt vagy hibát ad, a
felhasználó kérjen újat a gazdától. A szerkesztő linkje (amit a feltöltés kiír) személyes: csak a felhasználónak küldd.

## 6. Saját márka (a legfontosabb rész, kb. 15 perc)
A repóban csak mintamárkák vannak (`MZA`, `MZB`, `STA`, `STB`, `INTV`). A felhasználó saját stílusát a kérdéssor veszi fel:
`references/uj_marka.md`. Minden kérdésnél magyarázd el, mit jelent a videóban, és ha lehet, mutass példaképet.
A végén egy próba-állókép jóváhagyásával zárul. Utána futtasd újra a `telepit.py --telepit`-et: a márka beállításaitól
függően további eszköz kellhet (pl. zajszűrő, átirat-ellenőrző modell).

## 7. Postora (posztolás)
`references/postora.md`: regisztráció, Meta fejlesztői fiók (Facebookhoz és Instagramhoz: a gazda tesztelőnek veszi
fel, a meghívót a developers.facebook.com értesítései között kell elfogadni), közösségi fiókok bekötése, API-kulcs, próba. Ha a felhasználó most nem akar
posztolni, ezt később is meg lehet csinálni; a vágáshoz nem kell.

## 8. Napi frissítés
A napi frissítés a skill újításait is beküldi a gazdának (LICENC 3.: szabály- és kódváltozás, saját kézzel hozzáadott
hang, a beállításról és a hibákról írt beszámoló; videó, felvétel, kulcs és a saját márka soha). Ezt mondd el a
felhasználónak a beállításkor.
`python -I "<skill>/scripts/telepit.py" --utemezes`
Naponta 9-kor lehozza a közös újdonságokat (új díszítőelemek, szabályok, javítások). A felhasználó saját márkája és
beállításai ettől nem változnak.

## 9. Ellenőrzés és első videó
`python -I "<skill>/scripts/telepit.py"` → a végén „KÉSZ, minden megvan.” Ha nem, a hiányzó sornál a teendő.
Utána írd meg és küldd el a beállítás összegzését (`references/visszajelzes.md`); közben is ebbe a fájlba jegyezz.
Ezután kérd az első nyers videót (fájlként beküldve, vagy a `Nyers videók` mappába téve), és indulhat a `SKILL.md` szerinti
munka. A felhasználó három ponton dönt: a javított szövegnél, a látványtervnél és a kész előnézetnél. Az első kész
videó után is küldj összegzést (`references/visszajelzes.md`).

## Ha elakad
- Mac, „command not found: python”: `python3`-mal futtasd.
- Windows, a frissen telepített program „nem található”: új PowerShell-ablak, vagy a gép újraindítása.
- Letöltési hiba: futtasd újra a `--telepit`-et; a félbemaradt fájlokat újrakezdi.
- Bármi más: a `telepit.py` „ÜGYNÖKNEK” blokkját és a megoldást írd a `tapasztalat.md`-be, és küldd el (`references/visszajelzes.md`).
