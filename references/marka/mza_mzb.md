# Mozgó felvétel: az alapfolyamat (`"felvetel": "mozgo"`)

Minden márka, amelyik kézben tartott telefonnal, mozgásban vesz fel, ezt a folyamatot követi. A márka saját leírása
(`references/marka/<kod>.md`) csak az eltéréseket és a stílusszabályokat írja le; a színek, a felirat, a sűrűség a
`scripts/markak.json` bejegyzéséből jönnek. A mintamárkák (MZA, MZB) ezen a folyamaton futnak.

## Felvétel és vágás
- Sok újrafelvétel egy fájlban. A felvételek határát **vizuális jelek** adják, a beszélő így jelzi, hogy az előző próbálkozás
  rossz volt: letakarja a kamerát, elrántja a telefont (ég/föld), vagy elfordítja a fejét. Az `elokeszit.py` futtatja a
  `kepelemzes.py`-t; a felismerést a márka kapcsolói hangolják (`vilagos_letakaras`, `takaras_csucs`, `sotet_kez_letakaras`,
  `fej_plato`; az `uj_marka.py` a kérdéssor „hogyan jelzed a rossz felvételt” válaszából állítja).
- Az ugyanarról szóló felvételek közül az utolsó a jó, hacsak a felhasználó másként nem dönt a szövegjavító felületen.
- A vágások látszódhatnak, ez adja a tempót. Nagytotálon a fejfordításhoz `fej_yaw.py` (`references/lepesek/2_vagas.md`).

## Felirat, cím
- Hook-cím (ha a márkán `"hook_cim": true`): a maszkolt alak mögött/előtt (`cim.json`, `references/lepesek/3_felirat_cim.md`),
  utána karaoke a márka `karaoke` beállítása szerint (betű, méret, szín, sáv).
- A felirat soha nem mehet az arcra; a díszítések arrébb tolhatják (`references/lepesek/3_felirat_cim.md`).

## Díszítés, B-roll, zoom
- Sűrűség: a márka `diszites.suruseg_percenkent` értéke; a hosszú beállításokban punch-in (`references/lepesek/4_diszites.md`).
- Ha a márkán `"referencia_elemek": true`: 20 mp-enként legalább egy referencia-elem, különbözők, és a márka előző két
  videójában nem szereplők (a `felirat.py` ellenőrzi; lista: `elem_katalogus.md` „Referencia-elemek”).
- B-roll csak ha a márkán `"broll": true`: 5 mp-nél hosszabb beszélő szakaszra, legalább félképernyősen, az arc szabadon
  marad (`pixabay.py`, kell hozzá a Pixabay-kulcs).
- Ráközelítés: a vágás után `ugras_zoom.py <mappa> --beir` a márka `diszites.zoom_tavolsag` értéke szerint (minden N.
  vágásnál), a díszítéstervezés előtt.
- Rajz-arány: a kiemelések legalább 40%-ánál legyen rajz is (D01 `rajz`, ikon, görbe, óra, akku).

## Zárás (CTA)
A márka `cta` beállítása szerint a díszítéstervbe kerül, a videó utolsó mondatához: `komment` → `komment_mezo_cim` elem
(`"cim": "ÍRD KOMMENTBE"` kettőspont nélkül, `"szoveg": <cta.szo>`; ha a kulcsszó üres, kérdezd meg videónként; a sima
`komment_mezo` felirata csak egy pillanatig látszik, és a `fejlec` paraméter keretes, apró módba vált, azt ne használd);
`kovetes` → `profil_cta`; `nincs` → semmi. Render előtt nézd meg az utolsó állóképen, hogy a zárás tényleg ott van.

## Hang, szín
- Szín: a márka `szinkorrekcio` értéke, alapból `termeszetes`; nem kérdés.
- Zene: a márka `zene.alap` értéke (ha `kerdezd`, kérdezd meg a hangulatot), hangerő a márka `hangarany` beállítása szerint (a `hang.py` magától veszi; `5_hang_zene.md`).

## Indulási kérdések (csak ami nem derül ki)
A kirakás napja (ebből a fájlnév), és amit a márka beállítása „kérdezd”-re hagyott (pl. a zene hangulata).
