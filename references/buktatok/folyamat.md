# Buktatók: folyamat, javítókör, együttműködés

- Teljes render a felhasználó kérése ellenére (az üzenete későn ért ide) → javításnál MINDIG csak a hibás szakasz (`reszleges.py`).
- A felhasználó egy dolgot félreértett („mozog a szöveg”) → kérdezz vissza, mielőtt javítasz.
- (2026-11-06) Egy másik munkamenet render közben átnevezte a skill mappáját → futó munka alatt a skillt ne cseréld/nevezd át;
  skill-átalakítás másolatban, átállás egyeztetve.
- (2026-11-09, STB_proba) A kész videóban maradt duplázás miatt minden újra kellett (idővonal-eltolódás) → a szöveget a vágás
  ELŐTT kell tisztára tenni (`rejtett_ismetles.py`); utólagos kivágás csak `kivag.py`-val.
- (2026-11-09, STB_26_11_11) A hibalista szerint a `vag.py` már kezelte a `"forras": null`-t, a kódban mégsem volt benne → hibalistába csak a kódba már bevitt javítást írd.
