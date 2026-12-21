# Díszítés: referenciák és technikák (2026-11-06)

Forrás: webes kutatás + 7 letöltött short kockánként (Hormozi ×2, Ali Abdaal ×2, Codie Sanchez ×2, Graham Stephan).
A számok ökölszabályok (főleg szerkesztői blogokból), nem mért adatok.

## Stílusirány a MZA-hez
**Ali Abdaal-féle elegáns irány**: serif (Playfair Italic) + arany, lágy glow, kevés, de kidolgozott elem. Kiegészítve a
Hormozi-féle fejezetcímkékkel és fehér vonalas UI-ikonokkal. A Graham-féle meme-B-roll túl harsány.

## Technikák (trigger → elem)
| Technika | Tartalmi trigger | Megjelenés | Kódból |
|---|---|---|---|
| Kulcsszó-címsor a fej fölött | a gondolat lényege, fordulat, kérdés | kis sans előmondat + 2–4 szó Playfair Italic aranyban, kézzel húzott aláhúzás; fade+blur, 2–4 s | könnyű |
| Szám-számláló | pénz, %, idő, darab | nagy szám pörög fel 0,4–0,8 s alatt (elmosódó számjegyek), alatta dőlt sor, 2–3 s | közepes |
| Punch-in / kivágásváltás | mondathatár, hangsúly | 10–20%-os ugrás vagy lassú rázoom (1,5–2%/s) | könnyű |
| Felsorolás-kártya | „3 dolog”, lépések | arany szám + sor, pontonként épül, a régi halványul | könnyű-közepes |
| Pill a feliratban | kulcsfogalom, pénzszó | a szó lekerekített dobozban (arany doboz, sötétkék betű) | könnyű |
| Fejezetcímke („1. LÉPÉS”) | új pont | két pill, mellkasmagasság, pop-in 0,15 s, a pont végéig | könnyű |
| UI-ikon / vonalas infografika | konkrét folyamat (naptár, idő, telefon) | fehér vonalrajz, 1–3 s (pl. hétnapos naptár töltődik) | közepes-nehéz |
| Kumulatív mérő | végigvitt szám | ugyanaz a grafika, nő rajta a szám | közepes |
| Gondolatbuborék | belső monológ („azt gondoltam…”) | fejmatrica + kézírásos sor gépelődik | közepes |
| Diagram a fej fölött | összefüggés, ellentét | pill-ek vonallal, piros X, arany ív | nehéz |
| Matrica (cutout pop) | pénz, tárgy | PNG pop 0→110→100% 0,2 s, 1–2 s | könnyű |
| Felső PiP B-roll | név, helyszín, bizonyíték, hosszú magyarázat | felső harmadban kerekített kép, a beszélő látszik, 2–4 s | könnyű |
| Kontraszt-szín | veszteség / nyereség | mélyvörös doboz a negatív, arany a pozitív szón | könnyű |
| Ragyogó szám | csúcsszám | lágy arany glow | könnyű |
| Részecske-kitörés | lezáró csúcs | konfetti/pénz 1 s, videónként max. 1× | közepes |
| CTA-kártya | zárás | „Írd kommentbe: »kulcsszó«” | könnyű |
| Képrázás | ütős állítás | 3–6 kocka, ±8–15 px, mértékkel | könnyű |

## Sűrűség (~40 s)
- Alapréteg: karaoke végig + 2–3 s-onként valami változás (vágás vagy punch-in); 5–7 s-nál hosszabb mozdulatlan fej kerülendő.
- Díszítés: 4–6 nagyobb grafikus esemény (6–8 s-onként) + 6–10 kiemelt szó a feliratban.
- A grafika 200–400 ms-mal a kulcsszó UTÁN lép be, a platform biztonsági zónáin kívül.

## Megnézett példák
- Abdaal „$2,000 question” https://www.youtube.com/shorts/sEqibjGicCc — legjobb márkaminta (serif hook-szalag, szám blur-ből, gondolatbuborék, felső PiP, pörgő számláló, kérdés-cím aláhúzással, színes felsorolás, CTA).
- Abdaal „trinity” https://www.youtube.com/shorts/AExEyDs2ILs — pill-diagram a fej fölött.
- Hormozi „sales fix” https://www.youtube.com/shorts/QC1yYIYQVhI — FIX #1–6 pill-párok, vonalas UI-ikonok (naptár töltődik, 45→15 MIN).
- Hormozi „profit” https://www.youtube.com/shorts/FiQZZoUSvsk — végig álló árcédula, növő ár.
- Codie Sanchez https://www.youtube.com/shorts/lEuBOkpBy7A, https://www.youtube.com/shorts/bWch6iBgU8o — minimalista, kivágásváltás.
- Graham Stephan https://www.youtube.com/shorts/yBH_ES9824Q — maximalista, MZA-hez túl harsány.

## Források
choppity.com (Hormozi/Abdaal stílus), strategia-x-v2.pages.dev (retention playbook), opus.pro, faceless.so, submagic.co,
subclip.app, jupitrr.com, fluxnote.io, riverside.com.

## Saját meglévő anyag
Promó promók (`Downloads\Promó_kesz`, platform szerinti mappák, térkép: `INDEX.md`): telefon-mockup valódi app-felvétellel, kiugró UI-kártya, animált számláló-gyűrű,
pipás kategória-címke, kinetikus kulcsszó. Kód: `Promó - Marketing\eszkozok` (paros_vagas.py stb.) → átemelhető a könyvtárba.

**Referencia-videók helye** (csak helyi, szerzői jog miatt a közös tárolóba nem kerül): `<munkamappa>\_referenciak\` (R1 = `tiktok_1\v.mp4`, R2 = `tiktok_2`, R3 = `tiktok_3` „17 video effects”, R4 = `tiktok_4` „19 video effects” (2026-11-29), plusz a megnézett shortok mappái). Új elemnél a katalógus R-helyét MINDIG nézd meg (buktatok/diszites.md).
