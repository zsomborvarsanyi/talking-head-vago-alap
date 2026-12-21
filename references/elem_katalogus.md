# Díszítőelem-katalógus (választható repertoár)

Forrás: a felhasználó 3 TikTok-referenciája (2026-11-06) + a webes kutatás + a saját javaslatok.
Minden elemnek azonosítója van; videónként a `diszites.json` hivatkozik rájuk. Állapot: `terv` → `kódolva` → `jóváhagyott`.

**Állapot (2026-11-06, első videó: 20261106_134700, a felhasználó jóváhagyta: „Nagyon szép munka”):**
- `jóváhagyott` (kódolva: `scripts/diszitok.py`, `felirat.py`): T01 hook-cím, T05 `cimsor`, G03 `szamlalo`, G10 `analitika`,
  G11 `naptar`, G12 `mero`, G13 `ikon_pecset`, G14 `mentes_ikon` + `komment`, G15 `buborek`, C01 `punch_in`, K01 `frame_break`,
  K04 `keret` (auto), M07 `osztott_broll`.
- `kódolva, opció`: T04 `uveg_betu` (a felhasználónak ennél a videónál nem tetszett, de a teljes szövegre később kipróbálandó).
- `terv`: ami ebben a listában a fenti és a lenti szakaszokban nem szerepel (K02, K03, K07, K08, C03) — igény szerint kódold le
  egy `scripts/elemek_*.py` modulba, a referencia-kockák összevetésével, és vedd fel ide az állapotot.
Jóváhagyott elemet ne írj át alapjaiban; ha más kell, új paraméter vagy új elem.

**Referencia-elemek (2026-11-14, KÖTELEZŐ MZA/MZB: 20 s-onként legalább egy, különbözők, a kirakási sorban ±2 videón belül
nem ismétlődhet; `felirat.py` `REF_ELEMEK`, lépés: `lepesek/4_diszites.md` 1e.):** a lenti „2026-11-09, skill-átalakítás”
tábla mind a 27 eleme (T02 `oriasszo` … K05 `felso_pip`) + M01 `fej_kartyak`. Új referencia-alapú elem: vedd fel a
`REF_ELEMEK`-be is.
Szabály: az arcra semmi nem lóghat rá; a platform-UI zónái szabadok; a vágások láthatók maradnak.

## A) Keretezés / elrendezés (a videó keretbe kerül, mellette grafika)
| ID | Név | Mit csinál | Forrás |
|---|---|---|---|
| K01 | frame break | a videó lekerekített kártyába szűkül (sötétített, elmosott háttér előtt), az alak „kilóg” a keretből | R3 04 |
| K02 | pull-back reveal | a kép kicsinyedik, és egy app-/szerkesztőablak része lesz (oldalt panel, lent idővonal) | R3 11, R2 0–1 s |
| K03 | green screen kártya | a kép kis kártyába kerül egy másik háttér előtt, alatta/fölötte a beszélő | R3 12 |
| K04 | osztott kép + grafika | fél képernyő videó, a másik felén grafikon/kártya/B-roll (az arc mindig szabad) | felhasználó kérése |
| K05 | felső PiP kártya | a felső harmadban kerekített videókártya (app-ablak keretben) | R1 44–46 s |
| K06 | phone mockup | telefon a kép szélén, benne UI/app, kiugró kártyával | R3 06, Promó promók |
| K07 | ui world | világos UI-háttér (pl. chat-ablak) a kép tetején, a beszélő alatta | R3 03 |
| K08 | cover story (magazin) | magazincímlap-elrendezés: nagy serif cím az alak mögött, apró sorok, keret | R3 16, R1 14–15 s |

## B) Szöveg mint grafika
| ID | Név | Mit csinál | Forrás |
|---|---|---|---|
| T01 | hook-cím mögött/előtt | maszkolt alak mögötti + előtti cím (MEGVAN: felirat.py) | saját |
| T02 | óriás serif szó a fej mögött | egy-egy kulcsszó („HUGE”, „NEVER”) a fej mögött | R1 27, 39 s |
| T03 | szókártyák színes háttéren | szóról szóra cserélődő teljes képes cím (pl. „A SINGLE” / „OF THIS VIDEO.”), időkóddal | R1 0–2 s |
| T04 | glass type | üveg-hatású szöveg a háttérben (MEGVAN: uveg_betu) | R3 17 |
| T05 | kulcsszó-címsor a fej fölött | kis sans + nagy dőlt serif, aláhúzás (javaslat 2, 5, 8) | Abdaal, saját |
| T06 | vegyes betűs címke-dobozok | „BIGGER *captions.*”, „THAT'S JUST ONE MORE *sentence.*” sötét dobozban | R1 41–43 s |
| T07 | címke-pill egy tárgyon | apró pill a képen egy dologra mutatva („ZOOM IN”), mozgással | R2 7 s |
| T08 | blokk-címke | „MOTION” vastag cím színes sávval | R2 9 s |
| T09 | nagy szám a fej mögött | számláló az alak mögött („72%”→„100%”, „01…05”) | R2 2–7 s |
| T10 | karaoke kiemelt sorral | a mondat kicsi, a kulcskifejezés nagy, sárga, alatta („26 video effects”) | R3 19–23 s |
| T11 | dobozos kiemelés a feliratban | a kiemelt szó színes dobozban (narancs/arany) | R2 |
| T12 | paper cut | ransom-betűk („PAPER CUT”), papírtépés-kollázs | R3 13 |
| T13 | `helyiseg_nev` (jóváhagyva 2026-11-18, INTV_26_11_02) | felsorolt helyiség neve nagyban, mindegyik más betűvel (kez/jos/anton/play/mont…), rugós beugrás, opcionális `alsor`; `doboz`: címkártya (bemutatópont címe) | a felhasználó kérése, nincs R-forrás |

## C) Adat, UI, grafika
| ID | Név | Mit csinál | Forrás |
|---|---|---|---|
| G01 | chart grow | vonaldiagram rajzolódik ki, a végpont ragyog | R3 10 |
| G02 | checklist | kártyán pontok pipálódnak egymás után | R3 07 |
| G03 | számláló | szám pörög fel (javaslat 10, 11) | saját, Abdaal |
| G04 | idő/hossz-összevetés | nagy időkód + vágás-sáv (kept/bad take/pause), „3:17.4 → 0:33.6” | R2 15–18 s |
| G05 | timer kártya | óra/visszaszámláló kártya | R1 20 s |
| G06 | chat/prompt sáv | gépelődő üzenet egy chat-mezőben, küldés | R1 6–10 s, R2 24 s |
| G07 | chat-buborékok | üzenetváltás buborékokban | R1 37–38 s |
| G08 | app-ikonok áthúzva | ikonok felpattannak, piros áthúzás | R1 4–5 s |
| G09 | idővonal/szerkesztő kártya | timeline-UI, „Drop raw footage” mező | R1 16–17 s |
| G10 | analitika-keret | kimutatás-panel, egy sor kiemelve (javaslat 7) | saját |
| G11 | naptár | hétnapos naptár töltődik (javaslat 3) | Hormozi |
| G12 | mérő | sáv töltődik és megáll (javaslat 4) | saját |
| G13 | ikon + pecsét | vonalrajz ikon, pecsét (javaslat 6) | saját |
| G14 | mentés-ikon, komment-buborék | kis UI-ikonok (javaslat 1, 12) | saját |
| G15 | gondolatbuborék | kézírásos buborék (javaslat 9) | Abdaal |
| G16 | arckövető UI-keretek | szögletes keretek a fej körül, státusz-felirattal | R2 12–13 s |
| G17 | profil/komment UI (CTA) | Insta-profilkártya, komment-panel, „Follow” gomb, „Comment X” buborék | R3 24–28, R1 48–54, R2 30–31 s |

