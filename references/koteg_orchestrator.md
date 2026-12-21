# Köteg-orchestrator: több talking head egyszerre, az elejétől a végéig (2026-12-13, a K1212 köteg tanulságaiból)

Részletes előzmény: `Videóvágás\_koteg_1212\TANULSAGOK.md` (1–42. pont), `TOKEN_TAKAREKOSSAG.md`, `ORCHESTRATOR_ELLENORZO.md`.
Ez a fájl a menet és a KAPUK. Ami itt kapu, azt nem lehet kihagyni.

## 0. Indulás (a felhasználó első üzenetére, egy körben)
- **K0-kapu: az orchestrator a felhasználó által NYITOTT session.** `get_session self`: ha van `parentSessionId` vagy
  `startedViaRemoteControl`, NEM lehet orchestrator (nem tud sessiont indítani/kiüríteni). Ilyenkor szólj, hogy a
  felhasználó nyisson egy sessiont, és abban kezdődjön a köteg. Orchestrator-cserét SOHA ne javasolj új sessionnel:
  a K-sessionöket csak az az orchestrator kezelheti, amelyik indította (`clear_session`, `start_session`).
- Óra: minden időbélyeg előtt `date` (a K1212-ben az átadás 3 órával tévedett, rossz keretdöntés lett belőle).
- (2026-12-19 óta) Előbb az orchestrator futtatja az átiratokat háttérben (`elokeszit.py`, 2 sor, BelowNormal), és a márka/nap-
  listát viszi a felhasználó elé (1b). A lista jóváhagyásának körében (felhasználói üzenet) MIND a videó-sessionök indulnak (`start_session` "user_asked", Sonnet, név: `MZA_K<HHNN>_<nn>` /
  `MZB_K<HHNN>_<nn>` a márka-előtaggal, hogy a márkakapcsolók éljenek). A nehéz előkészítést az orchestrator futtatja
  háttérben, max. 2 párhuzamos sorban; a sessionök a naplót várják.
- Minden brief végén: „Jelentés CSAK kész eredménnyel vagy elakadással, egy sor, ide: <orchestrator id>.
  Ha az orchestrator nem ismeri a köteget, olvassa: `_koteg_<HHNN>\HANDOFF_ORCHESTRATOR.md`.”

## 1. Jóváhagyások (a felhasználó csak az orchestratorral beszél)
- A sessionök a továbbított idézetet NEM fogadják el jóváhagyásnak (engedélykezelő), és saját magukat sem üríthetik.
  **Ezért a jóváhagyást az orchestrator írja be** a felhasználó szavaival: `diszites.json` → `beallitas.latvanyterv_jovahagyva: true`
  + `beallitas.jovahagyas_forras: "<ki, mikor, szó szerint>"`. A session ezt elfogadja, nem kérdez újra.
- **Minden döntés az orchestratorban** (a felhasználó, 2026-12-13: „sehol máshol nem akarok eldönteni semmit”). Ha egy session
  kapumódosítást vagy kivételt kér, és a saját engedélykezelője nem engedi: az orchestrator kérdezi meg a felhasználót, és a
  jóváhagyás után ő maga végzi el a kapumódosítást / írja be a kivételt (`kivetel_forras`), igazolással (régi hibás → HIBA,
  javított → OK, korábbi jóváhagyott videó → változatlan). A sessiont SOHA ne küldd a felhasználóhoz beírásért.
- Döntéseket egyben, AskUserQuestion-nel, ajánlott válasszal. Ha a felhasználó azt mondja, „mind mehet”, minden függő
  pontot az orchestrator dönt el a jóváhagyott tervek szerint, és nem visz elé tervlapot.
- Kis javítás után NINCS újabb átnézés/visszaküldés: javítás, utána render.
- Ha a felhasználó azt kéri, hogy a kész videókat ő nézi át: se az orchestrator, se a session nem nézegeti a kész videót,
  csak a szkriptelt kapuk futnak.

