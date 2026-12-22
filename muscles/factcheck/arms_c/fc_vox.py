"""read-only: signed-volume vs voxel volume of posed muscles, L vs R (is the test's volume metric reliable?)"""
import bpy, sys, numpy as np
sys.path.insert(0, "C:/Users/USER/Desktop/coding/claude_code_project/blender/testing_25_11_2026_10_muscles/scripts")
import mlib as L
from mathutils.bvhtree import BVHTree
ob = bpy.data.objects
for t in ("arm_controls_ui.py", "hand_controls_R.py", "hand_controls_L.py"): exec(bpy.data.texts[t].as_string(), {"__name__": "ui"})
C = bpy.context.scene.arm_ctl
def ev(o):
    dg = bpy.context.evaluated_depsgraph_get(); e = o.evaluated_get(dg); m = e.to_mesh()
    V = np.array([v.co for v in m.vertices]) * 1000; F = np.array([p.vertices[:] for p in m.polygons]); e.to_mesh_clear(); return V, F
def vox(V, F):
    g = L.level_set(V, F, 3.0); lo = np.floor(V.min(0) / L.H) - 4; hi = np.ceil(V.max(0) / L.H) + 4
    a = L.dense(g, lo, tuple((hi - lo + 1).astype(int))); return float((a < 0).sum() * L.H ** 3 / 1000)
def selfx(V, F):
    t = BVHTree.FromPolygons(V.tolist(), F.tolist()); return len(t.overlap(t))
for e in (0, 90, 142):
    for s in "RL": setattr(C, "elbow_" + s, e)
    bpy.context.view_layer.update()
    for m in ("PronatorTeresHumeralHead", "TricepsMedialHead", "FlexorCarpiRadialis", "Brachialis"):
        out = []
        for s in "RL":
            V, F = ev(ob["M_%s_%s" % (m, s)]); out.append("%s signed %.2f voxel %.2f selfx %d" % (s, abs(L.tri_vol(V, F)) / 1000, vox(V, F), selfx(V, F)))
        print("elbow", e, m, " | ".join(out), flush=True)