## D) Képek, kollázs, rajz
| ID | Név | Mit csinál | Forrás |
|---|---|---|---|
| M01 | orbit (`fej_kartyak`, kódolva) | képernyőképek/kártyák keringenek az alak körül (előtte-mögötte, a hátsók maszkolva) | R3 01 |
| M02 | couch wall | képek/thumbnailek a falon az alak mögött | R3 02 |
| M03 | headline wall | újságcikk-kivágások pattannak fel körben | R3 08 |
| M04 | thumbnail-rács | videó-bélyegképek rácsa a kép tetején / teljes képen | R1 12–13, 28 s |
| M05 | doodle boil | kézzel rajzolt, „vibráló” körvonal az alak körül + firka-ikonok (szív, csillag, kérdőjel) | R3 14 |
| M06 | kártya-köteg | egymásra rakott telefon/app-kártyák | R2 27–28, 19–21 s |
| M07 | B-roll (teljes / osztott) | Pixabay B-roll; teljes képen 1,5–2,5 s vagy osztott képen, az arc szabad | saját |

## E) Kamera / átmenet
| ID | Név | Mit csinál | Forrás |
|---|---|---|---|
| C01 | digital zoom / punch-in | ráközelítés hangsúlyra | R3 05 |
| C02 | zoom-through cut | gyors ráközelítés + elmosás átmenetként | R3 09 |
| C03 | vertigo (dolly zoom) | a háttér „húzódik”, az alak marad | R3 15 |
| C04 | before/after csúszka | függőleges vonal választja a régi/új állapotot | R1 11 s |
| C05 | look-váltás mint effekt | színkorrekció látványos váltása („make it moody”) | R1 23–27 s |

## Színkorrekció (minden videónál automatikus)
`eszkozok/szinkorrekcio.py`: klipenkénti fehéregyensúly, expozíció, kontraszt és csúcsfény-tömörítés, a klipek egymáshoz
igazítva. Look: `termeszetes` | `marka` (arany fények, mélykék árnyék) | `filmes` (visszafogott szín, kemény kontraszt).

## Új elemek (2026-11-06, MZA_26_11_11, a felhasználó kérésére; állapot: `kódolva`, a 3. jóváhagyáson nézi)
| ID | `elem` | Mit csinál | Paraméterek |
|---|---|---|---|
| G18 | `akku` | „nem elég” 2. kinézet: akkumulátor-ikon szegmensenként töltődik, megáll, pirosra vált és villog, alatta remegő címke | `szint`, `cimke`, `felirat` |
| G17b | `komment_mezo` | komment-BEVITELI MEZŐ (nem buborék): a kulcsszó NAGYBETŰVEL, nagyban begépelődik, kurzor, küldés gomb | `szoveg`, `helyorzo`, `y` |
| G03 + `ora` | `szamlalo` | időnél animált analóg óra a szám mellett (kismutató 1 kör = 12 óra) | `"ora": true` |
| G03 + `penzeso` | `szamlalo` | pénznél bankjegyek repülnek ki a szám mögül, lapos ívben, forogva | `"penzeso": true` |
Szabály: ugyanazt az elemet két egymás utáni videóban ne ugyanúgy használd (a felhasználó a mérőnél „kicsit mást” kért) →
váltogasd a változatokat (mero ↔ akku, komment ↔ komment_mezo).

## Új elemek (2026-11-07, MZA_26_11_10 és MZB_26_11_10; állapot: `kódolva`, a felhasználó a 3. jóváhagyáson nézi)
- **K06 `telefon`** (phone mockup): a fej mellé (a fejjel ellentétes oldalon) becsúszó telefon a valódi app képével
  (`assets/promo_telefon_kaloria.png`, param `kep`), enyhe dőlés és lebegés, fölötte arany címke (`cimke`, pl. „Ez az Promó.”).
  Param: `magas` (alap .44 H), `y`, `oldal` (bal/jobb). Promó-ágon az app bemutatásának mondatához („lefejlesztettem egy
  applikációt”, „elhoztam nektek”). Közelin a vizsgáló kicsinyíti (0,7), a fej mellé teszi.
- **`fej_kartyak`** (M01 orbit, 2026-11-07 2. kör, a referencia „17 video effects” 01 orbit szerint): 3-5 app-képernyő kártya
  (`assets/promo_kartya_<nev>.png`; param `kartyak`) egy döntött 3D-gyűrűn kering az alak körül. A gyűrű közepe az áll alatt,
  RÖGZÍTETT (a szakasz fej-mediánja; a kockánként követett fej rángatott). A HÁTSÓ fél kisebb (0,6), halványabb, sötétebb, és az
  alak MÖGÖTT megy el (RVM alak-maszk: `kell_maszk`, a felirat.py erre az időre is kiszámolja) — ettől lesz „glória”: a fej
  és a test előtte marad. Az ELÜLSŐ fél (1,0) a mellkas előtt halad át; a szkript 1°-onként ellenőrzi, hogy az arc-dobozba ne
  érjen, különben a gyűrűt lejjebb teszi (napló: `orbit …: elöl-szabad: igen`). Param: `szeles` (.24 W), `fordulat` (62 fok/s),
  `ry` (.075 H), `kezdo_szog`. Másik réteg-elemmel (telefon) ne fedjen át időben. Az előző téglalap-pálya elvetve.
- Új kártya/telefon-kép: `scratchpad`-szerű segédszkript helyett a modulkockából vágd ki (lásd `assets/README.md`).

## Új elem (2026-11-07, STA_26_11_12; állapot: `kódolva`)
| ID | `elem` | Mit csinál | Paraméterek |
|---|---|---|---|
| G19 | `pulzus` | EKG-görbe rajzolódik ki (arany), középen kiugrik, pirosra vált és megremeg, alatta remegő piros címke; fájdalom, nehézség, „rossz lesz” mondatokhoz. Az akku (G18) helyett, ahol nem a „kevés/nem elég” a lényeg | `cimke` (alap „FÁJNI FOG”), `felirat` (a görbe fölé; közelin ütközik a csúccsal, inkább hagyd el) |
Frame break / hátralépés: `frame_break` + `{"kartya": false, "kicsinyit": 0.28}` = kártya nélküli „hátralépés” (lásd `marka/sta.md`).

## Új elem (2026-11-08, STA_26_11_09; állapot: G02 `jóváhagyott` 2026-11-08)
| ID | `elem` | Mit csinál | Paraméterek |
|---|---|---|---|
| G02 | `checklist` | sötét kártyán max. 4 sor (Bebas 100) úszik be, majd a jelölőnégyzetek egyenként kipipálódnak (arany pipa, ding) | `sorok`, `cim`, `pipa_kezd`, `pipa_koz` vagy `pipa_idok` (soronkénti idő a szöveghez); a ding MAGÁTÓL a pipa beanimálásakor szól, mélytől felfelé (-12 / -6 / 0 félhang), kézi `hangok` nélkül. Közeli képen hátralépéssel (`frame_break` `kartya: false`), keretben túl kicsi |

