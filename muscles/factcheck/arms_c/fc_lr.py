"""read-only: is the left-arm deformation the mirror of the right? bones vs muscles, DQS vs LBS."""
import bpy, sys, numpy as np
sys.path.insert(0, "C:/Users/USER/Desktop/coding/claude_code_project/blender/testing_25_11_2026_10_muscles/scripts")
import mlib as L
ob = bpy.data.objects
for t in ("arm_controls_ui.py", "hand_controls_R.py", "hand_controls_L.py"): exec(bpy.data.texts[t].as_string(), {"__name__": "ui"})
C = bpy.context.scene.arm_ctl
for s in "RL": print(s, "ArmRig det", round(ob["ArmRig_" + s].matrix_world.determinant(), 3), "HandRig det", round(ob["HandRig_" + s].matrix_world.determinant(), 3),
                     "muscle det", round(ob["M_Brachialis_" + s].matrix_world.determinant(), 3), "parent", ob["M_Brachialis_" + s].parent)
MIR = L.rig_mirror("ArmRig_R", "ArmRig_L")
def ev(o):
    dg = bpy.context.evaluated_depsgraph_get(); e = o.evaluated_get(dg); m = e.to_mesh()
    V = np.array([v.co for v in m.vertices]) * 1000; F = np.array([p.vertices[:] for p in m.polygons]); e.to_mesh_clear()
    M = np.array(o.matrix_world); return V @ M[:3, :3].T + M[:3, 3] * 1000, F
def mir(V): return (V / 1000) @ MIR[:3, :3].T * 1000 + MIR[:3, 3] * 1000
from mathutils.bvhtree import BVHTree
from mathutils import Vector
for e in (90,):
    for s in "RL": setattr(C, "elbow_" + s, e)
    bpy.context.view_layer.update()
    for b in ("Humerus", "Ulna", "Radius"):
        d = np.abs(np.array(ob[b + "_L"].matrix_world) - MIR @ np.array(ob[b + "_R"].matrix_world)).max()
        print("elbow", e, b, "L vs mirror(R) world matrix max diff", round(float(d), 5))
    for m in ("Brachialis", "FlexorCarpiRadialis", "TricepsMedialHead", "PronatorTeresHumeralHead"):
        for dq in (True, False):
            for s in "RL":
                for md in ob["M_%s_%s" % (m, s)].modifiers:
                    if md.type == "ARMATURE": md.use_deform_preserve_volume = dq
            bpy.context.view_layer.update()
            VR, FR = ev(ob["M_%s_R" % m]); VL, FL = ev(ob["M_%s_L" % m]); t = BVHTree.FromPolygons(mir(VR).tolist(), FR.tolist())
            d = np.array([t.find_nearest(Vector(p), 100)[3] for p in VL])
            print(m, "DQS" if dq else "LBS", "vol R %.2f L %.2f" % (abs(L.tri_vol(VR, FR)) / 1000, abs(L.tri_vol(VL, FL)) / 1000), "L to mirror(R) p50 %.2f max %.2f mm" % (np.median(d), d.max()), flush=True)
        for s in "RL":
            for md in ob["M_%s_%s" % (m, s)].modifiers:
                if md.type == "ARMATURE": md.use_deform_preserve_volume = True
