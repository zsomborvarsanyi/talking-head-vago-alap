# 9., 11., 12. lépés: render, javítókörök, leadás
> Előbb: `references/buktatok/hang_render.md` (csak ez a téma). Márkánkénti eltérés: a márka-referencia (`references/marka/`). Utak: config (`scripts/kozos.py`).

## Render
- `felirat.py <mappa> --szalak N --ki <név>_kep.mp4` — 1. menet: alak-maszk + fej (gyorsítótár: `elemzes_cache.npz`, a
  `vagott.mp4` módosítási ideje a kulcs), RVM a cím/frame break idejére (`rvm_cache.npy`, mmap); 2. menet párhuzamosan.
- Szálak: a szabad RAM szerint (~0,5 GB/folyamat): `Get-CimInstance Win32_OperatingSystem` → 2 GB alatt 2, 5 GB felett 4.
  78 s nyers / 41 s kész videó: ~3 perc 4 szálon. Hosszú parancsot háttérben futtass, ne pollozz.
- Próba egy szakaszra: `--elonezet a-b` (csak azt rendereli). Ellenőrzés: `kockalap.py` a kritikus időpontokra.
- Olvasás kockapontosan: `-ss` 1 s-mal korábbra + `trim=start_frame/end_frame` (a `-frames:v` időpontos kereséssel a
  részhatárokon kocka esett ki). **Minden leadás előtt: kockaszám = a `vagott.mp4`-é** (a `_kep.mp4`-re; a VEGLEGES
  címes márkánál +1, lásd lent).

## Cover-kocka (2026-11-18, a felhasználó szabálya; minden hook-címes márka: MZA, MZB, STB…)
A videó LEGELSŐ kockája a teljes, kint lévő cím legyen, hogy a platform ezt vegye borítónak. Automatikus: a `felirat.py` a
cím 1. képernyőjének teljesen kint lévő szakaszából (belépés kész, kilépés előtt) a közepét a `cim_kocka.json`-ba írja, a
`hang.py` ezt az egy kockát a videó elé fűzi (+1 kocka, a hang 1 kockával késleltetve, a kép újrakódolva CRF 17).
`cim.json` nélkül (Dóra) nincs fájl, nincs elé-fűzés. Leadás előtt nézd meg a VEGLEGES 0. kockáját: teljes cím, arc nem
takar bele, nincs félig belépett elem. A `_kep.mp4` és a részleges render NEM tartalmazza, csak a VEGLEGES.

## Javítókör (jóváhagyás 3 után)
1. A felhasználó a TELJES, hangeffektes, zenés előnézetet kéri, hogy minden hibát egyszerre lásson — ezt add.
2. A javításokat egyben vidd végig; kérdezz, ha egy kérés kétértelmű (pl. „ne mozogjon” — a takarás vagy a szöveg?).
3. **Csak a hibás szakaszt rendereld újra:** `reszleges.py <mappa> <előző_kep> <új_kep> a-b c-d` (párhuzamosan, kockapontos
   összefűzéssel), utána `hang.py`. A díszítés idejét ±0,3 s ráhagyással vedd. Ha egy változás globális (pl. a vizsgáló
   logikája), a már jóváhagyott, nem hibás szakaszokat ne rendereld újra — a felhasználó szabálya.
