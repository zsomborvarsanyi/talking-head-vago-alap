# Buktatók: hook-cím és karaoke (6. lépés)

- Fej-doboz kockánként váltakozott (archáló/multiclass) → egységesítés (teteje: ±2 min, többi: ±4 medián).
- A selfie-maszk felnagyítva „felhős” szélt ad a nagy mögöttes szöveg körül → RVM (éles, hajszál), nagytotálon 0,5-ös arány.
- (2026-11-07) A cím vége ne a mondatvégtől függjön, ha a horog rövid vagy két kérdésből áll → `vege_szo`.
- (2026-11-07, STA_26_11_12) **A karaoke az arcra került**: közelin a 4 rögzített sáv szinte mindig ütközött, és a „legkevésbé
  rossz” nyert. Javítva: folyamatos hely a valódi szövegdobozzal + kockánkénti végellenőrzés (hely híján rejtett); a darab a
  punch-in határán részekre bomlik; a punch-in az áll köré nagyít (.70); archáló minden kockán (`elemzes_cache.npz` ver 2).
- (2026-11-09, STB) A feliratot a mintavideó pixeleiből becsültem → nem tetszett. Új márka feliratánál ELŐBB kérd el a
  szerkesztő beállításait (betű, súly, méret, sormagasság, szín, körvonal, árnyék X/Y/elmosás/szín, animáció), és a méretet
  a mintavideó sorszélességén kalibráld (a szerkesztő 90-e ≈ 75 px 1080 szélesen). Lásd `references/uj_marka.md`.
- (2026-11-18, INTV_26_11_03, a felhasználó: „ne legyen előbb kiírva a lényeg, mint hogy elhangzik”) A cím ütős része
  („Fele ennyiből megvan”) a horogban állt, holott a 24 millió csak a 17. s-ban hangzik el; a díszítések -0,3…-0,44 s-mal
  a szavuk előtt léptek be. Javítva: a cím csak elhangzott szöveg, az `elott_szo` a kimondásnál; `[!] ELŐRE KIÍRVA`
  figyelmeztetés a `felirat.py`-ban; szöveges/számos díszítés `eltol` ≥ 0.
- (2026-11-21, MZA_26_11_25, a felhasználó: „az a legalján egy betűtípus legyen… az előttem lévő szövegben is legyen legalább
  egy másik betűtípus”) A `*legalján*` csak az egyik szót emelte ki („A” Anton maradt), az ütős rész egybetűs volt → a
  kiemelés a teljes kifejezésre kerüljön (`*a legalján*`), és az ütős részben is legyen `*csillagos*` szó (lásd `3_felirat_cim.md`).
- (2026-11-26, INTV_26_11_11, a felhasználó: „egyre többször látom, hogy a címek kilógnak a teljes képméretből. Ez hogy lehetséges?”)
  Ok: a kevert betűs ütős rész (`betu_mix` / `*csillag*`, `elott_mix_sprite`) csak a sorok SZÁMÁT ellenőrizte, a szélességet
  nem: egy tördelhetetlen hosszú szó (dőlt Playfair ×1,12, 210 px) szélesebb lett a képnél, a széle és a csillag levágódott.
  Javítva: a legszélesebb sor is ≤ 0,88 W (mint a nem kevert ágon). A `betu_mix` melletti `*csillag*` kiíródott → **JAVÍTVA:**
  csillagnál a csillagos kiemelés megy (dőlt Playfair a csillagos szó, a többi Anton).
- (2026-11-26, INTV_26_11_09) `betu_mix: true` mellett az ütős rész `*csillagos*` szava SZÓ SZERINT, csillaggal jelent meg
  (a `cim_sprite` a betu_mix ágat a csillag-ág ELŐTT futtatta). Javítva a kódban (a csillag-ág az első), tesztelve.
  Render után a 0. (borító) kockát MINDIG nézd meg.
- (2026-11-26, INTV_26_11_09) Pontos (illesztett) szóidővel a mondatvégi felirat-darab a vágás utáni snit elejére is átért →
  `_alap.felirat_vagasig`: a darab a következő vágásnál véget ér (felirat.py, tesztelve).
- (2026-12-06, MZA_26_12_10) Az ütős rész (`elott_szo`) az utolsó szóra („mellett”) volt horgonyozva, így a cím alsó sora csak a
  mondat végén villant fel, nem lehetett elolvasni. Az `elott_szo` mindig az `elott` ELSŐ kimondott szava; a `felirat.py`
  `_alap.cim_elott_elso_szo` kapcsolóval magától is az első szóra teszi (`[i] cím: …`), tesztelve.
