# Buktatók: render, hang, keverés, leadás (9–12. lépés)

- Concat-os hangvágás elvágta a szót a J-vágásnál → átfedéses `amix`.
- Egymenetes `loudnorm` → zaj és zene felhúzva; `-shortest` → kockavesztés.
- A zene fix dB-vel hangos/halk számnál félremegy → a zene saját hangossága szerint.
- (2026-11-07, STA_26_11_12) A csúcsot mintacsúcsként mértük; AAC után +0,9 dBFS lett → `hang.py` limit 0,75, és leadás előtt
  MINDIG `ebur128=peak=true`.
- (2026-11-08) A párhuzamos render összefűzése `-shortest`-tel 3 kockát vesztett → `-t <hossz>`; a leadás előtti
  kockaszám-ellenőrzés fogta meg.
- (2026-11-08) 153 s-os videó 720p előnézete 35 MB lett (Remote Control: 30 MB) → a `hang.py` 29 MB felett kétmenetes kódolás.
- (2026-11-08) `--cel-lufs` nélkül -14,6 LUFS lett (a többi ≈ -12) → leadáshoz mindig `--cel-lufs -10.5`.
- (STB_26_11_11, 2. kör) A `hang.py` limitere ellenére a valódi csúcs (true peak) +0,1 dBFS lett (-10,5 LUFS cél, halk, zongorás zene mellett) → a leadás előtti `ebur128=peak=true` mérés KÖTELEZŐ; ha > -0,3: a hangsáv utólagos halkítása (`-c:v copy -af volume=-0.6dB`), nem újrarender.
- A `vagas.json`-ból összeadott vágott idő és a tényleges `vagott.mp4` kockái között 2–3 kocka eltérés halmozódott 33 s-ig (szakaszonkénti kockakerekítés, VFR forrás) → a `kivag.py`-nak a tartományt a KÉSZ kép kockáiból add meg (kockalap 1/30 s-onként), ne a JSON-ból számold. A `kivag.py` a kivágott tartományba eső szót a feliratból is törli: ha a szó hangja megmaradt (itt az „Az”), tedd vissza a `szavak_vagott.json`-ba, és `reszleges.py` a szakaszra.
- (2026-11-13, MZA_26_11_18) A `ding_01` (pipa-hang) a checklist mellett a számlálók, a mentés-rajz és a grafikonok végén is
  szólt → idegesítő ismétlés. Szabály: a `ding_01` CSAK a checklist pipáinál; a többi elem alapja `csillogas_01`, a
  mentés-rajzé `kepernyokep_01`. A Kozyie „Hat Films improv remix” (hiphop/game) nem háttérzene a MZA-mentorvideókhoz,
  hiába 129 BPM: előbb a jóváhagyott Quick Cut Hype Loop vagy pozitív pop/upbeat, és kétes esetben 3 mintát adj.

## 2026-11-13 (MZA_26_11_19)
- `--szalak 8` mellett mind a 8 rész `ArrayMemoryError`-ral bukott (a gépen más is fogta a RAM-ot): **3 szál** biztos. A `felirat.py`
  mostantól kiírja a hibás rész hibaüzenetét (korábban csak „Párhuzamos rész hibás: [1,…]”).
- A videónál rövidebb zene (Quick Cut Hype Loop 45 s) a `hang.py`-ban `-stream_loop -1`-gyel ismétlődik, nem hallgat el.
- (2026-11-14, MZA_26_11_17) A checklist három dingje fix időkön szólt (0,75 + i*0,32 s, a `pipa_idok`-tól függetlenül, és
  4 db 3 sorra), ráadásul háromszor ugyanolyan magas csipogás → a felhasználó: „akkor jöjjön, amikor a pipa beanimálódik”, és
  „egy nagyon mély, egy közepesen mély, meg a mostani”. Megoldás: `Checklist.hang_esemenyek` a pipa-időkből számol, soronként
  `felhang` -12 ... 0 (a mélyek +3 dB); a `hang.py` a `felhang` mezőt `asetrate`-tel valósítja meg (bármely effektre használható).
- (2026-11-18, INTV_26_11_01) Az `av_ellenor.py --kesz` a cover-kockás VEGLEGES-en +36 ms hang-csúszást mért „HIBA”-val: a
  borítókocka mindent 1 kockával később indít, a mérő ezt nem tudta (a kép-összevetés statikus snitten 0-t talál). Javítva:
  `cim_kocka.json` esetén a VEGLEGES-t 1/30 s-mal arrébb méri. Valódi eltérés: +3 ms.
