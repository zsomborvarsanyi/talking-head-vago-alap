# 6. lépés: hook-cím és karaoke (`felirat.py`, `cim.json`)
> Előbb: `references/buktatok/felirat.md` (csak ez a téma). Márkánkénti eltérés: a márka-referencia (`references/marka/`). Utak: config (`scripts/kozos.py`).

## Stílus (MZA, a márka-palettából — `markak.json`, `diszites.json` `beallitas.marka`)
- Betűk: karaoke **Bebas Neue**; cím mögöttes része **Anton** (nagybetűs, magazincímlap-szerű), ütős rész **Anton**;
  kiemelt szó **Playfair Display Italic**; kézírás **Caveat**; sans **Josefin Sans**. Mind latin-ext (ő/ű).
- Színek szerepek szerint: kiemeles (MZA arany #70BBCD), sotet (#40251B), vilagos, figyelmeztet, krem.

## Hook-cím (`cim.json`)
```json
{"kiemeles": "forditott", "kepernyok": [
  {"mogott": "Miért dolgozol *másnak*", "elott": "300-500 ezer forintért?", "mogott_szo": "Miért", "elott_szo": "300-500"}]}
```
- `mogott_szo` / `elott_szo`: a `szavak_vagott.json` egy szava (írásjel- és kisbetű-független egyezés); ha nincs ilyen, a
  szkript érthető hibával leáll. Egy képernyő a mögöttes szó kimondásától a következő képernyőig / a cím utáni első szóig tart.
- **Az ütős rész az ELSŐ szavára lép be, soha nem az utolsóra (2026-12-06, MZA_26_12_10, a felhasználó: „az utolsó szóra jön ki
  a felirat, de annyi idő alatt el kellene tudni olvasni… mindig előbbre kéne rakni”):** az `elott_szo` az `elott` szöveg első
  (kimondott) szava (`"elott": "ezer *a munkahelyed* mellett"` → `"elott_szo": "ezer"`, nem „mellett”). A `felirat.py` ezt
  magától is így teszi (`markak.json` `_alap.cim_elott_elso_szo`, `[i] cím: … első szavára`); ha az első szó el sem hangzik
  (átfogalmazott cím), `[!] CÍM KÉSŐN` → az `elott` eleje a kimondott szó legyen.
- A címet a díszítés-látványtervvel EGYÜTT hagyatd jóvá (jóváhagyás 2), `--allokep`-pel a cím 2–3 pillanatáról is.
- Általában EGY képernyő; csak hosszú horognál kettő. A címszöveg lehet tömörebb, mint ami elhangzik: te javasolod (a
  felosztást is: mi kerül az alak mögé, mi elé), a felhasználó jóváhagyja.
- **Mögött:** az alak (RVM-maszk, éles szél) mögött, nagybetűs Anton, soronként a teljes szélességre (0,94 W) méretezve,
  max. 2 sor; a sortörés az, ahol a kisebbik sor betűmérete a legnagyobb. Magasság: ~12% takarás (6–20%), olvasható maradjon.
  `*csillag*` = kiemelt szó; `kiemeles`: `forditott` (sötétkék betű, arany körvonal — a felhasználó választása),
  `arany`, `krem` (túl erős), `uveg_betu` (üvegből készült betű, opció a jövőre), `uveg_kek`, `uveg_kivagott`.
- **Előtt:** Anton, max. 2 sor, ~.70 magasságban, árnyékkal; a kimondásához igazítva lép be.
- **Belépő animáció:** változatos készletből (`ANIM`), képernyőn belül és két egymás után sem ismétlődik; a sorsolás md5-ös
  magú (determinisztikus — a `hash()` folyamatonként véletlen).
- **Olvasási idő:** képernyőnként ≥ 0,5 s + 0,30 s/szó (az ütős rész ≥ 0,4 + 0,3 s/szó); a képernyő vége kötött (a mondat
  végén eltűnik), ezért hosszú szövegnél a belépés KORÁBBAN indul a kimondásnál. Ha így sem fér ki: `[!] RÖVIDÍTSD`.
- **Két betű a cím MINDKÉT sorában (2026-11-21, MZA_26_11_25, a felhasználó szabálya, minden címes márkára):** a cím alap
  betűje (Anton) mellett a mögöttes sorban ÉS az előtte álló (ütős) sorban is legyen legalább egy kiemelő betűs rész:
  `"mogott": "Ott voltam *a legalján*"`, `"elott": "*Nulla* forint a számlán"`. Több szavas kiemelés egy csillagpárban egy
  betűvel jelenik meg (a `*a legalján*` mindkét szava dőlt Playfair). Az ütős részben a `*csillag*` kapcsolja be a szavankénti
  kiemelést (dőlt Playfair fehér, a többi Anton arany); csillag nélkül a régi, egybetűs működés marad. Ne az egész sort jelöld ki.
- A cím alatt nincs karaoke.
- **Nincs fehér a címben (2026-11-23, MZB_26_11_24, a felhasználó: „a fehér … elugrik a képtől, vegyük ki annak a lehetőségét”):**
  `markak.json` `"cim_feher": false` (MZA, MZB, INTV) → az ütős rész kiemelt (csillagos) szava is a „forditott” stílust kapja
  (sötét betű, arany körvonal), a `serif` ütős rész arany. Kapcsoló nélkül (STA, STB) marad a fehér.
- **Mögöttes cím magassága kézzel:** képernyőnként `"mogott_y": 0.30` (a sor közepe, 0..1) felülírja az automatikus
  (~12% takarású) helyet. MZB_26_11_24: a felhasználó „egy kicsit följebb” kérte, 0,37 → 0,30 (takarás 5%) lett jó.
- **Nagytotál, kicsi fej (2026-12-06, MZB_26_12_07, a felhasználó: „rácsúszik az arcomra a felirat”):** a kis fej maszkja durva,
  a vágás eleji kockákon el is csúszik → a mögöttes cím NE a fej magasságában álljon: `"mogott_szel": 0.78` (kisebb, 2 sor) +
  `"mogott_y"` úgy, hogy a cím alja a fejtető (rvm_cache.npy maszk legfelső sora a képernyő alatt) fölött legyen. Állóképen a 0,1–0,5 s-t is nézd.
- **Semmi nem lehet előre kiírva (2026-11-18, INTV_26_11_03, a felhasználó szabálya, minden márkára):** a cím (mögött ÉS előtt)
  csak azt írhatja ki, ami a megjelenése pillanatáig már ELHANGZOTT; a lényeget (megoldás, ár, csavar) sosem előzheti meg.
  Az olvasási idő miatti korábbi belépésnél a `felirat.py` jelez: `[!] ELŐRE KIÍRVA` → rövidebb `elott`, vagy későbbi
  `elott_szo`/`vege_szo`. Ugyanígy a díszítések: szöveget/számot kiíró elem `eltol`-ja ne legyen negatív.
- **Cover-kocka (2026-11-18):** a teljes cím egy kockája automatikusan a videó legelső kockája lesz (`cim_kocka.json` →
  `hang.py`, részletek: `6_render_javitas.md`). Ezért a cím 1. képernyője önmagában is működjön borítóként.

- **Kevert betűs cím (2026-11-20, INTV_26_11_08, a felhasználó: „a címben többfajta betűtípus legyen keverve”):** `cim.json`
  `"betu_mix": true` (vagy stíluslista: `anton`, `kiemelt`, `montserrat`, `caveat`) → a mögöttes és az előtte álló rész szavai
  váltakozó betűvel (Anton, dőlt Playfair, Montserrat Black, Caveat). Sötét háttér előtt a `kiemeles: "arany"` olvasható (a
  `forditott` éjkék betűje a sötét faburkolaton eltűnt).
- **Cím hangjai (2026-11-20):** alapból whoosh_rovid_01 + impact_02; `cim.json` `"hangok": {"mogott": [fájl, dB], "elott": [fájl, dB]}`
  felülírja (ha a nagy effektek nem ismétlődhetnek, lásd `5_hang_zene.md`).

- **Szám a címben: óriásszám a háttérben (2026-11-26, INTV_26_11_14, a felhasználó: „ha van szám a címben, lehet azzal is játszani,
  hogy egy hatalmas szám a háttérben, és úgy jön hozzá a szöveg… nem kell mindig szóként kiírni”, minden címes márkára):** a
  kimondott számot SZÁMJEGGYEL írd (két → 2, tizennégy → 14), a mögöttes rész csak a szám (`"mogott": "14"`, vagy `"2+2"`
  szóköz nélkül), képernyőnként `"mogott_max": 760–980` (px; alapból 330 a korlát) → a szám a fél képet betölti az alak
  mögött, az ütős rész a hozzá tartozó szó(ka)t adja (`"elott": "millió *alatt*"`). Több szám a horogban = képernyőnként egy
  óriásszám (INTV_26_11_14: „2+2” / „háló, fürdő”, majd „14” / „millió alatt”). A következő képernyő `mogott_szo`-ja lehet a
  szám UTÁNI szó is, ha az előző képernyő ütős része különben a kimondás előtt jelenne meg (`[!] ELŐRE KIÍRVA`).
  Óriásszámnál a körvonal se oldalt, se alul nem vágódhat le (a felhasználó kétszer jelezte): a kód alapból 0,80 W-ra
  méretez (`mogott_szel`) és az utolsó sor alját nem vágja (`teljes_alj`); render után a 0. kockán nézd meg a szám ALJÁT is.

## Karaoke
- Egy sor, max. 4 szó, írásjelnél vagy 0,45 s-nál hosszabb szünetnél tör; az éppen kimondott szó arany; 100 px Bebas Neue.
- **Folyamatos arckerülés (2026-11-07, STA_26_11_12; a felhasználó szabálya: a felirat SOHA nem kerülhet az arcra, se díszítés
  előtt, közben, se utána).** A 4 sáv (felső .19, közép-felső .36, közép-alsó .60, alsó .74) csak a kedvelt hely
  (`sav_sorrend`); a valódi hely folyamatos. A darab VALÓDI szövegdobozát (szélesség, magasság) a darab MINDEN kockáján
  összeveti a kimeneti arc-dobozzal (+2,5% ráhagyás, a díszítések átalakítása után), a díszítések foglalt sávjával és a
  tiltott zónákkal (.11 fölött, .82 alatt, jobb oldali ikonok); a kedvelt sávhoz legközelebbi szabad magasság nyer, az előző
  hely előnyben (ne ugráljon). Ha nem fér: 0,85 / 0,72-es betű; ha úgy sem: a darab (rész) rejtett. Inkább nincs felirat,
  mint az arcon.
- **Részek a képváltásnál:** ha egy darab átnyúlik egy kép-elem (punch-in, frame break, keret, osztott kép) elején/végén,
  ott részekre bomlik, és minden rész saját helyet kap (a vágással egy kockán vált). A 0,25 s-nál rövidebb, máshova eső
  rész kimarad (villogás ellen).
- **Végellenőrzés** minden futásnál: `felirat-arc végellenőrzés: 0 ütköző darab (rendben)`. Ha nem 0, NEM adható le.
  Hibakereséshez: `KAR_DEBUG=<másodperc>` kiírja az adott rész akadályait. A napló (`sav_naplo.json`) részenként `y`, `skala`.
- Az arc-doboz az archálóból jön MINDEN kockán; tartalékként a multiclass ARC osztálya. A haj csak a fej tetejét tolja
  feljebb (vállig érő hajnál az „áll” különben .78-on volt a valódi .62 helyett).
- **Elengedés:** ha a díszítés kiírja, ami elhangzik (`kiirja`), vagy nincs arcmentes hely, a karaoke arra a darabra (részre)
  eltűnik. Osztott képnél a választóvonalon, keretes módban a kártya alatt fut, ha ott sincs arc; különben a rendes keresés dönt.
- A punch-in közepe úgy áll be, hogy a nagyított áll legfeljebb .70 legyen (`all_max`, kikapcsolás: `"kar_hely": false`):
  így a ráközelítés alatt is elfér a felirat az áll alatt.

## Mögött és előtt ne folyjon össze (2026-11-06, MZA_26_11_11)
Az ütős rész (előtt) alapból .70-en van, de legalább 6% hézag kell a mögöttes cím alja alatt (automatikus); ha két sorban így
nem fér a .82-es alsó UI-sáv fölé, EGY sorba kerül kisebb betűvel. Kézi felülírás: `cim.json` képernyőnként `"elott_y"`.
Rövid horognál (≈2,3 s) a cím legyen 3–5 szó (pl. „*Unod* már, / hogy csóró vagy?”), különben `[!] RÖVIDÍTSD`.

## A cím vége: `vege_szo` (2026-11-07)
Alapból a cím az ütős rész utáni első mondatvégi szóig (?.!) marad. Ha ez túl korai (rövid horog → `RÖVIDÍTSD`) vagy túl
késői (két mondatos horognál a következő díszítés a címre lógna): az utolsó képernyőn `"vege_szo": "untam."` (+ opcionális
`"vege_szo_hanyadik"`): a cím ennek a szónak a végéig marad, a karaoke az utána jövő szóval indul.

## Márkánkénti karaoke (2026-11-06, `markak.json` → `karaoke`)
- MZA és MZB: fehér Bebas, fekete körvonal, az aktív szó ARANY betű (#70BBCD; a MZB aranya ugyanaz, nem sárga). MZB-nál csak a
  sötét szín más: 2026-11-07 óta az Promó mélyzöldje **#4D1F49** (a felhasználó kérése; előtte #1F1811 volt).
- Dóra (STA): NINCS hook-cím (`cim.json` nélkül a karaoke az első szótól megy, 2026-11-07). Elrendezés a `STA_2026_10_29`
  referencia szerint: 1–3 szó (`max_szo`), egy sor, alsó sáv előnyben (`sav_sorrend`), az arckerülés és a tiltott zónák
  ugyanúgy döntenek. Fehér Bebas, fekete körvonal, az aktív szó fehér betű **#166231 bordó dobozban** (`aktiv_hatter`). A grafikához a
  sarakoczka.com színei: arany #51ABC8, rose-taupe #5D9077 (körvonal/panel), sötét rózsa #3D6B54, #62B7D4, #F5F5F5.
- Forrás: a márka saját feliratszabályai (márkánkénti cím- és feliratszabályok) + a felhasználó.
