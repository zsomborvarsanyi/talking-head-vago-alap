# Buktatók: díszítés, ütközésvizsgáló, látványterv (7. lépés)

- (2026-11-23, MZA_26_11_24) **Közelin a „mentsd le” rajz nem fér a fej fölé:** keretes módban kicsi lett és elmosott háttér
  előtt állt, `sima` módban az arcra tolódott, a G14 a mellkasra csúszott (kicsi). Bevált: **hátralépés** (`frame_break`,
  `"kartya": false`, `"kicsinyit": 0.38`, a vágás után ≥ 0,6 s) + a rajz `mod: sima`, `x` .5, `y` .19, `meret` 1,0, a hátralépés
  vége előtt ~0,2 s-mal ér véget. Ugyanígy a záró ajándék („A MEGOLDÁS”). A cikkfal (M03) keresősávja alapból apró:
  `meret` .55, egyetlen rövid keresés.
- A díszítés rögzített „foglalt területe” felülírta az áthelyezett helyet → mindig a vizsgáló adja.
- A vizsgáló az első jó helyet fogadta el kicsinyítve → a legnagyobbat keresse; a halvány ragyogás ne számítson.
- Amit a felhasználó jónak tartott, ne tegye a szkript keretes módba; amit keretbe kért, oda kerüljön (`mod`).
- Fehér háttér-négyzet az ikon mögött: nem kell; csak maga az ikon animálódjon.
- Kockánként követő középpont „rángat” → rögzített középpont a szakaszra.
- (2026-11-06) A „sima” módú elem a legkisebb átfedést fogadta el → az arcra lógott → tartalék hely a fej alatt; a napló
  „FIGYELEM: az arcra lóg!”-ot ír. A kicsinyítés 0,5-ig ment → a szöveg kisebb lett a karaokénál → `min_skala`.
- (2026-11-07) Saját helyet számoló (fejhez kötött) elem: ellipszis-pálya átlósan az arcra visz → téglalap-pálya; a
  láthatatlanná váló elem a látványterven „semmi sincs ott” hibaként jelenik meg → mindig több időpontban nézd.
- (2026-11-07) Szóródó díszítés (pénz, pirula) ne hulljon lefelé a fej fölül: oldalra szóródjon, és halványuljon el.
- (2026-11-07) Kis ráközelítés (1,12–1,25) egy snitten belül hibának, ugráló képnek látszik → punch-in legalább 1,3 (alap 1,35).
- (2026-11-07) A kockánként követett pálya (fej_kartyak v1) rángatott → rögzített pálya a szakasz mediánjából. Mindig keresd
  meg a felhasználó referenciájának adott részét (`references/referenciak.md`, R-azonosító), és ahhoz igazodj.
- (2026-11-07) Két réteg-elem 0,4 s-ig egymásra csúszott → egymás utáni elemeknél a következő a másik `t1`-e után induljon.
- (2026-11-07, STA) `"mod": "sima"` közeli képen nem ad helyet, hanem az arcra teszi az elemet → frame break / hátralépés alá.
- (2026-11-08, STA) Közelin a hosszú `elo` sor kilógott, az `ikon_pecset` 0,8-ra zsugorodott, a `komment_mezo` hosszú szóval
  túlfutott → közelin **rövid (≤ 14 betűs) címsor**.
- (2026-11-08) A frame break melletti rajz (D01) a platform-ikonsávba ért; a vizsgáló „az arcra lóg!”-ot írt → a DEBUG-sorral
  (`UTKOZES_DEBUG=<id>` környezeti változó) nézd meg, mi ütközik, és kézzel adj helyet (x, y, meret).
- (2026-11-09, STB_proba) Keretes `rajz` címkéjére ráment a felirat (fix ±0,1 sáv) → param `"doboz": [y0, y1]`; render után
  kockalapon nézd meg a keretes rajzokat.
- (2026-11-08) Az RVM-et igénylő elemekre (frame break, hátralépés, orbit, maszk mögötti szöveg) a felirat.py a teljes
  videóra számol maszkot: 150 s-nál ~35 perc CPU-n. Szólj előre a felhasználónak; a végső render ezt újrahasznosítja.
