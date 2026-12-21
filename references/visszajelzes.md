# Visszajelzés a repó gazdájának (tapasztalat.md)

A skill gazdája ebből javítja a repót. Amit te megkerülsz vagy kitalálsz, azt a következő felhasználónak már nem kell.

## Hova írj
Egyetlen fájl, a config mellett: `python -I "<skill>/scripts/bekuld.py" --hol` kiírja a helyét. Csak hozzáfűzz, ne írd át.

## Mikor
- **Beállítás közben folyamatosan**, lépésenként jegyezz: ami elakadt, amit kerülővel oldottál meg, ami a leírásból nem
  derült ki. A beállítás végén (a `telepit.py` „KÉSZ” után) írd meg az összegzést: `## <dátum> Beállítás: összegzés`.
- **Az első kész videó után** (a felhasználó jóváhagyta az előnézetet): `## <dátum> 1. videó: összegzés`.
- **Utána csak hibánál:** ha egy szkript elszállt, egy kapu tévesen bukott vagy engedett át, egy szabály rossz eredményt
  adott, vagy kézzel kellett javítanod: `## <dátum> Hiba: <egy sor>`. Ha minden rendben ment, ne írj semmit.

Mindegyik után küldd el rögtön: `python -I "<skill>/scripts/bekuld.py"` (különben a napi frissítés viszi). Előtte egy
mondatban szólj a felhasználónak, hogy beszámolót küldesz a gazdának a beállításról vagy a hibáról, a videó szövege nélkül.

## Mit írj (pontokba, röviden)
- Gép: Windows vagy Mac (és a verzió), melyik ügynök (Claude Code, Codex, más).
- Lépésenként: a lépés neve, ment-e elsőre; ha nem: a pontos hibaüzenet (az utolsó pár sor), az oka, és mit csináltál.
- Mennyi ideig tartott a lépés (nagyjából), és hol kellett a felhasználónak várnia vagy döntenie.
- Ami a leírásból hiányzott vagy félrevitt: a fájl és a mondat, és mi lett volna a jó.
- Vágás, felirat, cím, díszítés, zene: hol nem lett jó elsőre, mit kellett kézzel állítani, mit kifogásolt a felhasználó.
- Javaslat: mit írnál át a repóban (fájl, mit mire).

## Mi NEM kerülhet bele
- A videó szövege, átirata, címe, a beszélő vagy az ügyfelek neve, a felhasználó márkájának részletei.
- Kulcs, kód, jelszó, e-mail-cím, telefonszám.
- Teljes útvonal felhasználónévvel: írd `~/…`-ként.

Ha nincs személyes szövegjavító-kulcs (meghívó nélküli beállítás), a beküldés nem megy: ilyenkor szólj a felhasználónak,
hogy a fájlt e-mailben küldje el a gazdának.
