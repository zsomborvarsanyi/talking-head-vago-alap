# Statikus felvétel: az alapfolyamat (`"felvetel": "statikus"`)

Minden márka, amelyik egy beállításban (állványon, ülve) vesz fel, ezt a folyamatot követi. A márka saját leírása
(`references/marka/<kod>.md`) csak az eltéréseket és a stílusszabályokat írja le; a színek, a felirat, a sűrűség a
`scripts/markak.json` bejegyzéséből jönnek. A mintamárkák (STA, STB) ezen a folyamaton futnak.

Statikus felvételen nincs letakarás, elrántás, fejfordítás, ezért nem vizuális jelre vágunk, hanem a **szövegre**, és a
kihúzás szerkesztői munka: a márka `kihuzas` beállítása (bátran / közepesen / óvatosan) adja a mértékét.

## Mi ugyanaz, mint a mozgó folyamatnál (`mza_mzb.md`)
Átirat, szövegjavító felület és véglegesítés (1. jóváhagyás), karaoke, díszítés a teljes katalógusból a márka színeivel,
látványterv (2. jóváhagyás), színkorrekció, zene + hangeffektek, zárás (CTA), előnézet + végleges, kész másolat.

## Mi más
| | mozgó | statikus |
|---|---|---|
| Vágás | vizuális jelre (`kepelemzes.py` + `vagasterv.py`) | szóhatáron: `vagasterv.py <mappa> --statikus` |
| Szünetek | maradnak a klipen belül | feszesre húzva: a márka `vagas.res` értékénél hosszabb csend kimegy |
| Kihúzás | újrafelvételek: az utolsó marad | ismétlés jelentés szinten is, újrakezdés, töltelék, kitérő (lent) |
| Ugrásvágás | látszó vágás | `ugras_zoom.py` vegyes punch-in (lent) |

## Kihúzás: a szerkesztői döntés (3. lépés)
0. **Előbb az automatikus átirat-ellenőrzés** (ha a márkán `"asr_ellenor": true`): `igazit.py <mappa>`, majd
   `asr_ellenor.py <mappa>` (`lepesek/1_atirat.md` 3a). A gyors, félig suttogó újrakezdéseket a whisper egy szóba vonhatja; a jelentés REJTETT_ISMETLES / ELTERES soraira a `dontesek.json`-ban dönts (kihúzás, szóidő, `csere`).
1. **Előbb olvasd el a márka naplóját:** `<munkamappa>\<KOD>_TANULSAGOK.md` (mit állított vissza / húzott ki pluszban a
   felhasználó korábban, melyik témánál mennyit lehetett elvenni).
2. Az átiratból állapítsd meg a **fő üzenetet** (mire akar kilyukadni a videó), egy mondatban. A `dontesek.json`-ba
   `"tema"` és `"uzenet"`; a feltöltés címébe is beírod (`javaslat.py --cim "<KOD>_ÉÉ_HH_NN · Üzenet: …"`), így a felületen látszik.
3. Kihúzandó, ha a megmaradó szöveg így is értelmes és kerek:
   - **ismétlés**: ugyanaz a gondolat egymás után, akár más megfogalmazásban (jelentés szintű egyezés is). Általában az
     utolsó marad, DE ha egy korábbi változat jobban viszi a fő üzenetet (ütősebb, rövidebb, pontosabb), az marad;
   - **újrakezdés**: nekifutás, félbehagyott mondat, elszólás és javítása, „hogy hívják azt?”;
   - **töltelék**: „amúgy”, „teljesen mindegy”, „ugye”, és a mondat, ami csak megismétli az előző mondat végét;
   - **kitérő**: ami nem viszi a fő üzenetet, és nélküle is érthető a gondolatmenet.
   Ne húzd ki: a kérdéssorok ritmusát (retorikai ismétlés szándékosan), az érzelmi csúcsot, a zárómondatot.
4. Minden kihúzás a `dontesek.json`-ban: `{"t0", "t1", "tipus": "ismétlés|újrakezdés|töltelék|kitérő", "tema", "ok"}`.
   Az `ok` a felületen látszik: írd úgy, hogy a felhasználó egy pillantással eldönthesse (mit, miért, mi marad helyette).