## 1b. Kirakási rend (a felhasználó, 2026-12-19; érvényes, amíg át nem írja)
- Az orchestrator az átiratokból dönti el a márkát (üzleti → MZA; a 2 Promós közül a MZA-hez jobban illő → MZA, a többi
  Promós és termékes → MZB) és a napot, és **listában, indoklással** a felhasználó elé teszi (videó → márka, nap, miért):
  a legerősebb fájdalompont a legerősebb napra (amikor a legtöbb ember kezében van a telefon, ünnepi hetekben mért adat
  alapján), vagy ahová a szöveg maga köti. A jóváhagyás után azonnal végleges nevet kap (`<BRAND>_ÉÉ_HH_NN`).
- **MZA hétfő: üzleti videó NEM megy** (oda más jellegű kerül). **MZA kedd = Promó-nap** (a MZA-es Promós videó ide).
- Márkánként naponta 1 videó; duplázás és hétvége csak akkor, ha jut rá videó (kevés videónál a hétköznapok előbb).
- A videó-sessionök CSAK a lista jóváhagyása után, abban a körben indulnak (az a felhasználó üzenete, így indíthatók).
  Átnevezéskor az orchestrator a `_koteg_<HHNN>\NEVEK.json`-ba írja: `{"<végleges név>": ["<MÁRKA>", "<HHNN>", "<nn>"]}` (a kapuk
  és a szemafor így a végleges néven is élnek), és MINDEN briefbe beírja a `K<HHNN>_<nn>` azonosítót (a token-őr erről ismeri fel).

## 1b1. Szöveg-állapot csak a szerverről (KAPU, 2026-12-19, a felhasználó: „elküldtél 4 dolgot, ami szerinted nincs jóváhagyva,
## pedig jóvá vannak hagyva”)
- A felhasználó elé vitt állapot („még vár: …”) MINDIG a `koteg_szoveg.py <HHNN> --letolt` kimenetéből jön, soha nem a sessionök
  jelentéseiből: a K1219-ben három session háttér-várakozója letöltött, de a sessiont nem ébresztette, így jelentés sem jött.
- A sessionbriefben: a `var_szoveg.py` a Bash `run_in_background`-dal induljon (nem `nohup`/`start`), mert csak így ébreszt.

## 1b1b. B-sessiont ELŐRE indíts (2026-12-19, K1219: „ennek elvileg automatikusan mennie kellett volna, nem?”)
- Ok: Remote Control alatt az orchestrator csak a felhasználó üzenetének körében indíthat sessiont, egy jelentés nem ébreszti
  indításra; így a véglegesítés után a B-session a felhasználó következő üzenetéig állt.
- Szabály: a B-sessionök (Opus) a SZÖVEG-FELTÖLTÉSSEL EGY KÖRBEN indulnak, a briefjük első lépése: háttérben
  (`run_in_background`) `szovegjavito.py letolt` ciklusban vár, amíg a `javitott.json` megjelenik; addig tokent nem költ.
  A vége-terv jóváhagyása is ugyanígy fájlra vár (veg_javitott.json). A szemafor (max 4) a nehéz lépéseket továbbra is fogja.

## 1b2. Termékes vég a szövegjavítón (a felhasználó, 2026-12-19; BEVEZETVE 2026-12-19)
- MZB termékes videónál a vég-szövegíró (Opus, egy ügynök az összesre) a szövegek FELTÖLTÉSE ELŐTT fut, és a szövegjavító
  felületen a felvétel szövege után MÁS SZÍNNEL (zöld keret) ott áll a vég narrációja és a választott termék neve, szerkeszthetően:
  a felhasználó egy helyen javítja a szöveget, a véget és a termékválasztást. A véglegesített vég-szöveg megy a gyártásba.
- Be: a `dontesek.json`-ba `"veg": {"narracio": "<a vég-terv narrációja>", "termek": "<terméknév>"}`, utána `javaslat.py` →
  `szovegjavito.py feltolt` (a `feltoltes.json` „veg” blokkja megy fel; szóidő nélkül, a vágást nem érinti).
- Ki: `szovegjavito.py letolt` a `javitott.json` mellé `veg_javitott.json`-t ír (`narracio`, `termek`): a vég gyártása EBBŐL
  dolgozik, nem a VEGEK_TERV.md-ből. „veg” nélkül minden a régi módon megy (régi tételek változatlanok).