## Új elem (2026-11-08, STA_26_11_11, a felhasználó kérésére: „a keret mellé valamilyen rajzot”; állapot: `jóváhagyott` 2026-11-08)
| ID | `elem` | Mit csinál | Paraméterek |
|---|---|---|---|
| D01 | `rajz` | kézzel rajzolt, vibráló (doodle boil, M05) vonalas rajz a frame break / hátralépés MELLÉ, a címsor témájához; sötét kontúr + fehér/arany vonal, 0,5 s alatt kirajzolódik | `tema`: `varazspalca` (pálca, arany csillag, csillanások; ceruza + csillogás hang) / `laptop` (laptop, felfutó arany grafikon, wifi-ívek; ceruza hang); `x`, `y` (közép), `meret` (1,0 ≈ 380 px), `min_skala`/`max_skala` |
Hely Dóra közelijén (frame break / hátralépés alatt): a kártya jobb felső, ég/mező része, x .63–.93, y .29–.46. Jobbra a
platform-ikonsáv (x > .86, y > .42) és az oldalsó 3% margó, balra az arc (frame breakben x ≈ .61-ig) szorítja: varázspálca
`x .76, y .39, meret .8`; laptop hátralépésnél `x .79, y .57, meret .85` (a vizsgáló .47-re emeli). Az elemet a címsor
UTÁN 0–0,3 s-mal indítsd, a hossza ≈ a címsoré. Új téma: ág a `Rajz.rajzol`-ban, ugyanazzal a `V()` kontúros vonallal.

## Új elemek (2026-11-09, STB_proba, a felhasználó kérésére; állapot: `kódolva`, a 3. jóváhagyáson nézi)
| ID | `elem` | Mit csinál | Paraméterek |
|---|---|---|---|
| D01 + `nagyito` | `rajz` | nagyító, kifelé mutató nyilakkal („zoomolj ki”), hátralépés mellé | `x`, `y`, `meret` |
| D01 + `lufi` | `rajz` | felfúvódó, remegő lufi, a végén piros áthúzás („ne fújd fel”) | ua. |
| D01 + `levego` | `rajz` | három hullámzó szél-ív („vegyél egy mély levegőt”) | ua. |
| D01 + `ikonsor` | `rajz` | felsorolás: ikonok egymás után, mindegyik a SAJÁT szava kimondásakor (aktatáska = munka, céltábla = cél, csillag = álom) | `ikonok`, `kesleltet` (s, a szavak idejéből), opcionális `cimkek`; a mellkas előtt (`y` .66, `meret` 1,15) |
| D01 + `ikonsor` (INTV) | `rajz` | új ikonok (2026-11-18, INTV_26_11_03, kódolva): `terasz` (pergola + arany deszkák), `jakuzzi` (kád, hullámzó arany víz, buborékok), `szauna` (arany pad + gőz); felsoroláshoz szöveg nélkül, `kiirja` | `ikonok`, `kesleltet`, `meret` 1,25 (közepesen keretes módba kerül) |
| D01 + `hogolyo` | `rajz` | a kis gond legurul a lejtőn, közben gyorsul és hógolyóként nő, a végén piros `cimke` („KATASZTRÓFA?”); közelin keretes módba kerül | `cimke`, `meret` 1,1 |
| G11b | `lapnaptar` | tépőnaptár, az évszám `tol`→`ig` pörög (felcsapódó lapok, tap hang), a végén `cimke` („SZÁMÍT MÉG?”); idő-távlathoz („öt év múlva”) az óra helyett | `tol`, `ig`, `koz` (0,18), `cimke`, `fejlec`; `mod: keret`, és ne fedjen időben a következő frame breakkel (különben „már keretes” → az arcra lóg) |
Szabály (a felhasználó, 2026-11-09): felsorolásnál („munkával, célokkal, álmokkal”) ne címsor + varázspálca, hanem ikonsor; időtávnál (évek) naptár, nem óra.

## Új elemek (2026-11-09, STB_26_11_11; állapot: `kódolva`, a látványterven jóváhagyva, a 3. jóváhagyáson nézi)
| ID | `elem` | Mit csinál | Paraméterek |
|---|---|---|---|
| D01 + `szelet` | `rajz` | szaggatott kör (amit nem lát), egy arany negyedszelet kiugrik („csak egy szeletet lát belőled”) | `cimke` („CSAK EGY SZELET”), `meret` ~1,05 |
| D01 + `merleg` | `rajz` | mérleg kirajzolódik, `billen` s-nál átbillen a másik oldalra („bizonyíték az ellenkezőjére is”) | `billen`, `cimke`; közelin `mod: keret` + `doboz` |
| D01 + `karacsonyfa` | `rajz` | feldíszített fa: zöld kitöltés, arany füzér, egyenként felpattanó gömbök, csillag a csúcson, csillanások (2026-11-13, MZA_26_11_18); a hook-cím UTÁN a fej fölé, nagyban (≥ 1,35 s) | `x` .5, `y` .29, `meret` ~1,05 |
| D02 + `fal_ablak` | `rajz_fent` (jóváhagyva 2026-11-18, INTV_26_11_02; 2. fázis legalább 1,2 s-ig kint, `ablak_ido` ~1,8) | falmetszet, a 20 cm szigetelés cikcakkal kitöltődik + mérőnyíl; mellette ablakmetszet, a 3 üvegréteg egymás után beúszik; alatta „20 CM / SZIGETELÉS”, „3 RÉTEG / ÜVEG” | `szig_ido`, `ablak_ido`, `szig_felirat`/`ablak_felirat` [nagy, kicsi], `meret` ~1,25 |
| D01 + `mentes` | `rajz` | NAGY, rajzolt „mentsd le”: lefelé mutató nyíl belecsapódik a könyvjelzőbe, arany kitöltés alulról, pipa, alatta „MENTSD LE!” (Bebas 150); a felhasználó: „akkora hely van a fejem fölött, miért mellém rakod kicsiben” → a fej fölé, ne a G14 kis ikonját | `cimke`, `x` .5, `y` .31, `meret` ~.95 |
| D01 + `hegy` | `rajz` | hegy hósapkával, szaggatott arany ösvény a csúcsig vándor-ponttal, a végén lobogó zászló („végigjárjuk az utat”); közelin `mod: keret` + `doboz`, a cimke elhagyható (a karaoke kiírja) | `cimke`, `meret` .85 |
| D01 + `sziv` | `rajz` | kirajzolódó, vörösre teltő, dobogó szív csillanásokkal („légy kedvesebb magadhoz”) | `x`, `y`, `meret` (.7 a frame break mellett, x .16) |
| ikonsor-ikonok (INTV) | `rajz` `ikonsor` | új ikonok (2026-11-18, INTV_26_11_06, kódolva): `agy` (ágy oldalnézetben, arany matrac), `kanape` (kanapé, arany ülőpárna) | `ikonok`, `kesleltet` |
| D02 + `agy_befer` | `rajz_fent` | (kódolva, INTV_26_11_06) felülnézetes kis szoba kanapéval, az ágy kívülről becsúszik + nyíl, arany pipa („befér az ágyad”) | `meret` .75 a fej fölött |
| D02 + `szallitas` | `rajz_fent` | (kódolva, INTV_26_11_09) mobilház utánfutón (alváz, vonórúd, 2 kerék), `alap_ido`-nál alatta betontömb + piros X, `indul_ido`-tól mozgásvonalak („nem kell fix alap, el lehet szállítani”) | `alap_ido` (.75), `indul_ido` (1.3), `meret` |
| D02 + `toloajto` | `rajz_fent` | (kódolva, INTV_26_11_09) háromtagú tolóajtó a tokban, `nyit_ido`-tól a tagok balra egymásra csúsznak, a nyílásban arany nap + sugarak („háromtagú tolóajtó, fényárba ússzon”) | `nyit_ido` (.55), `meret` |
| D02 + `szallitas` | `rajz_fent` | (JÓVÁHAGYOTT 2026-11-26, INTV_26_11_09) mobilház utánfutón (alváz, vonórúd, 2 kerék), `alap_ido`-nál alatta betontömb + piros X, `indul_ido`-tól mozgásvonalak („nem kell fix alap, el lehet szállítani”) | `alap_ido` (.75), `indul_ido` (1.3), `meret` |
| D02 + `toloajto` | `rajz_fent` | (JÓVÁHAGYOTT 2026-11-26, INTV_26_11_09; nagytotálon a fej fölé, x .5, y .18, meret .62, `mod: sima`) háromtagú tolóajtó a tokban, `nyit_ido`-tól a tagok balra egymásra csúsznak, a nyílásban arany nap + sugarak („háromtagú tolóajtó, fényárba ússzon”) | `nyit_ido` (.55), `meret` |
| ikonsor-ikonok | `rajz` `ikonsor` | új ikonok: `gyerek` (pálcikaember), `sapka` (diplomasapka bojttal), `gyuru` (két összefonódó gyűrű) | `cimkek` legfeljebb ~8 betű (a 240 px-es ikontávolságba férjen) |
Hely STB közelijén (a kép ~.23 H arc): a mellkas előtt NINCS hely (mikrofon, kezek) → ikonsor hátralépéssel FENT (`y` .34, `meret` 1,1),
a nagy rajz keretes módban a videókártya ALATT (`y` .66–.71, `doboz`). Cím és rajz ugyanabban a keretben ne egyszerre, hanem
egymás után (a cím 2 s, utána a rajz), mert a keretes cím is a kártya alá kerül.