- (2026-11-09, STB_26_11_11) Egy hátralépés vége pontosan a következő keretes cím elejére esett → a cím „már keretes” állapotot kapott, és az arcra lógott → a hátralépés érjen véget 0,2 s-mal a következő elem előtt.
- (2026-11-09, STB_26_11_11) A `rajz` elemeknél a kártyás frame break melletti hely (x .2) STB-közelin kevés, a vizsgáló az arcra tolta → keretes mód + `doboz`, lásd `elem_katalogus.md` (STB_26_11_11).
- (2026-11-09, skill-átalakítás) Új elemeket a katalógus szöveges leírásából kódoltunk, a referencia megnézése nélkül → a felhasználó kifogásolta. **Új vagy átírt elemnél KÖTELEZŐ**: a „Forrás” oszlop R-helyéről 3–4 kocka (`<munkamappa>\_referenciak\tiktok_N\v.mp4`, R1–R3 = tiktok_1–3) összevető lapon a saját állókép mellé, és a referencia lényegét kövesse.
- (2026-11-09, STB_26_11_11) A látványterv után rövidítettem egy hátralépést (H04), és a rajta ülő ikonsor 0,2 s-mal túlnyúlt rajta → az ütközésvizsgáló „már keretes”-nek látta, arrébb tolta és kicsinyítette, a feliratra lógott → a réteg-elem MINDIG a hátralépés/frame break vége előtt érjen véget, és BÁRMELY időzítés-módosítás után nézd meg a `felirat.py` `ütközés:` sorait az összes érintett elemre.
- (2026-11-13, MZA_26_11_18/19, a felhasználó: „akkora hely van a fejem fölött, miért mellém / a mellkasomra rakod kicsiben?”) Nagytotálon és félközelin a fej fölötti üres sáv a fő díszítőhely: oda NAGY elem kerüljön (`rajz` téma, `x` .5, `y` a fej teteje és .12 közé), ne a kis G14-ikon vagy mellkasra tolt elem. Ha az ütközésvizsgáló a mellkasra tolja, adj kézzel `x`/`y`/`meret`-et. Elvárás a kreativitás: a kulcsszóhoz MAGADTÓL rajzolj témát (karácsony → fa, út → hegy, csapat → csapatrajz, ugyanitt voltam → térkép X-szel, csökkenő fizetés → lefelé ívelő grafikon), ne csak címsort; ugyanaz a B-roll ne legyen két egymás utáni videóban.
- (2026-11-13) A hook-cím teljesen `*csillagos*` szövege Playfair dőlt kisbetűre váltott és két sorba tört → a kiemelés csak egy szóra kerüljön. A cím alatt rajz nem fér el: a cím `vege_szo`-ját hozd előrébb, és a rajz a cím UTÁN jöjjön a fej fölé.
- (2026-11-14, a felhasználó: „nagyon sokszor ugyanazokat a díszítéseket használja újra”; karácsony, zakó, „ugyanitt voltam”
  rajz nélkül maradt, külön kellett kérni) A 11-13-i kreativitás-szabály egy sor volt itt, semmi nem kényszerítette ki →
  most kapu: `diszites.json` `"rajzkereses"` (mondatonként felírt rajzolható pillanatok, `jelent` = mit jelent ott a mondat,
  `rajz` = elem-id vagy indokolt kihagyás), nélküle a `--allokep` leáll; és `[!] ISMÉTLŐDÉS` a márka legutóbbi 3 videójához
  mérve (`_diszites_naplo.json`). Lépés: `lepesek/4_diszites.md` 1b–1d.
- (2026-11-18, INTV_26_11_01, a felhasználó: „a díszítések, a zoomolások rácsúsznak a vágásokra… csak úgy tűnik, mintha
  rángatnánk a kamerát”; a MZA-szabály szerint is) Az összevetés pont a vágáson indult keretesen, egy ráközelítés 0,1 s-mal a
  vágás előtt ért véget. **Szabály, minden márkára: a vágás előtt és után 0,6 s-ig semmilyen díszítés, zoom, keret** (csak a
  felirat). A `felirat.py` kiírja: `[!] VÁGÁSRA CSÚSZIK …`; ezt a látványterv előtt javítsd (időzítés, `hossz`).

