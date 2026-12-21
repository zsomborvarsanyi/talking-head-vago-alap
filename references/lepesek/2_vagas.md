# 2. és 5. lépés: klipek, vizuális jelek, vágás
> Előbb: `references/buktatok/vagas.md` (csak ez a téma). Márkánkénti eltérés: a márka-referencia (`references/marka/`). Utak: config (`scripts/kozos.py`).

## Bemenet
Általában EGY összefűzött fájl több telefonos klippel (kemény váltások), hibánál néha több fájl. A telefonos videó forgatott
(display matrix -90°): az ffmpeg magától forgat, a kimenet 1080×1920.

## Jelenethatár három forrásból
1. **Átirat:** nagyobb szünet, vagy „3, 2, 1” visszaszámlálás (utána kezdődik a használható felvétel).
2. **Háttér:** bizonytalan esetben a klip közepén vett kockát hasonlítsd az előzőhöz (`hatter.json` ugrásai).
3. **Vizuális jel a klip elején és végén** (a felhasználó vágási jelei):
   - **Letakarás:** a szöveg vége körül (±3–5 s) az a kocka, ahol a kamera teljesen le van takarva (szórás < 12, fényerő < 140).
     Az előző klip a teljes letakarásnál ér véget, a következő a még letakart utolsó kockánál kezdődik (a levett tenyér első
     kockái kiégett fehérek). Letakarás → letakarás vágás vizuálisan folytonos.
   - **Fejfordítás:** negyedes (90°) fordulat; a vágás a KIFELÉ forduló 45°-nál, a következő klip a visszaforduló 45°-nál.
     A 45° után +1–2 kocka ráhagyás (a fordulás látsszon). Szót SOHA nem vágunk le: ha a jel a szó közepére esik, a hang J/L-vágással
     átnyúlik a szomszéd klipbe (átfedés + átúsztatás, `hang_elotte`/`hang_utana`); inkább beszéljen egyszerre (`buktatok/vagas.md`).
     Nagytotálon a 270×480-as elemzés nem lát arcot → teljes felbontású kivágás az alak körül (540×540), azon FaceLandmarker
     (yaw a transzformációs mátrixból).
   - **Kamera-elrántás (jobbra/balra/fel/le):** vágás ott, ahol a beszélő már nincs a képben és a motion blur eltakarja a
     vágást; a következő klip elején is. A klip UTOLSÓ kockája az első erősen elmosódott (élesség < 25), beszélő nélküli kocka
     (nem a mozdulat eleje!). Égnél/földnél az élesség-minimum félrevezet (a sima ég eleve „életlen”): a mozgás
     számít — az utolsó/első kocka, ahol a mozgás > ~15. Ég vagy föld elmosódás nélkül = a rántás előtti/utáni állókép
     (max. 1–2 s), az kimarad.
   - **Az utolsó klip végén** (pl. kisétálás) nincs jel: az utolsó szó vége után ~0,2 s-nál vágj.
- Ellenőrzés tokentakarékosan: `jelek.md` → csak a gyanús pontokra `kockalap.py <video> <ki.jpg> 23.4-26.6:0.2`.

## Vágásterv: `vagasterv.py <mappa>` → `vagas_javaslat.json`
A javított szövegből (`javitott.json`: az ÁTHÚZOTT szavak kimaradnak — egy szakaszon belül áthúzott szónál is vágás lesz,
szóhatáron) és a képi jelekből (`kockak.json`) javasolja a szegmenseket. Prioritás: letakarás > fejfordítás > rántás;
klip elején a rántás legelmosódottabb kockája, végén az utolsó mozgó kocka (a szó után max. 1,2 s-on belül); az utolsó
klip az utolsó szó + 0,2 s-nál ér véget. A J/L-vágás max. 0,35 s; ha a whisper szókezdése gyanús, figyelmeztet.
Az első videón 4-ből 3 szakasz ±0,07 s-ra egyezett a kézi vágással; a negyedik nagytotál volt (fejfordítás).
**Teendő a „NINCS JEL” / „NAGYTOTÁL” jelzésnél:** `fej_yaw.py <nyers.mp4> <t0> <t1> [--kivag x,y,w,h]` → a kifelé forduló 45°
kockája; vagy `kockalap.py` ±0,1 s-onként. Ellenőrzés után mentsd `vagas.json` néven.

## Vágásjel csak a szöveg mellett (2026-11-26, INTV_26_11_10, a felhasználó szabálya; `markak.json` `_alap.jel_szovegkozel`)
- A szakasz végén a jel (fejfordítás, rántás, letakarás) csak az utolsó szó után 0,6 s-on belül számít, az elején az első szó
  előtt 0,8 s-on belül; ha nincs ilyen, a szó után 0,2 s / előtte 0,15 s a vágás. A nyers felvétel KEMÉNY KLIPVÁLTÁSÁN
  (új felvétel) túl a szakasz soha nem nyúlhat: a következő klip mozdulata nem jel. Ha a visszafordulás elején nincs mérhető
  arc (profil), a 45° az első mért arc előtti kocka (a felhasználó szerint még 1–2 kockával korábban jobb).
