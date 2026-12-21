# Szakaszváltás: friss session minden jóváhagyási pont után (2026-12-13, a felhasználó kérése)

**Miért:** egy videó 3 jóváhagyási pontján a session órákig vár, közben a kontextusa 100–400 ezer token. Minden ébredés
(jelentés, javítás) ezt újraolvassa. A videó teljes állapota fájlokban van (`allapot.py <mappa>` megmondja a következő
lépést), ezért a következő szakaszhoz nem kell a régi beszélgetés. A felhasználó szavai: modellt menet közben ne
váltsunk (az új modell az egész beszélgetést drágán újraolvassa); helyette átadási üzenet és új session.

## A szakaszok (egy szakasz = egy session, a modell a szakasz elején dől el)
| Szakasz | Lépések (SKILL.md tábla) | Vége | Modell |
|---|---|---|---|
| A | 0–4: indulás, átirat, kihúzás, szövegjavító | Jóváhagyás 1 | Sonnet (Opus csak új márkánál) |
| B | 5–8: vágás, cím, karaoke, díszítés, látványterv + MINDEN rajz (új díszítőelem, a vég terve és megrajzolása) | Jóváhagyás 2 | Opus (kreatív terv és rajz; 2026-12-19, a felhasználó) |
| C | 9–12: render, hang, zene, előnézet, javítókörök | Jóváhagyás 3 / végleges | Sonnet (ha itt derül ki rajzigény: Opus-alügynök, az ATADAS.md-vel) |
| D | 13 + angol változat (talking-head-angol) + takarítás | kész | Sonnet |

Javítókör a C szakaszon belül marad. Ha a session kontextusa 250 ezer fölé nő (`get_usage`, kötegben a token-őr jelzi), az is
szakaszhatár: az orchestrator bármikor kiürítheti a sessiont, ezért az ATADAS.md MINDIG naprakész (lent).

## ATADAS.md folyamatosan (2026-12-19, a felhasználó: „mindenkinek legyen egy fájlja, ahova el van mentve minden korábbi munka,
## hogy kiürítés után minőségromlás nélkül menjen tovább, és ne kelljen fölöslegesen újraolvasni”)
- Minden befejezett lépés után (nem csak a szakasz végén) a session egy sort ír az `ATADAS.md` „Napló” részébe:
  `<idő> <lépés>: kész → <fájlok> | döntés: … | a felhasználó szó szerint: „…”`. A fejrész (márka, ág, kirakás, nyitott
  döntések, következő lépés) mindig a mostani állapotot mutatja.
- Ide kerül minden, ami csak a beszélgetésben van (kérés, kifogás, bírálói verdikt, elvetett változat oka, foglalások).
  Ami fájlban már megvan, arra csak hivatkozás (út), nem másolat.
- Kiürítés után a friss session CSAK az `ATADAS.md`-t, az `allapot.py` kimenetét és a következő lépés referenciáját olvassa;
  a kész fájlokat (átirat, terv, kód) csak akkor, ha a következő lépés tényleg módosítja őket.

## Modellváltás TILOS menet közben
A futó session modelljét nem állítjuk át (`set_session_model` sem). Más modell kell → átadás + új session azzal a modellel.

## A szakasz végén (a jóváhagyásra küldéssel EGYÜTT, még a várakozás előtt)
1. Írd meg: `<mappa>\ATADAS.md` (felülírod, max. 25 sor):
   - márka, név, ág (Promó-ág, statikus stb.), a 0. lépés válaszai (zene, kirakás napja, célcsoport);
   - a felhasználó minden eddigi kérése és kifogása **szó szerint**, ami fájlban még nincs benne (ez vész el legkönnyebben);
   - nyitott döntések, eltérés a jóváhagyott tervtől, ismert hibák;
   - következő lépés: mi indul a jóváhagyás után (a `allapot.py` kimenete), melyik referenciát kell olvasni.
2. A jóváhagyási kérés végére egy sor a felhasználónak: „A jóváhagyás után a következő szakasz friss sessionben indul.”
3. **Jóváhagyás után** (a felhasználó szava ebben a sessionben vagy az orchestratornál):
   - **Kötegben (orchestrator van):** az orchestrator indítja az új sessiont (`start_session`, `context: "fresh"`, a táblázat
     szerinti `model`), a briefje: „talking-head-vago skill, `<mappa>`, olvasd: ATADAS.md, aztán `allapot.py`. A felhasználó
     szó szerint: „…”.” A régi sessiont archiválja (az új jelent neki).
   - **Egy videó (nincs orchestrator; 2026-12-22, a felhasználó: „zavarja, hogy 3x kell új sessiont indítani… magától
     indítsa”):** a felhasználó jóváhagyó üzenetére válaszolva a session MAGA indítja a következő szakaszt: `start_session`,
     `initiation: "user_asked"` (a jóváhagyás a felhasználó kérése a folytatásra, ez a szabály az ő állandó kérése),
     `context: "fresh"`, a táblázat szerinti `model`, ugyanazzal a brieffel. A felhasználónak egy sor: „A következő
     szakasz itt fut tovább: [cím](link)”, és a régi session itt megáll (nem dolgozik tovább a régi kontextusban).
   - **Ha nem indítható új session** (nincs `start_session` eszköz: parancssor, Codex, Telegram; vagy az app elutasította):
     ugyanebben a sessionben folytasd, kártya és várakozás nélkül. Az `ATADAS.md` ugyanúgy készül; új session csak akkor,
     ha a kontextus 250 ezer fölé nőtt, vagy a felhasználó kéri (ilyenkor adj neki egy kész brieft, amit bemásol).
   - (2026-12-22 előtt itt az állt, hogy egyedül a session csak kártyát ajánl. A következő egyedi videónál ellenőrizd, hogy
     a magától indítás tényleg kattintás nélkül megy-e; ha az app elutasítja, írd ide az okát.)
4. Az új session ELSŐ lépése: `ATADAS.md` + `allapot.py <mappa>`, utána a szakasz lépés-referenciái. A régi beszélgetést
   nem keresi vissza.