## 1c. Foglalási tábla (KAPU, 2026-12-19, a felhasználó: „ugyanazok a díszítések, grafikák kerültek bele”)
Eszköz: `scripts/koteg_foglalas.py` → `_koteg_<HHNN>\FOGLALAS.json` + `FOGLALAS.md` (ezt nézi mindenki, kézzel nem szerkeszti).
- **Kártya:** amíg van SOSEM használt referencia-elem (`koteg_foglalas.py szabad <mappa>`), minden session a szövege alapján
  foglal EGYET ezek közül (`foglal <mappa> kartya <elem> "<mondat>"`), és beépíti; azt senki más nem kódolja, nem használja.
- **Grafika:** minden rajz (elem + téma) és referencia-elem foglalással kerül a videóba; **márkán belül a héten egy session**
  használhatja, a másik márka legfeljebb egyszer. Ha neki is kellene, de foglalt: megnézi a táblában, mit használnak a többiek,
  és MÁST talál ki és rajzol meg (`elemek_rajz2.py`, `elem_katalogus.md`), nem a régit hozza újra.
- **Nagy hangeffekt:** ugyanez a FÁJLRA (`foglal <mappa> nagyhang <út>`); ha foglalt, hasonló jellegűt keres
  (`Hangeffektek\_eszkozok\uj_hang.py`, Openverse/Freesound kulccsal). Kis hang (pop, ding, suhanás) szabad.
- A foglalás a látványterv ELŐTT történik (a szövegből), nem a render után. Kapu: a `felirat.py` (rajz, ref) és az
  `effekt_ellenor.py` (nagy hang) köteg-mappán (`MZA_K1219_03`) leáll, ha a videó olyat használ, amit nem ő foglalt.

## 2. Tokenkapuk (folyamatosan, az orchestrator dolga; mérve 2026-12-19, `scripts/token_or.py`)
**Mérés (K1212):** a kézzel vezetett egyedi talking head medián 5,8 M, p75 7,5 M egység. A K1212-ben a vég nélküli MZA-videók
6,4–9,2 M-ből megvoltak (normál), a termékes/Promós végűek 16–26 M-et égettek (a végek 4 irányváltása Opuson, 450–850 ezres
kontextusok, bírálói körök), plusz az orchestrator. A pazarlás tehát a végeknél és a hosszú kontextusoknál volt, nem a vágásnál.
- **Beragadás-figyelés (2026-12-19, a felhasználó: „az orchestrator felelőssége, hogy ne nekem kelljen két óra után észrevennem”):**
  a token-őr minden körben a köteg videómappáinak friss naplóit is nézi; ha egy lépés ≥ 20 perce csak várakozást ír
  (pl. „várok RAM-ra”), BERAGADÁS-riasztással ébreszt. Teendő azonnal: mire vár (RAM → WSL-zár / más folyamat; foglalás →
  ki tartja), megoldani vagy a felhasználó elé vinni. Az őrnek a köteg VÉGÉIG futnia kell, a javítókörökben is: exit 2 után
  mindig újraindítani. Ok: a K11 hangja 2 órát várt RAM-ra (WSL zár nélkül futott, a felhasználói 3 GB tartalék sosem fért el).
- **Token-őr háttérben** az első session indulásától: `token_or.py <HHNN> --figyel 10 --orch "<az orchestrator első üzenetének
  egyedi része>"` (run_in_background). Tokenbe nem kerül; csak ÚJ riasztásnál lép ki (ébreszt), utána újraindítandó.
  Állás: `_koteg_<HHNN>\TOKEN_ALLAPOT.md`. Küszöbök videónként: **8 M figyelem** (az orchestrator megnézi az okát),
  **11 M stop** (session leáll, a felhasználó elé), **250 ezer kontextus → ATADAS.md + `clear_session` + azonnal brief**,
  **30 kör / 10 perc = pörgés** (várakozás tokenből → háttérszkript). Orchestrator: 250 ezer → HANDOFF, 25 M → jelzés.
- **Szemafor:** egyszerre legfeljebb 4 session dolgozik (`koteg_hely.py var <mappa>` háttérben a nehéz munka előtt, `kesz`
  jóváhagyásra várás előtt és a végén). A várakozó session tokent nem éget.
