# 7–8. lépés: díszítés (motion graphics, keretezés, B-roll) és színkorrekció
> Előbb: `references/buktatok/diszites.md` (csak ez a téma). Márkánkénti eltérés: a márka-referencia (`references/marka/`). Utak: config (`scripts/kozos.py`).

## Folyamat
1. **Javaslat** a szövegből (`szavak_vagott.json`): érzelmi csúcspont, szám/pénz, felsorolás, kérdés, CTA → elem a
   katalógusból (`references/elem_katalogus.md`). Sűrűség ~40 s-ra: 4–6 nagy esemény (6–8 s-onként) + pár kicsi, a hosszú
   beállításokban punch-in. „Ennél a fajta videónál nem kell túlzásba vinni.” Táblázatban add át: idő, elhangzik, elem, súly.
1b. **Rajzkeresés (KÖTELEZŐ, a látványterv előtt; 2026-11-14, a felhasználó: „a rajz tök sokat segít”, „bőven tudunk ilyen
   helyeket találni”).** Nincs előre megírt szólista: olvasd végig a szöveget mondatonként, és kérdezd meg minden mondatnál:
   *mit tudnék ide egyszerű vonalrajzzal lerajzolni, amitől hang nélkül is érthető, miről beszél?* Tárgy (zakó → zakó,
   karácsony → karácsonyfa, mérleg → mérleg), hely és mozgás (ugyanitt voltam → térkép X-szel, út → hegy), változás
   (csökken → lefelé ívelő görbe, 30 kiló → mérleg 100 → 70), érzés (szív, villám, felhő), szám (számláló). Minden
   találatot írj a `diszites.json` `"rajzkereses"` listájába:
   `{"t": 4.2, "szo": "karácsonyra", "jelent": "a pénzt karácsonyi ajándékra szánja", "rajz": "D03"}` vagy
   `"rajz": "kihagy: a cím alatt nincs hely, és 1 s-mal később jön a hegy"`. A `rajz` egy `elemek`-beli `id`; ha a témához
   még nincs rajz, **rajzolj új témát** (`elemek_rajz2.py`, `elem_katalogus.md`), ne cseréld szövegre. Hely a cím mellett / a
   fej fölött is van: a hook-cím `vege_szo`-ja után a rajz a fej fölé jöhet. Legalább egy jelölt ~8 s-onként; a
   `felirat.py --allokep` enélkül leáll (`RAJZKERESES_KESOBB=1` csak javítókörhöz, ha a terv már jóvá van hagyva).
1c. **Illik-e a rajz a helyzethez:** a `jelent` mezőt a MONDAT értelméből írd, ne a szóból (a „felfújt” lehet lufi, de ha a
   mondat azt mondja, „ne fújd fel a dolgot”, akkor áthúzott lufi kell). Az állóképen nézd meg: hang nélkül is kiderül a
   rajzból, miről szól a mondat? Ha nem, cseréld. A látványterv-táblázatban add át a `jelent` oszlopot is.
1d. **Ismétlődés:** a `felirat.py` kiírja `[!] ISMÉTLŐDÉS …`, ha egy rajzos elem (elem + téma) a márka legutóbbi 3 videójának
   valamelyikében már szerepelt (`<munkamappa>\_diszites_naplo.json`). Ilyenkor másik elem, vagy ugyanannak **új
   rajzváltozata** (pl. `karacsonyfa2`: más forma, más mozgás). Ami minden videóban visszatér (számláló, mentés-ikon), abból
   2–3 változat legyen, és felváltva menjenek. Kivétel: a K06 Promó-telefon (a termék maga).
1e. **Referencia-elemek (KÖTELEZŐ MZA-en és MZB-on; 2026-11-14, a felhasználó: „vannak kártyák a referenciavideókból, de
   magától nem használja őket”).** A 3 referenciavideóból kódolt elemekből (`elem_katalogus.md` „Referencia-elemek”:
   papírkivágás, óriásszó, szókártya, időzítő, chat, cikkfal, kártyaköteg, előtte-utána, orbit stb.) **20 s-onként legalább
   egy, mind különböző**, és egyik sem lehet benne a márka kirakási sorában ±2 videón belül. Nincs előre megírt
   „mikor melyik” lista: olvasd végig a szöveget, és mindegyiket oda tedd, ahová a mondat értelméhez **a legjobban illik**.
   A `felirat.py` kiírja a választhatókat (elöl a sosem / rég használtak: ezeket részesítsd előnyben), és a látványterv
   leáll, ha kevés vagy ismétlődik (`REFELEM_KESOBB=1` csak javítókörhöz). Napló: `<munkamappa>\_diszites_naplo.json` `"ref"`.
   A még nem jóváhagyott (`kódolva`) elem első használatát a látványterven és a 3. jóváhagyás üzenetében külön jelezd
   („új elem, első használat: T12 papírkivágás, 12,4 s”): a mozgást a felhasználó az előnézet-videón ítéli meg (2026-11-14,
   külön bemutató nem kell). Ha a videót jóváhagyja, az elem a katalógusban `jóváhagyott`; ha kifogásolja, javítás, és a
   kifogás a katalógus sorába kerül.
