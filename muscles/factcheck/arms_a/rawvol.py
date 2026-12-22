"""Read-only: raw BodyParts3D volume per arm muscle vs built (measure.json) volume. Never saves."""
import bpy, sys, os, json, re, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); S = os.path.join(HERE, "..", "..", "scripts"); sys.path[:0] = [S]
import mlib as L
src = open(os.path.join(S, "build_arms.py")).read(); MUS = eval(re.search(r"MUS = (\{.*?\})\n", src, re.S).group(1))
sys.path[:0] = [L.B_ + "testing_25_11_2026_5_torso/scripts"]; import build_torso as BT
BT.prepare(); sc = BT.ST["sc"]; M = json.load(open(os.path.join(HERE, "measure.json")))
rows = []
for m, fjs in MUS.items():
    v = sum(abs(L.tri_vol(*L.read_fj(f))) for f in fjs) * sc ** 3 / 1000; b = M["M_%s_R" % m]["vol_cm3"]
    rows.append((b / v, m, v, b))
for r in sorted(rows): print("VOL %-38s raw %7.1f built %7.1f ratio %.2f" % (r[1], r[2], r[3], r[0]))
print("scale", sc, "DONE")
