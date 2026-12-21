# Buktatók: környezet (Windows, eszközök, gép)

- `python -I` figyelmen kívül hagyja a PYTHONIOENCODING-ot → a szkriptek `sys.stdout.reconfigure(encoding="utf-8"); sys.stderr.reconfigure(encoding="utf-8")`-tel kezdenek.
- Az ffmpeg `drawtext` fontfile nélkül összeomlik → a kockalapot OpenCV feliratozza.
- Az ffmpeg concat lista UTF-8 + perjeles útvonal (cp1250-ben az ékezetes út „Impossible to open”).
- HF-gyorsítótár symlink: WinError 1314 → modellek sima mappában (config: `modellek`, `whisper_modellek`; a `telepit.py` így tölti le).
- TikTok-letöltés (csak referencia-videóhoz): a Windows-os yt-dlp hibázik; a WSL-es működik
  (`wsl -e bash -lc "yt-dlp -o /tmp/tt/x.%(ext)s <url>"`). Bot-védelem megkerülése (impersonate) tilos. WSL nélkül kérd el a fájlt.
- Hosszú heredoc-os Python-patch a shellben megbicsaklik → patch-szkriptet fájlba írj, onnan futtasd.
- A gépen gyakran ~2 GB szabad RAM: nagy tömb mmap-pel (`.npy`), maszkok uint8-ban; egyszerre egy `felirat.py` fusson.
- (2026-11-06) Egy másik munkamenet render közben átnevezte a skill mappáját → a skill mappáját soha ne nevezd át, amíg
  videó fut; skill-átalakítás másolatban, az átállást egyeztesd.
- (2026-11-09) A `cv2.imwrite` ékezetes úton (Videóvágás) hiba nélkül NEM ír fájlt → `open(p, 'wb').write(cv2.imencode('.jpg', kep)[1].tobytes())`.
- (2026-11-26, INTV_26_11_11, Tibor másik gépe) A DeepFilterNet hiányzott, a `telepit.py` nem jelezte, a `vag.py` csak egy
  figyelmeztetéssel szűretlenül vágott. Pótlás (a felhasználó jóváhagyásával): a hivatalos v0.5.6 Windows-program
  (`github.com/Rikorose/DeepFilterNet/releases/download/v0.5.6/deep-filter-0.5.6-x86_64-pc-windows-msvc.exe`) →
  `<modellek>\deepfilter\deep-filter.exe`. **JAVÍTVA:** a `telepit.py` ellenőrzi
  (és `--telepit`-tel letölti), ha bármely márka `zajszures: deepfilter`; a `vag.py` hiányánál megáll (`szuretlen_ok` csak kifejezett döntésre).
- (2026-11-26, INTV_26_11_11) Szinkronütközésnél a `intv_kartyak.md`-ből a másik gép foglalása (INTV_26_11_10) KIESETT: két gép
  ugyanoda fűzött sort, a `git merge-file --ours/--theirs` csak a frissebb oldalt tartotta meg. **JAVÍTVA:** `szinkron.py`
  markdownban `--union` (mindkét oldal sorai megmaradnak, az ütközés továbbra is az UTKOZESEK.md-be kerül), és
  `references/marka/*_kartyak.md merge=union` (.gitattributes). Kódban marad a frissebb oldal.