2. **Látványterv (jóváhagyás 2):** írd meg a `diszites.json` tervezetét, majd `felirat.py <mappa> --allokep t1,t2,…` (minden
   elem csúcspontja ≈ t0 + 0,7·hossz, és a cím 2–3 pillanata) → `allokep_*.png` a valódi motorral és ütközésvizsgálattal.
   Fűzd tervlapba (ffmpeg `hstack`, 6–7 kép), és küldd el. Inkább mutasd, mint írd — a felhasználó a képből látja,
   ugyanarra gondoltok-e. Új (még nem kódolt) elemnél előbb kódold le a `diszitok.py`-ba, és úgy mutasd.
2b. **Látványterv-kapu (2026-11-26, INTV_26_11_09, a felhasználó: „nem álltunk meg díszítés tervére, és nem is hagytam jóvá
   semmit”):** a teljes `felirat.py --ki` render leáll, amíg a `diszites.json` `beallitas.latvanyterv_jovahagyva` nem `true`.
   A tervlap elküldése után VÁRJ a válaszra; párhuzamos „előre renderelés” tilos (a felhasználó az előnézet előtt akar dönteni).
   Javítókörben a `reszleges.py` nem érintett. Kapcsoló: `markak.json` `_alap.latvanyterv_kapu`.
3. **Beépítés:** `<mappa>\diszites.json` → a `felirat.py` rendereli. Az ütközésvizsgáló naplóját (`ütközés: …`) olvasd el.

## Valós tárgy = valós kinézet, kártya-nyilvántartás (2026-11-26, INTV_26_11_10)
- Ha a mondat valós, felismerhető jelre utal (közúti tábla, márkás kút, repülőtér), a rajz a VALÓDI jelet kövesse (pl. a KRESZ
  F-020 / F-004 tábla), ne doodle-t; a minta a Wikimedia Commonsból (`Hungary road sign <kód>`).
- INTV: minden videóban kártyás díszítés és (ha van) montázs-technika, márkán belül nem ismétlődhet: `references/marka/intv_kartyak.md`,
  tervezéskor „foglalva”, jóváhagyás után „kész”. Párhuzamos session (más gépen is) ugyanide foglal; a szinkron viszi.
- A párhuzamosan készülő, ugyanazon márkájú videó rajzai és nagy hangeffektjei is számítanak az ismétlésnél (`_diszites_naplo.json`,
  a másik mappa `hang_esemenyek.json`-ja).

## `diszites.json`
```json
{"beallitas": {"marka": "MZA", "szinkorrekcio": "termeszetes", "szin_erosseg": 0.5, "zene": "<fájl a zenemappában>"},
 "elemek": [
  {"id": "G03", "elem": "szamlalo", "szo": "1", "hanyadik": 1, "eltol": 0.0, "hossz": 1.9,
   "param": {"cel": 1000000, "utotag": " Ft", "ragyog": true, "mod": "sima"}},
  {"id": "G10", "elem": "analitika", "szo": "szám", "eltol": -0.3, "hossz": 1.9, "param": {"mod": "keret"}},
  {"id": "M07", "elem": "osztott_broll", "szo": "munkahelyre,", "hossz": 1.6, "param": {"fajl": "pixabay_215751.mp4", "kezdet": 3.0}}]}
```
Elemek (`diszitok.ELEMEK`): `cimsor`, `szamlalo`, `naptar`, `mero`, `ikon_pecset`, `analitika`, `buborek`, `mentes_ikon`,
`komment` (rétegek); `punch_in`, `frame_break`, `osztott_broll`, `keret` (kép-elemek). Közös paraméterek: `mod`
(`auto` | `keret` = mindenképp keretes | `sima` = soha), `max_skala`, `kiirja`, `hangok` (felülírja az alap hangokat).
Új elem: osztály a `diszitok.py`-ban (`rajzol(t, ctx)` → PIL RGBA, vagy `kep(f, t, ctx)`), `hangok` alapértékkel,
felvéve az `ELEMEK`-be és a katalógusba (`terv` → `kódolva` → `jóváhagyott`). Jóváhagyott elemet ne írj át; újat adj hozzá.

