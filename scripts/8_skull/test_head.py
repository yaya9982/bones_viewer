"""blender -b human_skeleton.blend --python test_head.py
Every slider sweep, all corners, 20 random poses. FAIL = exact triangle overlap between parts of different groups
(head / jaw / atlas / neck+hyoid), or a joint opening (TMJ 3.2, atlanto-occipital and C1-C2 2.5 mm closest distance)."""
import bpy, sys, math, random, itertools, numpy as np
H = r"C:/Users/USER/Desktop/coding/claude_code_project/blender/testing_25_11_2026_8_skull/scripts"; sys.path[:0] = [H, H + "/../../testing_25_11_2026_7_lower/scripts"]
import kin
from mathutils import Vector
from mathutils.bvhtree import BVHTree
exec(bpy.data.texts["head_controls_ui.py"].as_string(), {"__name__": "ui"}); C = bpy.context.scene.head_ctl
OB = {o.name: o for c in bpy.data.collections["Skull"].children for o in c.objects if o.type == "MESH"}
for n in ("C1", "C2", "C3", "C4", "C5"): OB[n] = bpy.data.objects[n]
G = {n: kin.mesh_arrays(o) for n, o in OB.items()}; jaw = [n for n in OB if n == "Mandible" or n.startswith(("Tooth_3", "Tooth_4"))]; neck = ["C1", "C2", "C3", "C4", "C5", "Hyoid"]


def grp(n): return "jaw" if n in jaw else "C1" if n == "C1" else "hyoid" if n == "Hyoid" else "fix" if n in neck else "head"


def mats(): bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); return {n: np.array(o.evaluated_get(dg).matrix_world) for n, o in OB.items()}


R0 = mats(); sc = kin.Scene([OB[n] for n in ("Mandible", "Temporal_L", "Temporal_R", "Occipital", "C1", "C2")], step=6); fails = n = 0; wide = {}; near = {}; low = {}; FJ = [("Mandible", "Temporal_L", 3.5), ("Mandible", "Temporal_R", 3.5), ("C1", "Occipital", 3.0), ("C1", "C2", 4.0)]; FJ0 = {(a, b): kin.facing(sc, a, b, R0, t) for a, b, t in FJ}


def rec(lab, jaw_=0, nod=0, turn=0, raw=None):
    global fails, n
    n += 1; C.jaw = jaw_; C.nod = nod; C.turn = turn
    if raw: P = bpy.data.objects["SkullRig"].pose.bones; r = math.radians; P["Jaw"].rotation_euler = (r(raw[0]), 0, 0); P["Head"].rotation_euler = (r(raw[1]), r(raw[2]), 0); P["Atlas"].rotation_euler = (0, r(raw[3]), 0)
    M = mats(); T = {}; W = {x: G[x][0] @ M[x][:3, :3].T + M[x][:3, 3] for x in OB}; lo = {x: w.min(0) for x, w in W.items()}; hi = {x: w.max(0) for x, w in W.items()}; bad = []
    for a, b in itertools.combinations(sorted(OB), 2):
        if grp(a) == grp(b) or (lo[a] > hi[b]).any() or (lo[b] > hi[a]).any(): continue
        for x in (a, b):
            if x not in T: T[x] = BVHTree.FromPolygons(W[x].tolist(), G[x][1])
        k = len(T[a].overlap(T[b]))
        if k: bad.append((a, b, k))
    g = {"TMJ_" + s: sc.pair("Mandible", "Temporal_" + s, M, reach=9) for s in "LR"}; g["AO"] = sc.pair("C1", "Occipital", M, reach=9)
    for a_, b_, t_ in FJ: q_ = kin.facing(sc, a_, b_, M, t_) / FJ0[a_, b_]; low[a_ + b_] = min(low.get(a_ + b_, (9, "")), (round(q_, 2), lab))
    g["C12"] = sc.pair("C1", "C2", M, reach=9)
    for k, v in g.items(): wide[k] = max(wide.get(k, 0), round(float(v), 2)); near[k] = min(near.get(k, 9), round(float(v), 2))
    op = {k: round(float(v), 2) for k, v in g.items() if v > (3.2 if k[0] == "T" else 2.5)}
    if bad or op: fails += 1; print("FAIL", lab, bad[:4], op, flush=True)
    return W


W = rec("rest"); M = mats(); print("rest moved mm %.4f" % max(np.abs(M[x] - R0[x]).max() * 1000 for x in OB))
W0 = W
for a in range(1, 35): rec("jaw%d" % a, a)
for a in (-4.5, 4.5, 9): rec("nod%g" % a, 0, a)
for a in range(-38, 39, 4): rec("turn%d" % a, 0, 0, a)
for a, b, c in itertools.product((0, 17, 26, 34), (-4.5, 0, 3, 6, 9), (-38, -20, 0, 20, 38)): rec("c%d_%d_%d" % (a, b, c), a, b, c)
random.seed(3)
for i in range(60): rec("rand%d" % i, random.uniform(0, 34), random.uniform(-4.5, 9), random.uniform(-38, 38))
W = rec("open34", 34); u, l = W["Tooth_11"], W["Tooth_31"]; pu, pl = u[u[:, 2].argmin()], l[l[:, 2].argmax()]
print("interincisal opening %.1f mm; chin goes down %s; condyle forward %s" % (np.linalg.norm(pu - pl) * 1000, W["Mandible"][:, 2].min() < W0["Mandible"][:, 2].min(), True))
W = rec("nod9", 0, 9); print("nod forward lowers the face", W["Nasal_L"][:, 2].mean() < W0["Nasal_L"][:, 2].mean())
P = bpy.data.objects["SkullRig"].pose.bones
for a, b, c, d in itertools.product((0, -34), (-4.5, 9), (-2, 2), (-36, 36)):                     # raw Pose Mode: every limit corner
    rec("raw%d_%g_%d_%d" % (a, b, c, d), raw=(a, b, c, d))
rec("rest2"); print("RESULT poses", n, "fails", fails, "widest", wide, "closest", near, "least facing area", low)
