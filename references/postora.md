# Posztolás a Postorán

A Postora egy posztidőzítő: egy helyről, előre beállított időpontban teszi ki a kész videót TikTokra, Instagramra,
YouTube-ra, Facebookra és más felületekre. Cím: https://postora.zsomborvarsanyi.com (config: `postora_url`).

## Beállítás (egyszer; az ügynök vezeti, a felhasználó kattint)
1. **Regisztráció.** A felhasználó nyissa meg a címet, válassza a regisztrációt (Sign up), adjon meg e-mailt és jelszót.
   A jelszót ő írja be, te soha ne kérd el.
2. **Meta fejlesztői fiók (Facebookhoz és Instagramhoz kell; TikTokhoz, YouTube-hoz nem).** A Postora Meta-alkalmazása
   még tesztüzemben van, ezért a gazda csak tesztelőként tudja beengedni, és tesztelő csak fejlesztői fiókkal lehet.
   Vezesd végig lépésenként (a kattintásokat ő végzi, a felületet a képernyője szerint írd le, mert a Meta néha átrendezi):
   - Nyissa meg: https://developers.facebook.com, és lépjen be a SAJÁT Facebook-fiókjával (azzal, amelyiken az oldala
     vagy az Instagramja van).
   - „Get Started” / „Kezdés”: a regisztráció lépései (a fejlesztői feltételek elfogadása az ő döntése; telefonszám vagy
     e-mail megerősítése, a kódot ő írja be; a foglalkozásnál bármelyik megfelel, pl. „Developer” vagy „Creator”).
     Alkalmazást NEM kell létrehoznia.
   - Ha kész, **írja meg a gazdának** (azon a csatornán, ahol a meghívót kapta): „Kész a Meta fejlesztői fiókom”, és küldje
     el vele a Facebook-profilja linkjét vagy a pontos Facebook-nevét, hogy a gazda megtalálja és felvegye tesztelőnek.
   - Amikor a gazda visszaír, hogy felvette: lépjen be újra a https://developers.facebook.com oldalra, és jobb felül az
     **értesítések** (harang) között, vagy a https://developers.facebook.com/requests oldalon fogadja el a tesztelői
     meghívót („Accept” / „Elfogadás”). Enélkül a Facebook- és Instagram-bekötés hibát ad.
   - Amíg a meghívó nem jött meg, a TikTok és a YouTube már beköthető; a Facebookot és az Instagramot hagyd későbbre, és
     a következő alkalommal kérdezz rá, megjött-e.
3. **Fiókok bekötése.** Bal oldalt az „Add Channel” (Csatorna hozzáadása) gomb, majd platformonként a bejelentkezés a saját
   fiókjával, és a hozzáférés jóváhagyása. Mondd el neki, hogy a Postora ezzel csak posztolni tud a nevében, a jelszavát
   nem kapja meg. Instagramhoz üzleti vagy alkotói fiók kell (ingyenes átállítás az Instagram beállításaiban).
4. **API-kulcs.** Jobb felül a beállítások (Settings), a **Public API** fül, és ott a kulcs másolása. Utána nálad:
   `python -I "<skill>/scripts/telepit.py" --kulcs postora_api_key` → ablak, beillesztés, Mentés.
5. **Próba:** `python -I "<skill>/scripts/postora.py" ellenoriz`, majd `… postora.py fiokok` (a bekötött fiókokat listázza).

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