## Új elemek (2026-11-09, skill-átalakítás; állapot: `kódolva`, referencia-összevetve, a felhasználó még nem hagyta jóvá)
Kód: `scripts/elemek_szoveg.py`, `elemek_adat.py`, `elemek_kep.py` (a `felirat.py` magától betölti). Mindegyik a katalógus
R-helyének kockáival összevetve készült (`<munkamappa>\_referenciak`), és a MZA-tesztvideón `felirat.py --allokep`-pel
kipróbálva (arcra nem lóg). Közelin a referencia „fej fölötti” helye gyakran nem fér el → a fej alá kerülnek (`y` felülírja).
Rajzként számít (rajz-arány): `rajzos = True` (G01, G04, G05, G08, G09, G16, M05).

| ID | `elem` | Mit csinál (a referencia szerint) | Fő paraméterek |
|---|---|---|---|
| T02 | `oriasszo` | álló, magas serif kulcsszó krémszínben a fej MÖGÖTT, betűnként íródik be | `szoveg`, `meret`, `szin`, `takaras` |
| T03 | `szokartya` | egyszínű háttér a beszélő mögött, felül tömör grotesk mondat szóról szóra, időkóddal | `szavak`, `koz`, `kartyak`, `idokod` (MINDEN elhangzó szó kell, a karaoke alatta elmarad; kártyánként 1 sor, lásd buktatok/diszites.md) |
| T06 | `cimke_doboz` | két lépcsőzetes doboz: vastag grotesk + jobbra tolt dőlt serif, a második később | `elso`, `masodik`, `masodik_doboz` |
| T07 | `pill` | kicsi, ritkított címke a vállnál, élő értékkel (számlál / begépel) | `szoveg`, `x`, `y`, `szam_tol`, `szam_ig` |
| T08 | `blokk_cimke` | sötét doboz szögletes betűkkel, alatta márkaszínű második sor felcsúszik | `szoveg`, `alsor` |
| T09 | `nagy_szam` | fehér szögletes szám a fej mögött, kis címkével, léptetve vált | `tol`, `ig`, `utotag`, `cimke` |
| T10 | `kiemelt_sor` | kisbetűs mondat + nagy márkaszínű kulcs a fej alatt, elmosásból élesedik | `mondat`, `kulcs` |
| T11 | `dobozos_szo` | feliratszerű sor, a kiemelt szó márkaszínű dobozban | `szoveg`, `kiemelt` |
| T12 | `papirvagas` | ransom-betűk papírkollázs-háttérrel, fehér szélű „matrica”-beszélő | `szoveg`, `kollazs` |
| G01 | `grafikon` | kártya nélküli vonaldiagram halvány rácson, a felfutó vége márkaszínű neon | `pontok`, `cimke`, `lefele` |
| G04 | `ido_osszevetes` | krém panel: nagy időkód hosszú → rövid, a vágás-sáv tömörödik | `tol`, `ig`, `szakaszok` |
| G05 | `timer` | sötét kártya pörgő számlapos (split-flap) számokkal, címke fölötte; `"szam": true` = darabszám óraformátum nélkül (INTV_26_11_14: 15 → 13 ház) | `mp`, `ig`, `porges`, `szam`, `felirat`, `felirat_vege` |
| G06 | `chat_sav` | krém beviteli mező, begépelődő szöveg, küldés → buborék | `szoveg`, `helyorzo`, `allapot` |
| G07 | `chat_buborekok` | krém komment-szál: avatar, név, „gépel…”, válaszsor becsúszik | `uzenetek`, `nev` |
| G08 | `ikonok_athuzva` | saját rajzú app-csempék egyenként, piros áthúzás, a végén dőlt serif szó | `ikonok`, `utana` |
| G09 | `idovonal` | szerkesztő-idővonal lejátszófejjel, vagy (`szoveg`) behúzó mező + fájl-chip | `szoveg`, `fajlnev`, `meret` |
| G16 | `arc_keret` | félig átlátszó ellipszis a fej körül, forgó arany ív, státusz-pill | `statusz` |
| G17 | `profil_cta` | fehér profil-pill, kurzor megnyomja a KÖVETÉS-t, „Írd kommentbe” buborék | `nev`, `monogram`, `kulcsszo` |
| M02 | `kepfal` | sűrű kártyafal az alak mögött, gyorsan felpattan | `kepek`, `cimek` |
| M03 | `cikkfal` | kis cikk-kivágások és keresősávok a fej körül | `cimek`, `keresesek` |
| M04 | `racs` | álló (9:16) borítók rácsa az alak mögött, vagy teljes képen | `kepek`, `cimek`, `mod`, `kiemelt` |
| M05 | `doodle_korvonal` | vékony, remegő kézi körvonal az alak körül + firka-ikonok | `ikonok`, `szin`, `tav` |
| M06 | `kartya_koteg` | kártyák legyezőben, a középső elöl | `kartyak`, `elrendezes` |
| C02 | `zoom_atmenet` | erős sugaras elmosású „beszippantó” átmenet | `zoom`, `ido` |
| C04 | `elotte_utana` | dőlt vonal végigsöpör, sarokcímkék; az arcon nem megy át (eltérés a referenciától) | `bal`, `jobb`, `irany` |
| C05 | `look_valtas` | begépelt parancs, fentről lesöprő színvilág-váltás, címke | `parancs`, `cimke`, `atmenet` |
| K05 | `felso_pip` | B-roll kártya serif-panellel; közelin az áll alá kerül (eltérés) | `fajl`, `cim`, `alcim` |
| K05b | `felso_pip` + `"allo": true` | ÁLLÓ (9:16) saját B-roll-kártya a fej MELLETT, az arccal ellentétes oldalon, oldalról beúszva, arany kerettel, serif névpanel (telefonos álló B-rollhoz; a fekvő vágás csak sávot hagyna). Első használat: INTV_26_11_11 (jóváhagyott; a felhasználó: csak ahol a helyiség NEM látszik a felvételen, és kicsiben, `szeles` .27) | `fajl`, `kezdet`, `cim`, `szeles` (.40), `y` (.44) |
Jóváhagyva (2026-11-21, MZA_26_11_25, első használat): T02 `oriasszo`, T06 `cimke_doboz`, T09 `nagy_szam`, T10 `kiemelt_sor`
(közelin keretes módba került), G08 `ikonok_athuzva` (egy ikon, név nélkül), G17 `profil_cta` (4,5 s-ig kint, lásd Olvasási idő).
Betűk: a T-elemek a referencia stílusához Windows-betűket is használnak (Bahnschrift, Times, Georgia Pro, Rockwell Nova);
ahol nincsenek, a `scripts/betuk` tartaléka lép be. Ezek licenc miatt nem kerülnek a közös tárolóba.

