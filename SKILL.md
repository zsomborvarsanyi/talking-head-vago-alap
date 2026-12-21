---
name: talking-head-vago
description: >-
  Telefonnal felvett, nyers talking head videók önálló összevágása kész rövidvideóvá (átirat, javítás a szövegjavító felületen,
  újrafelvételek kiszűrése, vágás, színkorrekció, hook-cím, karaoke-felirat, díszítőelemek, hangeffektek, zene, keverés, MP4),
  majd időzített posztolás a Postorán. Első használatkor végigvezet a telepítésen (Windows, Mac), a kulcsokon és a saját márka
  beállításán (BEALLITAS.md). Használd MINDIG, ha a felhasználó nyers felvételt vagy .mp4-et küld, azt kéri, hogy vágd össze
  a videóját, feliratot, címet, díszítést, zenét kér rá, új márkát akar felvenni, posztolni akarja a kész videót, angol változatot kér belőle, vagy ennek a
  repónak a linkjét adja oda azzal, hogy állítsd be.
---

# Talking head videó összevágása (útválasztó)

A nehéz munkát szkriptek végzik (`scripts/`, mindig `python -I "<skill>\scripts\<szkript>.py" …`); az agent dönt, ellenőriz,
javít. **Csak azt olvasd be, ami a márkához és az aktuális lépéshez kell** (lent). A gépenkénti utak a configból jönnek:
`python -I scripts/kozos.py` kiírja őket (munkamappa, zene, hangeffektek, B-roll, kulcsok). Új gépen vagy ha valami hiányzik:
`python -I scripts/telepit.py` (ellenőriz, és megmondja, mit kell pótolni; lépésenként: `TELEPITES.md`). Ha létezik
`_utkozes/UTKOZESEK.md` (a közös szinkron ütközése), előbb azt nézd át, és szólj a felhasználónak.
**Munka elején egyszer:** `python -I scripts/frissit.py` (naponta legfeljebb egyszer lehozza a közös újdonságokat; ha ma már volt, azonnal kilép).

## Első használat és saját márka
- **Ha a gépen még nincs beállítva** (`python -I scripts/telepit.py` ✗-et ad, vagy nincs saját márka a `scripts/markak.json`-ban, csak a `"minta": true` mintamárkák): előbb a `BEALLITAS.md` végigvezetése, lépésenként, a felhasználóval.
- A mintamárkák (MZA, MZB, STA, STB, INTV) csak példák. A felhasználó videóit a SAJÁT márkájával vágd; ha még nincs, vedd fel: `references/uj_marka.md`.
- Posztolás a kész videó után: `references/postora.md` (időzítés csak a felhasználó igenje után).
- Angol változat egy kész magyar videóból (a felhasználó saját, klónozott hangján, szájhoz illesztve): `angol/SKILL.md`.
- Visszajelzés a gazdának: a beállítás és az első kész videó után összegzés, később csak hibánál (`references/visszajelzes.md`).
- **Közös kódban (scripts/, lépés-referenciák) új működés csak kapcsolóval** (config vagy `markak.json`), a kapcsoló nélkül a régi működés marad. Ütközésnél a frissítés soronként fésül, a másik változat az `_utkozes/` alá kerül: nézd át.

## 0. Indulás: minden kérdés egyben, az elején
Egy `AskUserQuestion`-hívás (max. 4 kérdés), csak ami a kérésből nem derül ki: **márka + kirakás napja** (név:
`<BRAND>_<ÉÉ>_<HH>_<NN>`, a NN a kirakás napja; azonos napon `_2`), **zene**, **B-roll** (csak ahol a márka `broll` beállítása engedi).
 A színkorrekciót NE kérdezd: mindig `termeszetes` (0,5), csak kifejezett kérésre más (elnevezett profil: „élénk zöld” = `szin_profil: "elenk_zold"`, `lepesek/4_diszites.md`). Ezután önállóan
