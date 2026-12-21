# 1–4. lépés: átirat, felvételek, javaslat, szövegjavító felület
> Előbb: `references/buktatok/atirat.md` (csak ez a téma). Márkánkénti eltérés: a márka-referencia (`references/marka/`). Utak: config (`scripts/kozos.py`).

## 1. Átirat — `atirat.py <video> <mappa>`
- Kimenet: `hang.wav` (16 kHz mono), `szavak.json` (szóidők, valószínűség), `szegmensek.json`, `atirat.md` (`[?]` bizonytalan,
  `>> ISMÉTLÉS?` újrakezdés-gyanú, hosszú szünetek). Az agent csak az `atirat.md`-t olvassa.
- Modell: **large-v3-turbo int8** (helyi mappa: config `whisper_modellek`/`large-v3-turbo`; ha hiányzik:
  `snapshot_download('mobiuslabsgmbh/faster-whisper-large-v3-turbo', local_dir=…)` — a HF-gyorsítótár symlinkje Windows-on
  WinError 1314). A large-v3 sok a 16 GB-os gépnek; a medium magyarul gyenge és a közel tartott mikrofonos, hangos horgot
  elveszítette („3, 2, 1”-et hallucinált a helyére).
- Ha két modell eltér, vagy hangos szakaszon csak rövid szót hall: hangenergia-profil (0,25 s RMS) + darabos újrafuttatás.
  Halk zajon a turbo „Köszönöm”-öt hallucinál. A végső ítélet a felhasználó füle.
- Számok: „300-500 ezer” → a gép „3 500 ezer”-t, „millióért” → „millió ér”-t ír. Javítsd a `szotar.json`-nal.

## 1b. Szóhatár-illesztés MINDEN márkán (2026-11-26, INTV_26_11_09; markak.json `_alap.igazit`, márkánként `"igazit": false` kikapcsolja)
Az `elokeszit.py` a whisper után magától futtatja az `igazit.py`-t (wav2vec2-hu kényszerített illesztés, ~0,35× valós idő, a
2 perces nyers ~40 s), és a `szavak.json`-t a pontos időkre frissíti (eredeti: `szavak_whisper.json`). **Miért:** a whisper a
szünet utáni ELSŐ szót 0,3–0,4 s-mal korábbra (néha később) teszi; ebből holtidős vágás, korán felgyulladó karaoke és
vágásra átnyúló felirat lett, több munkamenetben is. Mérve (INTV_26_11_09): Két/Egy/13 → +13/+12/0 ms a hangenergiához képest.
Folyamatos beszéden belül a whisper is pontos (±0,1 s), a hiba a mondat- és felmondáskezdetekre esik.
- A modell: `<modellek>\wav2vec2-hu` (~1,3 GB; `telepit.py --telepit` csak ezt tölti le, ha az asr_ellenor nincs bekapcsolva).
  Ha nincs a gépen: az összefoglaló „[!] NINCS MODELL”-t ír, és a régi (whisper) időkkel megy tovább, nem áll le.
- **Utólag beírt szavaknál** (kihagyott felmondás pótlása kézzel, mint a tolóajtós snit): a beírt időt a hangenergiából vedd
  (50 ms RMS), vagy futtasd rá az `igazit.py --forras <fájl>`-t, NE a darabos whisper-időt.
- A lassú `asr_ellenor.py` (szótagszám + large-v3 újraátírás, ~14 perc) továbbra is csak STA-n: a gyors, suttogó újrakezdést
  keresi, ez Dóra statikus felvételeinek a hibája; a mozgó felvételeknél a vágásjel-kapu és a holtidő-kapu fogja.

## 1d. Rövid újrakezdés automatikus pótlása (2026-12-05, MZB_26_12_07; `markak.json` `_alap.lefedes_potol`)
Az `elokeszit.py` az újrakezdés-javítás után futtatja a `lefedes_potol.py`-t: minden ≥ 0,5 s-os, szó nélküli hangos szakaszt
(50 ms RMS, p95 − 15 dB) prompt nélkül külön átír, a szavakat beszúrja a `szavak.json`-ba (`"potolt": true`, eredeti:
`szavak_lefedes_elott.json`), és a `lefedes.md`-be írja. **Ez szinte mindig egy újrakezdés UTOLSÓ, jó felmondása** (jellemzően
fejfordítás/vágójel után, gyorsan elhadarva): a kihúzás az ELŐZŐ felmondásra kerül, a pótolt szavak maradnak. A `dontesek.json`
előtt a `lefedes.md`-t mindig olvasd el. A kihúzás határát se tedd hangos szakasz közepére: ha a kihúzás vége előtt 1 s-on belül
hangos rész van, az egy felmondás, nézd meg, mi az.

