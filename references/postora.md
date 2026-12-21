# Posztolás a Postorán

A Postora egy posztidőzítő: egy helyről, előre beállított időpontban teszi ki a kész videót TikTokra, Instagramra,
YouTube-ra, Facebookra és más felületekre. Cím: https://postora.zsomborvarsanyi.com (config: `postora_url`).

## Beállítás (egyszer; az ügynök vezeti, a felhasználó kattint)
1. **Regisztráció.** A felhasználó nyissa meg a címet, válassza a regisztrációt (Sign up), adjon meg e-mailt és jelszót.
   A jelszót ő írja be, te soha ne kérd el.
2. **Fiókok bekötése.** Bal oldalt az „Add Channel” (Csatorna hozzáadása) gomb, majd platformonként a bejelentkezés a saját
   fiókjával, és a hozzáférés jóváhagyása. Mondd el neki, hogy a Postora ezzel csak posztolni tud a nevében, a jelszavát
   nem kapja meg. Instagramhoz üzleti vagy alkotói fiók kell (ingyenes átállítás az Instagram beállításaiban).
3. **API-kulcs.** Jobb felül a beállítások (Settings), a **Public API** fül, és ott a kulcs másolása. Utána nálad:
   `python -I "<skill>/scripts/telepit.py" --kulcs postora_api_key` → ablak, beillesztés, Mentés.
4. **Próba:** `python -I "<skill>/scripts/postora.py" ellenoriz`, majd `… postora.py fiokok` (a bekötött fiókokat listázza).

## A kész videó posztolása
1. Írd meg a poszt szövegét a márka szabályai szerint (zárás: a márka CTA-ja). CC BY zenénél a szerző kötelező
   feltüntetése a szöveg végére (a `ZENEK_OPENVERSE.md`-ben a „Kötelező szöveg”).
2. Időpont: ha a felhasználó nem mondja meg, `postora.py szabad <fiók_id>` ad egy szabad időpontot. ISO-formátum,
   időzónával (pl. `2026-12-24T18:00:00+01:00`).
3. **Előbb a terv:** `postora.py utemez --video "<Kész videók/…mp4>" --szoveg "…" --ido "…" --fiok <id,id> [--cim "…"] --szaraz`
   → mutasd meg a felhasználónak (fiókok, időpont, szöveg). Csak az igenje után futtasd újra `--jovahagyva` kapcsolóval.
4. A sikeres időzítést a Postora naptárában (Calendar) is láthatja; ott módosíthatja vagy törölheti.

## Tudnivalók
- TikTok: a poszt nyilvánosan megy ki, duett, stitch és zene nélkül (alapértékek a `postora.py`-ban). Ha a TikTok azt
  jelzi, hogy az alkalmazás még nem engedélyezett nyilvános posztra, a videó privátként jelenik meg: ilyenkor a TikTok
  appban kézzel nyilvánosra állítható. Szólj erről a felhasználónak.
- YouTube: a `--cim` a videó címe (max. 100 karakter), alapból nyilvános.
- A feltöltés legfeljebb 1 GB-os videót fogad.