dolgozz; a felhasználót csak a 3 jóváhagyási ponton keresd (1: szövegjavító, 2: látványterv, 3: teljes előnézet).
**Minden jóváhagyási pont szakaszhatár (2026-12-13):** a jóváhagyásra küldéssel együtt `<mappa>\ATADAS.md`, a jóváhagyás
után a következő szakasz FRISS sessionben, a szakasz modelljével; menet közbeni modellváltás tilos → `references/szakaszvaltas.md`.
**Egy videó (nincs orchestrator):** az új sessiont a jóváhagyás után a session MAGA indítja (kattintás nélkül); ha erre
nincs eszköz (parancssor, Codex, Telegram), ugyanitt folytatja (2026-12-22, `szakaszvaltas.md` 3. pont).
Ha a mappában van `ATADAS.md`, a munka azzal + `allapot.py <mappa>`-val kezdődik.
**Köteg (több videó egyszerre, orchestratorral):** kötelező `references/koteg_orchestrator.md` (kapuk: ki lehet orchestrator,
jóváhagyás beírása, tokenkapuk, kiürítés + brief, befejező brief).

## Márka → olvasd el EZT az egyet
| Márka | Referencia | Lényeg |
|---|---|---|
| MZA, MZB | `references/marka/mza_mzb.md` | mozgó felvétel, vizuális vágójelek, hook-cím, B-roll mehet |
| STA (Dóra, `STA`) | `references/marka/sta.md` | statikus, szerkesztői kihúzás, ugrásvágás-zoom, nincs cím, nincs B-roll |
| STB (Bence) | `references/marka/stb.md` | statikus (a STA szerint), blokkfelirat, visszafogott díszítés (max. 2/perc, keret nélkül), levegő-kivágás + `blokk_szel.py`, zenét kérdezd |
| INTV (Minta E) | `references/marka/intv.md` (+ `mza_mzb.md`) | a MZA folyamata INTV-színekkel (arany #2285BB + éjkék), max. 2 díszítés/videó, nincs B-roll, név: `INTV_ÉÉ_HH_<havi sorszám>` |
| INTV **utómunka** (már vágott videó: „utómunka”, „ne vágd”) | `references/marka/intv.md` → „INTV UTÓMUNKA-ÁG” | nincs vágás (`vagasterv.py --utomunka`), minden más igen: hangjavítás (DeepFilterNet), szín, cím, karaoke, tartalomvezérelt díszítés |
| INTV **interjú** („interjú”, kérdés-válasz, ügyfél-/háztulajdonos-ajánlás) | `references/marka/intv.md` → „INTV INTERJÚ-ÁG” | hook-idézet, kérdéskártya Remy-hanggal (`interju_kartya.py`), névkártya a felső sarokban, tartalomvezérelt díszítés |
| INTV **statikus** („statikus”, egy beállításos, állványos felvétel) | `references/marka/intv.md` → „INTV STATIKUS-ÁG” (+ `sta.md`) | Dóra vágása (szövegre, szerkesztői kihúzás, `--statikus`, ugrásvágás-zoom) + INTV cím, karaoke, tartalomvezérelt díszítés, attribúció nélküli zene |
| Saját márka (minden más kód a `markak.json`-ban, a fájlnév eleje) | `references/marka/<kod>.md` (+ az abban megnevezett alapfolyamat: `sta.md` statikus, `mza_mzb.md` mozgó) | a márkaleírás „Stílus és szabályok” része minden videónál kötelező; ismeretlen kód → `references/uj_marka.md` |
| új márka / beszélő | `references/uj_marka.md` | választós kérdéssor → `markak.json` + márka-referencia + állóképes próba |

## Lépések → szkript → referencia (a lépés-referencia fejléce megnevezi a téma buktatófájlját; csak azt olvasd)
| # | Lépés | Szkript | Olvasd (`references/`) |
|---|---|---|---|
| 1–3 | Mappa, átirat, **szóhatár-illesztés (igazit.py, minden márkán, 2026-11-26)**, képi jelek, rejtett újrakezdések (a hosszú szóba vontakat automatikusan javítja): **egy hívás**, tömör összefoglaló; **több részben érkezett videó: mind a részeket add meg** (sorrend és illesztés automatikus) | `elokeszit.py <nyers.mp4> [<rész2.mp4> …] --nev <NÉV>` | `lepesek/1_atirat.md` |
| 3a | **STA (`asr_ellenor` kapcsoló, a lassú rész; az `igazit.py` már mindenhol fut az elokeszit.py-ban):** automatikus átirat-ellenőrzés: pontos szóhatár, szótagszám, célzott újraátírás large-v3-mal | `igazit.py <mappa>`, `asr_ellenor.py <mappa>` | `lepesek/1_atirat.md` (3a) |
| 3 | Kihúzási javaslat (te írod a `dontesek.json`-t) | `javaslat.py <mappa> --cim <NÉV>` | ua. |
| 4 | **Jóváhagyás 1**: szövegjavító felület | `szovegjavito.py feltolt / allapot / letolt <mappa>` (szövegjavító-kulcs nélkül: a megtartott szöveg a chatben, javítás után `szovegjavito.py helyi <mappa>`) | ua. |
| 5 | Vágásterv + vágás (statikus: `--statikus`, utána `hatar_finomit.py`, majd `ugras_zoom.py --beir`); MINDEN márkán a `vag.py` után `szoveg_ellenor.py <mappa>` (TÖBBLET = bent maradt áthúzott szó, HIÁNY = levágott szó: javítsd, ne menj tovább); a vag.py végén kötelező kép-hang szinkronmérés ÉS vágásjel-ellenőrzés (kontaktlapok: `_vagasok\`) | `vagasterv.py`, `vag.py <mappa>` (`av_ellenor.py`, `vagas_ellenor.py`) | `lepesek/2_vagas.md` |
| 6 | Hook-cím + karaoke | `felirat.py` (`cim.json`) | `lepesek/3_felirat_cim.md` |
| 7–8 | Díszítés: előbb **rajzkeresés** (`"rajzkereses"`, nélküle az állókép leáll), aztán **Jóváhagyás 2** (`felirat.py <mappa> --allokep t1,t2`) — **a teljes render a `diszites.json` `beallitas.latvanyterv_jovahagyva: true` nélkül LEÁLL; ezt csak a felhasználó kimondott jóváhagyása után írd be, ne indíts rendert „időspórolásból” előtte (2026-11-26)**, szín automatikus | `diszites.json` | `lepesek/4_diszites.md`, `elem_katalogus.md` |
| 9 | Képrender (párhuzamos) | `felirat.py <mappa> --szalak N --ki <NÉV>_kep.mp4` | `lepesek/6_render_javitas.md` |
| 10 | Effektek + zene (ütemre: `zene_illeszt.py`; **„FORDULÓ”** = eleje szomorú, a lelkesítő résztől gyors: `zene_fordulo.py`) + keverés + 720p előnézet (a `hang.py` futtatja a nagy-effekt kaput: `effekt_ellenor.py`) | `zene_elemzes.py`, `zene_illeszt.py <mappa> <zene>`, `hang.py … --zene-kezdet <x> --elonezet --cel-lufs -10.5` | `lepesek/5_hang_zene.md` |
| 11–12 | **Jóváhagyás 3**, javítókör (csak a hibás szakasz), leadás + Kész videók másolat | `reszleges.py`, `kivag.py` | `lepesek/6_render_javitas.md` |
| 13 | **Végleges jóváhagyás után azonnal, kérdés nélkül:** köztes fájlok törlése | `takaritas.py <mappa>` → `--torol` | `lepesek/6_render_javitas.md` (Takarítás) |

**Tokentakarékosan:** hol tartunk és mi a következő: `allapot.py <mappa>`; az átirat tömören (a `diszites.json` szavaihoz):
`allapot.py <mappa> szoveg [--tol a --ig b]`. Nagy JSON-t (`szavak*.json`, `kockak.json`, `vagas.json`, `sav_naplo.json`,
katalógusok) ne olvass be egészben, a szkriptek összefoglalóját használd. Hosszú kimenetet fájlba irányíts (`> x.log`), és
csak a végét nézd. Több egymást követő parancsot egy Bash-hívásba fűzz (`&&`). Állóképet kicsinyítve nézz.

## Alapszabályok (minden márkára)
- **KÖTELEZŐ, nem kihagyható (2026-11-14, a felhasználó kétszer egymás után: „nem javítottál ki semmit, ne legyél lusta”):**
  minden lépés ELŐTT olvasd be a lépés-referenciát ÉS a fejlécében megnevezett buktatófájlt, és ami benne áll, azt csináld
  végig, rövidítés nélkül. Az átirat feltöltését a `szovegjavito.py` kapuja megtagadja, amíg a `dontesek.json`-ban nincs
  `"atolvasva": true` és minden p < 0,8 megtartott szóról nincs döntés (`csere` vagy `rendben`). A kaput ne kerüld meg:
  az `atolvasva` csak a mondatonkénti végigolvasás és javítás UTÁN kerülhet be.
- **A kapukat (vágásjel, holtidő, szinkron, olvasási idő) SOHA nem kerülöd meg szöveggel vagy kapcsolóval (2026-11-26, a
  felhasználó harmadszor javíttatta ugyanazt a rántásos vágást):** hibánál a helyes kockát/időt keresed meg az adatokban
  (`kockak.json`, `hang.wav` RMS). Vágáshoz a szó eleje/vége a hangenergiából jön, nem a gépi átiratból.
- **A vágás körül 0,6 s-ig nincs díszítés, zoom, keret** (a vágás teljesen látsszon; `felirat.py`: `VÁGÁSRA CSÚSZIK`).
- **Kimerevített kép nincs (2026-11-26, a felhasználó):** csak mozgó kép; a záró címkártya is a mozgó képen áll (`av_ellenor` kapu).
- **Montázs saját B-rollból** (kérésre, beszéd nélküli betét): `scripts/mozaik_montazs.py` (`references/marka/intv.md`).
- **Az arcra semmi nem lóghat rá** (díszítés, felirat, B-roll); ezt az ütközésvizsgáló dönti el, nem a szem.
- A platform-UI zónái szabadok: fent 11%, lent 18%, jobb oldali ikonsor. A vágások látszódjanak.
- Az ugyanarról szóló felvételek közül mindig az utolsó a jó. A felhasználó kifejezett döntését (`param.mod`) ne bíráld felül.
- Javításnál **csak a szükséges részt rendereld újra** (`reszleges.py`); teljes rendert csak a végén vagy kérésre.
- **Szálszám: ne add meg kézzel (2026-11-26).** A gépenkénti configban `"eroforras": "auto"` mellett a `felirat.py`, `reszleges.py`,
  `atirat.py`, `asr_ellenor.py`, `igazit.py` a `scripts/eroforras.py` elosztótól kéri a szálszámot: az adott gép magjaiból és
  szabad RAM-jából, a gépen futó többi session foglalásait levonva (közös mappa: `%LOCALAPPDATA%\videovagas\eroforras\`).
  Ha nem fér el, vár. `"eroforras_tanul": true` mellett (2026-12-07) a render a saját mért RAM-csúcsaiból becsül, és csak másik
  futó munkára vár. Kézi `--szalak` felülírja. Állapot: `python -I scripts/eroforras.py`. A kapcsoló nélkül a régi alapértékek
  maradnak: új gépen tedd be a configba. Ha a configban `"wsl_or"` (a `wsl_or.ps1` útja) is van, render-foglalásnál az
  elosztó MÉRÉS ELŐTT maga zárja le a WSL-t (ChatGPT.exe bezárása, saját zár, őr, vár a vmmemWSL eltűnéséig), és a zárat a végén törli.
- Telefonra 30 MB a korlát: mindig `_elonezet.mp4` (720p) is. Ha `AskUserQuestion`/`SendUserFile` nincs, szövegben.
- Szöveg a videóban: magyar, nincs „—/–” és gépies fordulat; „gramm”, nem „grám”.
- **Hangerő-határok (2026-11-23, a felhasználó: „ennél hangosabb nem lehet”):** pipa/ding visszajelző hang ≤ −22 dB; narráció alatt a
  zene ≤ beszéd − 9,4 dB (részletek: `5_hang_zene.md`). Hook-címben nincs fehér, ahol a márkán `"cim_feher": false`.
- **Csak vokál nélküli zene, minden ágban (2026-11-23, a felhasználó szabálya).** Ha a felhasználó egy számra azt mondja, hogy vokálos: töröld a zenemappából (Lomtár) és a katalógusból (`ZENEK_OPENVERSE.md`), és többé nem kerül elő. Zenét választáshoz: 3 minta, csak a zene.
- Javítókör végén: `references/onfejlesztes.md` (a tanulság a skillbe kerül). Mentés/visszaállítás: `references/visszaallitas.md`.
- Új díszítőelem tervezése: `references/referenciak.md` + `elem_katalogus.md`; kód egy `scripts/elemek_*.py` modulba.

- **Szövegkapu (2026-12-19, a felhasználó):** minden narráció- és képernyőszöveg átmegy a `python ~/.claude/skills/hungarian-humanizer/scripts/magyar_lint.py --mod video <fájl>` ellenőrzőn (ha a hungarian-humanizer skill nincs telepítve: ugyanezeket a szabályokat kézzel nézd végig; a helyes kötőjeles szóösszetétel, pl. „réges-rég”, nem hiba), 0 hibával: nincs kötőjel, hosszú kötőjel és kettőspont (folyó szövegként kimondható legyen), nincs gépies fordulat.
