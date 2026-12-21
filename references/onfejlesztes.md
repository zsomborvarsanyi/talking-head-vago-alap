# Minden javítókör után: építsd be a skillbe (önfejlesztés)

A felhasználó kérése: minden körben nézd meg, mit kellett javítani, és építsd be, hogy a következő videónál ne kelljen.
Itt nem kell a videó végét kivárni (más skilleknél a „végén egyben jóváhagyás” szokás él): körönként frissíts, és a záró
üzenetben számolj be róla. A kör végén, mielőtt az új változatot elküldöd:

1. **Listázd a kör javításait** (a felhasználó üzeneteiből és a saját ellenőrzésedből): mi volt a hiba, mi volt az oka.
2. **Osztályozd és vezesd át**:
   - *szkripthiba / rossz alapérték* → javítsd a `scripts/`-ben (előtte mentés: `references/visszaallitas.md`), teszteld egy
     rövid szakaszon (`--elonezet` / `--allokep`), és írj mellé rövid megjegyzést a kódba (dátum + miért);
   - *szabály / ízlés* („ne legyen fehér négyzet”, „nagyobb legyen”) → a lépés-referenciába (`references/lepesek/`) vagy a
     márka-referenciába (`references/marka/`), általánosítva;
   - *ismétlődő hiba* → a téma buktatófájljába (`references/buktatok/<téma>.md`, egy sor: mi történt → szabály);
   - *új díszítőelem* → új osztály egy `scripts/elemek_*.py` modulban (a `diszitok.py` jóváhagyott elemeit ne írd át
     alapjaiban), és a `references/elem_katalogus.md`-be `kódolva` állapottal; a felhasználó jóváhagyása után `jóváhagyott`;
   - *új hang/zene/B-roll* → a megfelelő katalógusba (`references/lepesek/5_hang_zene.md`, `pixabay.py`).
3. A futó naplóba: `<munkamappa>\TANULSAGOK.md` (márkaágon a `<MÁRKA>_TANULSAGOK.md`), körönként egy fejezet.
4. A záró üzenetben röviden írd le, mit építettél be a skillbe.

A közös tárolóba (GitHub) a napi `szinkron.py` (és munka elején kézzel) viszi fel a skill változásait; sürgős megosztásnál futtasd kézzel
(`python -I scripts/szinkron.py`). A katalógusba csak `kódolva` / `jóváhagyott` elem kerüljön, tesztelt állóképpel.