- **Végek iránya rögzített:** a jóváhagyott K1212-receptek (Promó-vég: promo-folytatas; termékes vég: szereplő
  nélküli termékpromó, `_koteg_1212\VEG_GYARTAS.md`). Irányváltás csak a felhasználó kérésére. Opus (2026-12-19, a felhasználó): a szöveg, MINDEN
  rajz (új díszítőelem, a vég terve és megrajzolása) → ezek a B szakaszban, Opus-sessionben; a többi (átirat, vágás, render,
  keverés) Sonnet. Bíráló: legfeljebb 1 kör, Sonnet, csak új rajzhoz. Minden session `ATADAS.md`-je lépésenként frissül
  (`szakaszvaltas.md`), ezért a kiürítés bármikor minőségvesztés nélkül mehet.
- Kép csak kicsinyítve (≤ 1600 px), egyszer; kész videót nem nézeget senki, ha a felhasználó nézi át.
- `get_usage` minden mérföldkőnél. Ha a felhasználó adott plafont (pl. „90%-ig mindennek késznek kell lennie”), az a
  tervezés alapja: ehhez igazítod a párhuzamosságot, nem a minőséget.
- Session-kontextus: 250 ezer fölött váltás (2026-12-19; korábban 400 ezer) (ATADAS.md + `clear_session` az orchestratortól + azonnal brief); 200 ezer alatt
  nem éri meg (egy friss indulás kb. 100–110 ezer). **Kiürítés után AZONNAL brief**: a K1212-ben a kiürített sessionök
  „needs_input” állapotban üresen álltak.
- Sessionben: nincs bíráló-alügynök a befejező (render) szakaszban, nincs Opus, nincs státuszjelentés, várakozás háttérszkripttel.
- (2026-12-19) Remote Control mellett a `clear_session self` NEM megy (és a háttérfeladatokat, pl. a token-őrt is leállítaná):
  ilyenkor HANDOFF frissítése után a felhasználót kérd egy sorban, hogy írja be a `/clear`-t (a háttérfolyamatok futnak tovább).
- Orchestrator: saját kontextus 250 ezer fölött → HANDOFF_ORCHESTRATOR.md, majd `clear_session self` (a saját sessionjét a
  felhasználó nyitotta, így a K-sessionök továbbra is az övéi). A következő jelentés a briefben lévő mondat miatt a
  HANDOFF-dal indul. NEM új orchestrator-session.
- **Archiválás és kiürítés AUTOMATIKUSAN, kérdés nélkül** (a felhasználó, 2026-12-19: „Írd be a skillbe az archiválást és
  kiürítést automatikusan”): „C-átadás kész, háttér üres” jelzésre az orchestrator „indulhatsz”-t küld a Sonnet-sessionnek, és
  AZONNAL archiválja a régi Opus-sessiont (`archive_session`). A 250 ezres kontextus-riasztásra, „ATADAS kész, háttér üres”
  jelzés után azonnal `clear_session` + brief. Ha a session még dolgozik (az eszköz „still working”-et mond), a következő
  jelzésnél próbáld újra, ne kérdezd a felhasználót. Az orchestrator ehhez NEM kér külön engedélyt.
  Előfeltétel: a két eszköz a `~/.claude/settings.json` allow-listáján (auto módban enélkül a szűrő letiltja). Ha a hívás
  „denied”-et ad: a felhasználó EGYSZER futtassa (egysoros, futtatás gombos parancs):
  `python "~\Videos\Claude animációs videók\_eszkozok\archivalas_engedely.py"` (mentést készít, mindkét sort beírja).
  Az orchestrator a saját engedélyeit nem írhatja át.

## 3. Ne javasolj olyat, amit nem tudsz végigvinni
Mielőtt egy megoldást a felhasználó elé teszel (új session, kiürítés, jóváhagyás-továbbítás, ütemezés), egy próbahívással
ellenőrizd, hogy működik ebből a sessionből. Ha nem működik, ne javasold; mondd meg, mi az akadály, és mi megy helyette.