4. **Ha a javítás KIVÁGÁS** (bent maradt ismétlés, felesleges mondat): NE vágd újra a nyers felvételt és ne renderelj
   teljesen (az idővonal eltolódik, a maszk-gyorsítótár elvész: ~20 perc). Helyette (2026-11-09, a felhasználó kérése):
   `kivag.py <mappa> <kep.mp4> <uj_kep.mp4> a-b [c-d …]` — az időpontok a KÉSZ videó idejében, szünetben (szavak közti csend,
   `szavak_vagott.json` / energia). Kivágja a kész képből és minden munkafájlból (vagott.mp4, szóidők, térkép, vágásterv,
   javított szöveg, díszítés `hanyadik`, gyorsítótárak), és csak a vágások körüli ±1,2 s-ot (+ a vágáson átnyúló díszítést)
   rendereli újra; utána `hang.py`. Mentés: `<mappa>\_kivag_mentes\<időbélyeg>\`. Ha a megmaradó felmondás szavai a
   kivágott részhez voltak időzítve (rejtett újrakezdés), előtte javítsd a `szavak_vagott.json`-t is, vagy azt a szakaszt
   vedd bele az újrarenderbe.
5. Kör végén: **önfejlesztés** a SKILL.md szerint (szkript / szabály / buktató / katalógus), majd az előnézet.

## Leadás
- `hang.py <mappa> <név>_kep.mp4 <név>_VEGLEGES.mp4 --elonezet [--cel-lufs …]` → `<név>_VEGLEGES.mp4` (1080×1920, H.264 CRF 17,
  AAC 192k) + `<név>_VEGLEGES_elonezet.mp4` (720p CRF 27, < 30 MB). A relatív utak a videómappához képest értendők.
- `SendUserFile`: a 30 MB feletti fájl csak az asztali appban látszik (Remote Control: nem) — mondd meg, és küldd az előnézetet.
- Ellenőrzés: kockaszám, `ebur128` (I, csúcs), 3–6 kocka a kritikus pontokról (díszítések, vágások).
- **Vágásjel-kapu (2026-11-18):** a `hang.py` csak akkor ad le, ha a `vagas_ellenor.py` az aktuális `vagott.mp4`-re rendben
  (`_vagasok/ellenorzes.json`); a 3. jóváhagyásnál a `_vagasok/vagas_<n>.jpg` kontaktlapokat is küldd el.
- Ha a felhasználó nevet adott (`MZA_26_11_12`), a végleges fájl ezt a nevet kapja. CC BY zenénél a `hang.py` kiírja a
  leírásba kerülő sort: add át a felhasználónak.
- **Kész videók mappa** (2026-11-07): a jóváhagyott végleges fájl MÁSOLATA: `<kesz_videok>\<BRAND>\<név>.mp4` (config
  `kesz_videok`; brandmappa a `markak.json` → `kesz_mappa`, alapból a név előtagja; a STA márka → `STA`), lecsupaszított
  néven (`_VEGLEGES` és egyéb utótag nélkül), előnézet nélkül. Javítókör után a másolatot is cseréld.
- **Takarítás a végleges jóváhagyás után (KÖTELEZŐ, külön kérés nélkül; a felhasználó szabálya, 2026-11-10):** amint a
  felhasználó jóváhagyta a videót és a Kész videók másolat megvan, töröld a csak javításhoz kellő köztes fájlokat
  (`rvm_cache.npy` = videónként 1–9 GB, `elemzes_cache.npz`, `nyers.mp4`, `vagott.mp4`, `_kep*.mp4`, `_th*.mp4`, előnézetek,
  `_v#` és `_kivag_mentes` mappák, wav-ok):
  `python -I scripts/takaritas.py <mappa>` (próbafutás, nézd meg a listát) → `python -I scripts/takaritas.py <mappa> --torol`.
  Marad: `<név>_VEGLEGES.mp4`, minden .json/.md/.py, `broll`. Jóváhagyás előtt és a javítókörök alatt SOHA ne futtasd.
  **Takarítás után mégis javítás (2026-11-23, MZA_26_11_24, zárás-rés):** a talking head a mentett JSON-okból azonosan
  újragyártható: a nyers vissza a mappába (`nyers.mp4`, a Letöltésekből), `vag.py` → `felirat.py <mappa> --szalak 2 --ki <név>_kep.mp4`
  → `hang.py … <név>_th.mp4` (~10 perc), utána az Promó-promó `promo.py` (a `_promo_kep.mp4`-et a promó mappájában takarításkor
  HAGYD MEG, így a promó képe nem renderelődik újra) és `vegleges.py`, végül újra takarítás.
  A mappába `TAKARITAS_NAPLO.md` kerül: ha később mégis javítás kell, az csak teljes újrarenderrel megy. Rákérdezni nem kell,
  a végén egy sorban jelezd, mennyi hely szabadult fel.