## Új elemek (2026-11-13, MZA_26_11_19, a felhasználó: „akkora hely van a fejem fölött, miért kicsiben mellé / a mellkasomra”; állapot: `kódolva`)
Kód: `scripts/elemek_rajz2.py`. Nagy, rajzolt elem a fej FÖLÖTTI sávba (.115 – fej teteje −3%), a D01 vonalstílusával.
| ID | `elem` | Mit csinál | Paraméterek |
|---|---|---|---|
| D02 + `terkep` | `rajz_fent` | lapos, összehajtott térkép, szaggatott arany út, a végén becsapódó piros X („én is itt voltam”, „ugyanebben a helyzetben”) | `meret` (1,15 közelin), `cimke` (inkább hagyd el: kisebb lenne a karaokénál) |
| D02 + `csapat` | `rajz_fent` | 5 pálcikaember egymás után, mindegyiknek saját karja, a szomszédok keze közöttük fog össze (kis arany kézfogás-pont; 2026-12-05, MZA_26_12_09, a felhasználó: a teljes csapaton végighúzott arany vonal nem jó), a középső arany („találtam egy csapatot”); a csapatos B-roll helyett | `letszam`, `cimke` |
| cím | `cim.json` `"elott_betu": "serif"` | az ütős rész vastag dőlt Playfair, fehér (az Anton arany beleolvadt a mögöttes arany címbe) | — |
Hely: közelin a fej fölött ~.11–.20 H marad → lapos elemek (grafikon `magas` .07, `y` .155, címke nélkül; pulzus `max_skala` .8).
Szabály: ugyanaz a B-roll ne kerüljön két videóba (a csapatos 137265 kétszer volt) → rajz helyette; nyaraláshoz MELEG, napos tengerpart.

## Új elemek (2026-11-18, INTV_26_11_05 interjú; állapot: `jóváhagyott` 2026-11-18)
| ID | `elem` | Mit csinál | Paraméterek |
|---|---|---|---|
| N01 | `nevkartya` (`elemek_szoveg.py`) | kis névkártya a felső sarokban, a szélhez zárva: sötét dobozban a név, alatta arany dobozban 1–2 soros szerep, a szélről csúszik be | `nev`, `sorok`, `oldal` (jobb/bal), `szel`, `y`, `nev_meret`, `sor_meret` |
| D02 + `eltevedes` | `rajz_fent` | körbe-körbe kanyargó szaggatott arany út, 3 kérdőjel pattan fel („köröztünk, eltévedtünk”) | `meret` |
| D02 + `lakokocsi` | `rajz_fent` | kicsi, repedt lakókocsi, `x_ido`-nál piros X + „NEM ELÉG” | `x_ido`, `x_felirat` |
| D02 + `arcedula` | `rajz_fent` | (2026-11-26: a cédula a felirat hosszához szélesedik; rejtett árhoz „? FT”, `alatt_ido` 99 = nincs alsó sor) árcédula „80 MILLIÓ”, `alatt_ido`-nál lefelé nyíl + „ALATT” | `felirat` [nagy, alsó], `alatt_ido` |
| D02 + `melypont` | `rajz_fent` (jóváhagyva 2026-11-21, MZA_26_11_25) | lefelé vezető lépcső, alján piros „?”, `fel_ido`-nál arany nyíl tör felfelé („van-e pincéje a mélypontnak, vagy elindulunk fölfelé”); nagytotálon a fej fölé | `fel_ido`, `x` .5, `y` .24, `meret` 1,35 |
| D02 + `penzkoteg` | `rajz_fent` (jóváhagyva 2026-11-21, MZA_26_11_25) | bankjegyek egyenként rácsúsznak a kötegre (a felső arany), opcionális `felirat` (alap „1 MILLIÓ FT”; videó végén `""`, mert nem lenne olvasási idő); a számláló (G03) ismétlődésének kiváltására | `felirat`, `y` .19, `meret` .7 |
| D02 + `csillagok` | `rajz_fent` | 5 arany csillag egymás után + csillanás (profizmus, minőség, értékelés) | `db`, `koz` |
| D02 + `elkelt_haz` | `rajz_fent` | KITÖLTÖTT mintahaz (lapos sötét tető, deszkás barna homlokzat, fekete spaletták, üveg tolóajtó, terasz) utánfutón, `alap_ido`-nál piros ELKELT pecsét (a ház jobb felén), `indul_ido`-tól jobbra elgurul; „mielőtt elvigyék” (INTV_26_11_14, jóváhagyva) | `alap_ido`, `indul_ido`, `pecset`; fej fölött `fix_hely` |
| C01 + `kozep` | `punch_in` | ráközelítés TÁRGYRA (pl. csörgő telefon az asztalon), a fej helyett a megadott pontra (INTV_26_11_14) | `"kozep": [x, y]` |
| D02 + `homokora` | `rajz_fent` | kidolgozott homokóra, a homok pereg, `fordul`-nál átfordul: „3 ÉV / TELEK” → piros „+3 ÉV / ÉPÍTKEZÉS” | `fordul`, `felirat`, `alsor` |
| D02 + `kezfogas` | `rajz_fent` | kódolva, de NEM felismerhető (a látványterven elvetve) → ne használd | — |
| ikonsor-ikonok | `rajz` `ikonsor` | `villanykorte` (okosabb), `villam` (gyorsabb), `malac` (olcsóbb, beeső érmével) | `kesleltet` a szavak idejéből, `cimkek`; közelin `x` .5, `y` .64, `meret` 1,0 kézzel (különben kilóg) |
| kérdéskártya | `scripts/interju_kartya.py` | teljes képes kérdéskártya Remy-hanggal (külön klip a `vagas.json`-ban, nem díszítőelem) | lásd a szkript fejlécét |

