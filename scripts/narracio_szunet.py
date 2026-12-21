"""Gépi narráció kapuja: rossz helyen lévő szünet és félrement kiejtés. (2026-12-13, K1212_08)

    python -I -X utf8 narracio_szunet.py <timeline.json> <szoidok.json>

timeline.json: {"scenes":[{"cues":[{"sub","file"}]}]}; szoidok.json: [{"szavak":[[szo, kezdet, veg, p]]}] mondatonként.
HIBA: (1) írásjel nélküli szóközben > 0,3 s szünet; rövid (<= 4 szavas) mondatban már >= 0,1 s;
      (2) egy >= 6 betűs szó a mondat whisper-átiratában semmire nem hasonlít (csúszóablakos arány < 0,65)."""
import difflib, json, os, re, sys

SZAM = ("egy", "kett", "két", "három", "négy", "öt", "hat", "hét", "nyolc", "kilenc", "tíz", "tizen", "húsz", "huszon", "harminc", "száz", "ezer")
tiszta = lambda w: re.sub(r"[^\wÀ-ž]", "", w.lower())


def szunetek(szavak):
    hatar = 0.095 if len(szavak) <= 4 else 0.3
    return [f"szünet {b[1] - a[2]:.2f} s: „{a[0]} | {b[0]}”" for a, b in zip(szavak, szavak[1:])
            if a[0][-1] not in ",.?!:;" and b[1] - a[2] > hatar]


def kiejtes(sub, atirat):
    t = "".join(tiszta(w) for w in atirat.split())          # a whisper egybeírhat szavakat, ezért csúszóablak, nem szavanként
    szam = any(c.isdigit() for c in atirat)
    jo = lambda w: max(difflib.SequenceMatcher(None, w, t[i:i + n]).ratio() for n in (len(w) - 1, len(w), len(w) + 1) for i in range(max(1, len(t) - n + 1)))
    return [f"kiejtés: „{w}” nincs az átiratban ({jo(w):.2f})" for w in map(tiszta, sub.split())
            if len(w) >= 6 and not (szam and w.startswith(SZAM)) and jo(w) < .65]


assert szunetek([["Éhes", 0, .3, 1], ["vagy", .4, .5, 1]]) and not szunetek([["Éhes", 0, .3, 1], ["vagy", .34, .5, 1]])
assert kiejtes("a farmered.", "a folyrmörd.") and not kiejtes("a farmered.", "a farmered.")


def main():
    from faster_whisper import WhisperModel
    tl = os.path.abspath(sys.argv[1])
    cues = [c for s in json.load(open(tl, encoding="utf-8-sig"))["scenes"] for c in s["cues"]]
    ido = json.load(open(sys.argv[2], encoding="utf-8"))
    assert len(cues) == len(ido), "a timeline és a szóidők mondatszáma eltér"
    m = WhisperModel(os.path.expanduser(r"~\.cache\whisper-modellek\large-v3-turbo"), device="cpu", compute_type="int8")
    hibak = []
    for i, (c, s) in enumerate(zip(cues, ido)):
        at = " ".join(x.text.strip() for x in m.transcribe(os.path.join(os.path.dirname(tl), c["file"]), language="hu")[0])
        hibak += [f"{i}. {h}  [átirat: {at}]" for h in szunetek(s["szavak"]) + kiejtes(c["sub"], at)]
    print("\n".join(hibak) or "narráció: rendben")
    sys.exit(1 if hibak else 0)


if __name__ == "__main__":
    main()
