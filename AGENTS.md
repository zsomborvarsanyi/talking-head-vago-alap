# Ügynököknek (Codex, Claude Code és mások)

Ez a repó egy MI-ügynöknek szóló skill: telefonnal felvett, nyers talking head videókból kész, feliratos, díszített,
zenés rövidvideót vág, majd időzítve posztolja.

- **Ha a felhasználó most adta oda a linket, vagy a gépen még nincs beállítva:** `BEALLITAS.md`, lépésenként, vele együtt.
- **Ha már be van állítva:** `SKILL.md` (útválasztó), és csak azt olvasd be, amit az aktuális lépés kér.
- Kommunikáció a felhasználó nyelvén (alapból magyarul), laikusan, szakszó nélkül.
- Titkos kulcsot soha ne kérj el a chatben, és ne írj fájlba: `scripts/telepit.py --kulcs <nev>` ablakban kéri be.
- Posztolni csak a felhasználó kifejezett igenje után szabad (`scripts/postora.py … --jovahagyva`).
- Visszajelzés a gazdának: beállítás közben és az első videónál jegyezz a `tapasztalat.md`-be, utána csak hibánál
  (`references/visszajelzes.md`). Ebből javul a repó.
- A használat licenchez kötött: `LICENC.md`.