5. **A gyanús félrehallásokat JAVÍTSD KI** a feltöltés előtt: `dontesek.json` → `"csere": [{"t0": 13.6, "t1": 13.8, "helyes": "ébresztőóra?"}]` (a `javaslat.py`
   cseréli). Nyelvtanilag hibás alak (abba → abban, elkezd → elkezdd), értelmetlen szó (anyúsod → anyósod), rossz
   ragozás a mondat alanyához (amit a főnököt szeretnél → amit a főnököd szeretne). Csak ahol végképp nem tudod, mi
   hangzott el, ott `bizonytalan_ido`. A szótárba a felhasználó végleges javításai kerülnek. A javítási folyamat (felület,
   véglegesítés, javítókörök) ugyanaz, mint a mozgó folyamatnál; csak a kihúzás logikája kifinomultabb.

## Vágás (5. lépés)
`vagasterv.py <mappa> --statikus` → `vagas_javaslat.json`: szakasz = egymás utáni megtartott szavak; új szakasz áthúzott
szónál vagy 0,40 s-nál hosszabb szünetnél. Kép = hang, első szó −0,10 s, utolsó szó +0,12 s (nincs J/L). **Utána mindig:** `hatar_finomit.py <mappa>` (a hangból: a szakasz a zöngés beszéd előtt 50 ms-mal indul, a belégzés és a ≥ 0,25 s-os belső csend/levegővétel kimarad; minden vágást whisperrel ellenőriz, szót nem vág le), majd a `vag.py` után `szoveg_ellenor.py <mappa>` (a vágott hang újraátírása a jóváhagyott szöveggel szemben: TÖBBLET = bent maradt ismétlés/újrakezdés, HIÁNY = levágott szó; hibánál ne menj tovább). A „FIGYELEM: az első
szó … hosszú” jelzésnél hallgasd vissza (a whisper a szókezdést néha korábbra teszi). Ellenőrzés után `vagas.json`, `vag.py`.

## Ugrásvágás-zoom: `ugras_zoom.py <mappa> [--beir]` (a vágás után, a díszítés-tervezés előtt)
Szabály: **vegyesen**; ha van zoom, legyen **jelentős**, ne hibának tűnjön. A mértéket a képkivágás adja
(arcmagasság / képmagasság): távoli < 0,12 → **1,60**; félközeli 0,12–0,25 → **1,30** (1,3 alatt hibának hat);
közeli ≥ 0,25 → **nincs zoom**, sima ugrásvágás. Zoom csak ott, ahol a fej a vágás két oldalán
szinte helyben van (elmozdulás < 0,04), és felváltva (eredeti → közel → eredeti), hangeffekt nélkül. Az elemek `Z..`
azonosítóval kerülnek a `diszites.json`-ba; a látványterven a felhasználó felülbírálhatja.

## Díszítés
- Szelfi-közelin (arc ≈ 0,27 képmagasság) a fej fölött nincs hely: a nagy elemek keretes módba kerülnek; a `"mod": "sima"`
  ilyenkor nem megoldás (az elem az arcra lóg). Kevesebb, ütősebb címsor, köztük punch-in.
- Változatosság: a nagy elemek felváltva kapnak keretes, frame break és hátralépés megjelenést (`4_diszites.md`); egymás
  után ne legyen kétszer ugyanaz.
- Sűrűség: a márka `diszites.suruseg_percenkent` értéke. B-roll csak ha a márkán `"broll": true`.

## Zárás (CTA)
Mint a mozgó folyamatnál (`mza_mzb.md` „Zárás”): `komment_mezo_cim` / `profil_cta` a márka `cta` beállítása szerint.

## Napló és szótár (minden videó után, az 1. jóváhagyás véglegesítése után)
1. `kihuzas_stat.py <mappa>` → `<munkamappa>\<KOD>_TANULSAGOK.md`: nyers vs. megtartott beszéd, kihúzás típusonként,
   mit állított vissza / húzott ki pluszban a felhasználó, félrehallások.
2. Írd mellé kézzel a **Tanulság** sort; ha 2–3 videó ugyanazt mutatja, vidd át a márka leírásába (`references/marka/<kod>.md`).
3. A félrehallásokat vedd fel a `scripts/szotar.json`-ba `"beszelo": "<KOD>"` címkével.