## 4. Gyártás (részletek: a TANULSAGOK.md)
- Minden részt a meglévő skill visz a teljes kapurendjével (Promó-vég: promo-folytatas, termékes vég:
  explainer-animation / szereplő nélküli termékpromó); az orchestrator nem talál ki gyártási módot.
- A végek iránya (referenciavideók kockánként, skill, megjelenítés) a gyártás ELŐTT végleges, egy közös jóváhagyással.
- Drága lépés csak olcsó minta + független bírálat után (max. 2 bírálói kör, utána az orchestrator dönt).
- Chrome: `list_connected_browsers` + `onThisComputer: true`. Flow-kép (ingyenes) szabadon kérhető, ha kell, de MINDIG az
  egy közös köteg-projektben (`K<HHNN> köteg`, az orchestrator hozza létre / adja meg a briefben), saját projekt nem nyílik;
  zár: `Videóvágás\_koteg_1212\flow_ablak.py` (egyszerre egy session generál, a renderek közben szünetelnek).
- Szövegjavító: egyszer tölts fel, a végén.

## 5. Befejezés
- Befejező brief (egy fájl, minden sessionnek ugyanaz): végig a végleges MP4-ig, zene + hangeffekt a konvenciók szerint,
  a végleges MP4 a videó SAJÁT mappájában marad (`<név>_VEGLEGES.mp4` + 720p `_elonezet.mp4`), ATADAS.md-ben „Idővonal”
  másodpercre (javításhoz), egy sor jelentés.
- **A `Kész videók` mappába CSAK a felhasználó által elfogadott videó kerül** (a felhasználó, 2026-12-19: „ameddig én nem
  fogadtam el, hogy jó, addig nem kerülhet be a kész videók közé”). A session NEM másol oda; az orchestrator másolja, a
  felhasználó jóváhagyása után (javított videónál a javítás elfogadása után). Átnézésre a sessionök fájljait küldd.
- Minden render WSL-zárral (`eroforras.py wsl <név> -- <parancs>`, SKILL.md); a brief tartalmazza.
- Angol változat (talking-head-angol): Sonnet írja a skill kapuival, a teljes angol szöveghalmazt a végén EGY Opus-ügynök nézi át.
- Takarítás csak a felhasználó végleges jóváhagyása után.

## C szakasz Sonnetben: a session ELŐRE indul (a felhasználó, 2026-12-19: „ez legyen javítva, hogy ne nekem kelljen észrevennem”)
Új session (start_session) csak a felhasználó üzenetének körében indítható (Remote Control), modellt váltani egy sessionön belül
tilos. Ezért a K1219-ben a C szakasz (render, összerakás, zene, keverés) tévesen a drága Opus-sessionökben futott tovább.
**Szabály:** minden olyan körben, amikor a felhasználó ír (főleg a látványterv-jóváhagyáskor), az orchestrator AZONNAL elindítja a
jóváhagyott videó(k) Sonnet C-sessionjét készenlétben („C: <név> (K…) · Sonnet”, model claude-sonnet-5-5, use_worktree false,
prompt: „most ne dolgozz, egy sor: ‚K… C készen áll’; az ‚indulhatsz’ üzenetre BRIEF_B + ATADAS”). A még nem jóváhagyott, de
közel járó videókhoz is előre indíthat. Az Opus-session a B végén nem kezd C-be: ATADAS + „C-átadás kész, háttér üres” jelzés →
az orchestrator „indulhatsz” üzenetet küld a Sonnet-sessionnek, és kérdés nélkül archiválja az Opus-sessiont (2. pont,
„Archiválás és kiürítés AUTOMATIKUSAN”). A BRIEF_B-ben ez álljon benne.

## 6. Átnézés és javítókör (K1219 tanulságai, 2026-12-19/20, a felhasználó jóváhagyta a végeredményt)
- **Átnézésre küldés:** minden kész videót a SAJÁT mappájából küldj, telefonra 30 MB alatt (720p `_elonezet.mp4`; ha nincs,
  ffmpeg `scale=720:-2 -crf 28` a scratchpadbe). Mellé videónként egy sor „mire figyelj” (gépi gyanúk: kérdő dallam, ASR-eltérés,
  csend a vágásnál, első használatú elem, hangerő), és a CC BY zenék szerzősora a leíráshoz. Előnézet SOHA a `Kész videók`-ba.
