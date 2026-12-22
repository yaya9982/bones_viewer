"""read-only: are the unexplained lost parts lost already in the muscle's own 0.5 mm level set (thin sheets / sign failure)?"""
import bpy, sys, numpy as np
sys.path.insert(0, "C:/Users/USER/Desktop/coding/claude_code_project/blender/testing_25_11_2026_10_muscles/scripts")
import mlib as L
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ob = bpy.data.objects
Z = np.load(L.HERE + "logs/reg_arms.npz")
allb = [L.Bone(o) for o in ob if o.type == "MESH" and not o.name.startswith(("M_", "Proxy_")) and len(o.data.vertices) > 100 and o.users_collection and "Muscle" not in o.users_collection[0].name]
for m in ("PectoralisMajorSternocostal", "FlexorDigitorumProfundus", "Lumbricals", "FlexorDigitorumSuperficialis"):
    V, F = Z[m + "__V"], Z[m + "__F"]; P, T = L.mesh_world_mm(ob["M_%s_R" % m]); t = BVHTree.FromPolygons(P.tolist(), T.tolist())
    d = np.array([t.find_nearest(Vector(p), 200)[3] for p in V]); k = np.nonzero(d > 2)[0]
    sd = L.sd_all(V[k], allb, 30.0)[0]; Q = V[k][sd > 0.6]
    g = L.level_set(V, F, 24.0); lo = np.floor((V.min(0) - 6) / L.H); hi = np.ceil((V.max(0) + 6) / L.H)
    a = L.dense(g, lo, tuple((hi - lo + 1).astype(int)))
    ijk = np.round(Q / L.H - lo).astype(int); r = 2; neg = []
    for i, j, kk in ijk: neg.append((a[i - r:i + r + 1, j - r:j + r + 1, kk - r:kk + r + 1] < 0).any())
    neg = np.array(neg)
    # thickness at those points: ray from point along inward normal (to nearest other side)
    src = BVHTree.FromPolygons(V.tolist(), F.tolist()); th = []
    for q in Q:
        c, n, _, _ = src.find_nearest(Vector(q)); h = src.ray_cast(Vector(q) - n * 0.01, -n, 50)
        th.append(h[3] if h[0] is not None else np.nan)
    th = np.array(th)
    print(m, "unexplained lost", len(Q), "of which NO interior voxel within 1 mm in the muscle's OWN level set:", int((~neg).sum()),
          "| local thickness p10/p50/p90 mm", np.round(np.nanpercentile(th, [10, 50, 90]), 2) if len(Q) else None, flush=True)