## Új elemek (2026-11-18, INTV_26_11_07 karácsonyi köszöntő, INTV statikus ág; állapot: `jóváhagyott` 2026-11-18)
| ID | `elem` | Mit csinál | Paraméterek |
|---|---|---|---|
| D02 + `kovetok` | `rajz_fent` | felpörgő követőszám (arany Bebas), alatta 11 egyenként felpattanó fej, a középső arany; alatta `cimke` (FACEBOOKON) | `szam`, `cimke`, `porges`; `karaoke_ki` |
| D02 + `ajandek` | `rajz_fent` | ajándékdoboz arany szalaggal, `nyit` s-nál a fedél felpattan, csillagok és hópelyhek repülnek ki („újdonsággal készülünk”) | `nyit` (.55), `cimke` („2027”); közelin `y` .66, `meret` .85 (az ölben) |
| D02 + `bejgli` | `rajz_fent` | (kódolva, 2026-11-26, INTV_26_11_13; a felhasználó ott fotót kért helyette) KITÖLTÖTT mákos bejgli tálon, tojásos fényes csík, repedések, porcukor; `szelet_ido`-nál két szelet csigavonalas vágott lappal ledől | `szelet_ido` (.55), `hopehely`, `meret` |
| `hopehely` | bármely `rajz_fent` | `"hopehely": true`: lassan hulló arany/fehér hópelyhek a rajz két oldalán (ünnepi videó) | — |

## Új elemek (2026-11-21, MZA_26_11_26; állapot: G14 nagy és M05 `kreta` `jóváhagyott` 2026-11-21 — a krétás doodle az ALAPÉRTELMEZETT (`"kreta": false` = régi); D02 `zseb` 3. változat `jóváhagyott` 2026-11-21 (az 1. lapos és a 2. felülről nyíló változat elvetve; a felhasználó: oldalra nyíló, részletes, a pénzen látsszon, hogy forint); D02 `kave` kódolva, nem használt)
| ID | `elem` | Mit csinál | Paraméterek |
|---|---|---|---|
| G14 nagy | `mentes_ikon` | ALAPBÓL nagy könyvjelző (2,4×) sötét kontúrral a fej fölötti sávban, a fejjel ellentétes sarokban, alatta „MENTSD LE” (a felhasználó általános szabálya) | `meret`, `x`, `y`, `"nagy": false` = a régi kicsi |
| D02 + `kave` | `rajz_fent` | bögre, körbe kevergető kanál, felszálló gőz (ne használd, ha a beszélő kezében valódi bögre van) | `meret` |
| D02 + `zseb` | `rajz_fent` | (3. változat, JÓVÁHAGYOTT 2026-11-21; a becsúszó jegyek a hátlap körvonala ELŐTT mennek) barna férfi kétrét bőrtárca varrással, OLDALRA, könyvszerűen nyílik (a gerinc bal oldalt, a tárca középen marad); belül balra kártyatartók kilógó kártyákkal, jobbra varrott bankjegyzseb; felülről 4 FORINT-bankjegy (zöld, portré-ovális, dőlt „Ft”, „10 000”) csúszik a zsebbe, majd bezárul, a köteg teteje kilátszik; utána opcionális arany `felirat`. A számláló (G03) helyett. Nyitva ~2× szélesebb: közelin `mod: sima`, `meret` ~.9 | `nyit` (.3), `be` (.8), `csuk` (1,55), `felirat`, `meret`; hossz ≥ 2,4 s |
| M05 + `kreta` | `doodle_korvonal` | a referencia (R3 14/17) pontosabb mása: krétás, szemcsés fehér vonal a kép ALJÁIG (teljesen körbeér), nagyobb ikonok SZÍNNEL kitöltve (villám/szikra/csillag sárga, szív rózsaszín), mellettük sárga csillanás-vonások (a felhasználó: „nem látszanak jól, kevés, körbe kellene érnie”) | `"kreta": true`, `ikon_meret` 2,0, max. 4 ikon (több nem fér el a fej körül) |

## Új elemek (2026-11-26, INTV_26_11_12 mintahaz, INTV dinamikus ág; állapot: `jóváhagyott` 2026-11-26) — `scripts/elemek_rajz2.py`
| ID | `elem` | Mit csinál | Paraméterek |
|---|---|---|---|
| D02 + `alvaz` | `rajz_fent` | horganyzott létraváz csillanással, `tengely_ido`-nál két arany tengely + 4 kerék felpattan; `alap_ido`-nál betonalap + piros X (a felhasználó szerint az alaphoz NEM kell rajz: `alap_ido: 99`) | `tengely_ido`, `alap_ido` |
| D02 + `vontatas` | `rajz_fent` | kitöltött autó vonórúdon húzza a házat, `daru_ido`-tól részletes toronydaru épül fel (rácsos torony, fülke, gém, ellensúly, kikötés), a horog hevederekkel felemeli a házat | `daru_ido` (~1 s) |
| D02 + `kozmu` | `rajz_fent` | kitöltött ház, alatta arany csatlakozódoboz; VÍZ / VILLANY / CSATORNA színes jelvények a saját szavuknál, vastag színes vezeték a dobozba, `egy_ido`-nál lüktetés („egy ponton csatlakozik”) | `idok` [3], `egy_ido`; `karaoke_ki` |
| D02 + `tv_haz` | `rajz_fent` | kitöltött retró fa-tévé, a képernyőn lobogó amerikai zászló („mint az amerikai műsorokban”) | `meret` |
| D02 + `adatlap` | `rajz_fent` | csiptetős tábla, sorok íródnak, forgó arany fogaskerék („műszaki adatok”) | `meret` |
| param | minden réteg-elem | `"fix_hely": true`: a vizsgáló nem mozdítja (hamis arc-doboznál); állóképen ellenőrizd | — |
| param | `diszites.json` | `"extra_hangok": [{"fajl", "t", "db", "elem"}]`: elemhez nem kötött hang (beégetett kompozit) | — |

## Utazás- és helyszín-elemek (`elemek_utazas.py`, kódolva 2026-11-28, első használat: MZA_26_12_03 „ingyen Szingapúr”)
A felhasználó kérése: „egyes jelenetekben a helyszín legyen a háttér, vagy a betűkben benne van… de ne 100%-ig kicserélve”,
„kártyás díszítés, ami még nem volt soron”. Státusz: **jóváhagyott** (2026-11-28, MZA_26_12_03, a felhasználó a 2. javítókör után jóváhagyta: háttércsere `alak`/`alak_skala`/`ferde` átmenettel, videós betű, beszállókártya, repülőút).
| ID | Elem | Mit csinál | Param |
|---|---|---|---|
| H01 | `hatter_csere` | (kép-elem) a beszélő MÖGÖTT (RVM) a háttér B-roll helyszínre vált, lassú pásztázással; belépés `kor` (a fej mögül nyíló kör) / `torles` / `kemeny`; vágásra érő kemény vége: `"teljes": true` (a vágászóna-kapu kivétele, a vége a vágás kockájára igazodik). Videónként 3–4 jelenet, ne végig Egész alakos snitt mögé csak szabad talajú, szemmagasságú B-roll + `alak` (talajra állítás, lásd buktatok/diszites.md 2026-11-28); közelin `alak_skala` .62 + `alak_ki: false` a videó végén | `fajl`, `kezdet`, `pan` [x0,x1], `zoom` [z0,z1], `atmenet`, `ki_atmenet`, `be_ido`, `telit`, `alak` {skala, cel, horgony}, `alak_skala`, `alak_ki`, `klipek` |
| T15 | `video_betu` | (kép-elem) óriás szó az alak mögött, a betűk belseje B-roll videó (élénk, éjszakai felvétel kell, a sötét nappali eltűnik), arany körvonal, betűnként leesik | `szoveg`, `fajl`, `kezdet`, `pan`, `y`, `szel`, `nyujt`, `telit` |
| K07 | `beszallokartya` | beszállókártya becsúszik, BUD után a repülő átrepül, SIN megjelenik, „INGYEN” pecsét csapódik rá (minden felirat ≥ karaoke, mezőcímke nincs, kitalált dátum nincs) | `honnan`, `hova`, `pecset`, `repul`, `pecset_t`, `y_fent` (`fix_hely`-lyel) |
| G18 | `repulout` | ív két város között, `n` lépésben (pl. 12 hónap) a repülő végigugrál rajta, kockák telnek, számláló „1×…12×”, a végén landol (ding ≤ −22 dB) | `n`, `honnan`, `hova`, `lepes_kezd`, `lepes_veg`, `utotag`, `y_fent` (`fix_hely`-lyel) |
| G02 + `sor_idok` | `checklist` | (2026-11-28) a sorok soronként, az elhangzásukkor úsznak be (a cím nem előzheti meg a szöveget) | `sor_idok` (s az elem elejétől) |

