"""read-only: where did the source vertices that are >2 mm from the final mesh go? inside bone (intended cut), inside another muscle (bisector), or neither (loss)."""
import bpy, sys, json, numpy as np
sys.path.insert(0, "C:/Users/USER/Desktop/coding/claude_code_project/blender/testing_25_11_2026_10_muscles/scripts")
import mlib as L
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ob = bpy.data.objects; L.rest_all()
Z = np.load(L.HERE + "logs/reg_arms.npz"); NAMES = sorted({k[:-3] for k in Z.files})
src = {m: (Z[m + "__V"], Z[m + "__F"]) for m in NAMES}; tree = {m: BVHTree.FromPolygons(v.tolist(), f.tolist()) for m, (v, f) in src.items()}
def inside(t, P):
    out = []; d = Vector((0.5773, 0.5774, 0.5774))
    for p in P:
        q = Vector(p); k = 0
        for _ in range(80):
            h = t.ray_cast(q, d)
            if h[0] is None: break
            k += 1; q = h[0] + d * 1e-4
        out.append(k % 2 == 1)
    return np.array(out)
bones = [L.Bone(o) for o in ob if o.type == "MESH" and o.name.endswith("_R") and o.name.split("_")[0] in ("Humerus", "Ulna", "Radius", "Scapula", "Clavicle", "Hand") or o.name.startswith(("Rib", "CC")) and o.name.endswith("_R") or o.name in ("Manubrium", "SternumBody")]
bones = [b for b in bones if b.n.endswith("_R") or b.n in ("Manubrium", "SternumBody")]
R = {}
for m in ("Lumbricals", "TricepsMedialHead", "PectoralisMajorSternocostal", "TeresMajor", "PectoralisMinor", "PectoralisMajorClavicular", "TeresMinor", "Subclavius",
          "FlexorCarpiUlnarisUlnarHead", "Subscapularis", "FlexorDigitorumSuperficialis", "Infraspinatus", "FlexorDigitorumProfundus", "FlexorPollicisLongus", "PalmarInterossei", "OpponensPollicis"):
    V, F = src[m]; P, T = L.mesh_world_mm(ob["M_%s_R" % m]); t = BVHTree.FromPolygons(P.tolist(), T.tolist())
    d = np.array([t.find_nearest(Vector(p), 200)[3] for p in V]); k = np.nonzero(d > 2)[0]; Q = V[k]
    sd = L.sd_all(Q, bones, 20.0)[0]; inb = sd < 0.6      # within margin of / inside a bone
    inm = np.zeros(len(Q), bool); who = {}
    for m2, t2 in tree.items():
        if m2 == m: continue
        h = inside(t2, Q[~inm]); idx = np.nonzero(~inm)[0][h]; inm[idx] = True
        if len(idx): who[m2] = int(len(idx))
    rest = ~inb & ~inm
    R[m] = dict(n_src=len(V), lost=len(k), in_bone=int(inb.sum()), in_other_muscle=int((inm & ~inb).sum()), unexplained=int(rest.sum()),
                unexplained_max_d=round(float(d[k][rest].max()), 2) if rest.any() else 0, top_other=sorted(who.items(), key=lambda x: -x[1])[:3])
    print(m, R[m], flush=True)
json.dump(R, open(L.HERE + "factcheck/arms_c/lost.json", "w"), indent=1)
