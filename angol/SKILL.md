# Angol változat egy kész magyar talking head videóból

A néző egy angolul beszélő embert lásson, ne egy alámondott videót. Ezt három dolog adja:
- a hang végig szól, amíg a száj mozog;
- a p, b, m hangok csukott szájra esnek;
- a tempó természetes.

Mindhárom a SZÖVEGEN dől el, az illesztés csak finomít. A hang a felhasználó SAJÁT, klónozott hangja. Nincs MI-szájcsere, minden helyben fut.

Jelölés:
- `A` = `angol/scripts`;
- `T` = a fő `scripts` mappa;
- `M` = az `_EN` mappa teljes útja.

Minden szkript: `python -I -X utf8 <szkript> …`. Szövegíráshoz: `angol/references/szoveg.md`.

## Egyszer, az első angol videó előtt
1. **Licenc és telepítés.** Futtasd az `A/angol_telepit.py`-t, és olvasd fel a felhasználónak a kiírt licencet.
   - A hangklónozó modell (OmniVoice) **csak nem üzleti célra** szabad.
   - Üzleti célú videóhoz a jogszerű használatról a felhasználónak kell gondoskodnia.
   - Csak a saját hangját klónozhatja.

   Csak az ő kifejezett igenjére: `A/angol_telepit.py --elfogadom`. Kb. 4 GB letöltés, 20–40 perc.
2. **Hangminta.** `A/hangminta.py <egy kész magyar videójának mappája>`. Kivág egy 6–11 s-os tiszta mondatot a vágott videóból.
   - Mutasd meg a kiírt szöveget: ha elírás van benne, javítsd a `ref.json`-ban.
   - Ha a rész zenés vagy zajos, válassz másikat (`--kezd`, `--veg`).
   - A minta a config mellé kerül, nem a skillbe, és a beküldés sem viszi.

## Lépések
1. **Indulás.** `A/kezdes.py <magyar mappa> [--nev <NÉV>]`. Megkeresi a nyerset, és létrehozza az `_EN` mappát.
2. **Vágás.** A magyar `vagas.json` be/ki pontjai 1-2 kockával arrébb (így más lesz, mint a magyar, ami külön fiókba megy), abba az irányba,
   amerre a vágójel megmarad: letakarásnál később, rántásnál és visszafordulásnál KORÁBBAN (rántásnál +1 kocka eltünteti
   az elmosódott kockát, és látható ugrás marad). Kapujelzésnél: „berántás a klip ELŐTT” → `be` 3-5 kockával korábbra;
   „álló kép” rántásos `ki`-nél → `ki` 3 kockával korábbra. Az utolsó klip a magyar beszéd végéig tartson.
   Ezután `T/vag.py M`; a vágáskapunak rendben kell lennie.
3. **Szájtérkép.** `A/szajterkep.py M` (pár perc). Snittenként kiírja:
   - a magyar szavakat;
   - a csukott száj idejét;
   - a szüneteket;
   - a beleférő szótagszámot.
4. **Szöveg.** Írd meg az `M/angol.json`-t a `references/szoveg.md` szerint, majd futtasd újra az `A/szajterkep.py M`-et: most a szótagtempót is mutatja.
   - Itt javíts: egy szó cseréje ingyen van, egy újragenerálás percekbe kerül.
   - A szöveget mutasd meg a felhasználónak, mielőtt hangot generálsz.
5. **Hang.** `A/angol_hang.py M` (háttérben; bekezdésenként kb. 2 perc CPU-n).
   - 0,95 alatti egyezés = hibás felvétel.
   - Javításnál csak a bukó bekezdést add meg név szerint, más `--seed`-del.
6. **Illesztés.** `A/angol_szinkron.py M` (`--csak-terv`: csak mér). Kapu nélkül ne menj tovább. A kiírt LASSÚ/GYORS helyek megmondják, hova kell még szótag, vagy honnan kell elvenni.
   A GYORS helyek a kaput nem buktatják, de 1,35 fölött kezeld hibaként (elharapás veszélye): szótag ki, vagy új `--seed`.
   A mért tempó seedenként szór (ugyanaz a frázis 1,05 és 1,50 is lehet), a `szajterkep` szótagsávja csak durva irány: a LASSÚ/GYORS lista dönt.
   Utána kötelező a hangkereső: `A/hang_hibakereso.py M/narracio.wav M/angol.json --nyers M`. Elharapott szót és dadogást keres.
   - ERŐS jelzésnél nem mehetsz tovább, amíg a felhasználó meg nem hallgatta azt a részt (vagy új seeddel el nem tűnt).
   - A végeket mindig hallgasd meg.
7. **Összerakás.** `A/angol_osszerak.py M`: a hang a kép alá kerül, utána vágáskapu.
8. **Cím, díszítés, render, zene, keverés.** A fő skill lépései szerint (`references/lepesek/3–6`), angol szövegekkel.
   - Minden horgony (`szo`, `hanyadik`, `elott_szo`, `vege_szo`, `mogott_szo`, `rajzkereses[].szo`) az ÚJ angol szavakra mutasson.
   - A `kezdes.py` törli a `latvanyterv_jovahagyva` jelzőt (újra jóvá kell hagyni), és a zeneillesztés nem jön át: `zene_illeszt.py` újra, MÁS zenével.
   - A cím és a díszítés hangeffektjeit cseréld másra (`cim.json`/`diszites.json` `"hangok"`), különben a nagyeffekt-kapu a magyar ismétlésének veszi.
   - Az angol szöveg rövidebb lehet: ha a cím ütős része „előre kiírva” jelzést kap, rövidítsd; a 0. kockát (borító) külön nézd meg, hogy a fej ne takarja a címet.
   A látványtervet (`T/felirat.py M --allokep …`, áttekintő: `A/lap.py`; előtte töröld a régi `allokep_*.png`-ket) a felhasználó hagyja jóvá.
9. **Ellenőrzés a kész fájlon.** Futtasd:
   - átirat a zenés videóról az `angol.json` ellen;
   - `T/av_ellenor.py --kesz` (csak ez a része: a vágott angol hangot a magyar nyershez mérő első rész angolnál mindig hamis hibát ad);
   - hangosság.

   Küldd el az előnézetet, és mondd meg, mit kell füllel megítélnie: természetes-e a hang.
10. **Jóváhagyás után:** másolat a `Kész videók/<márka>` mappába `<NÉV>_EN.mp4` néven, majd posztolás (`references/postora.md`, külön angol fiókokba).

## Költség
Minden szövegjavítás teljes bekezdés-újragenerálás: CPU-n bekezdésenként 2–3 perc + az egyezésmérés. Az első hanggenerálás
letölti a hangmodellt (~3 GB) és a Whisper large-v3-turbót (~1,6 GB). Ezért a szöveget a generálás előtt csiszold.

## Ismert korlátok
- A klónozott hang elharaphat szavakat, vagy dadoghat úgy, hogy az ASR-egyezés és a p/b/m-kapu nem jelez. A hangkereső segít, de nem biztos. A füllel hallgatás kötelező.
- Kérdő mondat végén a dallam hibázhat: ilyenkor új seed kell.
- Macen a hangklónozó CPU-n fut, és még nem próbáltuk ki.