- **Javítókör:** a felhasználó szavai szó szerint egy `JAVITAS_<n>.md`-be (videónként), a javítandó v1 kikerül a `Kész videók`-ból
  (`<mappa>\<név>_atnezett_v1.mp4`, nem törlés), videónként egy friss Opus-session (JAVITAS + BRIEF_B + ATADAS), csak a
  kifogásolt rész újrarenderelve. Szöveget érintő javítás: a session ELŐBB szöveget küld, az orchestrator AskUserQuestion-nel
  a felhasználó elé teszi, csak utána narráció. Jóváhagyás videónként → azonnal bemásolás a `Kész videók`-ba.
- **A kép a SZÖVEG állítását mutassa** (K09: „a kalóriák égnek” alá égő idővonal került, a felhasználó: „ennek mi értelme van?”).
  A látványtervet jóváhagyásra küldés előtt az orchestrator mondatonként összeveti: ami ég/nő/fogy a szövegben, az látszik-e
  a képen. Kötelező új kártya-kiosztás (első 4 videó) sem írhatja felül.
- **Számok és szóvégek:** mérleg, kijelző, számláló mindig számmal (K08). Gépi narráció mondatvége ne vágódjon el (K08 végén
  a TTS vágta el): `szovagas_ellenor` + RMS-lecsengés minden mondatvégen.
- **Kérdés-narráció:** ha a felhasználó egy mondatot egyben kér újramondatni, a TH-ból a töredék kimarad, a vég eleje mondja
  egyben (K10); kérdő dallam `kerdo_dallam.py` JÓ.
- **Rajz térbeli logikája:** a kulcs a lakat ELŐTT megy a kulcslyukba (K03); mozgó elem (oszlop, sáv) a mondattal együtt induljon,
  ne az utolsó fél másodpercben.
- **Kivágás:** a PunchIn nagyítás a maszkot is nagyítja (közös `diszitok.py` javítva 2026-12-19, K11); termékfotónál a kivágás
  lyukmentes (kókusz).
- **Állókép/felirat-futás visszaírja a kézi hangeffekt-cseréket** (K03, K09): javítókörben a keverés előtt a session vesse össze
  a `hang_esemenyek.json`-t az előző körrel.
- **Leállt session:** ha a session jelentése „kész” helyett félbemaradt (K11: VEGLEGES 20:41, másolás és jelentés nélkül
  megállt), az orchestrator a fájlok mtime-jából azonnal látja, és egy üzenettel befejezteti.
- **Memóriára váró lépés:** a 3 GB felhasználói tartalékkal a hangmodell 6,7 GB szabadot kér, ez WSL futása mellett sosem
  jön össze (K11: 2 óra várakozás). Minden hang- és renderlépés `eroforras.py wsl`-lel indul; a token-őr BERAGADÁS-riasztása
  20 perc várakozás után ébreszt (2. pont). Ha WSL nélkül sem fér el: a felhasználó dönt (Chrome bezárása / tartalék nélkül).
- **Token STOP render közben:** a háttér-render nem fogyaszt tokent; STOP-nál a felhasználó dönt, ajánlott: „befejezés köretek
  nélkül” (fűzés + mérés + jelentés, nincs új bíráló).
- **Peer-állítást ellenőrizz:** a session „a Kész videók-ban még a régi v1” állítása hamis volt; fájlrendszerből nézd.
- **Takarítás:** a `takaritas.py --torol` auto módban tiltott (végleges törlés) → a felhasználótól külön engedély; ha angol
  változat jön, a takarítás az angol kör UTÁN.
- **Videószöveg-kapu:** `magyar_lint.py --mod video` 0 hiba (nincs —, –, -, kettőspont), 2026-12-19.

## 7. Angol köteg (a felhasználó, 2026-12-20: „mindegyikből az angol verzió”, cél: a heti keret ≤ 10%-a 10 videóra)
- Szakaszolás mint a magyarnál, az orchestrator átadó + /clear után indul.
- **A szöveg:** EGY Opus-session írja mind a 10 angol szöveget egyben (talking-head-angol kapui: szájmozgás, szótag), a felhasználó
  egyszerre hagyja jóvá. Utána a szöveghez nem nyúl senki.
