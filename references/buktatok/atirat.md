# Buktatók: átirat, újrakezdések, kihúzás (1–4. lépés)

- (2026-11-14, MZB_26_11_16, a felhasználó: „nem javítottál ki semmit… ne legyél lusta”) A 11-13-i szabály ellenére ismét
  javítás nélkül töltöttem fel („láthatlan beeldönteni”, „krémszínűz a kóthoz”, „megérdezni”, „összapagolni”). Oka: a lépés
  előtt nem olvastam be ezt a fájlt. Azóta a `szovegjavito.py feltolt` kapuval védett (lásd SKILL.md, Alapszabályok).
  Gyakori minta: a whisper két szót egybe/szét ír fonetikusan („krémszínűz a kóthoz” = krémszínű zakóhoz, „láthatlan
  beeldönteni” = látatlanban eldönteni): az értelmetlen tokensort mindig hangalakra olvasd vissza.

- Whisper-szóidő: a szókezdés néha 1 s-mal korábbi, nulla hosszú szavak is vannak → átfedés + időpont szerinti hozzárendelés.
- (2026-11-07, MZA/MZB_26_11_10) A whisper egy teljes felmondást kihagyott (hangos szakasz, szó nélkül a szavak.json-ban) →
  vágás előtt a megtartott szakaszok KÖRNYÉKÉN is nézd meg az energiát: ha egy kihúzott/átugrott részen hosszabb hangos
  szakasz van, darabos újraátirat (`faster-whisper`, `word_timestamps`); lehet, hogy az a mondat UTOLSÓ felmondása.
- (2026-11-08, STA_26_11_09) A whisper a többször felmondott mondatrészt egyetlen 2–4 s-os „szóba” nyomta, rossz szóidőkkel →
  **2 s-nál hosszabb szónál mindig darabos újraátirat**, és a megtartott szavak idejét a jó (utolsó) felmondásra tedd,
  különben az előző, félbehagyott felmondás hangja kerül a vágásba.
- (2026-11-09, STB_proba) Egy félbehagyott nekifutás és a jó felmondás egy 1,8 s-os szóba került (közte 0,4 s csend) →
  **1,2 s-nál hosszabb szónál is nézd meg az energiát** (az `elokeszit.py` listázza őket); ha csend van benne, darabos
  újraátirat, és a szóidőt a `javitott.json`-ban a jó felmondásra tedd, MIELŐTT a `vagasterv.py` fut.
- (2026-11-09, STB_proba) **Duplázás maradt a kész videóban**: a whisper két rövid újrakezdést egy-egy 1,3–2,3 s-os szóba vont,
  a szegmensenkénti újraátírás sem látta → `rejtett_ismetles.py` a kihúzási javaslat előtt (az `elokeszit.py` futtatja), és
  a megtartott hosszú szavaknál a vágás után is.
- (2026-11-09) A `kihuzas_stat.py` mindig a `STA_TANULSAGOK.md`-be írt → a márka a mappanév előtagjából jön, `--marka` felülírja.
- (2026-11-09, STB_26_11_11) A `rejtett_ismetles.py` egy 3 s-os és egy 3,5 s-os szót „rendben”-nek írt (a szűk újraátírás csak az első felmondást látta), pedig alatta teljes újrakezdés volt → minden ≥ 1,2 s-os szónál nézd meg az energiát (0,1 s RMS): ha a szó KÖZEPÉN csend (< -35 dB) van, darabos újraátirat a csend két oldalán külön; a megtartott szavak idejét a `szavak.json`-ban az utolsó felmondásra tedd.
- (2026-11-09, STB_26_11_11) Két szomszédos `csere` összeakadt, az egyik kiesett → egymás melletti szavakat EGY cserében javíts.
- (2026-11-13, MZA_26_11_19, a felhasználó: „miért nem javítottad? Nagyon sokat kellett belenyúlnom”) 10 javítást hagytam a
  felületre, köztük amit magam is gyanúsnak jelöltem („érdekált” → érdekelt), és amit a `rejtett_ismetles.md` szűk átirata
  már helyesen mutatott („csopatot” → csapatot, „leforgása”). **Feltöltés előtt a megtartott szöveget mondatonként olvasd
  végig magyar nyelvtanra** (rag, egyeztetés, személy: „tettek” → tettünk, „akik” → akiknek, „hogyha nem” → hogy hogyan),
  és minden gyanús szót JAVÍTS `csere`-vel (vesd össze a rejtett_ismetles.md változatával); a felületen csak a ritka
  maradék legyen. Bizonytalant ne a chatben kérdezz: írd be a legvalószínűbbet.