## 1c. Átirat-lefedettség (2026-11-26): az `elokeszit.py` jelzi a szöveg nélküli hangos szakaszokat (`[!] ÁTIRAT NÉLKÜLI
HANGOS SZAKASZ`); ezeket a kihúzási javaslat ELŐTT darabosan írd át (kihagyott felmondás lehet, gyakran épp a jó).

## 3a. Automatikus átirat-ellenőrzés (márkakapcsoló: `markak.json` <márka>`.asr_ellenor`, 2026-11-23 óta a STA/STA-nél be)
Az `elokeszit.py` UTÁN, a `dontesek.json` ELŐTT, ebben a sorrendben (a modelleket a `telepit.py --telepit` tölti le, ha bármely
márkánál be van kapcsolva):
1. `igazit.py <mappa>`: kényszerített illesztés (magyar wav2vec2 CTC, `<modellek>\wav2vec2-hu`): a szóhatárok a hangból, ~20 ms
   pontosan (a whisper a szó elejét a belégzésre tette). Felülírja a `szavak.json` időit (az eredeti: `szavak_whisper.json`);
   `igazit.md`: a gyengén illeszkedő szavak (a szöveg nem illik a hangra: félrehallás, bent maradt ismétlés) és a nagy eltolódások.
2. `asr_ellenor.py <mappa>`: `szotag_ellenor.py` (a szöveg szótagszáma = magánhangzók ↔ a hang zöngés szótagmagjai, a felvétel
   globális arányára normálva) jelöli a gyanús helyeket; ezeket külön kivágva, prompt és előzmény nélkül újraírja large-v3-mal
   és large-v3-turbóval, a belső csenddel tagolt hangcsomókat egyenként is. `asr_ellenor.md`: REJTETT_ISMETLES (több felmondás
   egy szóban: az utolsó maradjon, a szóidő arra kerüljön), ELTERES (a modellek mást hallanak: hallgasd vissza / `csere`), rendben.
3. A `javaslat.py` a kapcsolónál az `asr_ellenor.json` és az `igazit.json` bizonytalan időit sárgára teszi a felületen.
A REJTETT_ISMETLES esetet a `dontesek.json` ELŐTT kezeld (kihúzás + szóidő), ne a felületre hagyd. Erőforrás: alapból 2 szál
(`--szalak N`; a szkriptek az OMP/MKL/OpenBLAS szálszámot is erre állítják az importok előtt), ~2,5 GB RAM. Mért idő (STA_26_11_23,
5:52 nyers, 2 szál, PÁRHUZAMOS RENDER mellett): `igazit.py` ~3 perc, `asr_ellenor.py` ~14 perc (6 jelölt egység, large-v3 + turbo).
Render közben NE futtasd több szálon: a 2026-11-24-i próbán a korlát nélküli numpy/OpenMP ~4 magot fogott, és lassította a rendert.

## 2–3. Felvételek és kihúzási javaslat
A nyers felvétel szerkezete jellemzően: előkészítő beszéd → horog több felmondásban (közben a kamera ég/föld felé néz) →
„3, 2, 1” → fő szöveg blokkokban → CTA. A klipek határát a `references/lepesek/2_vagas.md` jelei adják.
- **Az ugyanarról szóló felmondások közül az utolsó a jó** (szinonimákkal, kis eltéréssel is ugyanaz). Félbehagyott klip
  végén nincs vizuális jel → ez az újrakezdés jele.
- **Rejtett újrakezdés (2026-11-09, STB_proba, a felhasználó: „vannak benne hagyva duplázások”):** a whisper a gyors
  újrakezdést egyetlen hosszú szóba vonja („problémák” 2,3 s: alatta egy teljes „Hagyd, hogy az apró problémák” ismétlés),
  és a teljes szegmens újraátírása SEM hozza elő. Ezért a `dontesek.json` ELŐTT mindig: `rejtett_ismetles.py <mappa>` →
  minden 0,9 s-nál hosszabb (vagy belső csendes) szó szűk környékét külön átírja; a GYANÚS helyeken a megtartott szavak
  idejét a `javitott.json`/`szavak.json`-ban az UTOLSÓ felmondásra tedd (az energia-szünet a határ).
- **Automatikus javítás (2026-11-26, `markak.json` `_alap.ujrakezdes_javit`):** az `elokeszit.py` a `rejtett_ismetles.py` után
  futtatja az `ujrakezdes_javit.py`-t: a ≥ 1,5 s-os, belső csendes „szót” a csend utáni (utolsó) felmondás szavaira cseréli
  (prompt nélküli újraátírás), az eredeti `szavak_ujrakezdes_elott.json`; az `ujrakezdes.md` kihúzási javaslatot ad az első
  felmondásra → vedd fel a `dontesek.json`-ba. Ami „nem javítva”, azt kézzel (fent).
- `<mappa>\dontesek.json`: kihúzási tartományok okkal (a felületen látszik), bekezdés-idők, kézi bizonytalan időpontok:
  `{"kihuz": [{"t0": 0, "t1": 12.9, "ok": "Előkészítés…"}], "bekezdes": [4.9, 13.1], "bizonytalan_ido": [71.7], "bizonytalan_p": 0.5}`
- `javaslat.py <mappa>` → `feltoltes.json` + `elonezet.md` (folyószöveg ~~áthúzással~~ — ebből ellenőrizz, olcsón).
  Bekezdés: az első szó, amely ≥ t−0,15 s-kor kezdődik.
- `scripts/szotar.json`: gyakran félrehallott tokensor → helyes szó. **Minden javítókör után bővítsd** a felhasználó
  átírásaiból (a whisper ugyanazt a szót futásonként más alakban írhatja: szári/szóri → mindkettő kell).

## 4. Szövegjavító felület (jóváhagyás 1)
**Feltöltés előtt (kapu, 2026-11-14):** az `elonezet.md` megtartott szövegét mondatonként végigolvasod, minden
félrehallást `csere`-vel javítasz, a p < 0,8 szavakról döntesz (`csere` vagy `"rendben": [kezdőidő, …]`), a végén
`"atolvasva": true` a `dontesek.json`-ba, `javaslat.py` újra. Enélkül a `feltolt` megtagadja a feltöltést.
Szövegjavító-kulcs nélkül (külsős, meghívó előtt): mutasd meg a felhasználónak a chatben a megtartott szöveget, a javításait
írd a `dontesek.json` `csere` listájába, majd `szovegjavito.py helyi <mappa>` írja a `javitott.json`-t (ugyanazzal a kapuval).
`szovegjavito.py feltolt <mappa>` → feltölti a szavakat ÉS a `hang.wav`-ból tömörített hangot (AAC mono 40 kbps, a
visszahallgatáshoz; véglegesítéskor a szerver törli; ha a hang nem megy fel, a felület lejátszás nélkül működik), kiírja az edit-URL-t (`https://zsomborvarsanyi.com/szovegjavitas/edit.php?id=<id>`).
A felhasználó: szót/szakaszt átír, áthúz, áthúzást visszavon, visszahallgat, majd **Véglegesítés** (kétlépéses
gomb: „Biztos? Koppints újra” — a böngésző-`confirm()` mobilon le volt tiltva). Utána `szovegjavito.py letolt <mappa>` →
`javitott.json` (`corrected_words`: i, orig, w, start, end, struck, merged_into). Ha még nincs véglegesítve, kérd meg rá.
- Kulcs: Windows Hitelesítőadat-kezelő (`videovagas/szovegjavitas_api_key`, `kozos.kulcs()`), env-vel felülírható; soha ne írd ki, ne olvasd ki, ne tedd fájlba.
- API: upload `{"title", "words":[{"i","w","start","end","struck","reason","para","uncertain","p"}]}`; a `w` egyetlen szó,
  szóköz nélkül; szóösszevonásnál a tokeneket előbb vond össze (az idő az első kezdetétől az utolsó végéig).
