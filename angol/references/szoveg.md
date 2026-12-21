# Az angol szöveg írása a szájhoz

## Mi látszik a szájon
A p, b, m (csukott száj), kevésbé az f, v, és a nagyon nyitott vagy kerekített magánhangzó. Nem azonos hang kell, hanem hasonló KÉP: a magyar „m” helyén állhat angol
p vagy b. Csak a közeli snitt számít (arc > 150 px); távoli képnél és teljes képes B-roll alatt szabadon írhatsz.

## Menet
1. Értelem szerint fordíts, ne szó szerint: a fájdalompont, az ígéret és a felszólítás maradjon, a mondat lehet más. Élőbeszéd legyen; a horog első mondata a legfontosabb.
2. A `szajterkep.py` „csukva” listájára tegyél p/b/m-es szót: make, people, but, be, my, job, paycheck, keep, step, simply, maybe, comment, able.
3. Ahol hosszan nyitva van a száj, és a mondat VÉGÉN, ne legyen p/b/m: house (nem home), day (nem time), journey (nem path).
4. A csukódások közé annyi szótag kerüljön, amennyi az időbe belefér: **6-7,5 szótag/s** (CMUdict szerint; a jóváhagyott videó mondatai 5,5 és 8 között voltak).
   6 alatt a hangot lassítani kellene, és az hallatszik. Töltelék p/b/m nélkül: that, today, single, really, several, out, to, ahead, truly, slowly, finally, inside.
5. Nyelvtanilag hibátlan legyen minden betoldás után is („helped several hundred people to start”, nem „helped out hundreds to start”).
6. Frázis = levegővétel nélkül mondott félmondat. `be`/`ki` a magyar beszéd szerint: a frázisok hézag nélkül érjenek össze (0,01-0,04 s), vágásnál a vágáspontnál.

## angol.json
```json
{"seed": 7, "bekezdesek": [
  {"nev": "u1", "hossz": 5.2, "szoveg": "Why do you keep on working for someone else for so little money, when you could be your very own boss, and make double that?",
   "frazisok": [{"be": 0, "ki": 2.42, "szoveg": "Why do you keep on working for someone else for so little money,"},
                {"be": 2.43, "ki": 4.34, "szoveg": "when you could be your very own boss, and make double that?"}]}]}
```
- A bekezdés `szoveg`-e a frázisok szövege egymás után, szóközzel.
- `hossz` = a frázisok összideje × **1,28** (MZA_26_11_25_EN: 1,2-vel 17, 1,28-cal 6 lassú hely az első körben). A generált hangból kikerül a szünet és a levegő; ha csak a kép hosszát kéred, utána nyújtani kell (ez volt a v2 hibája).
  Sokkal többet se kérj: a túl hosszú kérésnél a modell egy teljes mondatot megismételt.
- Bekezdés 3-10 s: hosszabb bekezdés másodpercenként gyorsabban készül, rövidebbet olcsóbb javítani. 13 s felett ne.
- `forras` mező: `fel_valaszt.py`-ból összerakott felvétel, a hanggenerálás kihagyja.

## Javítás a LASSÚ / GYORS lista alapján
| Jel | Teendő |
|---|---|
| LASSÚ két p/b/m között | 1-2 szótag p/b/m nélkül abba a részbe („hundreds of” → „several hundred”) |
| LASSÚ a mondat utolsó szavánál | hosszabb zárás („make double?” → „make double that?”) vagy a frázis `ki`-je 0,03-0,04 s-mal korábban |
| az egész frázis tempója 0,9 alatt | `hossz` növelése és bővebb szöveg |
| GYORS | szótag ki, vagy kisebb `hossz` |
| p/b/m nyitott szájon (`-` jel), közeliben | szócsere p/b/m nélkülire; ha sok van egy helyen, B-roll |

## Szócsere iránya és tanulságok (K1220_EN)
- A LASSÚ hely (q < 0,85) = kevés szótag a szájablakhoz: BETOLDÁS az adott két csukódás közé; GYORS (q > 1,22) = sok szótag: ELHAGYÁS onnan. A szükséges szótag = mostani szótag ÷ q. A teljes frázis maradjon a `szajterkep` sávjában.
- Betoldásra jó: right?, enough, just, now, lasting, ever (egyszer); elhagyásra: just, Sure, paycheck → pay. Tilos a halmozott töltelék („never ever … at all”), ami nem természetes beszélt angol.
- p/b/m: a csukódás szótagja = (csukódás − frázis `be`) / 0,139; a p/b/m-es szó a csukódásra essen, új p/b/m szót nyitott szájra ne tegyél (possibly, people, times), mondat végén se.
- 0,3 s-nál hosszabb csend beszéd közben: a frázis végére egy szótag („from home now.”) tölti ki. Kerülendő: „comment START”, „double on”, egymás utáni ismételt szó.
- Címhorgony az első sor első szavára; képszöveg csak elhangzott szót írjon; kötőjel és kettőspont a képen tilos.
- A szövegíró a javítókör előtt kapja meg a mért LASSÚ/GYORS listát, és a cseréket egyszerre, egy fájlban adja, így nincs négy hangkör.
- A szótag/s önmagában nem jelzi a dadogás-kockázatot (a mért K1220_EN: jóváhagyott 6,7-7,5, elutasított 7,1-7,3 összátlag); l. SKILL.md „Ismert korlátok”.