## Jóváhagyva (2026-11-28, MZA_26_12_02, a felhasználó: „Jóváhagyom”, első használat)
- M06 `kartya_koteg` legyező, fotós kártyákkal (`kepek` a videómappából, 2 kártya, `koz` a kimondáshoz, `szeles` .40); sétáló
  nagytotálon, a közeli előtt érjen véget.
- C04 `elotte_utana`, `cimkek: false` (a sarokcímkék kisebbek a karaokénál): fakó → meleg söprés a fordulópontnál.
- D02 `rajz_fent` + `kezfogas2`: kitöltött kézfogás (emoji-alapú, bőrszín, kék kontúr, rázás, csillanás); `mod: sima`, `y` .68.
- H01 `hatter_csere` + `alak_skala` .6 + `klipek` (4 helyszín ~1,4 s-onként): helyszín-bemutatás, a látványosság az alak fölött.
- `beallitas.hatter_szin` (háttér-élénkítés alak-maszkkal, `szinkorrekcio.py` `hatter` look).

- (2026-11-28, MZB_26_12_01, kódolva) G08 `ikonok_athuzva` új ikon: `fazek` (lábas fedővel, gőzzel; „négyszer főzni → elég egyszer”).
  M06 `kartya_koteg` új opcionális param: `kozep` [x, y] + `skala` (kézi hely/méret, ha az automatikus túl kicsi; az arcot nem
  ellenőrzi, állóképen nézd; közelin a mellkas előtt [.5, .71], skála 1,0 jó volt). Közelin a hátralépés (frame_break) alatt a
  legyező az arcra került (a helykeresés a nem átalakított arcot nézi): kártya-köteget hátralépéssel NE kombinálj.
- D02 `rajz_fent` + `hocipo` (JÓVÁHAGYOTT 2026-11-28, MZA_26_12_01, „tele volt a hócipőm”): barna, fűzős hócsizma vastag talppal,
  pelyhek hullanak bele, a hó kitüremkedik a peremen, két hócsomó legurul. Nagytotálon a fej mellé, `mod: sima`, `y` .21, `meret` .75.
- M01 `fej_kartyak` saját kártyákkal: `assets\promo_kartya_login1..3.png` (belépést kérő ablakok), `szeles` .42 = nagy, nyitó kártyás
  díszítés nagytotálon (JÓVÁHAGYVA 2026-11-28, MZA_26_12_01).

## Új paraméterek (2026-11-28, MZB_26_12_03; jóváhagyva 2026-11-28)
| ID | `elem` | Mit csinál | Paraméterek |
|---|---|---|---|
| G02 + `y_fent` | `checklist` | a kártya felső sorának helye (0..1); közelin a mellkas elé (.715) a fej fölötti sáv helyett, `fix_hely: true`-val | `y_fent` |
| G02 + `be_hang` | `checklist` | a belépő hang (alap `whoosh_rovid_03`) cseréje a nagy-effekt kapuhoz; a pipák felhangja marad | `be_hang` |
| M02 + saját képek | `kepfal` | márka nélküli „app-képernyő” kártyák (a videó mappájába generált png-k) az alak mögött, a kimondott szám UTÁN temetik be a képet | `kepek`, `meret` .22, `koz` .05 |