## Ütközésvizsgáló (`utkozes_megoldas`) — az arcra semmi
- Az elemet 7 időpontban lerajzolja (csak a látható rész: alfa > 90), és összeveti az arc KIMENETI helyével (a kép-elemek —
  punch-in, frame break, osztott kép, keret — átalakítása után, +3%) és a tiltott zónákkal, az elem teljes ideje alatt.
- Jelöltek: a LEGNAGYOBB méret előbb (1,4-ig, `max_skala`), aztán a legkisebb eltolás (±1,5% lépés), tükrözés utoljára;
  oldalt ≥ 3% margó. Ha egyik sem jó: keretes mód. Ha már keretes a kép (frame break, osztott): legkisebb átfedés.
- Fej-doboz: a teteje a ±2 kocka minimuma (a haj is benne — az archáló a homloknál végződik), a többi ±4 medián.
  Hibakeresés: `UTKOZES_DEBUG=<elem-id>`.
- **Fejhez kötött elem** (gondolatbuborék): saját helyet számol a simított fej-helyből, a vizsgáló nem tolja (különben a
  körök nem a fej felé mutatnak).
- Egy elem szélessége a VÉGSŐ szöveghez méretezve (≤ 0,80–0,90 W), különben rajzoláskor levágódik.
- Két elem ne legyen egyszerre ugyanott; elemenként egyedi idősáv. Címsor frame break közben: csak ha a fej már lent van.
- Kockánként követő kép-elem (punch-in, osztott kép) RÖGZÍTETT középponttal (a követés rángatott).

## Kép-elemek
- **frame_break (K01):** kártya középen, a fej felül, a láb alul lóg ki, a láb a képernyő aljáig ér (skálázás az alsó él
  körül, kártya .46–.85). Ne indítsd elmosódott kockán. Kell hozzá RVM-maszk (a `felirat.py` kiszámolja).
- **osztott_broll (M07/K04):** fent B-roll, lent a beszélő (arc az alsó fél felső részén), karaoke a vonalon.
- **keret (K04):** a videó fent kártyában (0,46), alatta a grafika — a felhasználó kérésére vagy automatikusan.
- **punch_in (C01):** 1,35× (alap; 2026-11-07: az 1,12–1,25 egy folyamatos snitten belül kamera-ugrálásnak, hibának hatott, legalább 1,3 kell), kemény ugrás rövid suhanással, mondathatáron, hosszú beállításokban; ne a hook-cím alatt.