- (2026-11-18, INTV_26_11_03, a felhasználó: „a pozitív dolgoknál túlhasználjuk ezt az effektet”) A `csillogas_01` 3 elemen (grafikon,
  nagy szám, fal_ablak) is az alap záróhang volt → elemenként más, a témához illő hang (`hangok` param): 60 M² `siker_01`,
  ablak `kapcsolo_01`, befektetés-grafikon `erme_02` halkan (-22 dB, a felhasználó választotta 3 mintából). Effekt-mintát a
  felhasználó CSAK HANGFÁJLként kér (a wav-ok), nem renderelt videórészletként.
- (2026-11-24, STA_26_11_23, a felhasználó: „lassan 2 órája várunk”) A render (RVM-maszk + 2. menet) mellett egy párhuzamos
  háttérmunka (whisper large-v3 + torch tesztek) a 2 szálas korlát ellenére ~4 magot fogott, a render a 6 magos gépen
  (Ryzen 5 4500U, nincs CUDA) ~1 órát csúszott. Szabály: render közben NE fusson nehéz párhuzamos munka; ha mégis, a
  szálkorlátot (OMP/MKL_NUM_THREADS, ctranslate2 cpu_threads, torch.set_num_threads) az import ELŐTT állítsd, és a
  folyamatot tedd 'Idle' prioritásra (PowerShell: (Get-Process -Id <pid>).PriorityClass='Idle'). Ezen a gépen (35 GB RAM)
  a 2. menet 5 szálon is futhat (`--szalak 5`), ha más nem fut. A felhasználó ilyenkor határidőt ad: mondd meg előre a
  várható időt, és ne ígérj rövidebbet.
- (2026-11-24, STA_26_11_23) A kivágás (levegővétel, szünet) után a videó 9 s-mal rövidebb lett, a régi hosszra fűzött zene
  vége (a természetes lecsengés) levágódott → minden újravágás után a zenét is az új hosszra illeszd (`_zene/illesztes_*.json`).
- (2026-11-18, INTV_26_11_01) Az `av_ellenor.py --kesz` a cover-kockás VEGLEGES-en +36 ms hang-csúszást mért „HIBA”-val: a
  borítókocka mindent 1 kockával később indít, a mérő ezt nem tudta (a kép-összevetés statikus snitten 0-t talál). Javítva:
  `cim_kocka.json` esetén a VEGLEGES-t 1/30 s-mal arrébb méri. Valódi eltérés: +3 ms.
- (2026-11-18, INTV_26_11_03, a felhasználó: „a pozitív dolgoknál túlhasználjuk ezt az effektet”) A `csillogas_01` 3 elemen (grafikon,
  nagy szám, fal_ablak) is az alap záróhang volt → elemenként más, a témához illő hang (`hangok` param): 60 M² `siker_01`,
  ablak `kapcsolo_01`, befektetés-grafikon `erme_02` halkan (-22 dB, a felhasználó választotta 3 mintából). Effekt-mintát a
  felhasználó CSAK HANGFÁJLként kér (a wav-ok), nem renderelt videórészletként.
- (2026-11-23, MZB_26_11_24, a felhasználó: „a pipálgatós hangeffektek legyenek halkabbak legalább 20%-kal”, majd még 20%)
  A checklist dingjei -16 dB-en túl hangosak voltak → alap -22 dB, ez a felső határ (`5_hang_zene.md`). Ugyanebben a videóban
  a Pitch Twit „Bulletproof (feat. J Dog)” férfihangos volt, a `zene_vokal.py` nem fogta meg: a cím „feat.”/„vocal” szava
  és a „male” címke = vokálos, narráció alá ne.
- (2026-11-26, INTV_26_11_10) Beszéd nélküli montázs alatt felhangosított zene (`hang.py --zene-emel a-b:dB`, +18 dB) mellett a
  hang.py limitere után a valódi csúcs +1,8 dBFS lett. Javítás utólag, újrakeverés nélkül: túlmintavételezett limiter
  (`aresample=192000,volume=+X dB,alimiter=limit=0.79,aresample=48000`, `-c:v copy`) → -11,4 LUFS, -1,2 dBFS.
- (2026-11-26, INTV_26_11_11) A kész videó mindhárom körben ~2 dB-lel a -10,5-ös cél ALATT lett (-12,6 LUFS, valódi csúcs -2,2):
  a +5,5 dB-es erősítés a -2,5 dBFS-es limiterbe ütközött, a csúcsok összenyomódtak. Kézzel +1,6 dB kellett (-11,0 / -0,7).
  **JAVÍTVA:** `hang.py` utóerősítés (`_alap.hang_utoerosites`): mérés a kódolt fájlon, a hiányzó erősítés legfeljebb
  -0,6 dBFS valódi csúcsig, `-c:v copy`; az előnézet már ebből készül.