- (2026-11-21, MZA_26_11_26, a felhasználó, ÁLTALÁNOS SZABÁLY: „a mentsd le-nél nagyon sokszor belefutunk, hogy icipici ikont tesztek oda, pedig fentre egy sokkal nagyobb kifér”) A G14 `mentes_ikon` alapból NAGY (`meret` 2,4), a fej fölötti sávban, a fejjel ellentétes felső sarokban; kicsit csak `"nagy": false` ad. Mentés-felhívásnál soha ne kicsi, jobb alsó ikon. Ugyanitt: ha a beszélő kezében ott a tárgy (pl. kávésbögre), ne rajzold mellé ugyanazt (a kávé-rajz a valódi bögrére került).
- (2026-11-21, MZA_26_11_26) A M05 doodle a referenciához képest gyenge volt (vékony sima vonal .80-nál véget ért, apró, kitöltetlen ikonok) → ref-elemnél a referenciát SŰRŰN képkockázd (fps=6, plusz egy teljes felbontású kocka), és a textúrát, kitöltést, a vonal kiterjedését is kövesd. Doodle: `"kreta": true`.
- (2026-11-21, MZA_26_11_25, a felhasználó: „ki van írva a kövess be, meg az érdekel komment… egyszerűen nem bírja végigolvasni
  az ember”) A G17 profil-CTA 2,2 s-ig volt kint, ebből 1,5 s a betöltődés. Most kapu: olvasási idő (`4_diszites.md`, Olvasási
  idő). Ugyanez fogta meg a MENTSD LE blokkcímkét (a vágás előtt nem fért ki) → ráközelítés lett helyette.

- (2026-11-28, MZA_26_12_03, a felhasználó: „mivel sétálok, nagyon hülyén néz ki, hogy ki van vágva mögülem a kép, és a
  levegőben sétálok”; „nézzük meg, hogy maximalizálva van-e a látványosság… állított nézetben úgy, ahogy ki van vágva, úgy is
  látszik-e, mit akarunk mutatni, vagy csak egy irreleváns részlete”) Két hiba a háttércserében (H01 `hatter_csere`):
  (1) a nagytotálos, egész alakos horogba vízparti látkép került: a talaj is kicserélődött, a beszélő a víz fölött lebegett.
  (2) a zárásban a fekvő látkép 9:16-os kivágásán szinte csak az ég látszott, az MBS / óriáskerék alig.
  **Szabály:** egész alakos (talpig látszó) snitt mögé CSAK olyan B-roll mehet, amelyen szemmagasságból, nyugodt kamerával
  forgatott, SZABAD talaj (sétány, híd, gyep) van az előtérben, a közeli emberek nélkül (a tömeg mellett óriásnak tűnik); az
  alakot `alak: {"skala", "cel"}`-lel a talajra kell állítani (kockánkénti talppont-követés). A Pixabay kevés ilyet ad:
  Pexels (`pexels.com/download/video/<id>/`, licenc: ingyenes, kereskedelmi célra is, forrásmegjelölés nélkül), az ÁLLÓ (2160×3840)
  felvétel a legjobb. Közelin (deréktól felfelé) a fekvő látkép csak `alak_skala` (~.62) kicsinyítéssel, `pan`-nal a
  nevezetességre igazítva menjen; minden háttércserénél állóképen nézd meg: a 9:16-os kivágásban felismerhető-e a helyszín.
  Ha nem, másik B-roll. Próbakocka gyorsan: RVM-gyorsítótár + egy B-roll-kocka kompozitja (a felirat.py nélkül).
