# Buktatók: vágás (5. lépés)

- (2026-11-06, MZA_26_11_11) A whisper „3, 2, 1”-et írt csendes szakaszra is (-78 dB) → a vágáspontot ENERGIÁBÓL ellenőrizd,
  ne a szóidőből.
- (2026-11-06) A `vagasterv.py` a klip végét a következő klip kemény váltására tette, pedig a fejfordítás volt a jel → a
  „rántás, utolsó mozgó kocka” végpontot mindig kockalapon nézd meg; a kifelé forduló fej a jobb vágás.
- (2026-11-07) Ég/föld felé rántásnál, ha a `kepelemzes` nem jelez semmit (csak kemény váltás): áttekintő kockalap 1 s-onként,
  majd 0,1 s-os a határokon; a kép a stabil első kockán induljon (1–2 kockás villanás kimarad).
- (2026-11-07, STA_26_11_12) A statikus vágás ráhagyása (−0,10 s) belelógott az előtte álló áthúzott szóba → a ráhagyás a
  szomszéd szó határáig ér (`vagasterv.py --statikus`).
- (2026-11-08) Első statikus futásnál nincs `vagas.json` → `"forras": null`, a `vag.py` elhasalt → tartalék: a mappa `nyers.mp4`-e.
- (2026-11-09) A Telegramból jött fájl VFR (`r_frame_rate=90000/1`); a `vag.py` 30 fps-re hozza, a kockaszámot ellenőrizd.
- (2026-11-09, STB_26_11_11) Az ugrásvágás-zoom 0,6 s-os szakaszt is kapott → a túl rövid (< 1,5 s) zoomot töröld, villanásnak hat; és ne fusson zoom rajz/checklist alatt.
- (STB_26_11_11, 3. kör) Az 51. s után négy snitt a mikrofon felé nyúlással kezdődött: a whisper az első szót 0,4–0,5 s-mal korábbra, a megfogás zörejére tette, a `blokk_szel.py` első változata csak +0,1 s-ig keresett és -36 dB-es küszöbbel a zörejt is beszédnek vette → hangos-mag alapú kezdet + mozgásmérés a ráhagyásban (lásd `marka/stb.md`). Szabály: a snittkezdeteket kockalapon is nézd, ne csak a hangot.
- (STB_26_11_11, 4. kör) A kamerához nyúlás a blokk VÉGÉN is előfordul (a mondat után azonnal elveszi a mikrofont) → a `blokk_szel.py` az utóhagyásban is mér mozgást, és a mozgás előtt vág.
- (2026-11-13, MZA_26_11_19) **Fejfordításnál benne maradt a fordulás** (a felhasználó: „nem a 45 foknál van elvágva”). Okok:
  1. A `vagasterv.py` a 45°-pontot két mért yaw-kocka közt interpolálta; az arcot csak ~2 kockánként méri, gyors fordulásnál
     (24°→56°) így 55–65°-os kockák kerültek be. Javítva: kifelé = az utolsó <45°-os mért kockával bezárólag, vissza = az első
     ≤45°-os mért kockától. 2. kör: a túlkorrigált (30°-nál vágott) változatra a felhasználó: „egyáltalán nem látszik benne a
     fejfordítás” → a fordulásnak LÁTSZANIA kell 45°-ig (ki) és 45°-tól (be), se több, se kevesebb. A mediapipe a 40° fölötti
     profilt gyakran már nem méri („-”): az utolsó mért kocka utáni 1 kocka a 45°-os.
  4. **Nagytotálon a klip VÉGÉN is lehet fejfordítás** (a mezős nyitókép: a „dolgozol?” után elfordította a fejét). A
     `karok leengedve` jelre vágtam, így ~0,4 s elfordult fej maradt bent. Nagytotálnál a klip végét is mérd:
     `fej_yaw.py <nyers> <t0> <t1> --kivag x,y,w,h` (a fej köré, ~360 px), és a kifelé forduló 45° előtt vágj.
  5. `kivag.py` után a `reszleges.py` két párhuzamos része egyszerre akarta újraszámolni az érvénytelen `rvm_cache.npy`-t
     (`OSError: Invalid argument`). Előtte egy szálon építsd fel: `felirat.py <mappa> --elonezet 0-0.5 --szalak 1 --resz-ki _rvm.mp4`.
  2. A kockalapot cv2 `CAP_PROP_POS_FRAMES`-szel készítettem: a telefonos (VFR) nyersen ez a 100. s körül ~0,08 s-ot csúszik
     a valódi kockaidőhöz (pts) képest, ezért a kockalap szerint jónak látszott. Vágáspontot a VÁGOTT/KÉSZ videón ellenőrizz,
     kockánként (1/30 s), ne a nyersen index szerint.
  3. **A beszélő profilból kezdett beszélni** („De aztán” elfordulva, utána fordult vissza), és a szót megtartottam, a vágást
     a szó elé tettem → ~1 s néma/elfordult kép. Szabály: a KÉP a vizuális jelen vált (visszaforduló 45° + 1–2 kocka), a
     profilból mondott szavak HANGJA J-vágással átnyúlik az előző klip végére (átfedés, ~80 ms átúsztatás) — a felhasználó
     (3. kör): „inkább beszéljek egyszerre, vagy kezdjem nagyon gyorsan a mondatokat egymás után, mint hogy le legyen vágva”.
     A szót hangból kivágni NEM megoldás. A felirat a valódi helyén, az előző szó vége után. `vag.py`-nál: `hang_elotte`;
     kivag.py utáni javításnál a vagott.mp4 hangsávja cserélhető (atrim + adelay + amix), a kép és az mtime maradjon
     (`os.utime`), így a gyorsítótárak érvényesek.

