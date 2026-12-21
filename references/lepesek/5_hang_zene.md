# 10. lépés: hangeffektek, zene, keverés (`hang.py`)
> Előbb: `references/buktatok/hang_render.md` (csak ez a téma). Márkánkénti eltérés: a márka-referencia (`references/marka/`). Utak: config (`scripts/kozos.py`).

## Hangeffektek
- Könyvtár: config `hangeffektek` (`python -I scripts/kozos.py` kiírja) (`KATALOGUS.md`, `katalogus.json`; CC0).
  Mindig ezzel kezdd; ami hiányzik: `Hangeffektek\_eszkozok\uj_hang.py <csoport> <azonosito> "<név>" "<mire jó>" <max_s> "<keresés>"…`
  (Openverse, CC0, kulcs nélkül; feldolgozva és katalógusba véve).
- Az elemek alap hangjai a könyvtárban vannak (`diszitok.py`, `hangok` attribútum); a `felirat.py` `hang_esemenyek.json`-t ír.
- Bevált párosítás (szakmai gyakorlat): felbukkanás → pop; becsúszó panel/keret → swipe/suhanás; kurzor/kiemelés → kattintás;
  pecsét → pecsét; rajzolás → ceruza; komment → értesítés + üzenetküldés; hook mögöttes szöveg → suhanás, ütős rész →
  impact; **pénz felpörgése → bankjegyszámoló (`penzszamolo`) + a végén „ka-ching” (`penztargep`)**; nem pénz számláló →
  kattogás + ding; „nem elég / hiba” → hiba-hang.
- **Pipa-/ding-hang FELSŐ HATÁRA (2026-11-23, MZB_26_11_24, a felhasználó: „legyen beírva, hogy ennél hangosabb nem lehet”):**
  checklist-pipa és minden hasonló kis visszajelző hang (ding, tick, pipa, kattanás-jelzés) legfeljebb **-22 dB** (a mély
  változat +3 dB-lel). A régi -16 dB-t a felhasználó kétszer egymás után halkíttatta. A `Checklist` ezt alapból adja, a
  `ding_db` param csak tovább halkíthat; kézzel írt `hangok` listában se legyen ennél hangosabb.
- Hangmagasság: eseményenként `"felhang": <félhang>` (`hang.py`, asetrate); egymás utáni azonos effekt ne legyen egyforma magas (checklist: -12 / -6 / 0).
- **KAPU (2026-11-26): `effekt_ellenor.py <mappa>`**, a `hang.py` magától futtatja, és hibánál nem keveri le (az INTV_26_11_09-ben két whoosh és egy csillogás az előző videókból jött át, kézi ellenőrzés mellett). Kivétel: `dobpergés_tadaa_*`.
- **Nagy effekt videónként egyszer (2026-11-20, INTV_26_11_08, a felhasználó):** a nagy effekt (whoosh, boom, impact, riser,
  papírgyűrés, csillogás, számláló-kattogás) egy videóban csak egyszer szólhat, és nem lehet ugyanaz a FÁJL, mint a márka előző 2
  videójában (a típus lehet ugyanaz). A kis UI-hangok (pop, kattanás, swipe, ceruza) ismétlődhetnek. Ellenőrzés: a render után a
  `hang_esemenyek.json`-t vesd össze az előző két videóéval; cserélni a cím `"hangok"`-jával és az elemek `hangok` paraméterével kell
  (a JSON kézi átírása csak az adott keverésre él). (2026-11-26 óta a suhanás KICSI: a ráközelítéseké ismétlődhet.)
- **Hangarány (2026-11-23, STA_26_11_23, MINDEN márkára; `markak.json` `_alap.hangarany`, márkánként felülírható):** a beszéd -16 LUFS; a zene integráltan **22,5 dB-lel alatta** (-38,5 LUFS; iparági ökölszabály 18–25 dB), minden effekt a SAJÁT fájlja mért pillanatnyi (400 ms) csúcshangossága szerint **16 dB-lel a beszéd alatt** (-32 LUFS; ökölszabály 12–18 dB), az elem `db`-je csak ±3 dB hangsúly. Ok: a fájlok saját hangossága 28 dB-t szórt (a `ding_01` -2,7 LUFS-es fájl -13,7 LUFS-en, a beszédnél HANGOSABBAN szólt, a pop -41,5-ön alig), a felhasználó: „a pipálós rész borzasztóan hangos”, a zene „nagyon hangos”, és egy egységes halkítás a halk effekteket eltüntetné. A `hang.py` kulcs nélkül a régi (fájl + elem-dB) működés. `--effekt-db` csak kifejezett kérésre.

