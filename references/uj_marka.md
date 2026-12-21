# Új márka felvétele (laikusoknak, lépésenként)

Mikor: a felhasználónak még nincs saját márkája a `scripts/markak.json`-ban, vagy a videó fájlnevének eleje (`XY_26_…`)
nincs benne. A mintamárkák (MZA, MZB, STA, STB, INTV) csak példák: a felhasználó videóit soha ne azokkal vágd.
Cél: technikai tudás nélkül, választással végigmenni; a végén a márka a `markak.json`-ban van, saját leírással
(`references/marka/<kod>.md`), és az első videó látványtervén a felhasználó jóváhagyja a kinézetet.

## Szabályok a kérdezéshez
- Ha van választós kérdés eszközöd (Claude Code: `AskUserQuestion`), azzal kérdezz: körönként **legfeljebb 4 kérdés**,
  kérdésenként **2–4 opció**, az ajánlott az első („(Ajánlott)”). Chatben (Telegram, Codex) számozott opciókkal kérdezz,
  egyszerre egy kört.
- Minden opció leírása egy mondatban mondja meg, **mit fog látni vagy hallani a videóban**, szakszó nélkül.
- Ahol a kérdésnél példakép van (`references/peldak/*.png`), előbb mutasd meg (küldd el vagy nyisd meg), utána kérdezz.
- Amire a felhasználó azt mondja „mindegy”, az ajánlott marad. Ha van mintavideója (egy videó, ami tetszik neki),
  kérd el, és a felirat- és díszítéskérdéseket ahhoz igazítva ajánld.
- A márka a felhasználóé: ne javasold a mintamárkák színeit, betűit vagy elemeit „mert azok beváltak”.

## A kérdéssor (6 kör)
**1. kör: alapok**
1. Mi a márka vagy a beszélő neve? (beírós; a rövid kódot, pl. `AB`, te képzed belőle: 2–4 nagybetű, nem lehet MZA, MZB,
   STA, STB, INTV; a videófájlok neve ezzel kezdődik majd: `AB_26_01_15.mp4`)
2. Hogyan készül a felvétel? *Kézben, mozgásban: sok próbálkozás egy fájlban, a rossz részt jelzed (Ajánlott, ha telefonnal
   sétálva vagy kézből veszel)* / *Egy helyben, állványon vagy ülve, egy beállításban*
3. (csak ha a 2. „kézben”) Hogyan jelzed, hogy egy próbálkozás rossz volt, és újrakezded? (több is választható)
   *Letakarom a kamerát a kezemmel (Ajánlott)* / *Elfordítom a fejem* / *Sötét ruhás kezemmel takarok (sötétebb kép)* /
   *Nem jelzem, csak újrakezdem a mondatot* → `jelzes`: `letakaras`, `fej`, `sotet_kez`; az utolsó = üres lista
4. Milyen gyors legyen a vágás? *Közepes: a mondatok között kis levegő marad (Ajánlott)* / *Feszes: pörgős, szinte nincs
   szünet* / *Laza: nyugodt, a gondolatok között megáll*

**2. kör: mit húzzunk ki** (statikus felvételnél ez a legfontosabb)
5. Mennyire bátran húzzunk ki a szövegedből? *Közepesen: ismétlés és újrakezdés ki, a kitérők maradnak (Ajánlott)* /
   *Bátran: a töltelékmondatok és a kitérők is mehetnek, ha a lényeg megmarad* / *Óvatosan: csak az egyértelmű elakadás*
6. Milyen a videóid hangneme, és kiknek szólnak? (beírós, 1–2 mondat; pl. „vidám, tegező, kezdő vállalkozóknak”) → `hangnem`

**3. kör: felirat** (mutasd: `peldak/felirat_stilus.png`, `peldak/betuk.png`, `peldak/felirat_hely.png`)
7. Hogyan jelenjen meg a felirat? *Szóról szóra kiemelve, egyszerre 3–4 szó (karaoke) (Ajánlott)* / *Két sorban, egész
   mondatrész egyszerre (blokk)*
8. Milyen betűvel? *Bebas Neue: magas, keskeny, csupa nagybetű (Ajánlott)* / *Montserrat: kerek, vastag, modern* /
   *Anton: tömör, ütős*
9. Hol legyen a felirat? *Középen alul, a mellkas magasságában (Ajánlott)* / *Lent, a kép alján* / *Fent, a fej fölött*
10. A kiemelt szó színe? *A márka kiemelőszíne (Ajánlott)* / *Fehér betű színes dobozban* / *Saját szín (írd be: hex kód)*

**4. kör: látvány** (mutasd: `peldak/szinvilagok.png`)
11. Színvilág? *Tenger: türkiz + mélykék* / *Erdő: almazöld + sötétzöld* / *Korall + fekete* / *Levendula + éjlila* /
    *Napsárga + grafit* (Other: a weboldalad címe vagy hex kódok: ezekből te állítod össze: `kiemeles`, `sotet`, `vilagos`,
    `figyelmeztet`, `krem`). Ajánlott: ami a logódhoz, weboldaladhoz legközelebb áll.
