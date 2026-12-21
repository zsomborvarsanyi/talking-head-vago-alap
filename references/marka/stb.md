# STB / Bence ág: statikus talking head, üzleti és pszichológiai tartalom (2026-11-09)

STB = Minta Bence (`markak.json`: `STB`, név `STB_ÉÉ_HH_NN`, kész másolat `Kész videók\STB\`). Témája üzleti és
pszichológiai (önismeret, érzelmek, kiégés, irány, döntések), NEM életmódváltás/izomépítés. A felvétel Dóra-szerű:
egy beállítás, ül, kézben tartott mikrofon, sok kézmozdulat, meleg, sötét szoba (zöld fal, mustársárga fotel).
A felirat-minta: `Downloads\Telegram Desktop\video_2026-11-09_14-27-18.mp4` (79 s, Bence kész videója).

## Mi ugyanaz, mint a STA-ágon (`references/marka/sta.md`)
- Vágás szóhatáron: `vagasterv.py <mappa> --statikus` (nincs `kepelemzes.py`), feszes szünetek (0,40 s fölött ki).
- **Szerkesztői kihúzás** (ismétlés jelentés szinten, újrakezdés, töltelék, kitérő), a fő üzenethez mérve; a félrehallásokat
  feltöltés előtt javítsd. Saját napló: `<munkamappa>\STB_TANULSAGOK.md` (`kihuzas_stat.py` + kézi Tanulság sor), szótárba
  `"beszelo": "STB"`.
- Ugrásvágás-zoom vegyesen (`ugras_zoom.py <mappa> --beir`).
- **NINCS B-roll**, díszítés a teljes katalógusból a STB színeivel (`diszites.json` → `"beallitas": {"marka": "STB"}`),
  változatos megjelenéssel (keret / frame break / hátralépés), látványterv (jóváhagyás 2).
- Nincs hook-cím (`cim.json` nélkül).

## Mi más: felirat = „blokk” (a minta szerint, `markak.json` → `STB.karaoke.stilus = "blokk"`)
- 2 soros, legfeljebb 5 szavas blokk, **egyben** jelenik meg (nincs aktív szó, nincs szókiemelés), belépő animáció nélkül.
- **Pontos beállítás (a felhasználó feliratszerkesztőjéből, 2026-11-09):** Montserrat **Bold** (700), szerkesztőben 90-es méret,
  sormagasság 1,2, középre zárt, csupa nagybetű (AG), kitöltés **#2BC4FF** (egyszínű), körvonal és háttér nincs, az aktív szó
  ugyanaz a sárga (nincs kiemelés), **éles árnyék** X 8 / Y 10, elmosás 0, **#3ADFD6** 100%. Belépő animáció nincs.
  Kalibrálás: a szerkesztő 90-e a kész 1080 széles videón ~75 px (árnyék 7/8 px) — a mintavideó sorszélességéből mérve.
  Ellenőrzés: a felirat a mintavideó kockája mellett (`STB_proba/felirat_osszevetes.png`). Az első (becsült) változat
  Black + 3D-mélység + barna körvonal + színátmenet volt: a felhasználónak nem tetszett → ha egy márka feliratát másolod,
  ELŐBB kérd el a szerkesztő beállításait (betű, súly, méret, szín, körvonal, árnyék), ne pixelből becsülj.
- Helye: **a fej fölött**, a kép ~17,5%-án (a mintában 13–22%), vízszintesen középen. A vessző nem tör blokkot, csak a
  mondatvég, a 0,45 s-nál hosszabb szünet és a szélesség (sor ≤ 0,60 W).
- **Díszítés alatt** (a felhasználó: „pontosan így, kivéve a díszítéseknél”): az arckerülés és a díszítés-ütközés szerint
  elmozdulhat, kisebb lehet, vagy elrejtőzhet; ha a díszítés kiírja, ami elhangzik, a felirat arra az időre elmarad.

## Zárás: komment-CTA, Bence mondja ki
- Nincs külön CTA-kártya: Bence a végén kimondja („Írd kommentbe: …”), a felirat azt **kiemelve** mutatja.
- Beállítás: `diszites.json` → `"beallitas": {"cta": {"szo": "kommentbe", "kulcsszo": "<KULCSSZÓ>"}}`. A `szo` első
  előfordulását tartalmazó blokktól a blokkok 1,2-szeresek, a kulcsszó dióbarna (#236B68) dobozban, krém betűvel.
- A kulcsszót az átiratból olvasd ki; ha nem hangzik el, kérdezd meg az indulásnál.

## Indulási kérdések STB-nél (a 0. lépés helyett / mellett)
A zene **minden videónál** külön kérdés (hangulat + hangerő; STB_26_11_11: békés, közepes hangerő). A színkorrekciót NE
kérdezd: mindig `termeszetes` (a felhasználó, 2026-11-09: „ha nem kérek külön semmit, minden videóra a természetes”). Ezen kívül: kirakás napja
(név), a CTA kulcsszó, ha nem hangzik el.

## Levegővétel és szájhang (STB-nél alapból, 2026-11-09, a felhasználó döntése)
- **Levegővétel = KIVÁGÁS** (képből is): `vagasterv.py <mappa> --statikus` után `levego.py <mappa> vagasterv` → a szavak
  közti (≥ 0,15 s, ≥ 80 ms zöngétlen zaj) levegőnél új ugrásvágás, a szakaszok elejéről/végéről a levegő lecsípve
  (eleje: szó −0,03 s, vége: szó +0,05 s). `--proba`: csak kiírja. Utána mentsd `vagas.json`-ként, `vag.py`.
- **Szájhang (nyammogás, cuppanás, kattanás) = csak a szavak KÖZÖTT némítva**: `vag.py` után `levego.py <mappa> szajhang`
  → `nemit.json`; a `hang.py` ott némítja a beszédsávot (a zene alatta szól). A szavakon belüli hangokhoz nem nyúl.
- Zöngésség-védelem: ha a szóközben periodikus (80–370 Hz) hang van, az beszéd (a whisper rosszul határolta a szót) →
  nem vágja/némítja, kiírja (`zöngés hang … NEM némítva`). A STB_proba-n: 6 lecsípett ráhagyás, 14 némítás, 4 védett hely.
- A többi márkánál csak kérésre (`markak.json` → `diszites.levego_szajhang`).

## Vágás: a szövegblokk szélei (a felhasználó, 2026-11-09, STB_26_11_11; CSAK STB, más márkára nem)
- Minden összefüggő megtartott szövegblokk a tényleges HANGKEZDET előtt 0,1 s-mal indul, és az utolsó szó HANGVÉGE után 0,1 s-mal
  véget ér; utána semmi (szünet, levegő, mozdulat) nem marad. Sorrend: `vagasterv.py --statikus` → `levego.py vagasterv` →
  mentés `vagas.json` → **`blokk_szel.py <mappa>`** (energiából méri a kezdetet/véget; `--proba` csak kiírja) → `vag.py`.
- A `blokk_szel.py` a zárhangot (d, t, k) nem veszi szóvégnek (≥ 120 ms csend kell), a blokk eleji levegőt nem hozza vissza.
- **Mikrofon felé nyúlás a snitt elején (2. kör):** Bence a mondat előtt a szájához emeli a mikrofont; ennek zöreje
  (-23…-36 dB) és a whisper 0,4–0,5 s-mal korábbi szókezdete miatt a kéz bent maradt. A `blokk_szel.py` ezért: (1) a hangkezdetet
  a beszéd HANGOS MAGJÁHOZ (> -20 dB, ≥ 60 ms) köti, onnan max. 0,15 s-ot lép vissza (> -32 dB), és a whisper-kezdet után 0,8 s-ig
  keres; (2) a 0,1 s-os ráhagyásban képkülönbséget mér (`--mozgas 4.5`): ha a kéz még mozog, a snitt a mozgás után indul,
  legkésőbb 0,02 s-mal a hang előtt; (3) ugyanígy a blokk VÉGÉN: ha az utóhagyásban mozdul a kéz, a mozgás előtt vág (legkorábban hangvég + 0,02 s). Ellenőrzés: kockalap MINDEN snitt első kockájáról (a mikrofon a szájnál legyen).

## Díszítés: VISSZAFOGOTT, percenként legfeljebb 2 elem (a felhasználó, 2026-11-09, STB_26_11_11; CSAK STB)
- Percenként **max. 2 vizuális elem** (94 s → 3). Nincs nagy vizuális váltás: NINCS keret, frame break, hátralépés, számláló-kártya,
  checklist-kártya. Kis, rövid elemek a **fej fölötti sávban** (y ≈ .15): cím (`cimsor`, `mod: sima`), `rajz` ikonsor
  (`meret` 1,0), kis `rajz` (pl. `sziv`, `meret` .75, ~2 s). Alattuk a felirat az áll alá kerül, ez rendben van.
- Rajz ne legyen hosszan kitartva: egy-egy rajz ~2 s; ikonsor csak annyi ideig, amíg a felsorolás tart (+1 s).
- A 4 ugrásvágás-zoom (1,3) maradhat (a felhasználó döntése), de ne fusson díszítés alatt.
- A lenti „RITKÁBB” szakasz (4–5/perc) ezzel ELAVULT, csak történeti.

## Díszítés-sűrűség: RITKÁBB (ELAVULT 2026-11-09 este, lásd fent) (a felhasználó, 2026-11-09: „elég kb. fele ennyi helyre”)
- STB-nél a kiemelések (grafika: címsor, rajz, checklist, naptár, keret, buborék) kb. FELE annyi, mint a többi márkánál:
  **~4–5 / perc** (a STB_proba 9 kiemelés / 66 s volt, ez sok). A `felirat.py` kiírja: `kiemelések: N (a márka célja ~X)`.
- A **zoom is ritkább**: két ugrásvágás-zoom között legalább 4 szakasz (`ugras_zoom.py` a `markak.json` STB
  `diszites.zoom_tavolsag` alapján; a STB_proba-n 6 helyett 3 zoom).
- Az „üres snit” figyelmeztetés STB-nél 7 s-tól jön (nem 3-tól): a nyugodt, díszítés nélküli szakasz itt a stílus része.
- Válogatás: a legerősebb pillanatok maradjanak (horog, fő fordulat, szám/idő, CTA előtti csúcs), a rajz-arány (≥ 40%)
  továbbra is él.

## Rajz-arány (minden márkára, itt különösen)
A kiemelések legalább **40%-ánál rajz is** legyen, ne csak szövegdíszítés (a `felirat.py` kiírja: `rajz-arány: …`). Üzleti /
pszichológiai témához a D01 `rajz` új témái kellenek (pl. agy, iránytű, lépcső, lánc, akku, gondolatbuborék-gubanc,
mérleg): új téma = új ág a `Rajz.rajzol`-ban, ugyanazzal a `V()` kontúros vonallal; jóváhagyás után az `elem_katalogus.md`-be.

## Állapot
- 2026-11-09: az ág felállítva, a blokk-felirat állóképen kipróbálva (STA-anyagon, STB-márkával). Első éles STB-videó még
  nem készült: annak tanulságai ide és a `STB_TANULSAGOK.md`-be kerülnek. A `markak.json` STB `megerositve: false`,
  amíg a felhasználó az első látványterven jóvá nem hagyja a színeket.
- 2026-11-09: STB_26_11_11 (első éles STB): a STB-színeket a látványterven jóváhagyta (`megerositve: true`); zene: békés, közepes (Relief in Every Drop, -27 LUFS).