- **Kimerevítés tilos** (csak mozgó kép): az `av_ellenor` hibát ad, ha a `vagott.mp4` hosszabb a vágástervnél.
- **Betét más fájlból** (montázs, kártya): szegmens `"forras"` = a betét mp4, `be` 0, `ki` = hossz; néma betétnél `"nema": true`
  (az `av_ellenor` csak a képet méri). A szavak csak a fő forrás szakaszaihoz rendelődnek (`vag.py`).

## Több nyers fájl
**Automatikusan (2026-11-26):** `elokeszit.py <rész1.mp4> <rész2.mp4> … --nev <NÉV>` → `osszefuz.py`: sorrend a Samsung-fájlnévből
(ÉÉÉÉHHNN_ÓÓPPMM = a felvétel kezdete), különben creation_time − hossz; közös 30 fps, a hang a saját képhosszára pótolva, egy
`nyers.mp4` + `nyers.json` (a részhatárok). A sorrendet az átirat elején/végén nézd meg (köszönés elöl, CTA a végén). Régi út:
Szegmensenként `"forras"` mező (alapértelmezés a felső `forras`); az átiratot és a képelemzést fájlonként futtasd külön
almappába, vagy fűzd őket előbb egybe (`ffmpeg -f concat`, azonos kódolásnál `-c copy`), és úgy dolgozz tovább egy fájllal.

## Vágásjel-ellenőrzés (KÖTELEZŐ kapu, 2026-11-18): `vagas_ellenor.py <mappa>`
A `vag.py` a szinkronmérés után magától futtatja, a `hang.py` (leadás) nem indul, amíg az aktuális `vagott.mp4`-re nem
„rendben”. Minden dinamikus vágásnál a VÁGOTT videó kockáin méri, hogy a jel benne van-e: elrántásnál az utolsó kocka
elmosódott és a beszélő már nincs a képen; fejfordításnál az utolsó kocka ≈ 45° (35–65°), a következő klip első kockája
≈ 45°-ról fordul vissza; letakarásnál sötét kocka. Kontaktlap vágásonként: `<mappa>/_vagasok/vagas_<n>.jpg` (10 kocka
előtte / 10 utána, piros keret = a vágás két oldala, kockánként élesség, arc, fejszög) — **a 3. jóváhagyáshoz ezeket is
küldd el**. Jel nélküli vágás (szóhatár, NINCS JEL): hiba, amíg a kontaktlap kockánkénti megnézése után a szegmensbe nem
kerül `"jel_ok": true`. **A `jel_ok` CSAK valóban jel nélküli helyre való** (letakart kamera, statikus snit, a forrás kemény
váltása); ha a kockákban mozgáscsúcs van, a kapu figyelmen kívül hagyja (2026-11-26). Rántásnál a klip VÉGE a csúcs utolsó
elmosódott kockája, az ELEJE a csúcs legelmosódottabb kockája; az „elmosódott” relatív (a nyugodt kockák élességének < 60%-a).
**Holtidő-kapu:** a klip eleje/vége és a HANGENERGIA szerinti első/utolsó szó között max. 0,45 / 0,6 s mozdulatlan kép; a
whisper szóideje vágáshoz nem mérvadó (0,3–0,4 s-mal korábbi lehet).
- A kockák ideje: a `kepelemzes.py` a VALÓDI képkockaszámon (átlagos fps, a „60 fps-es” telefonos fájl gyakran 30 fps
  tartalom ismételt kockákkal) és időrácson mér, és minden kockán fejszöget. Kockalapot NE a `kockalap.py`-jal ellenőrizz
  (cv2-index, VFR-en 2–4 kockát csúszik), hanem a `_vagasok` lapjaival.

## `vagas.json` → `vag.py <mappa>`
```json
{"forras": "C:/…/nyers.mp4", "szegmensek": [
  {"be": 21.00, "ki": 23.47, "hang_elotte": 0.0, "hang_utana": 0.05, "be_cue": "égből lerántás", "ki_cue": "fejfordítás 45° kifelé"},
  {"be": 26.65, "ki": 30.97, "hang_elotte": 0.2, "be_cue": "fejfordítás 45° vissza", "ki_cue": "teljes letakarás"}]}
```
- `be`/`ki` = a KÉP vágáspontja (a jel kockája). `hang_elotte`/`hang_utana` = J/L-vágás: a hang előbb indul / tovább szól,
  átfedéssel keverve (`amix normalize=0`), így szó nem vágódik el, a kép mégis a jelen vált.
- Kimenet: `vagott.mp4`, `terkep.json`, `szavak_vagott.json` (a javított, nem áthúzott szavak a vágott időben; a legnagyobb
  átfedésű hangtartományhoz rendelve — a whisper a szókezdést néha 1 s-mal korábbra teszi; nulla hosszú szó időpont szerint).
- Ellenőrizd a vágáspontokat kockalapon (±0,1 s), és hogy a kiírt „kimaradt” lista üres-e.