- (2026-11-28, MZA_26_12_02, a felhasználó: a vonalas kézfogás „így nem éri el ugyanazt”) A `rajz_fent` `kezfogas` (vékony vonalak)
  hang nélkül nem ismerhető fel. Helyette `kezfogas2`: a Windows színes emoji kézfogás-ábrája bőrszínre festve, sötétkék
  kontúrral, beugrik + megráz + arany csillanás; közelin `mod: sima`, `x` .5, `y` .68, `meret` 1,0 (a mellkas előtt).
- (2026-11-28, MZA_26_12_02, a felhasználó: „legyek lekicsinyítve, hogy jobban látsszon a háttér… lehet gyorsabban váltogatni…
  nézd meg, hogy a látványosság ténylegesen látszik-e”) Háttércserénél (H01) helyszín-bemutatásra: `alak_skala` .6 (az alak az
  alsó él közepe körül kicsinyedik, az arc-doboz `atalakit`-tal követi) + `klipek` (4 kép ~1,4 s-onként, kemény vágással).
  Klipenként a `pan`-t úgy állítsd, hogy a látványosság a kicsinyített alak FÖLÖTT / MELLETT legyen, és állóképen nézd meg.
- (2026-11-28, MZA_26_12_02) Az utolsó klip vége a szó után 0,45 s-mal volt, benne az elfordulás → az utolsó szó HANGJÁNAK vége
  (RMS) + 0,15 s, a fejszög (fej_yaw) változása előtt. Kivágás után a záró ráközelítés a videó utolsó kockájáig érjen (különben
  1 kockás kiengedés-ugrás).
- (2026-11-28, MZA_26_12_03) A vágásig érő háttércsere (`"teljes": true`) végét a `vagaszona_auto` a vágás − 0,6 s-ra rövidítette
  (a horog utolsó fél másodperce visszaváltott a mezőre, a borítókocka is). JAVÍTVA (felirat.py): a vágástól ≤ 0,25 s-ra végződő
  teljes képes elemet nem rövidíti. Ha a vége PONTOSAN a vágás ideje, a vágás utáni első kockán még aktív (1 kockás villanás):
  a `hossz` végződjön 0,01–0,25 s-mal a vágás ELŐTT, így a „teljes B-roll a vágáson” igazítás a vágás előtti kockára teszi.
  Kivágás (`kivag.py`) után a vágásig érő elemek `hossz`-át ellenőrizd.
- (2026-11-28, MZB_26_12_03) Közelin a 4 soros checklist (G02) sehol nem fért el: `auto`-ban KERETES lett ELMOSOTT háttérrel (tilos, „nincs
  elmosás”), a hátralépés (`frame_break` `kartya: false`) is keretes kártyát adott, `sima`-ban az arcra lógott. Bevált: KÉT 2 soros checklist
  egymás után (`sorok` 2-2, `pipa_idok` a kimondáshoz), `mod: sima`, `fix_hely: true`, új param `y_fent: 0.715` (a mellkas előtt, a karaoke fölötte
  elfér). Az új `be_hang` param a belépő whoosh cseréje (nagy-effekt kapu), a pipák felhangja marad. Állóképen MINDIG ellenőrizd.
- (2026-11-28, MZB_26_12_03) Ref-elem kapu: a párhuzamosan készülő MZB_26_12_01 már használta a G08/M06-ot → M02 `kepfal` saját, márka nélküli
  „app-képernyő” kártyákkal (`kepek`: generált png-k a videó mappájában; a `cimek` nélküli alap videó-bélyegképet rajzol, az app-témához nem illik).

- (2026-11-29, R4-effektek, a felhasználó) A kézhez kötött effekt (T16 air marker, T17 sticky text) csak akkor működik, ha a
  felvételen VALÓDI gesztus van hozzá: „úgy kell majd megcsinálni, hogy a videóban is számolok rá”. Utólag, gesztus nélkül ne
  erőltesd (a kör nem az ujj nyomán rajzolódik → hamis). A forgatás előtti szövegben jelöld a gesztust.
- (2026-11-29) 4 párhuzamos próbarender ugyanarra a videóra: mind külön számolta az RVM-maszkot (2,8 GB/db), a gép telített,
  az első eredmény 40+ perc. Egyszerre legfeljebb 2 render, és a kész `rvm_cache.npy` + `.json` másolható (mtime igazítva).
