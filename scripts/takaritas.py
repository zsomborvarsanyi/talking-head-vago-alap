#!/usr/bin/env python3
"""Jóváhagyás utáni takarítás: egy KÉSZ, JÓVÁHAGYOTT videó mappájából törli a csak javításhoz kellő köztes fájlokat.

Használat (mindig előbb próbafutás, utána --torol):
    python -I takaritas.py <videómappa>                      # csak kiírja, mit törölne
    python -I takaritas.py <videómappa> --torol              # végleges törlés (nem Lomtár)
    python -I takaritas.py <mappa> --kesz-mappa <dir> ...    # a <dir>-ben lévő kész másolattal azonos méretű fájl is marad
    python -I takaritas.py <mappa> --megtart "*/jelenet_*.mp4"  # további védett minta (fnmatch, a mappához relatív út)

CSAK a felhasználó kifejezett jóváhagyása után futtasd, és csak annak a videónak a mappáján. Utána javítás = teljes újrarender.

TÖRLŐDIK (médiafájl: mp4 mov wav m4a npy npz webm, a köztes mappákban jpg/png is):
  - köztes mappák teljes médiatartalma: _kepek*, _cache, prev, seg, _munka_v#, _klipek, _archiv, _v#, _kivag_mentes,
    audio_fit, kockak, *_elott_javitas
  - minden más hang/videó/gyorsítótár a mappában (pl. _kep.mp4, kep_nyers.mp4, *_elonezet.mp4, *_v1.mp4, *_elott_*.mp4,
    nyers.mp4, vagott.mp4, mix.wav, hang.wav, rvm_cache.npy, elemzes_cache.npz)
MARAD:
  - *VEGLEGES*.mp4 (kivéve VEGLEGES_v#, VEGLEGES_elott*, VEGLEGES_elonezet), zene_*, *_alfa.mov
  - a külön hangsávok: *_effekt.wav, *_zene.wav, *zene_nelkul*.wav (a modulok effektsávját a talking-head-folytatás használja)
  - az újrahasznosítható mappák egésze: flow, felvetelek, sajat_felvetelek, zaro_klipek, _broll, broll, zenek, narracio,
    audio, termek, kepek, forras, referenciak, allokepek, eszkozok
  - minden kód és szöveg (.py .js .mjs .json .md .txt .srt …), és a köztes mappákon kívüli képek (karakterlap, termékfotó)
  - a --kesz-mappa kész másolataival bájtra azonos méretű fájlok, és a --megtart minták
"""
import argparse, fnmatch, os, re, sys, datetime
sys.stdout.reconfigure(encoding="utf-8"); sys.stderr.reconfigure(encoding="utf-8")

AV = re.compile(r'\.(mp4|mov|wav|m4a|npy|npz|webm)$', re.I)
KEP = re.compile(r'\.(jpg|jpeg|png)$', re.I)
# külön hangsávok (effekt / zene / zene nélküli): a talking-head-folytatás a modulok effektsávját újra felhasználja
SAV = re.compile(r'(_effekt|_zene|zene_nelkul[^.]*)\.wav$', re.I)
KOZTES = re.compile(r'^(_kepek.*|_cache|prev|seg|_munka_v\d+|_klipek|_archiv|_v\d+|_kivag_mentes|audio_fit|kockak|.*_elott_javitas)$')
VEDETT_MAPPA = {'flow', 'felvetelek', 'sajat_felvetelek', 'zaro_klipek', '_broll', 'broll', 'zenek', 'narracio', 'audio',
                'termek', 'kepek', 'forras', 'referenciak', '_referenciak', 'allokepek', 'eszkozok', 'Kész videók'}


