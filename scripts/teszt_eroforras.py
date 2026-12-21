"""Az eroforras.py tanuló módjának ellenőrzése: python -I -X utf8 teszt_eroforras.py"""
import json, os, sys, tempfile, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import eroforras as E
d = tempfile.mkdtemp(); E.MAPPA = os.path.join(d, "f"); E.MERES = E.MAPPA + "_meres.jsonl"
be = [True]; E.tanul = lambda: be[0]; E.wsl_le = lambda *a: None; E.terheles_magok = lambda *a: 0.0; E.szabad_ram_gb = lambda: (3.0, 16.0)
assert E.mert_igeny("elso", 40, 6.4) == 6.4                                   # nincs mérés: a régi állandó
E._AKT = ("elso", 40.0); E.csucs_gb = lambda most=False: 2.0 if most else 5.0; E.meres_ment(); E.meres_ment("szal")
assert E.mert_igeny("elso", 80, 0) == 11.0 and E.mert_igeny("szal", 0.0, 0) == 5.5 and E.mert_igeny("kesz", 40, 3) == 3
E.meres_ment("tart"); assert E.mert_igeny("elso_tart", 40, 0) == 2.2
alvas = []; E.time.sleep = lambda s: alvas.append(s)
assert E.foglal("x", 1.2, 6.0, var_perc=1) == 1 and not alvas                 # nincs más munka: azonnal indul
E.foglalasok = lambda: [dict(pid=1, szal=2, ram=3, ido=0)] if len(alvas) < 3 else []
assert E.foglal("x", 1.2, 6.0, var_perc=1) == 1 and len(alvas) == 3           # más munkára vár, a végén indul
alvas.clear(); E.szabad_ram_gb = lambda: (5.0, 16.0)                          # a csúcs (5,5) nem fér el, de a szálak igen
E.foglalasok = lambda: []; assert E.foglal("render", 0.5, 2.0, max_szal=6) == 4 and not alvas   # nincs más: teljes szálszámmal indul
E.foglalasok = lambda: [dict(pid=1, szal=2, ram=3, ido=0)] if len(alvas) < 2 else []
assert E.foglal("render", 0.5, 2.0, max_szal=6) == 4 and len(alvas) == 2      # más munka mellett megvárja
E.szabad_ram_gb = lambda: (3.0, 16.0); E._AKT = None
be[0] = False; E.foglalasok = lambda: []; alvas.clear(); t = [0.0]; E.time.time = lambda: t.__setitem__(0, t[0] + 10) or t[0]
E.foglal("x", 1.2, 6.0, var_perc=1); assert alvas                             # kapcsoló nélkül a régi várakozás
assert E.mert_igeny("elso", 80, 7) == 7
print("rendben")