## B-roll (`pixabay.py`, közös katalógus: `<broll>\`)
- Mindig ELŐBB a katalógus: `pixabay.py katalogus <szó>`; ha nincs megfelelő: `pixabay.py keres "<angol kulcsszavak>"`, a
  kiválasztott: `pixabay.py letolt <id> --tema "<magyar téma>"` (a közös `<broll>\` mappába kerül); a
  `diszites.json`-ban csak a fájlnév kell (`"fajl": "pixabay_<id>.mp4"`, a felirat.py megtalálja). Használat után
  `pixabay.py hasznalt <id> <videónév> "<melyik mondatnál>"`. A katalógus (`BROLL_KATALOGUS.md`) mindig naprakész legyen.
- Legalább félképernyős (osztott) vagy teljes képes 1,5–2,5 s; csak hosszabb beszélő szakaszra; az arcra soha.

## Színkorrekció (`szinkorrekcio.py`, automatikus, klipenként)
Fehéregyensúly (középtónusokból, mérsékelve), expozíció/kontraszt (percentilis), csúcsfény-tömörítés, a klipek egymáshoz
igazítva. Look: `termeszetes` (alap) | `elenk` (vibrance, bőrtónus-védett: élénkebb táj, változatlan arc) | `marka` | `filmes` | `eredeti`; `szin_erosseg` alap 0,5 (az 1,0 a felhasználónak erős).

## Tartalék hely: a fej ALATT (2026-11-06, MZA_26_11_11)
Közeli képen a fej teteje és a platform-UI között alig ~9% marad: a széles elem (pl. „1 000 000 Ft” + bankjegyek) sehol nem fért
el, és „sima” módban a vizsgáló a legkisebb átfedést fogadta el → az ARCRA lógott. Most: ha fent/oldalt nincs ütközésmentes
hely, a vizsgáló a fej alatti sávot (mellkas előtt, .58–.74) próbálja (1,0→0,6 skála), csak utána jön a keret / legkisebb
átfedés. A napló „FIGYELEM: az arcra lóg!”-ot ír, ha mégis átfedés maradna — ilyenkor javítani kell (mod, hossz, elem).

## Méret, sűrűség, B-roll (2026-11-06, MZA_26_11_11, 2. kör — a felhasználó szabályai)
- **A díszítő szöveg SOHA nem lehet kisebb a karaokénál (100 px Bebas), inkább legyen nagyobb.** Kód: `min_skala` (elemenként:
  címsor 0,9 — a kis sora JOS 110; számláló 0,75; akku 0,9; param `min_skala` felülírja). Ha fent nem fér ki ekkorában: a fej
  MELLETT (másik oldalán), aztán a fej ALATT (mellkas előtt), végül keretes mód. Kicsinyítés helyett mindig áthelyezés.
- **Hosszú snit:** 3 s-nál tovább ne legyen „üres” szakasz (vágás, díszítés, punch-in, B-roll nélkül) — a felhasználónak a 20 s-os
  ülős snit a kevés díszítéssel túl hosszú volt. A `felirat.py` kiírja: `[!] HOSSZÚ ÜRES SNIT a–b s`. Töltsd motion graphics-szel,
  ráközelítéssel vagy B-rollal (a felhasználó mindegyiket elfogadja).
- **Teljes képes B-roll a vágáson (2026-11-26):** ha a széle 0,25 s-on belül van egy vágáshoz, a `felirat.py` a vágás
  kockájára igazítja (eleje a vágás kockájától, vége a vágás előtti kockáig): 1 kockányi villanás / az előző snit takarása
  nem fordulhat elő. A kemény vágásra eső B-roll nem kap „VÁGÁSRA CSÚSZIK” jelzést.
- **B-roll:** hosszú snitben legyen 1–2 B-roll is. `osztott_broll` + `"teljes": true` = teljes képes B-roll (kemény vágás be/ki,
  1,7–2,0 s); a karaoke rajta a rendes sávban. Osztott képnél a karaoke a B-roll ALSÓ részén (.40), nem a választóvonalon (ott a
  homlokra lógott), és csak arra a darabra, amelynek nagyobbik fele az osztott kép idejére esik (különben utána az arcra lógott).
- Karaoke-sáv: az áll alatt 8% hézag (a fej-doboz az állnál ér véget; 4%-nál a szakállra lógott).
- A naptár (G11) kis feliratai a karaokénál kisebbek → csak nagy, egyszerű elemet használj, vagy címsort.
- **Rajz-arány (2026-11-09, a felhasználó szabálya, minden márkára):** a kiemelések (időben átfedő réteg-elemek csoportja)
  legalább **40%-ánál** legyen rajz is (D01 `rajz`, `ikon_pecset`, `pulzus`, `akku`, `mero`, `szamlalo`, `analitika`…), ne
  csak szövegdíszítés (`cimsor`, `buborek`, `komment_*`). A `felirat.py` kiírja: `rajz-arány: X/Y (Z%)`, 40% alatt a hiányzó
  időpontokkal. Ha a témához nincs rajz, rajzolj új D01-témát (lásd `elem_katalogus.md`).

## Mentés-felhívás („mentsd le”) — általános szabály (2026-11-21)
Mindig NAGY ikon a fej fölé / a felső sarokba (`mentes_ikon`, alapból nagy; vagy a D01 `rajz` `mentes`), nem kicsi ikon a kép alján. A két változat felváltva menjen (ismétlődés-szabály).

## Vágászóna automatikusan (2026-11-26, `_alap.vagaszona_auto`)
Ha egy díszítés VÉGE legfeljebb 1 s-mal lóg a vágás előtti 0,6 s-ba (pl. újravágás után rövidebb lett a klip), a `felirat.py` a végét
magától a vágás − 0,6 s-ra teszi (`vágászóna: …` sor), ha utána is marad ≥ 0,8 s. A belógó ELEJÉT (vágás után 0,6 s-on belül) kézzel javítsd.

## Olvasási idő (2026-11-21, MZA_26_11_25, a felhasználó szabálya: „miután az adott szövegrész teljesen betöltődött, utána
legyen még ideje elolvasni”; a „kövess be / Írd kommentbe: ÉRDEKEL” kártyát 2,2 s alatt nem lehetett végigolvasni)
- Minden szöveges díszítés (cím, felirat, címke, buborék, kulcsszó stb.) a szövege TELJES betöltődése után még legalább
  **0,4 s + 0,3 s/szó** ideig kint marad. A `felirat.py` számolja: betöltődés = az elem `betoltes` attribútuma (alap 0,4 s;
  `NagySzam`: a pörgés, `ProfilCta`: 1,3 s + a kulcsszó betűi) + a `kesleltet` param; a szavakat a szöveges paraméterekből
  (`szoveg`, `elso`, `masodik`, `mondat`, `kulcs`, `cimke`, `kulcsszo`, `nev`, `felirat`, `sorok` …) számolja.
- Ha kevés: `[!] OLVASÁSI IDŐ KEVÉS`, és a látványterv/render LEÁLL azoknál a márkáknál, ahol a `markak.json`-ban
  `"olvasasi_kapu": true` (MZA, MZB, INTV). Javítás: hosszabb `hossz`, kevesebb szó, vagy szöveg nélküli elem (rajz, ráközelítés).
  Ha a vágás előtti 0,6 s-os tiszta sáv miatt nem fér ki, NE rövidítsd a szöveget olvashatatlanra: válassz szöveg nélküli elemet.
- Új szöveges elemnél adj meg `betoltes`-t (s, vagy `staticmethod(lambda p: …)`), ha a szövege később áll össze.


## Háttér-élénkítés maszkkal (2026-11-28, MZA_26_12_02, a felhasználó: „a háttérbe annyi színt, amennyit lehet, az arc ne változzon”; jóváhagyva 2026-11-28)
`diszites.json` `beallitas.hatter_szin: {"look": "hatter", "erosseg": 1.0}` → a `felirat.py` az RVM alak-maszkkal szétválasztja a
képet: az alak a rendes lookot kapja (`termeszetes`), a háttér a `szinkorrekcio.py` `hatter` lookját (telít 1,28, vibrance 0,7,
enyhe meleg). A kapcsoló nélkül a régi működés marad. Mellékhatás: a zöldes zuzmó cián felé tolódik.
**Kártya-legyező (M06) kamera felé sétáló snitten:** a méretet a legszűkebb (közeli) pillanathoz igazítja → csak a nagytotálos
szakaszra tedd (itt 2 kártya, `koz` a kimondáshoz), a közelibe érve a helyszínt háttércsere mutassa.

## Elnevezett színprofil: `elenk_zold` („élénk zöld”, 2026-11-28, MZB_26_12_01, a felhasználó: „a háttér legyen élénk, a zöldek jöjjenek ki, az arcszínem, testszínem ne változzon meg… legyen rá elnevezés, hogy ne kelljen minden alkalommal elmondani”)
Ha a kérésben ez a név (vagy „élénk zöld színkorrekció / színezés”) szerepel: `diszites.json` `beallitas.szin_profil: "elenk_zold"`,
mást nem kell beírni. A `felirat.py` a `szinkorrekcio.PROFILOK`-ból tölti ki: az alak `termeszetes` 0,5, a háttér (RVM alak-maszkon
kívül) `hatter_zold` look (telít 1,18, vibrance 0,6, `zold` 0,55: a sárgászöld–zöld árnyalatok telítettebbek, a sárgászöld a zöld
felé fordul, kicsit világosabb; bőrtónus-védelem). A kézzel megadott `beallitas`-kulcsok felülírják. Új profil: a `PROFILOK`-ba.
Olcsó változat (2026-12-12, jóváhagyott „D”): gépenkénti kapcsoló `~/.config/videovagas/config.json` `"elenk_zold_olcso": true`. Ekkor a
háttér-színezés nem kér teljes videós RVM-et (csak a címig / maszkot kérő elemekig fut), a háttér a kis alakmaszkon kívül kapja a
`hatter_szin` görbéjét + erős zöld–kék telítést (`szinkorrekcio.hatter_olcso`), az RVM-es kockákon is. Kapcsoló nélkül a régi út.