- (2026-11-23, STA_26_11_23, a felhasználó: „az ülök kétszer szerepel, a javítófelületen csak egyszer van”) A „Mert itt [1 s szünet] mert itt ülök” gyors, suttogó újrakezdését a whisper egyetlen 1,44 s-os „tudok” szóba vonta; a `rejtett_ismetles.py` „rendben”-t írt, mert a szűk kivágásban a modell a ráírt kontextus szerint ugyanazt hallotta. Csak a zöngés hangcsomó (energia + periodicitás) KÜLÖN, prompt nélküli átírása mutatta meg („Mert itt lök”). Az első, félbehagyott „Mert itt” bent maradt → „Mert itt, mert itt ülök”. Védelem: (1) hosszú szónál, ha a belsejében csend után új zöngés csomó van, azt külön írd át, prompt nélkül; (2) a `vag.py` után KÖTELEZŐ `szoveg_ellenor.py` (a vágott hang újraátírása, TÖBBLET-et jelez); (3) a felületen a sárga (bizonytalan) szavakat a felhasználó visszahallgatja.
- (2026-11-23, STA_26_11_23, automatizálás) A fenti „ülök” esetre beépítve (STA, `asr_ellenor` kapcsoló): `szotag_ellenor.py` (a szótagszám a magyarban = magánhangzók; a hang zöngés szótagmagjai a felvétel globális arányára normálva: Dórán ×0,81, mert a gyors beszédben összeolvadnak; jelölés TÖBB ≥ ×1,6 és +3, KEVESEBB ≤ ×0,4), `asr_ellenor.py` (a jelöltek külön, prompt nélkül, large-v3 + turbo), `igazit.py` (wav2vec2-hu kényszerített illesztés). Buktató: az `initial_prompt` a rövid kivágásnál a promptot „hallja” vissza (a „Mert itt ülök most előtted.” prompt minden darabra ugyanezt adta) → ellenőrzéshez SOHA ne adj promptot. A HF `snapshot_download` (xet-háttér) itt elakadt 0 bájtnál: a nagy súlyfájlt `curl -L -C -` a /resolve/main/ címről.
- (2026-11-23, MZB_26_11_24) A `dontesek.json` `csere` CSAK azokat a szavakat cseréli, amelyek TELJESEN a [t0, t1]-be esnek
  (start ≥ t0 és end ≤ t1): pontszerű tartomány (t0 = t1 ± 0,01) semmit nem cserél, a túl rövid t1 a szót bent hagyja, a
  túl hosszú a következő szót is lenyeli („kinézni, és és”). A t1 = az utolsó cserélendő szó `end`-je + 0,01.
- (2026-11-23) A letöltött `javitott.json` szerkezete `{"data": {"corrected_words": […]}}`.
- (2026-11-26, INTV_26_11_09, a felhasználó: „a szövegfeliratnál lett valamilyen megoldás beleépítve… miért nem használjuk… több
  sessionben is folyamatosan előforduló hiba”) Az `igazit.py` (kényszerített illesztés) 11-23 óta megvolt, de csak a STA
  `asr_ellenor` kapcsolójához kötve, kézzel futtatandóan, és ezen a gépen a modellje sem volt fent → INTV/MZA/MZB/STB a whisper
  pontatlan mondatkezdő szóidejével ment (holtidős snitkezdet, korai karaoke). Most az `elokeszit.py` minden márkán futtatja
  (`_alap.igazit`), a modell telepítve. Ugyanitt: a felirat-darab nem nyúlhat át vágáson (`_alap.felirat_vagasig`, felirat.py),
  mert pontos idővel a mondatvégi darab a következő snit elejére is átért. Régi videó javításánál a már letöltött
  `javitott.json` whisper-idős: a megtartott mondatkezdő szavak idejét az `igazit.json` (`--proba`) alapján told a
  `szavak_vagott.json`-ban, a hozzájuk kötött díszítések `eltol`-ját ugyanennyivel vissza, majd `reszleges.py` az érintett helyekre.
- (2026-11-26, INTV_26_11_09) A whisper egy TELJES, hangos felmondást kihagyott (a jó tolóajtós snit), és a rosszabb került be;
  a felhasználó vette észre. Most az `elokeszit.py` összefoglalója jelzi: `[!] ÁTIRAT NÉLKÜLI HANGOS SZAKASZ` (≥ 1,2 s beszédhang
  szó nélkül; tesztelve: pontosan a 72,0–75,7 s-ot jelezte, máshol semmit). Ilyenkor darabos újraátírás a szakaszra
  (faster-whisper, word_timestamps), és a `dontesek.json` előtt döntsd el, nem ez-e az utolsó (jó) felmondás.
- (2026-12-05, MZB_26_12_07, a felhasználó: „az energiatérképből meg a szóillesztésből meg kellett volna tudni mondani, hogy ott
  van egy újrakezdés”) Fejfordítás után 1,0 s alatt elhadart „Én is így voltam vele” kimaradt a whisper átiratából; a lefedettség-
  jelzés 1,2 s-tól szólt, így nem jelzett. Én láttam a hangos szakaszt és a darabos átírásban a „voltam vele”-t, mégis a
  kihúzás végét erre tettem, és az ELSŐ felmondás maradt. Most `lefedes_potol.py` (az elokeszit.py futtatja, 0,5 s-tól) magától
  beszúrja; szabály: a kihúzás az előző felmondásra kerül, az utolsó (pótolt) marad.
