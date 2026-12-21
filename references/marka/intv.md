# INTV ág: Minta E (mobilházak), dinamikus vágó

INTV = MINTA Team Kft. (a márka weboldala, Minta város). `markak.json`: `INTV`. A folyamat **a MZA ág** (`mza_mzb.md`): mozgó, kézben
tartott felvétel, vizuális vágójelek (letakarás, elrántás, fejfordítás), ugyanazok az átmenetek, hook-cím a maszkolt alak
mögött/előtt, karaoke, hangeffektek, zoom. Előbb azt olvasd el; itt csak az eltérés áll.

## Eltérések a MZA-től (2026-11-18, a felhasználó)
- **Név:** `INTV_ÉÉ_HH_NN`, ahol **NN a videó sorszáma a hónapon belül**, nem a kirakás napja (INTV_26_11_01 = 2026 november
  első videója). A sorszámot a felhasználó adja vagy a `Kész videók\INTV\` alapján a következő szabad. Kész másolat:
  `<kesz_videok>\INTV\`.
- **Színek** (az `MintaELogo.mp4`-ből): kiemelés/cím/aktív karaoke-szó arany `#2285BB`, sötét felület éjkék `#1C150F`,
  figyelmeztetés piros `#E70001`. A címanimáció is ezekkel megy.
- **Díszítés visszafogottan: videónként MAXIMUM 2 díszítőgrafika** (`diszites.max_videonkent: 2`, a `felirat.py` jelzi a
  túllépést). A MZA 20 s-os referencia-elem szabálya és a 3 s-os „üres snit” figyelmeztetés itt nem él. A ráközelítés
  (zoom) és a hangeffektek a MZA szerint maradnak.
- **Nincs B-roll.**
- **Kártyás díszítés minden videóban, INTV-n belül nem ismétlődhet (2026-11-26, a felhasználó):** előbb `references/marka/intv_kartyak.md`,
  ott tervezéskor foglald le („foglalva”), render után „kész”. A fájl a közös szinkronnal mindhárom gépre eljut.
- **Hang:** klipenkénti hangerő-kiegyenlítés + DeepFilterNet (zaj és visszhang, erős) minden klipen (`markak.json` `hang_klipenkent`, `vag.py`).
- **Zárás:** ahogy a műsorvezető zárja, logó-animáció nincs. A zárás elemei NEM számítanak bele a 2 díszítésbe:
  - ha a CTA „írd kommentbe: <SZÓ>” (ÁR, BEMUTATÓ, HITEL, TELEK, ZAFÍR…): a kimondásnál megjelenik a komment-elem
    (`komment_mezo` vagy `profil_cta`, a kulcsszó nagybetűvel, INTV-színekkel);
  - ha utána a bemutatóhelyre hív („nézd meg a bemutatópontunkon…”): a videó végére kiírjuk a pontos címet:
    **6000 Minta város, Szolnokihegy tanya 69.** / **(ORLEN benzinkút mellett)** (2026-11-18, a felhasználó adta; a
    Strategia/HANDOFF.md „Békéscsabai út” adata ezzel felülírva). Kártyaként, az utolsó szó után is állva maradjon
    olvashatóan (min. ~2,5 s), az arcra nem lóghat.
- **Zene:** a témához illő számot az agent választja (nem kérdés), szín `termeszetes`.

