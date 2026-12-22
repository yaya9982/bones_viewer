import bpy, sys, numpy as np
sys.path.insert(0, "C:/Users/USER/Desktop/coding/claude_code_project/blender/testing_25_11_2026_10_muscles/scripts")
import mlib as L
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ob = bpy.data.objects; L.rest_all()
Z = np.load(L.HERE + "logs/reg_arms.npz")
allb = [L.Bone(o) for o in ob if o.type == "MESH" and not o.name.startswith(("M_", "Proxy_")) and len(o.data.vertices) > 100 and o.users_collection and "Muscle" not in o.users_collection[0].name]
for m in ("PectoralisMajorSternocostal", "FlexorDigitorumProfundus", "Lumbricals"):
    V, F = Z[m + "__V"], Z[m + "__F"]; P, T = L.mesh_world_mm(ob["M_%s_R" % m]); t = BVHTree.FromPolygons(P.tolist(), T.tolist())
    d = np.array([t.find_nearest(Vector(p), 200)[3] for p in V]); k = np.nonzero(d > 2)[0]; Q = V[k]
    sd, arg, _, _ = L.sd_all(Q, allb, 30.0)
    far = sd > 0.6
    import collections
    print(m, "lost", len(k), "nearest bone (all objects) for those >0.6mm from any bone:", collections.Counter(arg[far]).most_common(5),
          "sd range", np.round(np.percentile(sd[far], [5, 50, 95]), 1) if far.any() else None, "dist-to-final p50/max", np.round([np.median(d[k][far]), d[k][far].max()], 1) if far.any() else None)
    print("  in-bone by bone:", collections.Counter(arg[~far]).most_common(6))