- **Gyártás:** videónként egy Sonnet-session, a magyar vágás, díszítés, rajzok újrahasználásával; nincs bírálókör, csak gépi kapuk.
  MZB-végeknél csak a narráció (angol hang) és a feliratok cserélődnek, új rajz nincs.
- **Fék:** `token_or.py <id> --figyel 10 --figy 3e6 --stop 4e6` (videónként 4 M egység), és az egész leáll, ha a heti keret
  (get_usage) eléri a 60%-ot: az orchestrator minden jelentéskor ránéz.

### 7b. K1220_EN tanulságok (2026-12-20; részletek: `Videóvágás\_koteg_1220_EN\TANULSAGOK.md`)
- **Szünet-üzenet:** ne „10:00-ig ne indíts olyat, ami nem végez” (mindenki 15 perccel korábban leállt). Helyes: „HH:MM-ig dolgozz; ami addig nem ér véget, azt HH:MM-kor állítsd le”, egy pontos leállási időponttal.
- **Token-őr /clear után:** az `--orch` a régi átiratot figyeli. /clear után a régi őr leáll (PID), újraindítás az új átirat-id elejével, saját háttérfeladatként; exit 2 után mindig újraindítani.
- **Hely:** a kész vagy jóváhagyásra váró session bent hagyta a flaget: a brief írja elő a `kesz`-t minden nehéz lépés után és a végén; az orchestrator a lista alapján takarít.
- **clear_session** csak háttérfeladat nélküli sessionön megy: előbb „állítsd le a saját háttérfeladataidat, zárd a kört: üres”. Szabályváltozás üzenetébe mindig: „ami már kész vagy fut, azt NE kezdd előlről”.
- **Foglalás** (zene, nagy hangeffekt, grafika) a terv lépésében legyen, nem a renderkor derüljön ki (több újrafuttatás).
- **Orchestrator-hiba, amit a felhasználó elutasított:** a női vég ASR 0,886-ját (küszöb 0,95) és a „pörgessük” utáni lassú helyeket elfogadtam. Időnyomásra sem adható kivétel tempóra / érthetőségre; kivétel csak a felhasználó szavával.
- **Elharapott szó, dadogás:** a gépi kapuk (ASR 0,96-1,00, p/b/m) átengedték a 3 elutasítottat. Angol kötegnél a `talking-head-angol\scripts\hang_hibakereso.py` kapu is kell; l. a skill „Nyitott probléma” fejezetét.
- **Gép kímélése:** `_koteg_<id>\hely\MAX.txt` felülbírálja a szemafort; Windows-oldali ffmpeg/python Idle prioritás. A vmmemWSL prioritása nem állítható. WSL leállítás a felhasználó szavával is tiltott auto módban: parancsot adj neki.
- **Jóváhagyás:** a felhasználó egyben kérte az előnézeteket: alap, hogy egyenként nem küldünk, a végén egy hívásban + táblázat „mire figyelj” + CC BY sorok.
- **Szócsere-körök:** legfeljebb 2, utána a felhasználó dönt (p/b/m kivétel: „75% felett elfogadom”). A szócsere irányát a LASSÚ/GYORS lista szabja (`talking-head-angol\references\szoveg.md`).

### 7c. Közös szkriptek, amelyek a K1220_EN alatt változtak
- `scripts/koteg_hely.py`: `MAX.txt` felülbírálás (új).
- `scripts/token_or.py`: `--orch` az átirat-id elejét is elfogadja.
- `scripts/elemek_rajz2.py`: új `cimkek` paraméter (ÉN/ŐK alapérték, angolul ME/THEM).
- `scripts/diszitok.py`: PunchIn-maszk javítás (K11).
- Új: `talking-head-angol/scripts/hang_hibakereso.py` (elharapott szó/dadogás felismerő; kalibráció: `Videóvágás\_koteg_1220_EN\DETEKTOR_KALIBRACIO.md`).