- **A hang csak addig szól, ameddig kell (2026-12-19, K1212 → K1219, a felhasználó: „a húsleves-főzés, a WC-lehúzás túllógott a
  szekción; ha 30 s-os vagy 30 perces a fájl, a releváns rész kerüljön be, ne menjen végig csak azért, mert a neve illik”).**
  Az elem hangja alapból az elem végéig (+0,5 s lecsengés, kiúszással) szól (`felirat.py`). Hosszú fájlnál (> 3 s) a releváns
  részt meg kell keresni: `effekt_resz.py <fájl> <hossz>` → kezdőpontok; beírás: `hangok`: `[["<fájl>", eltolás, dB,
  {"kezd": K, "hossz": H}]]`, illetve `extra_hangok` eseményben `"kezd"`/`"hossz"`. KAPU: az `effekt_ellenor.py` (a `hang.py`
  futtatja) leáll, ha 3 s-nál hosszabb fájlnak nincs `hossz`-a, vagy a hang tovább szól, mint az elem.
- **Effektet a KARAKTERE alapján válassz, ne a hossza alapján (2026-11-26, INTV_26_11_09, a felhasználó: „tudod-e, milyen
  dobpergést szoktak bevágni egy nagy reveal előtt?”).** Mérd meg a burkológörbét (100 ms RMS + 6 kHz feletti sáv): erősödik-e,
  van-e záró ütés. **Reveal / ár felfedése előtt: pergődob (snare roll) crescendóval + cintányér-csattanás (crash) PONTOSAN a
  felfedett szó hangenergia szerinti kezdetén** → **MINDIG `04_rajzfilmes/dobpergés_tadaa_01.wav` (a felhasználó választása, 2026-11-26: „bármilyen ilyen szituációban ez jöjjön elő”)**: pergés 2 s → „ta” ütés 2,05 s-nál → „daa” akkord; rövid (≈1,4 s) szünethez `dobpergés_tadaa_01_rovid.wav` (ta-ütés 1,40 s-nál). A ta-ütés a felfedett szó HANGENERGIA szerinti kezdetére kerül (a `hangok` eltolása = kezdet − ütés ideje); mellé ne tegyél pénztárgépet vagy más nagy effektet (a daa-akkord alatt összemosódik). **Kivétel a „nagy effekt nem ismétlődhet az előző 2 videóból” szabály alól** (a felhasználó kifejezetten mindenhová ezt kérte). Tartalék csak kérésre: `dobpergés_reveal_01..03.wav` (CC0, 1,8 s pergés → crash 1,80 s-nál;
  01 egyenletes, 02 erősödő = alap, 03 erősödő + mély ütés). A régi `dobpergés_01..03` (rendezetlen pergés, crash nélkül /
  rimshot-sting) revealhez NEM jó. Új jelöltből 3 mintát küldj HANGFÁJLként, a felhasználó választ.

## Zene
- **Csak vokál nélküli zene, minden ágban (2026-11-23, a felhasználó szabálya).** Ha a felhasználó egy számra azt mondja, hogy vokálos: töröld a zenemappából (Lomtár) és a katalógusból (`ZENEK_OPENVERSE.md`), és többé nem kerül elő. Zenét választáshoz: 3 minta, csak a zene.
- Könyvtár: config `zene` (Pixabay mp3-ak + Openverse, `ZENEK_OPENVERSE.md`).
- Választás: `zene_elemzes.py --min-hossz <videóhossz>` → tempó + ütősség. Talking head-hez pörgős: 120–135 BPM, ütősség > 12
  (a 117 BPM / 9-es „Inspiring Corporate” túl lágy volt). Bevált: Quick Cut Hype Loop (Pixabay, 129). Tartalék: Kozyie (CC0).
  Vokálos számot kerülj (címkében „male/female/vocal”). CC BY → a `hang.py` kiírja a leírásba kerülő sort.
- A zene végig hallatszik: a márka `hangarany.zene_alatt` szerint (alap 22,5 dB-lel a beszéd alatt, lásd fent), beszéd alatt enyhe
  sidechain-lehajlás (~4–5 dB), be/ki úsztatás.

## FORDULÓ zenei mód (2026-12-05, a felhasználó elnevezése: „fordulós zenével”, „FORDULÓ”)
Jelentése: az eleje (fájdalompont, borús rész) alatt **lassú, szomorú zene**, a lelkesítő rész első szavától **gyors, lelkesítő
zene**, egy fájlba keverve. Ha a kérésben „FORDULÓ”/„fordulós zene” áll (vagy körülírva: eleje szomorú, utána pörgős), ezt csináld:
1. A fordulópont: az első szó, ahol a szöveg a problémából a megoldás/lelkesítés felé fordul („De ne aggódj”, „De van megoldás”);
   a vágás után a `szavak_vagott.json`-ból.
2. Zenék (vokál nélkül, 3 mintás szabály itt is, ha bizonytalan): szomorú = lassú zongorás/vonós (bevált: Ehma „Prélude” 1 s-tól);
   gyors = 120–135 BPM, ütős, pozitív (bevált: Blue Dot Sessions „Wingspan”, Quick Cut Hype Loop). A gyors szám legyen
   hosszabb a fordulópont utáni résznél.