- (2026-11-29) G21 posztolás-kártya: a felhasználó elnagyoltnak találta; a referenciában a lényeg, hogy a saját videója NAGYBAN
  látszik a kártyán. UI-kártyánál a beszélő saját képe/videója legyen a hangsúly, ne a sorok.
- (2026-11-29, R4 C06) Kép-elemnél, ami a fej mellé tárgyat tesz (telefon), az arc-burkot CSAK arra az időre számold, amíg a tárgy
  látszik (a teljes elemidőre a mozgó beszélő miatt nem fért el). A szakasz elején a beszélő gyakran még beérkezik: az elemet
  1–1,5 s-mal a vágás után indítsd.
- (2026-11-29, R4 C07) Széteső/szilánkos effektnél az arcos darab a helyén marad és legfelül van; a szilánkok fölé az élő arc
  lágy ellipszissel kerül vissza (az első próbán a szilánkok a szájra úsztak). A darabok legyenek bátran elkeverve (a felhasználó:
  „a keze jobban eltér a kéz eredeti helyéről”): ~110–230 px elmozdulás, ±60° szórás; ~50 px „túl rendezett”.
- (2026-11-29, R4 T19) Háttér sötétítésénél/cseréjénél RVM-maszkkal az asztal/ablak hamis maszkfoltjai világosak maradtak
  („fehér felhő” a márványasztalon) → csak a maszk legnagyobb összefüggő foltja az alak (`elemek_r4_szoveg._alak`).
- (2026-11-29, R4 T18) Hulló elem, aminek a célja a fej alatt van, felülről nem eshet egyenesen (átmenne az arcon): oldalsávban
  esik az áll vonaláig, onnan csúszik be; a pályát a forgatott burkolóval ellenőrizd. A halom ne egyenes oszlop (a felhasználó):
  ±8–20° ferdén, egymásra és oldalra csúszva.
- (2026-11-29, R4 T20) A falmintát a fej alja alatt fogyaszd el (különben a bútorra is kerül); minta-erősség .20. A szöveges
  R4-elemeknél az alapszín a márka színe (a felhasználó a sárga helyett az aranyat választotta).
- (2026-11-29, R4 UI) App/UI-kártyánál a referencia apró UI-szövege (~30 px) a karaoke-méret szabály miatt nem hozható: kevés,
  nagy elem, letisztult, és a beszélő saját képe/videója NAGYBAN (a durva „UI-utánzat” G21-et elvetette a felhasználó).
- (2026-11-29, R4 UI) Videókocka-bélyegkép: ne fix időpont (üres fal jött ki), hanem a legnagyobb arcú kocka, arc köré vágva;
  átfedő legyezőben az arc a látszó sávba kerüljön.
- (2026-11-29, R4, a felhasználó) Az effektet ÁLTALÁNOS eszközként kódold (pl. az égés `kilepes` hookként bármely elemre), ne egy
  kártyába sütve: „maga a burn effekt… sokkal fontosabb, mint az, hogy timeline legyen mögötte”.
- (2026-11-29) Párhuzamos próba-workerek ugyanarra a felvételre: mind külön számolta az `elemzes_cache`-t és az RVM-et (az első
  futás 39 perc). Az első render előtt másold a kész gyorsítótárakat (mtime igazítva); az elosztó (`render_alap`) `--elonezet`-nél
  is a teljes videóhosszal számol (túlbecslés, várakoztat).

- (2026-12-05, MZB_26_12_09, a felhasználó: „feleslegesen lett kirendelve egy adag… amikor megváltozott az időzítés, nem javítottad
  a feladatot magadtól”) Az `--allokep` a `[!]` figyelmeztetéseket (OLVASÁSI IDŐ KEVÉS, „az arcra lóg!”, VÁGÁSRA CSÚSZIK) az RVM-maszk
  ELŐTT írja ki. Én hagytam végigfutni, közben átírtam a `diszites.json`-t, így az állóképek a régi tervvel készültek el, és újra kellett
  renderelni. **Szabály:** az `--allokep` indítása után azonnal olvasd a naplót a „RVM maszk” sorig. Ha van `[!]` vagy FIGYELEM,
  AZONNAL állítsd le (TaskStop), javíts, és csak a javított tervvel indítsd újra. Futó render alatt soha ne módosítsd a tervet úgy,
  hogy a futó render eredménye ne legyen érvényes. Ha mégis változik a terv, a futó rendert azonnal állítsd le, ne fejezd be.