12. Legyen nagy cím a videó elején, a beszélő mögött vagy előtt? *Igen: az első mondat kulcsszavai nagyban (Ajánlott
    mozgónál)* / *Nem: rögtön a felirattal indul (Ajánlott állványosnál)*
13. Mennyi díszítés (grafika, rajz, számláló, ikon) legyen? *Normál, percenként kb. 6 (Ajánlott)* / *Kevés, percenként
    4–5* / *Sok, percenként kb. 9: nagyon pörgős*
14. Milyen jellegű díszítés illik hozzád? (beírós; pl. „letisztult, kevés rajz”, „vicces, rajzos”) és van-e, ami soha ne
    legyen a videóidban? (pl. állatok, emoji, pénz) → `diszites_jelleg`, `tilos`

**5. kör: kép és hang**
15. Közelítsünk rá a vágásoknál? *Normál: minden második vágásnál (Ajánlott)* / *Ritkán: minden negyediknél* /
    *Gyakran: minden vágásnál*
16. Mehet illusztráló videóbejátszás (stock videó a témáról, a kép felén)? *Nem (Ajánlott személyes témánál)* /
    *Igen, a hosszabb beszédrészekre (kell hozzá a Pixabay-kulcs)*
17. Zene? *Videónként megkérdezzük a hangulatot (Ajánlott)* / *Mindig pörgős* / *Mindig nyugodt háttérzene*
18. Zene hangereje? *Közepes: jól hallható, de a beszéd az első (Ajánlott)* / *Halk* / *Hangosabb*
19. Hangeffektek (suhanás, pukkanás a grafikákhoz)? *Igen, visszafogottan (Ajánlott)* / *Sok, rajzfilmes* / *Nem kell*
    → `hangeffekt`

**6. kör: zárás és leadás**
20. Mivel zárjon a videó? *„Írd kommentbe: <SZÓ>” felirat (Ajánlott)* / *„Kövess be”* / *Nincs külön zárás*
21. (ha komment) Mi legyen a kulcsszó? (beírós; javasolj 1–2-t a témából)
22. Hol posztolod, és mikor szoktál? (beírós: fiókok, nap, időpont, hashtagek) → `posztolas`; a Postora-időzítés ezt ajánlja
23. A kész videók mappája és a fájlnév? *`<KOD>` mappa, `<KOD>_ÉÉ_HH_NN` (a kirakás napja) (Ajánlott)* / *saját*

A színkorrekciót ne kérdezd: alapból természetes (`termeszetes`); csak ha a felhasználó magától kér mást.

## Válaszfájl → beírás → próba
1. Írd a válaszokat egy `valaszok.json`-ba (a munkamappába):
   `{"kod": "AB", "nev": "…", "leiras": "1–2 mondat: téma, célközönség, felvétel", "felvetel": "mozgo|statikus",
   "jelzes": ["letakaras", "fej"], "vagas_tempo": "kozepes|feszes|laza", "kihuzas": "kozepes|batran|ovatosan",
   "felirat_stilus": "karaoke|blokk", "felirat_betu": "bebas|montserrat|anton", "felirat_szin": "#hex vagy null",
   "felirat_doboz": false, "felirat_hely": "kozep_also|also|felso", "hook_cim": true, "diszites": "normal|ritka|suru",
   "szinek": "tenger|erdo|korall|levendula|napsarga vagy {kiemeles, sotet, vilagos, figyelmeztet, krem}",
   "zoom": "normal|ritka|gyakori", "broll": false, "zene": "kerdezd|porgos|nyugodt", "zene_hangero": "kozepes|halk|hangos",
   "cta": "komment|kovetes|nincs", "cta_szo": "…", "kesz_mappa": "AB", "nevsema": "AB_{EE}_{HH}_{NN}",
   "hangnem": "…", "diszites_jelleg": "…", "tilos": "…", "hangeffekt": "…", "posztolas": "…"}`
   Csak a `kod` és a `nev` kötelező; ami hiányzik, az ajánlott értéket kapja.
2. `python -I scripts/uj_marka.py beir <valaszok.json>` → `markak.json` + `references/marka/<kod>.md` (előtte mentés).
3. Telepítsd, ami a márkához kell: `python -I scripts/telepit.py --telepit` (pl. zajszűrő, ha a márka kéri).
4. Ha már van feldolgozott videó: `python -I scripts/uj_marka.py proba <KOD>` → állóképek a `<munkamappa>/_marka_proba_<KOD>/`
   mappában; mutasd meg. Ha még nincs: az első videó látványterve (2. jóváhagyási pont) lesz a próba, ez így rendben van.
5. Javítás: a márka `markak.json`-bejegyzését írd át (szín, méret, hely), vagy a válaszfájlt `"felulir": true`-val írd be
   újra. Ha a felhasználó az első videót jóváhagyta: `"megerositve": true`. Visszavonás: `uj_marka.py torol <KOD>`.
6. A `SKILL.md`-t ne írd át: a saját márkát a `markak.json` és a `references/marka/<kod>.md` írja le, a SKILL ezeket olvassa,
   és a frissítés a SKILL-t felülírhatja. Ha a márka egy szabálya később változik, a `references/marka/<kod>.md`
   „Stílus és szabályok” részébe írd.