3. `zene_fordulo.py <mappa> <szomorú> <gyors> --szo "<fordulópont szavai>" [--szomoru-kezdet 1.0]` → `_zene\zene_fordulo.wav`
   + `fordulo.json`: azonos szintre mérve (szomorú −1,5 dB), a gyors szám erős hangindítása pontosan a szó kezdetére (0,25 s
   beúszás, a szám vége a videó végén cseng le), a szomorú 0,75 s alatt kiúszik.
4. `hang.py … --zene "<mappa>\_zene\zene_fordulo.wav" --zene-kezdet 0` (a `zene_illeszt.py` itt NEM kell). Minden újravágás
   után a `zene_fordulo.py` újra (a fordulópont ideje elmozdul). CC BY: mindkét szám a leírásba.

## Ütemre illesztett zene (2026-11-26, INTV_26_11_10, a felhasználó: „a ritmushoz alkalmazkodó zenei aláfestés”)
- MINDEN videónál: `zene_illeszt.py <mappa> <zene> [--bpm-montazs <BPM>]` a `vag.py` után → a legjobb `--zene-kezdet`
  (a vágások, a hook-cím ütős része és a montázs fázisváltásai a zene hangindításaira esnek; itt 3,5× az átlagnál jobb).
  Minden újravágás után újra (az idővonal eltolódik).
- Beszéd nélküli montázs/betét alatt a zene felhangosítva: `hang.py … --zene-emel <a>-<b>:18` (0,3 s-os úsztatással; a
  montázs így a beszéd szintjén szól). A `hang.py` a végén méri a valódi csúcsot, és -1,0 dBFS fölött magától
  túlmintavételezett limitert tesz a hangsávra (a kép másolva); a „leadás: … LUFS, valódi csúcs …” sort add át.
- Párhuzamos videók (ugyanabban a márkában, egyszerre) ne kapják ugyanazt a zenét.

## Keverés (`hang.py <mappa> <kep.mp4> <ki.mp4> [--cel-lufs -14] [--effekt-db 2]`)
- Beszéd ÁLLANDÓ erősítéssel -16 LUFS-re, a keverék KÉTLÉPÉSESEN normalizálva (mérés → állandó erősítés + limiter): az
  egymenetes dinamikus `loudnorm` a halk részeket (szél, zaj, zene) felhúzta.
- **Utóerősítés (2026-11-26, `_alap.hang_utoerosites`):** a -2,5 dBFS-es limiter miatt a kész fájl ~2 dB-lel a cél alatt maradt; a
  `hang.py` a kódolt fájlon méri a valódi csúcsot és a hangosságot, és a hiányzó erősítést (≤ -0,6 dBFS valódi csúcsig) a hangsávra
  teszi (`utóerősítés: …` sor). Kézi `volume` utólag nem kell.
- **Kicsi és nagy effekt (2026-11-26, a felhasználó):** a KICSI effektek (suhanás/whoosh, swipe, pop, ding/ping, beep, kattintás,
  tap, értesítés, gépelés, ceruza…) ismétlődhetnek, a ráközelítések suhanása is. A NAGY, jellegzetes effektek listája:
  `markak.json` `_alap.nagy_effektek` (pénztárgép, pénzszámoló, impact, boom, braam, riser, glitch, csillogás, fanfár, dobpergés,
  ta-da, taps, gong …): egy videóban csak EGYSZER szólhatnak (a csoport bármely változata; `penztargep_kar` = `penztargep`), a
  `felirat.py` a második előfordulást kiveszi (`hang: … kimarad`). Új nagy effekt a könyvtárban → vedd fel a listára.
- Végső hangosság: alap -14 LUFS; a felhasználó a 2026-11-06-os videónál +50%-ot kért → `--cel-lufs -10.5` (csúcs -0,4 dBFS).
  Kérdezd meg, ha nem egyértelmű; a platformok a -14 körülire halkíthatnak.
- A végső mux: `apad` + `-t <kép hossza>`, NEM `-shortest` (az a hang hosszára vágta a képet: 1222/1225 kocka).

## Pénz: „cash machine” (2026-11-06, MZA_26_11_11)
A felhasználó a pénzes számlálóhoz igazi régi pénztárgép-hangot kért (kar meghúzása + csengő), nem csak pénzszámolást:
`08_penz_vasarlas/penztargep_kar_01.wav` (Openverse CC0, „Vintage cash register”; a kar 0,6 s-nál, a csengő ~2,1 s-nál), a szám
megjelenése előtt 0,6 s-mal indítva, -9 dB; alatta a pénzszámoló -15 dB. A `Szamlalo` ezt adja alapból pénznél.
## Zeneválasztás (2026-11-06)
A felhasználó nem szeret próbálgatni: ha a zene nem tetszik, küldj 3 jelöltet 25 s-os részletben (a videó alá kerülő szakaszból,
`zene_jeloltek\`), és ő választ. Választott itt: Black Box „Epic” (Pixabay) a 31. s-tól. Vokálos (tag: male/feat) kerülendő.