- (2026-11-26, INTV_26_11_11, a felhasználó: „a kis hangeffektek ismétlődhetnek, suhanások, ping…, de a nagy hangeffektek, pl. a
  cash machine, nem”) Eddig nem volt elkülönítve, mi nagy és mi kicsi (a suhanást is nagynak vettük). **JAVÍTVA:** lista
  (`_alap.nagy_effektek`) + `felirat.py`: a nagy csoport második előfordulása kimarad; a kicsik ismétlődhetnek.
- (2026-11-26, INTV_26_11_11) Üres gépen az erőforrás-elosztó 2 szálat adott a 6-ból: a renderelő a SAJÁT nehéz első menete után
  mérte a terhelést, és azt „mások”-nak számolta (egy 0,5 s-os pillanatkép). **JAVÍTVA:** `eroforras.py` a hívó folyamat
  CPU-idejét levonja, 3 rövid mérés mediánja.
- (2026-11-26, INTV_26_11_10) Beszéd nélküli montázs alatt felhangosított zene (`hang.py --zene-emel a-b:dB`, +18 dB) mellett a
  hang.py limitere után a valódi csúcs +1,8 dBFS lett. Javítás utólag, újrakeverés nélkül: túlmintavételezett limiter
  (`aresample=192000,volume=+X dB,alimiter=limit=0.79,aresample=48000`, `-c:v copy`) → -11,4 LUFS, -1,2 dBFS.
  2026-11-26 óta a `hang.py` ezt magától csinálja (valódi csúcs > -1,0 dBFS → túlmintavételezett limiter).
- (2026-11-28, MZA_26_12_02) **Két zene átkeverése** („amíg borús, szomorú zene, utána felemelő”): a `hang.py` egy zenét kezel, ezért
  előre keverj egy fájlt (`<mappa>\_zene\zene_atkevert.wav`, `atkeveres.json`): mindkét rész ebur128-cal mérve azonos szintre
  (a borús 1,5 dB-lel halkabb), a felemelő szám egy erős hangindítása (spektrális fluxus) pontosan a fordulópont szavára
  (itt „De ne aggódj”), 0,25 s-os beúszással, a szomorú 0,75 s alatt kiúszik; utána `hang.py --zene <wav> --zene-kezdet 0`.
  Bevált pár: Ehma „Prélude” (1 s-tól) → Blue Dot Sessions „Wingspan” (160,04 s-tól: a vége a videó végén cseng le). CC BY: a leírásba mindkettő.
- (2026-11-28) **Két session állóképe egymásra várt** (15,7 GB-os gép, 5,2 GB szabad, mindkét render-foglalás ~7 GB-ot kért):
  20 perc után egyszerre indultak volna → a sajátot leállítottam, és a másik folyamat (pid) végét megvárva indítottam újra.
- (2026-12-05, MZB_26_12_10) Az `effekt_ellenor` a `whoosh_rovid_*`-ot NAGY effektként kezeli (a hook-cím két „mögött” hangja 2× → hiba), pedig az `5_hang_zene.md` szerint a suhanás 11-26 óta kicsi. Gyors megoldás: a cím `hangok`-jában `swipe_02` (kicsi), az ütős részhez az előző 2 videóban nem szereplő impact. A kódot nem módosítottam (a felhasználó döntése, melyik a helyes).
- **Dupla kulcsszó-animáció / túlnyúló gépelés-hang (2026-12-13, K1212_10):** a chat_sav és a záró komment_mezo ugyanazt az „ÉRDEKEL”-t gépelte be egymás után, az 5 s-os gépelés-fájl pedig végig szólt. Kapu: `effekt_ellenor.py` (a gépelés-hang `hossz`-át a diszitok.py adja, a hang.py vágja).
- (2026-12-13, K1212_09, „beszéd fel, zaj le”) A `hang.py` `--cel-lufs` nélkül futott (-14,3 LUFS), zajszűrés nem volt → az alap cél -10,5, hangerő-kapu (cél -2 alatt leáll) és zaj-kapu (32 dB alatt `beallitas.zajszures` döntés kell) a `hang.py`-ban; zene hangosítása: `beallitas.zene_alatt`.

- (2026-12-13, K1212_08) Gépi narrációban rövid kérdésen belüli rés („Éhes | vagy”) és félrement szó („farmered” → „folyrmörd”) jutott a kész videóba, mert a kérdő/átirat-jelzést nem kapu zárta. **KAPU:** `scripts/narracio_szunet.py <timeline.json> <szoidok.json>` a leadás előtt; javítás: az érintett mondat újragenerálása (TTS-alak: „Éhesvagy”, „farmer-ed”).
