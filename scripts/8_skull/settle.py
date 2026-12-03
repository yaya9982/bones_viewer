"""Each lower premolar/molar rises (max 1.2 mm) until it is .12 mm from the uppers -> settle.json. Run after the crossbite shift."""
import sys, os, json, numpy as np
H = r"C:/Users/USER/Desktop/coding/claude_code_project/blender/testing_25_11_2026_8_skull/scripts"; sys.path[:0] = [H, H + "/../../testing_25_11_2026_7_lower/scripts"]
if os.path.exists(H + "/settle.json"): os.remove(H + "/settle.json")
import skull_load as SL, kin
from mathutils import Vector
from mathutils.bvhtree import BVHTree


def bv(V, F): return BVHTree.FromPolygons([Vector(v) for v in V], F)


for close in (.5, .7, .9, 1.1):
    P, _ = SL.load_all(close); U = {n: (P[n][0], bv(*P[n])) for n in P if n.startswith(("Tooth_1", "Tooth_2"))}; res = {}

    def gap(q, dz):
        V, F = P["Tooth_%d" % q]; V = V + (0, 0, dz); B = bv(V, F); m = 9.
        for W, Bu in U.values():
            if (W.min(0) - 2 > V.max(0)).any() or (V.min(0) - 2 > W.max(0)).any(): continue
            m = min(m, kin.sd(Bu, V[((V > W.min(0) - 2) & (V < W.max(0) + 2)).all(1)], 3.).min() if ((V > W.min(0) - 2) & (V < W.max(0) + 2)).all(1).any() else 9, kin.sd(B, W[((W > V.min(0) - 2) & (W < V.max(0) + 2)).all(1)], 3.).min() if ((W > V.min(0) - 2) & (W < V.max(0) + 2)).all(1).any() else 9)
        return m
    g0 = {q: round(float(gap(q, 0)), 2) for q in (31, 32, 33, 34, 35, 36, 37, 44, 45, 46, 47)}; print("close", close, g0, flush=True)
    if min(g0.values()) < .05: break
    best = (close, g0)
    P0 = P
P, U = P0, {n: (P0[n][0], bv(*P0[n])) for n in P0 if n.startswith(("Tooth_1", "Tooth_2"))}; out = {}
for q in (34, 35, 36, 37, 44, 45, 46, 47):
    z = 0.0
    while z < 1.2 and gap(q, z + .1) > .12: z += .1
    out[q] = round(z, 2)
for a, b in ((34, 44), (35, 45), (36, 46), (37, 47)): out[a] = out[b] = min(out[a], out[b])
print("CLOSE", best[0], "settle", out, {q: round(float(gap(q, z)), 2) for q, z in out.items()}); json.dump(out, open(H + "/settle.json", "w"))