- (2026-11-14, MZB_26_11_17, a felhasználó: „vissza-visszatérő, hogy el van csúszva a kép a hanghoz képest a vágott részeken”,
  a STB-nél is látta) KÉT hiba a `vag.py`-ben, mindkettő javítva, mérve: (1) az ELSŐ szakasz J-vágásos hangja (`hang_elotte`) a
  0 elé esett, a `max(0, …)` levágta → az egész első szakasz hangja ennyivel késett (MZB_26_11_17: +383 ms, MZB_26_11_16:
  +237 ms). Most az első szakasznál a kép is korábban indul. (2) szakaszonként `trim → setpts → fps=30` a telefon változó
  képkocka-idején → kockányi kerekítések összeadódtak (STB_26_11_11: a végére 67–100 ms, 15 szakasz hibás). Most a vágópontok a
  30 fps-es rácson vannak, a kép kockapontosan (fps a forrás abszolút rácsán, n kocka) vágódik.
  **Ellenőrzés: `av_ellenor.py <mappa> [--kesz <th.mp4> …]`** szakaszonként a forráshoz méri a vágott fájl hangját ÉS képét
  (keresztkorreláció + kocka-összevetés); > 34 ms eltérésnél hibával lép ki. A `vag.py` a végén magától futtatja, és hibánál
  leáll: SOHA ne menj tovább csúszó vagott.mp4-gyel. Render + keverés után futtasd `--kesz`-szel is.

- (2026-11-18, INTV_26_11_01) Az új klipenkénti zajszűrés (`hang_klipenkent`, ffmpeg `afftdn`) **25 ms-mal késlelteti a hangot**
  (16 és 48 kHz-en is mérve) → az `av_ellenor` minden szakaszon +24 ms-ot, egy szakaszon a kép ±1 kockájával együtt 58 ms-ot mért.
  Javítva: a szakasz hangja 25 ms-mal tovább olvasódik, az afftdn után `atrim=start=0.025`. Új hangszűrő bevezetésénél mindig
  mérd le a késleltetését (keresztkorreláció a szűretlen hanggal), mielőtt a láncba kerül.
