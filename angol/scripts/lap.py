"""Állóképekből áttekintő lap: python -I lap.py <mappa> <ki.png> [oszlop=7]"""
import glob, os, sys
from PIL import Image
f = sorted(glob.glob(os.path.join(sys.argv[1], "allokep_*.png"))); o = int(sys.argv[3]) if len(sys.argv) > 3 else 7; s = Image.new("RGB", (o * 304, -(-len(f) // o) * 537), (20, 20, 20))
for i, x in enumerate(f): s.paste(Image.open(x).convert("RGB").resize((300, 533)), (i % o * 304, i // o * 537))
s.save(sys.argv[2])
