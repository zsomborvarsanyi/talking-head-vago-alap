# Ha a felhasználó Telegramon (vagy más csevegőn) át küldi a videókat

Néhányan saját, mindig futó ügynököt használnak (pl. egy Telegram-bothoz kötött Claude Code vagy Codex a saját gépükön).
Ilyenkor ugyanez a skill fut, csak a bemenet és a visszajelzés a csevegőn megy.

- **A videó fogadása:** a csevegőből érkező fájlt tedd a munkamappa `Nyers videók` mappájába, eredeti néven. Ha a
  csevegő tömörít (a Telegram a sima „videóként” küldött fájlt igen), kérd meg a felhasználót, hogy **fájlként**
  (dokumentumként) küldje, különben romlik a minőség.
- **A három jóváhagyás** (javított szöveg, látványterv, előnézet): a szövegjavító felület linkjét és a képeket, a végén
  a kész videót küldd vissza a csevegőbe, és várd meg a választ. Nagy videónál küldj kisebb előnézetet, a teljeset
  csak a végén.
- **Kulcs a csevegőben soha.** A kulcsokat a gépen, a `telepit.py --kulcs` ablakában kell megadni (a felhasználó ehhez
  egyszer üljön a gép elé, vagy távoli asztallal csinálja).
- **Posztolás:** a `postora.py utemez --szaraz` tervét küldd el, és csak a csevegőben kapott igen után futtasd
  `--jovahagyva`-val.
- A beállítás (`BEALLITAS.md`) is mehet a csevegőn át, kivéve azt, ami a gép előtt kell: programtelepítés jelszóval
  (Mac), kulcsablak.
