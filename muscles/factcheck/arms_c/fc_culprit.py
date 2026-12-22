"""read-only: replay sdf_rebuild's cut terms at the unexplained lost points; which bone/muscle term removed them?"""
import bpy, sys, collections, numpy as np
sys.path.insert(0, "C:/Users/USER/Desktop/coding/claude_code_project/blender/testing_25_11_2026_10_muscles/scripts")
import mlib as L
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ob = bpy.data.objects; H = L.H
Z = np.load(L.HERE + "logs/reg_arms.npz"); NAMES = sorted({k[:-3] for k in Z.files}); MUS = {m: (Z[m + "__V"], Z[m + "__F"]) for m in NAMES}
allb = [L.Bone(o) for o in ob if o.type == "MESH" and not o.name.startswith(("M_", "Proxy_")) and len(o.data.vertices) > 100 and o.users_collection and "Muscle" not in o.users_collection[0].name]
# the bone list build_arms used (right side)
import re
src = open(L.HERE + "scripts/build_arms.py").read()
HANDS = re.findall(r'"(\w+)": "FJ\d+"', src.split("HANDFJ = ")[1].split("CARPAL")[0])
BN = (["Humerus_R", "Ulna_R", "Radius_R", "Scapula_R", "Clavicle_R", "Manubrium", "SternumBody", "Xiphoid"] + ["Rib%d_R" % i for i in range(1, 13)] + ["CC%d_R" % i for i in range(1, 8)] + ["CC8_10_R"] +
      ["C%d" % i for i in range(1, 8)] + ["T%d" % i for i in range(1, 13)] + ["Hand_%s_R" % h for h in HANDS] + ["Occipital", "Temporal_R"])
BOBJ = [ob[n] for n in BN if n in ob]
for m in ("PectoralisMajorSternocostal", "FlexorDigitorumProfundus", "ExtensorDigitorum"):
    V, F = MUS[m]; P, T = L.mesh_world_mm(ob["M_%s_R" % m]); t = BVHTree.FromPolygons(P.tolist(), T.tolist())
    d = np.array([t.find_nearest(Vector(p), 200)[3] for p in V]); k = np.nonzero(d > 2)[0]
    sd = L.sd_all(V[k], allb, 30.0)[0]; Q = V[k][sd > 0.6]
    # step inward 0.4 mm so the sample is inside the source muscle
    tr = BVHTree.FromPolygons(V.tolist(), F.tolist()); Qi = np.array([np.array(c) - np.array(n) * 0.4 for c, n, _, _ in (tr.find_nearest(Vector(q)) for q in Q)])
    pad = 6.0; lo = np.floor((V.min(0) - pad) / H); hi = np.ceil((V.max(0) + pad) / H); shape = tuple((hi - lo + 1).astype(int))
    ijk = np.round(Qi / H - lo).astype(int); at = lambda a: a[ijk[:, 0], ijk[:, 1], ijk[:, 2]]
    dm = at(L.dense(L.level_set(V, F, 24.0), lo, shape)); cul = collections.Counter(); vals = collections.defaultdict(list)
    for o in BOBJ:
        W, Fb = L.mesh_world_mm(o)
        if np.any(W.max(0) < V.min(0) - pad) or np.any(W.min(0) > V.max(0) + pad): continue
        mg = L.small_margin if False else (0.25 if o.name.startswith(L.SMALL) else 0.5)
        term = mg - at(L.dense(L.level_set(W, Fb, 4.0), lo, shape)); hit = term >= 0
        if hit.any(): cul["bone:" + o.name] += int(hit.sum()); vals["bone:" + o.name] = np.round(np.percentile(term[hit], [50, 100]), 2).tolist()
    for m2, (V2, F2) in MUS.items():
        if m2 == m or np.any(V2.max(0) < V.min(0)) or np.any(V2.min(0) > V.max(0)): continue
        d2 = at(L.dense(L.level_set(V2, F2, 24.0), lo, shape)); term = (dm - d2) / 2 + 0.1; hit = term >= 0
        if hit.any(): cul["mus:" + m2] += int(hit.sum()); vals["mus:" + m2] = [np.round(np.percentile(d2[hit], [0, 50]), 2).tolist()]
    print(m, "points", len(Qi), "dm p50 %.2f" % np.median(dm), "removed by:", cul.most_common(6), {k_: vals[k_] for k_, _ in cul.most_common(6)}, flush=True)
