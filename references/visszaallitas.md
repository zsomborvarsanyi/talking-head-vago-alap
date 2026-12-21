# Mentés és visszaállítás

- **Mentés nagy módosítás előtt:** a módosítandó fájl(ok) másolata ide: `<skill>\_mentesek\<ÉÉÉÉ-HH-NN>_<rövid ok>\<relatív út>`
  (pl. `_mentesek\2026-11-09_stb_ag\scripts\felirat.py`). Teljes skill-mentés: a `_mentesek` és `__pycache__` nélkül, ugyanígy.
- A `_mentesek` gépenkénti: a közös GitHub-tárolóba nem kerül fel (`.gitignore`). Ott a git-előzmény a mentés:
  `git -C <skill> log --oneline -- <fájl>`, egy fájl visszaállítása: `git -C <skill> checkout <commit> -- <fájl>`.
- **Visszaállítás mentésből:** a mentett fájlt másold vissza a helyére (előtte a mostanit mentsd `_mentesek\<dátum>_visszaallitas_elott\`-be).
- Futó render alatt ne cserélj szkriptet, és a skill mappáját soha ne nevezd át.