- (2026-12-06, MZB_26_12_08, jóváhagyva) Referencia-elem a kapuhoz: a homokóra/szókártya KÖZELIN a fej mögé vagy az arcra esett, a
  G05 időzítő túl kicsi lett (felirata kisebb a karaoke-nál). Bevált: T03 szókártya FÉLKÖZELIN. A checklist félközelin `y_fent: 0.22`-vel
  (a fej fölött) fért el; a .715/.765 a karaoke-ra lógott. Vágásjel-kapu „jel nélküli” hibánál a kontaktlapon fejfordítást keress
  (itt 45° a nagytotálon), és azt írd a `ki_cue`-ba.
- (2026-12-06, MZB_26_12_08) A nagy-effekt kapu a whoosh_rovid_02/03 ismétlését és a márka előző 2 videójában szólt impact_03-at
  dobta: eleve swipe_01/02, whoosh_mely_01, suspense_hit_02 közül válassz, és nézd meg az előző 2 MZB-videó hang_esemenyek.json-ját.
- (2026-12-06, MZB_26_12_07, a felhasználó: „vigyük följebb, hogy még az alsó is olvasható legyen, … egymásra csúsznak”) A 4 soros
  `jelenet_szoveg` 0,80-as sorközzel egymásba lógott, és az alsó sor a fej mögé esett. 3+ szónál `"racs": 2` (2 oszlop, átfedés nélkül)
  + `"y"` úgy, hogy a blokk alja a fejtető fölött legyen (a log kiírja: „y a–b (fej teteje c)”: b < c kell).
- (2026-12-06, MZA_26_12_08, a felhasználó: „amikor a kék kitöltés van, figyeljünk rá, hogy minden szó ki legyen írva, mert így
  nem értelmezhető, ha valaki nem hallja”) A T03 `szokartya` alatt a karaoke ELMARAD (`kiirja`), én csak 4 kulcsszót adtam meg
  (JANUÁRIG / VÁR / FEBRUÁRRA / SEHOL) → hang nélkül értelmetlen. **Szabály:** a szókártya idején MINDEN elhangzó szó szerepel a
  `kartyak`-ban, a `koz` = minden szó kezdete a t0-tól (`szavak_vagott.json`). Egy kártya = EGY sor (a 2. sor a fej mögé csúszik):
  a sorhossz `MONT(meret, 900)` + `_ritkit_szel` szerint ≤ 0,86 × 1080; hosszú szó külön kártyára (az egyszavasat a kód kicsinyíti).
  Bevált: `meret` 130, 1–2 szó/kártya. Tap-hang ne minden kártyára, csak a hangsúlyos 1–2 szóra.

- 2026-12-13 (K1212_01): a zárókártya „Írd kommentbe” felirata az „ÉRDEKEL” mezőbe lógott (keretes módban két elem egy helyre került). Kapu: `felirat.py` + `diszitok.atfedesek` (egyszerre látható rétegek nem metszhetik egymást). Megoldás: `komment_mezo` `fejlec` paraméter (felirat a fej fölött).

- (2026-12-13, K1212_02) A mérő (G12) piros matricája fix 360 px volt, a „NEM FOG MENNI” kilógott → a matrica a szöveghez nő, `diszitok.matrica_kapu` leállítja a rendert, ha a szöveg + margó nem fér bele.

- (2026-12-13, K1212) A checklist mindig ugyanazzal a kártyával jött → 5 változat (`valtozat` 1-5, alapból a naplóból a legrégebbi); a `felirat.py` megáll, ha ugyanaz a változat 3 egymást követő videóban jönne.