- A felület forrása: a szövegjavító szerver saját forrása (nem része ennek a repónak). Éles deploy csak a felhasználó jóváhagyásával;
  a repó `scripts/deploy.sh` drift-ellenőrzése Windows-ról CRLF miatt hamis riasztást ad → CRLF-mentes összevetés, majd a
  szkript lépései kézzel (mentés + DB dump, scp, `php -l`, smoke, DEPLOY_LOG). Felületen soha ne legyen `confirm/alert/prompt`.
- Ötlet (még nincs kész): zeneválasztó a felületen, előhallgatással.

## Ha a felhasználó kérdezi: hogyan írjon át egy szót a felületen
Egyszeri koppintás = áthúzás/visszaállítás (NEM átírás!). Átírás (2026-11-13 óta, Descript-szerű): telefonon **hosszan nyomd**
a szót (húzva több szót is kijelölhetsz), gépen **Ctrl+kattintás** (Ctrl+húzás = szakasz). A szó helyén szerkeszthető mező
nyílik: írd be az új szöveget → **Enter** / **✓ Kész** (vagy koppints máshová). Üresre törölve = a szakasz áthúzása;
**Eredeti** = visszaállítás, **Mégse** / Esc = elvetés. Visszahallgatás: fent **▶** (a legutóbb érintett mondattól), vagy a
bekezdés elején a zöld **▶ időbélyeg**. Visszavonás: ↶ Vissza. Véglegesítés: a gombot kétszer.