## Új elemek a „19 video effects” referenciából (R4, 2026-11-29, a felhasználó kérésére; állapot: MIND KÓDOLVA, G21 kivételével JÓVÁHAGYVA 2026-11-29; próbák: Videóvágás_r4_effektek)
Forrás: R4 = `<munkamappa>\_referenciak\tiktok_4\v.mp4` (tenfoldmarc, 38 s; kontaktlapok: `sheet1/2.jpg`, kinagyítva `A.jpg`, `B.jpg`).
A 19-ből ami MÁR megvan (nem új): 01 frame break K01, 04 headline wall M03, 05 couch wall M02, 06 orbit M01, 07 zoom-through C02,
08 vertigo C03, 09 green screen K03, 10 pull-back reveal K02, 14 cover story K08, 16 paper cut T12, 18 before/after C04, zárás:
46-os rács M04, komment-mező G17b, carousel-telefon K06, Creator Studio-kártya G02 + G09. Az alábbiak újak; kódolásnál az R4 idejét nézd.
| ID | `elem` (javasolt) | Mit csinál (R4 szerint) | Forrás |
|---|---|---|---|
| T16 | `leggel_marker` (`elemek_r4_kez.py`; KINÉZET JÓVÁHAGYVA 2026-11-29) | „air marker”: a kulcsszó (`szo`) a fej fölé ugrik, a felemelt ujjhegytől piros filces ellipszis rajzolódik köré; ha az ujj valóban kört ír, a vonal maga az ujjhegy pályája. **Csak ott, ahol a felvételen tényleg van gesztus** (a felhasználó: „úgy kell majd megcsinálni, hogy a videóban is számolok rá”): felemelt mutatóujj, kör a levegőben a kulcsszónál | `szo`, `rajz_ido` (1,0), `kesleltet`, `vastag`, `szin`, `meret`, `x`/`y`, `palya`, `kovetes` | R4 4,4–5,6 s |
| T17 | `ujjra_ragadt` (`elemek_r4_kez.py`; KINÉZET JÓVÁHAGYVA 2026-11-29) | „sticky text”: fehér, lekerekített címke az ujjhegyre tapad, követi a kezet, billeg, `pocc`-nál (alap: a kéz leejtése) elpöckölve, pörögve kirepül. **Csak ott, ahol a felvételen van gesztus**: felemelt ujj ~1–1,5 s-ig, a végén pöccintő/leejtő mozdulat | `szoveg`, `pocc`, `palya`, `kovetes`, `doles` | R4 20,4–21,8 s |
| T18 | `szohalom` (`elemek_r4_szoveg.py`; JÓVÁHAGYVA 2026-11-29, v2: ferde, egymásra csúszó halom) | „word pile”: a kimondott kulcsszavak címkéi (sötét / sárga dobozban) oldalsávban esnek az áll vonaláig, onnan becsúsznak a mellkas előtti halomba, ±8–20° ferdén, egymásra csúszva; a végén kisöpörve. A fejre nem eshetnek | `cimek`, `sarga`, `idok`, `meret` (96), `szel`, `ferde` [8,20], `atfedes` (.25), `padlo`, `x`, `sopres`, `sopres_irany`, `mag` | R4 17,2–19 s |
| T19 | `blackout` (`elemek_r4_szoveg.py`; JÓVÁHAGYVA 2026-11-29, MZA-próba: „vaksötét.” a „vaksötétben kell kevergetni” mondatra) | a háttér (alak-maszk mögött) erősen elsötétül, az alak világos marad; a fej mögött óriás, izzó sárga szó („blackout.”) élesedik ki elmosásból, ragyogással | R4 18,8–20 s |
| T20 | `jelenet_szoveg` (`elemek_r4_szoveg.py`; JÓVÁHAGYVA 2026-11-29 ARANY színnel: a sárga helyett a márka arany az alap, `"szin": "kek"` választható; `"racs": 2` = 2 oszlopos rács a fej fölött, 3+ szónál) | „scene text”: a falra (alak mögé) apró ismétlődő szóminta kerül tapétaként, rá vastag, sárga, enyhén 3D-s szavak egymás alá íródnak a fal síkjában, a fej mögött | R4 22,9–24 s |
| C06 | `kepernyo_merules` (`elemek_r4_kamera.py`; JÓVÁHAGYVA 2026-11-29 a mockup-változat: beúszó telefonba merül a kép, a telefonon látott klip lesz a következő snitt; param `fajl`, `kezdet`, `oldal`, `meret`, `emel`, `merul`, `merul_ido`, `dol`. Valódi változathoz felvétel: telefon a nem domináns kézben, kijelzővel a kamera felé az arc mellett 1–1,5 s nyugodtan, max. fényerő; a mutatott tartalom külön teljes képen is (a kijelző-sarokpont követése még nincs kódolva)) | „screen dive”: a beszélő a kamerába tartja a telefonját, ráközelítés a kijelzőre (elmosással), és a telefon képe lesz a következő jelenet (másik felvétel, teljes képen) | R4 6–7,6 s |
| C07 | `szilank_3d` (`elemek_r4_kamera.py`; JÓVÁHAGYVA 2026-11-29 v2: elmozdulás 110–230 px, ±63° szórás, mélység .74–1.08; param `szet`, `reped`, `robban`, `repul`, `melyseg`, `seed`) | „shatter 3d”: a kép téglalap darabokra esik, a darabok 3D-ben szétúsznak (fekete hézagok, eltérő mélység), majd üvegszilánkként szétrobbannak, és a teljes kép visszaáll | R4 25,9–27,5 s |
| G20 | `idovonal_eges` + ÁLTALÁNOS `"kilepes": "eges"` (`elemek_r4_ui.py`, hook: `diszitok.KILEPESEK` / `KILEPES_HANGOK`; JÓVÁHAGYVA 2026-11-29, v2) | ÉGÉS bármely réteg-elemre (a felhasználó: „maga a burn effekt… sokkal fontosabb, mint az, hogy timeline legyen mögötte”): az elem az utolsó `eges_ido` s-ban megáll, zajos szélű izzó front égeti el, előtte pörkölődés + hőremegés, mögötte kiég (átlátszó), lángnyelvek, szikra, parázs, füst, narancs fény; a parázs a fejtől el, az arc dobozában semmi; hang magától (öngyújtó, mély whoosh, sistergés). `idovonal_eges`: színes vágó-idővonal (a videó saját kockáival) a mellkas előtt, `eg`-nél ég el | bármely elemen: `kilepes: "eges"`, `eges_ido` (1,1), `eges_irany` (balrol/jobbrol/alulrol/fentrol/kozeprol; csak a balrol videón tesztelt), `eges_pont`; idővonal: `eg` (.55), `kozep`, `skala` | R4 15,5–17 s |
| G21 | `posztolas_allapot` (`elemek_r4_ui.py`; FÉLRETÉVE 2026-11-29: a felhasználó szerint elnagyolt, nem letisztult; a referenciában az a jó, hogy a saját videója nagyban látszik a kártyán; nem tudni, hol használnánk → ne használd, csak kérésre csiszold) | sötét app-kártya: bélyegkép + „your reel / + 8 trial reels / + the carousel”, alatta platformsorok (Instagram, TikTok, YouTube) „ready” → forgó jel → sárga „posted” pipa egymás után; gomb „Post” → „Posting” → „Posted” | R4 34–36 s |
| M06 `kartya_szetvalas` (`elemek_r4_ui.py`, új elem, a `kartya_koteg` érintetlen; JÓVÁHAGYVA 2026-11-29, v3: enyhe ív, szélesebbre húzva (a kép ~82%-a)) | kis álló videókártya (a beszélő legnagyobb arcú kockája) arany „1 VIDEÓ” pillel; a kártya a legyező közepére csúszik és megnő, majd egy távoli közös forgáspontból ENYHÉN ívelt sorba nyílik (a szélsők ±11°, kicsit lejjebb; NEM erős kártyalap-legyező), szellemképpel; az arc a látszó részen; a pill „1 VIDEÓ, {n} VÁLTOZAT”, a végén balra kicsúszik | `n` (6), `szet` (.9), `ivszog` (11), `sugar` (4,85 × kártyamagasság; nagyobb = szélesebb sor, kevesebb átfedés), `kep_t`, `cimke`, `cimke2`, `kozep`, `skala` | R4 31,5–33 s |
Kódolás előtt: buktatok/diszites.md, és az arcra itt sem lóghat semmi (T16 ellipszise és T17 címkéje a fej FÖLÖTT van a referenciában).
Kézhez kötött elemek (T16, T17): a felvételkor TERVEZETT gesztus kell (a felhasználó számol vele). Forgatás előtti szövegnél / rajzkeresésnél jelöld, hol kérsz gesztust; utólag, gesztus nélküli felvételre a kézi `palya` csak végszükség.

## Új elemek (2026-12-05, MZB_26_12_10; állapot: `jóváhagyott` 2026-12-06)
| ID | `elem` | Mit csinál | Paraméterek |
|---|---|---|---|
| D02 + `agy` | `rajz_fent` | KITÖLTÖTT agy oldalnézetben (rózsaszín, kanyargó tekervények, kisagy, agytörzs); `csepp_ido`-nál arany „DHA” csepp hull bele, az agy felragyog, `felirat_ido`-tól alatta `felirat` (alap „OMEGA-3”). Nagytotálon a fej fölé | `csepp_ido`, `felirat_ido`, `felirat`, `meret` |
| D02 + `hal` | `rajz_fent` | KITÖLTÖTT lazac (sötét hát, pettyek, uszonyok, csapkodó farok, buborékok); `rud_ido`-nál alatta panírozott halrudacska csúszik be, piros X („igazi halat, ne halrudacskát”) | `rud_ido`, `meret` |
| D02 + `pirula` | `rajz_fent` | KITÖLTÖTT kapszula (piros/fehér) + 2 tabletta, `x_ido`-nál piros X („mielőtt begyógyszereznénk”); közelin a fej fölé `fix_hely`, `y` .19, `meret` .7 | `x_ido`, `meret` |
| M05 + `tuz`, `robbanas` | `doodle_korvonal` ikonok | kitöltött láng (narancs, sárga mag) és cakkos robbanás-csillag (vörös, sárga mag), a villámok mellé (a felhasználó kérése: düh, kiabálás). 4 ikonnál `ikon_meret` 1,6 (2,0-nál a 4. nem fért el) | `ikonok` |
| G08 ikon `pirula` | `ikonok_athuzva` | kapszula + tabletta vonalikon (kódolva, nem használt) | — |