def vegleges(nev):
    return 'VEGLEGES' in nev and not re.search(r'VEGLEGES_(v\d|elott|elonezet)', nev)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('mappa')
    ap.add_argument('--torol', action='store_true')
    ap.add_argument('--kesz-mappa', action='append', default=[])
    ap.add_argument('--megtart', action='append', default=[])
    ap.add_argument('--nincs-vegleges-ok', action='store_true', help='akkor is fusson, ha nem talál védett véglegest')
    a = ap.parse_args()
    M = os.path.abspath(a.mappa)
    if not os.path.isdir(M):
        sys.exit(f'nincs ilyen mappa: {M}')
    if os.path.basename(M) in VEDETT_MAPPA:
        sys.exit('ez egy újrahasznosítható mappa, nem videómappa')
    kesz = set()
    for k in a.kesz_mappa:
        for dp, dns, fs in os.walk(k):
            dns[:] = [d for d in dns if not d.startswith('_regi')]   # a felülírt régi változatok nem védenek
            for f in fs:
                if AV.search(f):
                    kesz.add(os.path.getsize(os.path.join(dp, f)))
    torol, vedett_veg = [], []
    for dp, dns, fs in os.walk(M):
        rel_dirs = os.path.relpath(dp, M).split(os.sep) if dp != M else []
        if any(d in VEDETT_MAPPA for d in rel_dirs):
            continue
        koztes = any(KOZTES.match(d) for d in rel_dirs)
        for f in fs:
            p = os.path.join(dp, f); rel = os.path.relpath(p, M).replace(os.sep, '/')
            if (any(fnmatch.fnmatch(rel, m) for m in a.megtart) or f.startswith('zene_') or f.lower().endswith('_alfa.mov')
                    or SAV.search(f)):
                continue
            if koztes:
                if AV.search(f) or KEP.search(f):
                    torol.append(p)
                continue
            if not AV.search(f):
                continue
            s = os.path.getsize(p)
            if vegleges(f) or s in kesz:
                vedett_veg.append(rel); continue
            torol.append(p)
    # biztonsági fék: legyen végleges a mappában vagy (rajzolt projektnél) a szülőmappa tetején
    szulo_mp4 = [f for f in os.listdir(os.path.dirname(M)) if f.lower().endswith('.mp4')]
    if not vedett_veg and not szulo_mp4 and not a.nincs_vegleges_ok:
        sys.exit('NEM találtam védett végleges videót (VEGLEGES a névben, kész másolat, vagy mp4 a szülőmappában). '
                 'Ellenőrizd, és ha biztos, futtasd --nincs-vegleges-ok kapcsolóval.')
    meret = sum(os.path.getsize(p) for p in torol)
    print(f'{"TÖRLÉS" if a.torol else "PRÓBAFUTÁS"}: {len(torol)} fájl, {meret / 1024**3:.2f} GB  ({M})')
    print('védett végleges:', ', '.join(vedett_veg) or ('szülőmappa: ' + ', '.join(szulo_mp4)))
    if not a.torol:
        for p in torol[:40]:
            print('  -', os.path.relpath(p, M))
        if len(torol) > 40:
            print(f'  … és még {len(torol) - 40}')
        print('Törléshez: ugyanez --torol kapcsolóval.')
        return
    hiba = 0; mappak = set()
    for p in torol:
        try:
            os.remove(p); mappak.add(os.path.dirname(p))
        except OSError as e:
            hiba += 1; print('hiba:', p, e)
    for d in sorted(mappak, key=len, reverse=True):
        while d.startswith(M) and d != M:
            try:
                if os.listdir(d):
                    break
                os.rmdir(d); d = os.path.dirname(d)
            except OSError:
                break
    with open(os.path.join(M, 'TAKARITAS_NAPLO.md'), 'a', encoding='utf-8') as f:
        f.write(f'\n## {datetime.date.today()}: jóváhagyás utáni takarítás\n'
                f'- Törölve {len(torol) - hiba} köztes fájl ({meret / 1024**3:.2f} GB): renderkockák, gyorsítótárak, '
                f'hang nélküli kép, előnézetek, régi verziók.\n'
                f'- Védett végleges: {", ".join(vedett_veg) or "szülőmappa"}.\n'
                f'- Javítás innen csak teljes újrarenderrel lehetséges.\n')
    print(f'kész, hiba: {hiba}; napló: TAKARITAS_NAPLO.md')


if __name__ == '__main__':
    main()