## Tanulságok (dinamikus ág)
- (2026-11-20, INTV_26_11_08 mintahaz, jóváhagyva) **Saját B-roll a házról** (a felhasználó küldi Telegramon, pl. `wcbroll.mp4`): az
  INTV „nincs B-roll” szabálya a Pixabay-re vonatkozik, a saját házfelvétel mehet, ha kéri. Átnevezés a Letöltésekben, hogy később is
  megtalálható legyen: `<ház>_broll_<helyiség>_<mi látszik>.mp4` (pl. `mintahaz_broll_haloszoba_franciaagy_iroasztal.mp4`), másolat a
  videómappa `broll\`-jába. Helyiség-felsorolásnál `dia_koteg` `kaosz` (M08) a felsorolás snittjében, a kimondás sorrendjében.
- (ua.) A 2 díszítés a felhasználó kéréséből: `penz_kuka` (D20, „megy ki a kukába”) + `dia_koteg`; a zárás komment-eleme külön
  (a `felirat.py` TÚL SŰRŰ jelzése a zárás miatt várható, elfogadott). Ha a CTA „kommentben küldjük a pontos címet”, a
  bemutatópont címét NEM írjuk ki (elvenné a komment okát).
- (ua.) Zene: Quick Cut Hype Loop (Pixabay); a Kozyie hiphop nem INTV-háttérzene. Cím: `betu_mix` + `kiemeles: arany`.
- (2026-11-26, INTV_26_11_11, a felhasználó) **Házbejárásnál, ahol a beszélő MUTATJA a helyiséget, nem kell B-roll-kártya** („úgy túl sok”):
  a nappalinál, vendégszobánál, mosókonyhánál semmi; csak ahol a helyiség NEM látszik a felvételen (itt: a külön WC a
  fürdőnél), ott jöhet, és akkor is KICSIBEN (`felso_pip` `allo`, `szeles` .27). Dinamikus vágásra (±0,6 s) B-roll nem kerülhet.
  A B-rollok a Letöltésekben (`mintahaz_broll_<helyiség>_<mi látszik>.mp4`), két párhuzamos videóban ne legyen egyforma a kezelésük.
- (ua.) Két félben érkezett nyers: a Samsung-fájlnév (ÉÉÉÉHHNN_ÓÓPPMM) a felvétel kezdete → sorrend; eltérő fps esetén közös 30 fps-re kódolva fűzd (`buktatok/vagas.md`).
- (2026-11-26, INTV_26_11_10, a felhasználó: „minden műszaki résznél rajzolt díszítés”, „kártyás díszítés, ami márkán belül nem ismétlődhet”)
  A dinamikus ágon is TARTALOMVEZÉRELT díszítés ment (`"utomunka": true`), 11 rajz + 1 kártya (`rajz_intv`, `elemek_intv2.py`: vese,
  tel_haz, haz_metszet, szig_osszevetes, europa, helyszin, tippek, elrendezes, termekkartya). Kártya: `intv_kartyak.md`.
- (ua., a felhasználó: „a repülőteres, ORLEN-kutas ábra legyen normálisan megrajzolva… olyan tábla, mint Magyarországon”) Valós
  helyre utaló jelnél a VALÓDI KRESZ-táblát rajzold, ne doodle-t: F-020 repülőtér (kék négyzet, fehér belső mező, fekete
  felülnézetes gép, orra balra fölfelé 45°), F-004 üzemanyagtöltő állomás (ugyanaz, fekete benzinkútoszlop kijelzővel, jobbra
  tömlő + pisztoly). Forrás: Wikimedia Commons „Hungary road sign F-0xx”. `rajz_intv` `tema: "helyszin"`.
- (ua., 2. kör, a felhasználó: „képet nem lehet kimerevíteni”) **KIMEREVÍTÉS TILOS** (az első körben a címkártya miatt a végére
  2,4–3 s kimerevített kép került: elutasítva). A bemutatópont címe (`helyiseg_nev` `doboz`) a MOZGÓ képen áll: a város
  szavától („helyben”) a videó végéig (≥ 3,5 s, 9 szó), `mod: "sima"`, `y` .74 (a mellkas előtt; a vizsgáló a kezet és a
  mikrofont arcnak méri, „az arcra lóg” itt állóképpel ellenőrizve elfogadható), a KRESZ-táblás helyszínrajz közben fent, a fej
  fölött (`rajz_intv` `helyszin`, sima, alap hely). Keretes módba NE kerüljön egyik sem (a kettő egymásra csúszott, a keret
  ki-be kapcsolt). Kapu: az `av_ellenor` hibát ad, ha a `vagott.mp4` hosszabb a vágástervnél.
- (ua.) Félközeli, ülő/álló beltéri beállításon a házrajzok (`haz`, `tel_haz`) a fej fölé: `mod: "sima"`, `x` .5, `y` .2,
  `meret` .72 (a vizsgáló alapból a törzsre tette őket, zsúfolt lett). Vese-rajz: vékony, kisebb X, hogy az „ELADÓ” olvasható
  maradjon; kártyaszalagon az ékezet is a szalagon legyen (magas szalag).
- (ua., a felhasználó: „az első fejfordításos vágásnál 1-2 képkockával hamarabb”) Ha a visszafordulás elején nincs mérhető arc,
  a becsült 45° még késő: a klip 2 kockával az első mért arc ELŐTT induljon (a `vagasterv.py` 1 kockát ad: ellenőrizd a
  kontaktlapon, és ha a fordulásból kevés látszik, told még 1–2 kockával előbbre).
- (ua., a felhasználó: „felhangosított videómontázs… a montázsnál ne legyenek duplázások, ugyanaz a videó egymás mellett
  ne legyen kétszer… teljes képernyőnél punch-out felirat”) `mozaik_montazs.py`: fázisonkénti kiosztás (`--teljes`,
  `--ketto`, `--negy`, `--kilenc`, egy képen minden klip egyszer, a szkript ellenőrzi), a hasonló helyiségek (fürdő,
  mosókonyha, WC) `--csoport`-tal nem lehetnek szomszédok, a teljes képes részeken és a záró nagyításon punch-out helyiségnév
  (`--nevek`; krém Anton, éjkék körvonal, rugós kiugrás, arany alávonás; NEM a 09-es arany lapos szobanév). Zene alatta:
  `zene_illeszt.py <mappa> <zene> --bpm-montazs <BPM>` → `hang.py --zene-kezdet … --zene-emel a-b:18`.
- (ua.) Ismétlés MÁSIK session videójával: a párhuzamosan készülő INTV-videó (`_diszites_naplo.json`) rajzai is számítanak
  (arcedula, alaprajz → `tippek`, `elrendezes`). Zene: mindkét párhuzamos videó más számot kapjon.

- (2026-11-26, INTV_26_11_09, mintahaz Premium, a felhasználó kérése) **Szobafelsorolás üres képen** (letakart kamera): `szoba_broll`
  (M09) szobánként, teljes képen, egyenes vágással, a tetején punch-out szobanév (éjkék lap arany szegéllyel, a betűkben a B-roll).
  A váltások a kimondott szóhoz legközelebbi zenei FÉLÜTEMRE kerülnek: ütemrács a zenéből (onset + autokorreláció), a
  `--zene-kezdet` úgy választva, hogy a szóidők és a félütemek eltérése minimális legyen (inkább a szó előtt váltson); a
  0,4 s-nál rövidebb szobát told egy félütemmel később. Karaoke a szakaszon nincs (a szobanév helyettesíti). A
  `VÁGÁSRA CSÚSZIK` jelzés itt elfogadott: a B-roll maga a kemény vágás.
- (ua.) **Műszaki tartalom = rajz** (a felhasználó: minden műszaki infó rajzot kap; a 2-es korlát helyett `"utomunka": true`):
  új `rajz_fent` témák `szallitas` (utánfutós ház, áthúzott betonalap) és `toloajto` (háromtagú tolóajtó, nap). Rejtett ár:
  `arcedula` „? FT” az „árát is felfedem”-nél, a végén ugyanaz az árcédula a valódi árral.
- (ua.) Cím: `betu_mix` mellett az `elott` `*csillagos*` szava SZÓ SZERINT, csillagokkal jelent meg → betu_mix-nél az
  `elott`-ba ne tegyél csillagot (a keverés úgyis két betűt ad). Render után MINDIG nézd meg a 0. (borító) kockát.
- (ua.) Erőforrás: a `felirat.py` 1. menete (üres gyorsítótár) a fő folyamatban ~0,16 GB/vágott s-ot eszik (49,7 s → 7,9 GB),
  9 szálon mind a 9 rész ArrayMemoryError-ral bukott → az `eroforras.py` (config `"eroforras": "auto"`) ezt már számolja,
  render előtt leállítja a WSL-t. `--szalak` kézzel csak indokkal.
- (ua.) A `vagasterv.py` a visszaszámlálás utáni szakaszt a letakarás VÉGÉRE tette (a „3, 2, 1” hangja bent maradt) → a
  `vagas.json` előtt nézd meg, hogy az első megtartott szó előtt nincs-e áthúzott szó a szakaszon belül (allapot.py szoveg).

- (2026-11-26, INTV_26_11_12 mintahaz „a házat is viheted”, jóváhagyva) **Két részletben, eltérő fps-sel (60 + 30) jött a nyers:**
  összefűzés `fps=30` + concat szűrővel, a hang `apad=whole_dur=<1. rész kockaszáma/30>`-val. A pontos CFR-forráson a
  `vag_felkocka` 1 kockát csúsztatott (minden szakasz -33 ms) → `vagas.json` `"felkocka": false` (videónkénti kapcsoló).
- (ua.) **Ház „kiemelkedik” Dóri mögül** (a felhasználó ötlete, jóváhagyva): beégetett kompozit a `vagott.mp4`-be a díszítés ELŐTT
  (`INTV_26_11_12\_haz\lepes1_plate.py` + `lepes1b_plate.py` + `lepes2_anim.py`, újrahasznosítható): ház-maszk poligon + GrabCut, ház nélküli
  háttér (ég inpaint, horizont-sáv), ORB-követés a kockákra, a ház a talajvonal alól ease-back mozgással emelkedik, sűrű porfelhő
  takarja a pótolt hátteret, Dóri RVM-mel elé. A ház-textúrából Dórit ki kell festeni (különben átlendüléskor dupla fej).
  Hang: `diszites.json` `"extra_hangok"` (mély suhanás indulásra, tompa dobbanás a helyére ülésre). A `vag.py` újrafuttatása
  felülírja: előtte töröld a `vagott_eredeti.mp4`-et, utána `lepes2_anim.py --ir`.
- (ua., a felhasználó a látványterven) **Műszaki rajzok:** „nincs alatta épített alap” → NEM kell rajz. A daru legyen
  részletes (rácsos torony, fülke, rácsos gém, ellensúly, kikötés, macska, horog, hevederek) — `rajz_fent` `vontatas` 2. változat.
  A közmű-bekötés vonalas ikonokkal nem volt felismerhető → kitöltött színes jelvények (kék csepp, sárga villám, barna cső) +
  felirat + vastag színes vezeték egy arany dobozba a ház alatt (`kozmu`). Tévé: kitöltve, a képernyőn amerikai zászló (`tv_haz`).
  Általános: INTV-n a rajz legyen KITÖLTÖTT és felismerhető, ne vékony vonalas ikon.
- (ua.) Kamera-átforgatásnál (ég/föld) a fej-detektor hamis arc-dobozt adott (y 0–0,5), és a vizsgáló minden rajzot Dórira tolt →
  `"fix_hely": true` (kézi hely, állóképen ellenőrizve).
- (ua.) A `vagasterv.py` a letakarás utáni klipet a LEGELSŐ letakart kockánál kezdte, így a letakart „3, 2, 1” (2,9 s) bent maradt →
  letakarás után a klip az UTOLSÓ letakart kockánál kezdődjön; ellenőrizd a vágott szóidőkön, hogy a klip eleje és az első szó
  között nincs-e hosszú rés.

- (2026-11-26, INTV_26_11_09, jóváhagyva) **A felhasználó INTV dinamikus kérései, amik alapból járnak:** természetes szín;
  „hangulatos, stimmelő” zene az agent választásával (itt: jonasblakewood „Pop Upbeat”, Pixabay; az előző videó zenéje nem
  ismétlődik), a zene indítása úgy, hogy a felsorolás váltásai ütemre essenek; minden műszaki adathoz rajz; üres képű
  felsoroláshoz `szoba_broll` (punch-out szobanév, karaoke nélkül, a beszéd hangja marad); ár előtti kérdés („megvan már a
  tipp?”) után a SZÜNET bent marad, alatta `dobpergés_tadaa`, a ta-ütés az ár első hangjára; kihagyott jó felmondást
  (amit a whisper nem írt át: hangos szakasz szöveg nélkül) mindig keress meg (energiaprofil), mielőtt a rosszabb
  felmondást használod.
- (ua.) Javítókörök tanulsága: 3 körre volt szükség, mert (1) a vágásjel-kaput szöveggel megkerültem, (2) a whisper
  szóidejéből vágtam, (3) a tervlapot nem vártam meg. Mindhárom ma kapu (vagas_ellenor relatív + nyers-oldali + holtidő,
  igazit.py mindenhol, latvanyterv-kapu); lásd buktatok/vagas.md, buktatok/atirat.md.
- (2026-11-26, INTV_26_11_14, mintahaz „15 → 13 ház”, jóváhagyva, a felhasználó) **Történetmesélő „elrontott” felvétel BENT marad:** ha a
  felmondást valami megszakítja (itt: felhívják telefonon), és a következő felmondásban már más a helyzet (15 helyett 13 ház),
  az a poén, nem hiba: a megszakított felmondás, a hívás, a csend és a „Na, újra” is bent marad, csak a 3-2-1 esik ki (a
  `vagas.json`-ban egy szakasz, a végén `"jel_ok": true`, mert jel nélkül vág a 3-2-1 elé; a holtidő-kapu miatt a „Na, újra”
  utáni csendből ~1 s lejött). Kérdezz rá, ha a kihúzási javaslatban egy félbeszakadt felmondás mögött történés van.
- (ua.) **A geg kiemelése:** a csörgéshez telefoncsörgés (`02_ui_app/telefoncsorges_02_rovid.wav`, 2,2 s, a felvételen a telefon
  néma volt) + ráközelítés a TELEFONRA (`punch_in` `"kozep": [x, y]`), a hívás alatt a fő zene némítva (`hang.py --zene-emel
  a-b:-60`), alatta liftzene (`10_hatter_hangulat/varakozo_zene_01.wav`, `extra_hangok`), unott arcra `punch_in`; a változott
  számra lapozó kijelző (`timer` `"szam": true`, 15 → 13, „KÉSZLETEN” → „MÁR CSAK”); „elvigyék” → `rajz_fent` `elkelt_haz`.
- (ua., a felhasználó: „közelebbi képet az mintahaz-ról”) A ház-rajz a VALÓDI mintahaz-ot kövesse (a márka weboldala fotói, mentve:
  `INTV_26_11_14/ref_mintahaz/`): hosszú, földszintes, lapos sötét fémtető, vízszintes deszkás barna homlokzat, fekete spaletták,
  középen üveg tolóajtó, fali lámpák, faterasz — kitöltve (`elkelt_haz`), nem vonalas doodle. Fej fölött kézi hely
  (`fix_hely`, `y` .14, `meret` .6), a kerekek ne érjenek a hajhoz (állóképen a legközelebbi kockán ellenőrizd).
## Indulási kérdések
Csak a hónapon belüli sorszám, ha nem derül ki. Szövegek tényei: `~\Videos\INTV Team\Strategia\HANDOFF.md`.

---
# INTV UTÓMUNKA-ÁG (2026-11-18, a felhasználó): a videó MÁR VÁGVA érkezik, minden más a mi dolgunk
Mikor: a kérésben „utómunka”, „csak utómunka”, „már vágott”, vagy a felhasználó azt mondja, a vágást ne csináld. A nyers
fájl a Letöltésekben jellemzően már a végleges néven jön (pl. `INTV_26_11_02.mp4`): ezt a nevet tartsd meg, ne kérdezd.
Minden, ami fent az INTV-ra és a `mza_mzb.md`-ben áll, ÉRVÉNYES, ezekkel az eltérésekkel:

**Vágás: SEMMI.** Nem húzunk ki szót, nem rövidítünk, nem teszünk át, nem vágunk ki szünetet. A videó hossza a beérkezővel egyezik.

## Lépések (a fenti SKILL-tábla sorrendjében, ami más:)
1. `elokeszit.py <nyers.mp4> --nev <NÉV> --statikus` (a `--statikus` itt csak a képi vágójelek elemzését hagyja ki, mert nem kell).
2. Átirat-javítás + **Jóváhagyás 1 (szövegjavító) MARAD**: a `dontesek.json` `"kihuz": []` (üres), csak `csere`/`rendben`,
   bekezdések, `"atolvasva": true`; a felület csak a FELIRAT szövegét javítja. Ha a felhasználó mégis áthúz valamit, az
   csak a feliratból marad ki, a videóból nem.
3. `vagasterv.py <mappa> --utomunka` → a meglévő vágásokat jelenetváltásból szegmensekre bontja (hézag nélkül, a teljes
   videó). Minden határt nézz meg kockalapon (`kockalap.py nyers.mp4 x.jpg` a határ −0,07 / +0,03 s-ánál): a hamisat (kézmozdulat,
   ugyanaz a beállítás) töröld úgy, hogy a két szomszédos szegmenst összevonod; az átsöprés (falon átsétálás) nem vágás.
   Nézd meg a határok közötti hosszú szakaszokat is (0,6 s-onként), hogy nem maradt-e ki vágás. Utána mentsd `vagas.json`
   néven, majd `vag.py <mappa>`: ez adja a hangjavítást (klipenkénti hangerő-kiegyenlítés + **DeepFilterNet**, a
   `<modellek>\deepfilter\deep-filter.exe`, zaj + visszhang, erős) és a `szavak_vagott.json`-t. Az av_ellenor itt is kötelező.
4. Cím, karaoke, díszítés, szín (`termeszetes`), effektek, zene, keverés, előnézet, jóváhagyások, Kész videók másolat,
   takarítás: **pontosan a normál INTV/MZA menet szerint.** A hook-cím az elejére megy, ahová a legjobban illik (nem kérdés).

## Díszítés az utómunka-ágon: TARTALOMVEZÉRELT (a 2-es darabkorlát itt NEM él)
`diszites.json` → `"beallitas": {"marka": "INTV", "utomunka": true, …}` (ezzel a `felirat.py` nem számolja a 2-es korlátot).
- **Minden magyarázott műszaki rész kap díszítést** (pl. „3 rétegű nyílászáró”, „20 centi szigetelés”, alapterület, energia,
  szerkezet, anyag): animált, rajzos elem, amely hang nélkül is megérteti és **megjegyezteti** az állítást (pl. az ablak
  keresztmetszete 3 üvegréteggel egymás után beúszva; a fal metszete, amelyben a 20 cm-es szigetelés „kitöltődik” és
  mérőnyíl mutatja a 20 cm-t). A számot a rajz és egy rövid felirat együtt adja. A rajz a helyén készül
  (`elemek_rajz2.py`, új téma, ha nincs), nem szövegkártya.
- **Helyiségek felsorolása** (nappali, háló, fürdő, konyha, gardrób…): NEM kell hozzá narráció/magyarázó grafika, hanem
  minden helyiség neve **más-más betűtípussal** kiírva, a kimondás pillanatában, egymás után beúszva (betűk:
  `scripts/betuk`: Anton, BebasNeue, Caveat, JosefinSans, Montserrat, PlayfairDisplay-Italic; INTV-színek: arany #2285BB,
  fehér, krém). Az arcra nem lóghat, a vágások körüli 0,6 s szabad.
- Ezen felül a MZA-szabályok szerint: rajzkeresés kötelező, ráközelítés, hangeffektek. A zárás (komment-elem, bemutatópont
  címe) a fenti INTV-zárás szerint.
- Videónként egyedi kérés (a felhasználó adja): az mindig előbbre való ennél a listánál.

## Tanulságok
Az utómunka-ág tanulságai ide kerülnek (dátum + videó), párhuzamos sessionöknél mindegyik ide írja, a végén összefésüljük.
- (2026-11-18, INTV_26_11_03, a felhasználó) **Nem-helyiség felsorolás** (terasz, jakuzzi, szauna, extrák): NEM kiírt szavak,
  hanem egymás mellett kirajzolódó IKONOK, szöveg nélkül, mindegyik a saját szavánál (`rajz` + `tema: ikonsor`,
  `ikonok: [terasz, jakuzzi, szauna]`, `kesleltet`), a karaoke közben elengedve (`kiirja`). Hiányzó ikont rajzolj meg
  (`diszitok.py` ikonsor-ág). A helyiségnevek (más-más betűvel) maradnak.
- (2026-11-18, INTV_26_11_03) A hook-cím csak azt írja ki, ami már elhangzott (`lepesek/3_felirat_cim.md`).
- (2026-11-18, INTV_26_11_02) A jelenetváltás-keresés 0,25-ös küszöbbel 3 valódi vágást kihagyott (köztük egy 0,5 s-os klipet),
  és egy kézmozdulatot vágásnak nézett → alap küszöb 0,12, min. 0,2 s; minden határt és a hosszú szakaszokat kockalapon nézd át.
- (2026-11-18, INTV_26_11_02) A szegmensenként darabolt kép 3 klipnél 1 kockát csúszott (az előző snitt utolsó kockája bevillant
  volna, az av_ellenor HIBA-t adott) → utómunka módban (`vagas.json` `"utomunka": true`) a vag.py a képet egyben viszi át, csak
  a hangot dolgozza klipenként. Utána az av_ellenor 0 hibát mutatott.
- (2026-11-18, INTV_26_11_02) Új elemek ehhez az ághoz: `rajz_fent` `tema: "fal_ablak"` (20 cm szigetelés + 3 rétegű üveg
  metszetben, `szig_ido`, `ablak_ido`, `meret` 1,25), `helyiseg_nev` (T13: név más-más betűvel, `alsor`, `doboz` = címkártya
  a bemutatópont címéhez). A helyiségnév a SAJÁT snittjén belül marad (a szoba képe alatt jelenik meg, a következő vágás
  előtt eltűnik): nem lóg át vágáson, de a ±0,6 s-on belül kezdődhet (a szoba snittje gyakran csak ~1 s), ezt a felirat.py
  `VÁGÁSRA CSÚSZIK` sora jelzi, a helyiségneveknél ez elfogadott. Szoba neve a KÉPHEZ időzítve, nem a kimondáshoz, ha a kettő eltér.
- (2026-11-18, INTV_26_11_02) A mögöttes hook-cím egy olyan snittre került, ahol a beszélő a kép SZÉLÉN állt: a sor vége mögé
  esett, „HELYETT” helyett „HELYET” látszott → a címet olyan snittre tedd, ahol az alak középen áll (itt a 2. snitt, ahol a
  fájdalompont, „50 millió hitel?” el is hangzik); ez lesz a borítókocka is.
- (2026-11-18, INTV_26_11_02) Közeli, ülő beállításon a `fal_ablak` keretes módban (K04) apró lett és levágódott → `mod: "sima"`,
  `x` .5, `y` .665, `meret` 1,0, `kiirja: true` (a karaoke elenged): a mellkas előtt, az áll alatt, jól olvasható. Állóképen
  ellenőrizd, az „arcra lóg” figyelmeztetést a kockalap dönti el.
- (2026-11-18, INTV_26_11_02) Rajz-arány: a helyiségnevek szövegesek (a felhasználó kérése), ezért a 40%-os rajz-arány jelzés itt
  várható; nem kell rajzzal kiváltani őket.
- (2026-11-18) Több utómunka-session fut egyszerre ugyanazon a gépen → a render/RVM 3–4× lassabb, szabad RAM ~2 GB: `--szalak 2`.
  A WSL-zárat (`_wsl_or\<név>.lock`) render előtt tedd le, után csak a sajátodat töröld.
- (2026-11-18, INTV_26_11_04, a felhasználó: „az elején a teljes kopogás le lett vágva… arra szükségünk lenne”) A DeepFilterNet
  a beszéd nélküli, történetmesélő zajt (kopogás az ajtón) is kiszűrte (-10 dB → -60 dB). Utómunkán a beszéd nélküli,
  hangeffektes snittet (kopogás, ajtócsapás, csengő) a szűrés után energián mérd (nyers vs. vagott, 0,1 s RMS), és ha a
  hang eltűnt, a `vagott.mp4` hangját ott cseréld a nyers szűretlenre (kép és mtime marad; mentés `_v1\`).
- (ua.) Cím: a felhasználó a rövidebbet kérte: mögött „29 ÉVESEN MÉG”, a kiemelt szó („anyukádéknál?”) UGYANABBAN a
  stílusban a szereplő ELŐTT (`cim.json` `"elott_betu": "kiemelt"`); a „Fél év múlva saját ház” felesleges, mert a videó
  megmutatja. Utómunkán a cím ne meséljen előre. Beégetett, felirat nélküli kártya előtt a cím `"vege_ido"`-vel tűnjön el.
- (2026-11-18, INTV_26_11_02 javítókör) Párbeszédes nyitásnál a cím SNITTENKÉNT: az 1. snittben a szó szerint elhangzó kérdés
  („Te mégis / mi a jó Isten csinálsz?”), a fő cím („50 millió hitel? / Feleannyiból megvan!”) csak abban a snittben, ahol a
  szereplő mondja. `cim.json` képernyőnként `"t0_ido"` (pontosan a vágásnál indul) + `"vege_ido"` (a vágás előtt tűnik el);
  ha a szélen álló alak takarja a mögöttes szöveget: rövidebb mögöttes rész + `"x"` (pl. 0,42).
- (ua.) Kétfázisú rajz (fal_ablak): a második fázis legyen kint legalább 1,2 s-ig a vágás előtti 0,6 s-os határig; ha a
  kimondás túl közel van a vágáshoz, a 2. fázis induljon előbb (itt 1,8 s-nál, a „szigetelés” alatt), ne a kimondott szónál.
- (ua.) Ha a nyers felvétel az utolsó szó közepén ér véget (a hang az utolsó mintáig teljes erővel szól), az nem javítható
  vissza: 70 ms-os hang-kiúsztatás + 0,7 s kimerevített utolsó kocka (`tpad=stop_mode=clone`), hogy ne csapódjon le.
  (2026-11-26 óta a felhasználó szabálya: kimerevített kép NEM lehet, csak mozgó; itt is csak a hang-kiúsztatás marad, a kép
  az utolsó valódi kockánál ér véget.)

---
# INTV INTERJÚ-ÁG (2026-11-18, a felhasználó; első videó: INTV_26_11_05, jóváhagyva)
Mikor: a kérésben „interjú”, „kérdés-válasz”, ügyfél-/háztulajdonos-ajánlás, ahol a felhasználó a kamera mögül kérdez, a
szereplők (pl. új háztulajdonosok) felváltva válaszolnak. Általában videótervet is ad (kérdések + kb. a válaszok szövege): ez a
kihúzás alapja, de a felvétel szövege eltérhet. Minden, ami fent az INTV-ra és a `mza_mzb.md`-ben áll, ÉRVÉNYES, ezekkel az eltérésekkel:

## Szerkezet (a felhasználó döntései, 2026-11-18)
1. **Nyitó idézet (hook, ~2 s):** a válaszok legütősebb, önmagában érthető mondata (INTV_26_11_05: „valószínűleg itt helyben
   kardunkba dőltünk volna”), a `vagas.json` ELSŐ szegmense; később a helyén újra elhangzik. Hook-cím (`cim.json`) NINCS.
2. **Kérdéskártya** minden kérdés előtt: teljes képes, INTV-színű (éjkék, arany kiemelés), a kérdést **Remy** mondja ki (+45%),
   a szavak a kimondáskor úsznak be: `scripts/interju_kartya.py <mappa>` (bemenet `kerdesek_be.json`, lásd a fejlécét).
   A felhasználó saját kérdező hangja a felvételről KIMARAD (kihúzás, `ok`: „a kérdező kérdései: Remy mondja ki”).
   Márkanév fonetikusan a `kimond` mezőben („Emhauz Tím”), a kiírt és kimondott szöveg szószáma egyezzen.
3. **Válaszok** a kérdés után, beszélőnként; az újrafelmondásokból az utolsó; a kamera nem mozog → a beszélőváltás kemény vágás,
   a `vagas.json`-ban `"jel_ok": true` (a kontaktlapot megnézve). Előkészítő beszéd, megbeszélés, üres kép a végén: ki.
4. **Névkártya** (`nevkartya` elem) a szereplő ELSŐ megszólalásakor: kicsi, a jobb felső sarokban, a jobb szélhez zárva
   (a felhasználó: „föntre a felső sarokba, egyik oldalra zárva”), név + „ÚJ ZAFÍR- / TULAJDONOS” (egy névhez egyes szám; a
   felhasználó választható opciói: új Hive / Zafír / Zafír Plus tulajdonos — az agent választ, a videóban elhangzott házat).
   A fej fölött nem fér el (ott ~6% marad): a fej melletti sarok. A karaokénál kisebb lehet (kifejezett kérés).
5. Díszítés: **tartalomvezérelt** (mint az utómunka-ágon, `"utomunka": true` a 2-es korlát kikapcsolásához), minden konkrétumhoz
   rajz (hely, ár, idő, felsorolás), a 0,6 s-os vágásszabállyal; a zárás (komment-elem) a fenti INTV-zárás szerint.
6. Zene: vidám, meleg (INTV_26_11_05: jonasblakewood „Pop Upbeat”), az agent választja.

## Lépések (a SKILL-tábla sorrendjében, ami más)
- `elokeszit.py` normálisan (mozgó). A `dontesek.json` kihúzásai: minden, ami nem válasz; a kérdező hangja is.
- A szövegjavító (Jóváhagyás 1) után: `interju_kartya.py <mappa>` → `vagas.json`: hook, kártya1, válaszok, kártya2, válaszok…
  (a kártya-szegmens `forras` = a kártya mp4 abszolút útja, `be` 0, `ki` a kiírt hossz).
- **A vag.py a szót csak EGYSZER rendeli hozzá:** a hookban megismételt mondat szavai a későbbi helyükről kimaradnak a
  feliratból → a `vag.py` után másold vissza őket a `szavak_vagott.json`-ba a későbbi szegmens idejére (eltolás = a szegmens
  vágott kezdete + (forrásidő − a szegmens forráskezdete)), `seg` = a későbbi szegmens.

## Tanulságok
- (2026-11-18, INTV_26_11_05) A kézfogás-rajz (rajz_fent `kezfogas`) állóképen nem volt felismerhető (szemnek/halnak látszott)
  → profizmushoz/minőséghöz `csillagok` (5 arany csillag egymás után). A `kezfogas` a kódban marad, de ne használd.
- (INTV_26_11_05) A homokórát a felhasználó „elnagyoltnak” találta → kidolgozott változat (kupak, oszlopok, íves búra, homorú
  homokfelszín, árnyékolt kupac, peregő szemcsék, átfordulás). Rajznál a sok ponton „boil”-olt vonal töredezett, repedésnek
  hat: hosszú íves vonalhoz kevés pont (25 px-enként), csillanás kontúr nélkül.
- (INTV_26_11_05) A WSL-őr indításakor a régi példány épp kilépett („nincs több zár”), az új „már fut” miatt kilépett → indítás
  után nézd meg a `naplo.txt`-t és a `vmmemWSL` folyamatot; ha még fut, indítsd újra az őrt.
- (2026-11-18, INTV_26_11_06, a felhasználó: „nem kell a caption oda, ahol a díszítés is kimondja ugyanazt, négyzetméter,
  helyiségnevek stb.”) A `kiirja` csak a díszítés idejének több mint felét lefedő karaoke-darabot rejtette, a félig átfedő
  („NÉGYZETMÉTER,”, „NAPPALI, WC,”) bent maradt → új param `"karaoke_ki": true` (felirat.py): MINDEN átfedő darab rejtett.
  Utómunkán minden szöveget/számot kiíró díszítésre (nagy_szam, helyiseg_nev, falmetszet, ikonsor, komment_mezo) tedd rá.
- (ua.) Új rajzok: `rajz_fent` `tema: "agy_befer"` (felülnézetes kis szoba, az ágy becsúszik, arany pipa; „befér az ágyad”),
  ikonsor-ikonok `agy`, `kanape`. A `fal_ablak` csak fallal: `ablak_ido: 99`, `x: .70` (a fal a kép közepére kerül),
  `szig_felirat` szabadon (pl. „15 CM / KŐZETGYAPOT”). A felhasználó a WSL-t render közben kérte futva hagyni: ilyenkor nincs
  zár/őr/taskkill (egyszeri kérés, a szabály marad).

---
# INTV STATIKUS-ÁG (2026-11-18, a felhasználó; első videó: INTV_26_11_07, karácsonyi)
Mikor: a kérésben „statikus”, vagy a nyers felvétel egy beállításos, állványos (ülő/álló, nem mozog a kamera, nincs
letakarás/elrántás). **A VÁGÁS = a STA/Dóra statikus ág** (`sta.md`): szövegre vágunk, szerkesztői kihúzás (ismétlés jelentés
szinten, újrakezdés, töltelék, kitérő), 0,40 s fölötti szünetek ki, `vagasterv.py <mappa> --statikus`, utána
`ugras_zoom.py <mappa> --beir` (vegyes punch-in a képkivágás szerint). Előbb a `sta.md` „Kihúzás” és „Vágás” fejezetét olvasd el.
Minden más az INTV szerint (fent + `mza_mzb.md`), ezekkel:
- `elokeszit.py <nyers.mp4> --nev <NÉV> --statikus` (nincs képi vágójel-elemzés).
- **Hook-cím VAN**, INTV-módra (`cim.json`, a maszkolt alak mögött/előtt, csak a már elhangzottat írja ki). Ebben eltér Dórától.
- **Karaoke az INTV-é** (arany #2285BB aktív szó, doboz nélkül), nem Dóra bordó doboza. Arcra soha.
- **Díszítés: TARTALOMVEZÉRELT** (mint az utómunka-ágon: `"utomunka": true` a `diszites.json` beállításában, a 2-es korlát
  nem él), minden konkrétum rajzot kap, `karaoke_ki` a szöveget kiíró elemeken; a hosszú snitet díszítés + punch-in tölti.
  Nincs B-roll. Zárás: INTV-zárás (komment-elem, bemutatópont címe).
- **Ünnepi/tematikus videó** (pl. karácsony, a felhasználó adja meg): a tartalmi elemek mellé visszafogott tematikus
  motívumok (hópehely, csillag, csillogás) az INTV aranyával, az arcra nem lógnak, a vágások körüli 0,6 s szabad.
- **Zene:** a témához illő, a leírásban szerzőmegjelölést NEM igénylő szám (Pixabay-licenc vagy CC0; CC-BY nem jó).
  Karácsonyi videóhoz: meleg, csilingelő (a felhasználó választása, 2026-11-18). Szín: `termeszetes`.
- Kihúzási napló: a `sta.md` szerinti `kihuzas_stat.py` → `<munkamappa>\INTV_TANULSAGOK.md` (nem a Dóráé).

## Tanulságok
Az INTV statikus-ág tanulságai ide (dátum + videó).
- (2026-11-18, INTV_26_11_06, a felhasználó: „az első mondat baromi halk a többihez képest, és a többiben is van eltérés”)
  A klipenkénti hangerő-kiegyenlítés egy klipen belül két beszélőt átlagolt (Dóra halk mondata + Tibor hangos „Ne aggódj”),
  az első mondat 7 dB-lel halkabb maradt. Utómunkán a vag.py UTÁN mérd mondatonként (szegmensek.json, 50 ms RMS felső fele),
  és ha > 2 dB a szórás: mondatonkénti erősítés -15,5 dB-re (lineáris átmenet a szünetekben, -4,5 dB fejtér, FLOAT wav),
  a vagott.mp4 hangját cserélve (mtime marad, mentés `_v2\`). Eredmény: minden mondat ±1 dB.
- (ua.) Termék-/házneve erős kiemelése: a hook-cím 2. képernyője a videó KÖZEPÉN (`cim.json` képernyő `"kozbenso": true`,
  `"vege_ido"` kötelező; `mogott: "Baby"`, `elott: "Zafír!"`): csak a saját idejére veszi el a karaokét. A felhasználó
  „baromira kiemelve”-t kért; az óriásszó (T02) és a blokkcímke (T08) ehhez gyenge volt.
- (ua.) Zeneválasztásnál a felhasználó 3 jelöltből választott: Soundrider „Upbeat Corporate” (CC BY, leírásba kell a sor).
- (2026-11-18, INTV_26_11_07) Statikus, egyforma kockáknál az `av_ellenor` egy szakaszon +33 ms képcsúszást mért (a vágás a
  forrás egy szabálytalan kockaidejére esett: 57,037 → 57,068) → a szakasz `be`-jét 1–2 kockával arrébb tettem, utána 0 hiba.
- (INTV_26_11_07) Jobb oldalon ülő beszélőnél a kétsoros mögöttes cím második sora a fej mögé esett („ünne…eket”) → a mögé
  EGY szó (Anton, egy sor, a fej fölött), a többi elhangzott rész előtte (`elott`).
- (INTV_26_11_07) Új `rajz_fent` témák: `kovetok` (felpörgő követőszám + fejek, `szam`, `cimke`), `ajandek` (kinyíló doboz,
  csillagok/hópelyhek), és `hopehely: true` bármely témára (ünnepi motívum). Karácsonyi zene: Openverse CC0 (zenedobozos
  jelöltek, `zene_jeloltek\`), a felhasználó választ.
- (2026-11-18, INTV_26_11_06, 3. kör, a felhasználó: „a zajszűrés elhomályosította a hangot, nem hallható a szöveg”) A DeepFilterNet
  (erős) a halk, kinti női mondatban a 3–10 kHz-et 8–9 dB-lel vágta (mássalhangzók), pedig a klip tiszta volt (SNR 58). A vag.py
  után mérd szakaszonként a nyers vs. szűrt 3–10 kHz arányt; ahol > 3 dB a veszteség, ott a szűrt helyett a nyersből
  `highpass=f=90,afftdn=nr=8:nf=-50,equalizer=f=4500:t=q:w=1:g=2` (a felhasználó 3 mintából ezt választotta; az enyhe,
  -a 12-es DeepFilterNet is 5 dB-t vett el), a jelenet másik beszélőjének szintjére hangosítva.
- (INTV_26_11_07, saját ellenőrzés a 3. jóváhagyás előtt) A D01 `rajz` szívre (alap hely, mellkas előtt) ráment a karaoke, az
  `ajandek` fedele a karaokéra csúszott → szív a fa elé, a fej mellé (`x` .22, `y` .40, `meret` .8), ajándék az ölbe
  (`y` .66, `meret` .85); a karaoke ilyenkor a fej fölé megy. Render után mindig nézz kockát minden rajz közepéről.
- (2026-11-26, INTV_26_11_10, a felhasználó: „felhangosított videómontázs olyan módszerrel, amivel még nem lett megcsinálva”)
  „Mutatok egy kis ízelítőt” után 10,4 s-os ütemre rácsosodó mozaik (`scripts/mozaik_montazs.py`, 9 saját B-roll: teljes →
  teljes → kettéosztott → 2×2 → 3×3 spirálban → a középső kinagyobbodik), a `vagas.json` néma betétje (`"nema": true`), alatta a
  zene `--zene-emel <a>-<b>:18`. Montázs-technika is márkán belül egyedi legyen (08: diakeret, 09: teljes képes szoba-B-roll,
  10: mozaik) → `intv_kartyak.md` mellé.
- (2026-11-26, INTV_26_11_13, újévi köszöntő a karácsonyfa mellől, 10 s, jóváhagyva) **Ételre (bejgli) a felhasználó FOTÓT kért a rajz
  helyett** („nézzél hozzá egy képet, egy fél mondat erejéig”): a bejgli-rajzot (`rajz_fent` `bejgli`, kódolva) nem fogadta el.
  Felismerhető ételnél, tárgynál előbb valódi képet keress. Ezen a gépen nincs Pixabay API-kulcs → a Pixabay-oldal fotói
  (Pixabay Content License, nem kell forrásmegjelölés; `cdn.pixabay.com/…_1280.jpg`) → `<mappa>\broll\pixabay_<id>.jpg`, ffmpeg-gel
  2 s-os 1080×1920 klip (elmosott, sötétített háttér + teljes szélességű kép középen, lassú ráközelítés) → `osztott_broll`
  `teljes: true`, ~1,2 s a félmondatra. A bejglire a Pixabay-en VIDEÓ nincs (sem poppy seed roll, sem makowiec); fotó: 4129826.
- (ua.) **Kimerevítés tilos statikus ágon is**: a nyers végéig vágtam (a „holtidő” 0,4 s), a bemutatópont címkártyája a
  „várunk”-tól állt mozgó képen (3,25 s elég volt a 8 szóhoz); a ráközelítés ezért kimaradt. A címkártya: `szoveg` „6000 Minta város,
  Szolnokihegy tanya 69.”, `alsor` „(ORLEN benzinkút mellett)”, `meret` 84, `x` .45 (szélesen a jobb ikonsávba lógott → „az arcra
  lóg” jelzés, valójában a tiltott zóna). Kártya: `lapnaptar` 2026 → 2027 (a „2027-ben”-re). Zene: Skibka „Winter Music 1” (CC0, Freesound).