- (2026-11-18, INTV_26_11_01, 2. kör, a felhasználó: „az elején víz alatti hangja van”) Az `afftdn` a BELSŐ jeleneteken a szoba
  visszhangját nézte zajnak (p10-es „zajpadló” = utózengés), mind a 6 klipre rátette, és a 6–12 kHz-et 3–4 dB-lel tompította
  (bugyborékoló hang). Visszhangot az ffmpeg-szűrők nem vesznek ki. Megoldás: `hang_klipenkent.zajszures: "deepfilter"`
  (DeepFilterNet 0.5.6, hivatalos Windows-program: `<modellek>\deepfilter\deep-filter.exe`, `-D` = késleltetés-kompenzálva,
  `-a 100` = erős; a felhasználó 4 mintából az erőset választotta). A `vag.py` egyszer lefuttatja a teljes forráshangon
  (`<mappa>\_df\`), és abból vág. Ha a program hiányzik a gépen: figyelmeztet, szűretlen. Új hangszűrőt mindig A/B mintával
  hagyass jóvá (`hangpróba\`), mielőtt a folyamatba kerül.
- (2026-11-18, INTV_26_11_01, a felhasználó: „nem jó helyen lettek rakva a vágások… csak úgy tűnik, mintha rángatnánk a
  kamerát”, és: „ezért soha többet ne kelljen szólnom”) Mind az 5 vágás 2–5 kockával a jel ELŐTT volt (fejfordítás 29°-nál,
  elrántások a mozdulat elején, éles, beszélős kockán). Négy ok: (1) `kepelemzes.py` t = n / r_frame_rate: a „60 fps-es” fájl
  30 fps tartalom volt ismételt kockákkal, VFR-rel → a jelek ideje elcsúszott; (2) az ismétlés miatt a mozgás minden 2.
  kockán 0 volt, a `vagasterv.py` az elrántás-sorozatot az első ismétlésnél lezárta (és a `mozgas < 45` feltétel a nagy
  elmosódás előtt megállt); (3) a `vag.py` `trim` szűrője a kocka végét is nézi, és duplikált kockánál a ki előtti utolsó
  kockát eldobta; (4) én a `kockalap.py`-jal ellenőriztem, ami VFR-en 2–4 kockával előbbre mutat. Javítva mind a négy, és új
  kapu: `vagas_ellenor.py` (a vágott kockákon méri a jelet, kontaktlapot készít, hibánál a vag.py és a hang.py leáll).
- (2026-11-20, INTV_26_11_08) **Két részletben felvett videó** (a felvétel megszakadt): `ffmpeg -f concat -c copy`-val összefűzve az
  `av_ellenor` a második rész minden szakaszán -82 ms-ot mért: az 1. fájl hangja 84 ms-mal rövidebb volt a képénél, így a 2. rész
  hangja előbbre csúszott. Szabály: összefűzés előtt `ffprobe` a részek hang- és képhosszára; a hangot `apad=whole_dur=<kép
  hossza>` + `concat` szűrővel fűzd (kép marad `-c:v copy`), és a már elkészült átirat szóidőit a határ után told el ugyanennyivel.
- (2026-11-23, STA_26_11_23) Az `av_ellenor` két szakaszon −67/−35 ms-ot mért a statikus felvételen. Pontos (pts-alapú)
  ellenőrzés: a vágott kocka forrásbeli pts-e a várt időhöz képest −42 ms volt (helyes tartomány: −33…0 ms, vagyis az a
  kocka, amit a lejátszó a forrásban akkor mutat) → a kép 1 kockát késett. Ok: a forrás kockafázisa vándorol (+15 ms 33 s-nál,
  −8 ms 232 s-nál), és a `vag.py` durva trim + `fps=30` láncában a rácspont előtti 2. kocka is bekerülhetett. Javítás
  kapcsolóval (gépenkénti config `"vag_felkocka": true`): fél kocka pts-eltolás az fps előtt; utána minden mért szakasz
  −21…+19 ms, az `av_ellenor` rendben. Érdemes a másik két gépen is bekapcsolni (a kapcsoló nélkül a régi működés marad).
- (2026-11-20, INTV_26_11_08) **Két részletben felvett videó** (a felvétel megszakadt): `ffmpeg -f concat -c copy`-val összefűzve az
  `av_ellenor` a második rész minden szakaszán -82 ms-ot mért: az 1. fájl hangja 84 ms-mal rövidebb volt a képénél, így a 2. rész
  hangja előbbre csúszott. Szabály: összefűzés előtt `ffprobe` a részek hang- és képhosszára; a hangot `apad=whole_dur=<kép
  hossza>` + `concat` szűrővel fűzd (kép marad `-c:v copy`), és a már elkészült átirat szóidőit a határ után told el ugyanennyivel.

- (2026-11-23, MZB_26_11_24) **Kültéri, ég felé/oldalra rántásnál kevés az elmosódás** (élesség 82–523, a kapu < 60-at vár),
  pedig a kockákon látszik a rántás. Teendő: a `kockak.json`-ból a rántás LEGELMOSÓDOTTABB kockáját keresd (klip vége: az első
  beszélő nélküli elmosódott kocka; klip eleje: a legelmosódottabb, mielőtt a beszélő beér), nézd meg 30 fps-es csempén
  (ffmpeg `-ss` + `tile`, a `drawtext` itt szegmentációs hibát dob: nélküle), majd a cue végére „(NINCS JEL a mérő szerint:
  kültéri rántás, …; kontaktlapon kockánként ellenőrizve)” + `"jel_ok": true`.
- (2026-11-23) A `vagasterv.py` a nagytotálos hook végét a felvétel kemény váltására tette (1,1 s néma, sétáló kép): a klip a
  kamera elrántásánál érjen véget (a szó után ≤ 0,2 s-mal kezdődik), a sétáló utókép kimarad.
- (2026-11-23) A `fej_yaw.py` „-”-t ad, ha nincs arc a képen: ott nem fejfordítás, hanem rántás a jel (csempén nézd meg).
- (2026-11-26, INTV_26_11_11, más gépen: Ryzen 5 4500U, saját 30 fps CFR-re kódolt forrás) **A `vag.py` 1 kockával előbbre vitte a
  képet** azoknál a szakaszoknál, amelyek `be`-je nem 0,1 s-os értékre esett (18,2333; 24,7667; 95,4667; 131,0333), a
  hang a helyén maradt → av_ellenor −33/−67 ms. A `"felkocka": true` sem segített. GYÖKÉROK (szintetikus kockaszámláló-videón
  mérve): a durva trim után az `fps` rácsa az első bejövő kockához igazodik, az IDŐALAPÚ finom trim tört be-nél ±1 kockát ugrik.
  **JAVÍTVA:** `vag.py` kockaszám alapú vágás (`markak.json` `_alap.kockapontos_vagas`), CFR-en és VFR-en 17/17 pont 0 eltérés;
  valódi felvételen a korábban hibás 18,2333 / 24,7667 / 95,4667 / 131,0333 is kockapontos. Régi kerülőút (már nem kell):
  a `be` 0,1 s-os rácson. Ellenőrzés kockánként (a vágott kocka ↔ forrás ±2 kocka, legkisebb eltérés):
  utána mind 0. Az av_ellenor a tört időpontból (-ss + fps) fél kockát csúszó kockasort mért, ezért ±33 ms-os téves HIBA-t is adott →
  **JAVÍTVA:** a mérési pont kockarácsra igazítva, a keresés negyed kockával előtte (a próbán: 8/8 szakasz 0 ms, egy
  szándékos 1 kockás csúszást +33 ms-nak mér).
- (ua.) A `vagas_ellenor.py` fejfordítás-vége próbája az utolsó kockákon keres ≥ 30°-os mért szöget; ha a fordulás közben a
  mediapipe már nem lát arcot (gyors fordulás, nagytotál), hibát adott, pedig a jel jó. **JAVÍTVA:** (1) ha az utolsó mért szög
  ≥ 15° és nő (kifelé fordul), utána nincs arc → jó; (2) ha a 10 kockán < 3 arc van, teljes felbontású 540×540-es kivágáson
  (a fej_yaw.py módján) újramér. Kézi „klipváltás, kézzel ellenőrzött jel” + `jel_ok` csak ha ez sem lát arcot.
- (2026-11-26, INTV_26_11_11, a felhasználó: „az első letakarásos vágásnál nem a letakart állapotban van elvágva… hogy soha
  többet ne kelljen miatta szólnom”) Két ok: (1) a közelről/fényben letakart kamera VILÁGOSSZÜRKE (fényerő 113–121, szórás
  13–15), a letakarás-feltétel (szórás < 12, fényerő < 140) nem látta, ezért a vágásterv a mondat utáni ELRÁNTÁSRA vágott (a
  letakarás 1,2 s-mal később jött); (2) a „teljes letakarás” végpont a vag.py kizáró `ki`-je miatt az első letakart kocka
  ELŐTT állt meg. Javítva, márkakapcsolóval (`markak.json` `"vilagos_letakaras": true`: INTV, MZA, MZB): a kepelemzes, a
  vagasterv és a vagas_ellenor a világos letakarást is látja (szórás < 18, élesség < 8, fényerő < 160, mozgás < 3), és a
  letakarásos `ki` = első letakart kocka + 1 kocka. Ugyanezen a videón a hálószobás snitt elejét is helyesen (64,47) adja.
  Ellenőrzés továbbra is: minden letakarásos vágás kontaktlapján MINDKÉT oldalon letakart kocka legyen.
- (2026-11-26, INTV_26_11_11, 2. kör, a felhasználó: „akkor kell elvágni, amikor a legnagyobb a kéz, amikor a legtöbb része
  ki van takarva a képnek, ha nem is a 100%-a”; „ott van elvágva, ahol látszik a lábam”) A világos-letakarás javítás után is
  két rossz vágás maradt: (1) TENYÉRREL takarás a klip végén: a bőr nem egyszínű (szórás 50, élesség 105), semmilyen
  letakarás-feltétel nem látta, a vágás a felvétel végére került, miután a kezét már elhúzta; (2) a kamera a mosógép tetejére
  közelített (a felület kitölti a képet, élesség 4, de MOZOG), a „mozdulatlan” feltétel kizárta, a vágás a későbbi szürke
  képre esett, amikor már a láb is látszott. Közös jel: a takarás csúcsán az élesség ÖSSZEOMLIK (2100 → 105; 470 → 4).
  Javítva, márkakapcsolóval (`markak.json` `"takaras_csucs": true`: INTV, MZA, MZB): a `vagasterv.py` a mondat vége után
  1,5 s-on belül az élesség-összeomlás (< 0,12 × a mondat előtti 1 s mediánja, arc nélkül) első 0,5 s-os csomójában a
  LEGJOBBAN kitakart kockára vág („letakarás csúcsa”, letakarás-prioritással), a `vagas_ellenor.py` ezt ellenőrzi (az utolsó
  kocka élessége < 0,15 × a 10 kocka legélesebbje, vagy < 10, és nincs arc). Szimulálva minden klipvégre: a többi vágás nem
  romlott (elrántásnál ±1 kocka). SZABÁLY: letakarásos vágás = a legjobban kitakart kocka, nem az első / utolsó részleges.
- (ua.) Két fél felvétel eltérő fps-sel (30 és 29,92): mindkettő `fps=30` + `apad=whole_dur=<kép hossza>` + concat szűrő,
  libx264 crf 15 újrakódolás; a Samsung-fájlnév (ÉÉÉÉHHNN_ÓÓPPMM) a felvétel KEZDETE, ez adja a sorrendet.
- (2026-11-26, INTV_26_11_10) **Klipváltás egy szegmensen BELÜL:** a nyers (összefűzött telefonos klipek) 6,17 s-nál új klipre vált
  (nagytotál hook → közeli, elfordult fejjel induló új felvétel). A `vagasterv.py` ezt nem vette határnak, az új klip elején
  VISSZAfordulást „fejfordítás 45° (kifelé)”-nek nézte, és a hook szegmensét 0,3 s-mal az új klipbe nyújtotta (a kontaktlap felső
  sorában kemény váltás látszott). Teendő: a kontaktlap felső sorában is keress kemény váltást; ha van, a szegmens a nyers klip
  utolsó kockájánál ér véget (`jel_ok`, cue: „a klip vége”). Ugyanitt: az `av_ellenor` 4 szakaszon +33 ms képkésést mért →
  `"vag_felkocka": true` a gépenkénti configban (ezen a gépen azóta be), utána rendben.
- (INTV_26_11_10) A kamera mögötti „3, 2, 1” alatt a szereplő állva vár, a vagasterv a kép elejét a visszaszámlálás elejére tette
  (2 s néma várakozás): a kép a beszéd energiából mért kezdeténél induljon (prompt nélküli újraátírás + 50 ms RMS), `jel_ok`.

- (2026-11-26, INTV_26_11_09, a felhasználó HARMADSZOR szólt ugyanazért: „miért kell 3-szor kijavítanom valami olyat, amire
  teljesen egyértelmű szabályok vannak… egy oldalra rántásos vágás”) Négy hiba egy videóban, egy közös okkal: **a kapu jól
  jelzett, én szöveggel (`"NINCS JEL…"` cue + `"jel_ok": true`) megkerültem, ahelyett hogy a `kockak.json`-ban megkerestem
  volna a jó kockát.** (1) 1. klip vége: a rántás ELEJÉN vágtam (5,40), majd a „rövidre vágva” kifogásra a klipváltásig
  (5,97) toltam → 0,4 s megállt ház. Jó: a csúcs UTOLSÓ elmosódott kockája (5,53; élesség 238, a nyugodt 1100). (2) 2. klip
  eleje: a berántás 11,87–12,00, én 12,10-nél kezdtem (a vagasterv rossz kockát adott, a kapu jelezte) → semmi mozgás. (3) a
  tolóajtós snit a gépi átirat szókezdetéből (71,58) − 0,6 s-tól indult, a beszéd a HANG szerint 71,85-től → ~0,9 s holtidő.
  (4) A „rövidre vágva” kifogást félreértettem: kérdés helyett hosszabbítottam.
  **Javítva a kódban (vagas_ellenor.py):** relatív elmosódás (az oldal 80. percentilisének 60%-a alatt; kültéren a rántás
  élessége nem megy 60 alá), mozgáscsúcsnál a `jel_ok`/„NINCS JEL” NEM kapcsolja ki a rántás-ellenőrzést, a csúcs után/előtt
  ≥ 3 álló kocka HIBA (a helyes kocka idejét kiírja), és új HOLTIDŐ-kapu (a hangenergia szerinti első/utolsó szó és a vágás
  között max. 0,45 / 0,6 s mozdulatlan kép). Regressziós próba: a hibás vagas.json-nal a kapu megbukik.
  **Szabály:** a kapu hibájára a válasz a helyes kocka megkeresése a `kockak.json`-ban (mozgás-csúcs + élesség-minimum),
  NEM a `jel_ok`. Szókezdetet/végét vágáshoz SOHA ne a whisperből vegyél: 50 ms-os RMS a `hang.wav`-on. Ha a felhasználó
  kifogása kétféleképp érthető („rövidre vágva”: a kép vagy a hang?), kérdezz vissza, mielőtt hozzányúlsz.
- (2026-11-26, INTV_26_11_10, 2. kör, a felhasználó: „az első fejfordításnál rossz helyen van a vágás… az utolsó nem 45 foknál…
  1,5 s csönd… a szöveg elejénél vagy végénél lévő visual cue-t vegye figyelembe”) Három hiba: (1) a második felmondás a
  visszafordulással indult, de előtte nem volt mérhető arc (profil), így a vagasterv nem látta fejfordításnak, és a fordulás
  vége után vágott (8°); (2) a szakasz vége átnyúlt a nyers felvétel klipváltásán (60,37), és a KÖVETKEZŐ klip elfordulásánál
  vágott: 1,9 s néma kép, és a két fordulás egymásba vágva „nem 45°-nak” látszott; (3) a végére kimerevített kép került (a
  címkártya miatt): TILOS, csak mozgó kép lehet. Javítás: `markak.json` `_alap.jel_szovegkozel` (vege 0,6 s / eleje 0,8 s),
  klipváltáson túl nincs keresés, az arc nélküli visszafordulásnál az első mért arc előtti kocka a 45°. A címkártya a mozgó
  képen áll (a „helyben” szótól a végéig ≥ 3,5 s).
- (ua.) `vag.py`: más fájlból jövő betét (montázs, kártya) is 0-ról indul; a szóhozzárendelés a nyers időkkel vetette össze, a
  „Hogyan” (1,24 s) a montázsba került, és a hook-cím 27 s-ig kint maradt → csak a fő forrás szakaszai, a szavak időrendben.
  Néma betétnél a szegmensbe `"nema": true` (az `av_ellenor` csak a képet méri).
- (2026-11-28, MZA_26_12_02) **Nagytotál | közeli vágásnál a `vagas_ellenor` nem látta a nagytotál kifelé forduló fejét**: a nagytotálos
  újramérés csak akkor futott, ha a 20 kockán ÖSSZESEN < 3 arc volt (a közeli oldal 10 arca miatt soha), és az 540-es ablakban a
  ~60 px-es fej nem volt felismerhető. JAVÍTVA: oldalanként mér újra, és 380-as ablakokat is próbál. A `jel_ok` itt nem kell.
- (2026-12-05, MZB_26_12_07) Nagytotálon a klip végén a fordulás közben 5 kockán át nem volt arc (előtte 3 mért kocka), ezért a `vagas_ellenor` nem mért újra 540-es kivágáson, és HIBÁT adott a jó 45°-os vágásra. Javítva: az előző klip utolsó 5 kockáján arc nélkül is újramér. A `vagasterv.py` ugyanitt a rántásos klipkezdetet 0,33 s-mal az elmosódás UTÁN, álló képre tette (30,367 helyett 30,033 a legelmosódottabb): klipkezdetnél mindig nézd meg a `kockak.json` élesség-minimumát.
- (2026-12-05, MZA_26_12_10) A közelről, árnyékosan kézzel takart lencse (sötét, teljesen életlen, de a tenyér fény-árnyék
  átmenete miatt szórás 21–28) a vágásjel-kapun „nincs letakarva” hibát adott, így a snit vagy 1,9 s holtidővel, vagy hibával
  indult. A felhasználó jóváhagyásával: márkakapcsoló `sotet_kez_letakaras` (MZA), a kapu letakarásnak veszi a fényerő < 100,
  élesség < 8, arc nélküli kockát is. A klip eleje a kéz levétele ELŐTTI utolsó sötét kocka (itt 70,30 s), nem a jelek.md első letakarása.
- (2026-12-06, MZA_26_12_08, a felhasználó: „hogyan lehetséges, hogy minden egyes fejfordításos vágásnál ez a hiba előfordul, és
  még nem lett beépítve a skillbe”) A nagytotál kifelé fordulását a `fej_yaw.py`-jal mértem; a 60-as `r_frame_rate`-ű telefonos
  VFR-en az ffmpeg 60 kocka/s-ot adott, a szkript n/30-cal számolt → az idő a t0-tól KÉTSZERES tempóban futott, a 45° 0,3 s-mal
  később látszott (17,57 a valódi 17,23–17,27 helyett), a vágás után 9 kockán át elfordulva állt a fej. A kapu átengedte, mert
  csak az UTOLSÓ kocka szögét nézte (35–65°), azt nem, hogy a fordulás már véget ért. **Javítva:** (1) `fej_yaw.py`: `fps=30` a
  szűrőben (CFR 30-on nincs változás); (2) `vagas_ellenor.py` márkakapcsolóval (`markak.json` `"fej_plato": true`: MZA, MZB, INTV):
  a vágás előtti 24 kockát teljes felbontáson méri, ha a fej ≥ 3 kockával a vágás előtt elérte a csúcsot (min(45°, max) − 2°),
  HIBA + javaslat (`ellenorzes.json` "javaslat"); (3) `vag.py` a javaslatot EGYSZER automatikusan beírja a `vagas.json`-ba és
  újravág (`--auto-javitva`). A két mérőablak (360-as kivágás / 540-es ablak) szöge 5–7°-kal eltérhet: a vágás a kettő közé esik.
  Szabály: kifelé fordulásnál a fej a vágásig MOZOG; ha a kontaktlap felső sorában ≥ 3 egyforma elfordult kocka van, a vágás késik.

- 2026-12-13 (K1212_01): az elrántás/húzás a vágás MINDKÉT oldalán le volt vágva, a "jel_ok" mellett nem bukott el. Kapu: `vagas_ellenor.py` (nyers kockaadat): álló, arcos klipszélen kívül 0,5 s-on belüli arc nélküli nagy mozgás = HIBA.

- (2026-12-13, K1212_12) Bent maradt 0,3 s-nál hosszabb szünet: a holtidő-kapu csak a klip elejét/végét nézte, a klipen belüli és a narráció-illesztési csendet nem. Kapu: `vagas_ellenor.py` (vagott.mp4 teljes beszéde) + `--csend <narráció.wav>`; zene az elejétől: `--zene-eleje <zenesáv> <beszédsáv>`.

- (2026-12-13, K1212_02) Fejfordítás 41°-os csúccsal: a „45°-hoz legközelebbi kocka” az elfordult fej lett, a kapu átengedte → a vágás a yaw-sebesség csúcsán (±2 kocka), minden márkán (`vagasterv.py` `_kozep`, `vagas_ellenor.py`).

- (2026-12-13, K1212_12) Félbehagyott fordulat a klip végén (31°-ig fordult, 21°-nál vágva) átment, mert a jel nem „fejfordítás” volt. Kapu: `vagas_ellenor.py` minden vágásnál (kivétel a felhasználó kérésére: `fordulat_ok`).
