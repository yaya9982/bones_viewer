"""read-only (no save): mirror the RIGHT muscle mesh + its weights to the left and drive it with ArmRig_L.
If its posed volume matches the right one, the L/R asymmetry comes from the left build's own mesh/weights, not from the negative-scale rig."""
import bpy, sys, numpy as np
sys.path.insert(0, "C:/Users/USER/Desktop/coding/claude_code_project/blender/testing_25_11_2026_10_muscles/scripts")
import mlib as L
from mathutils import Matrix
ob = bpy.data.objects
for t in ("arm_controls_ui.py", "hand_controls_R.py", "hand_controls_L.py"): exec(bpy.data.texts[t].as_string(), {"__name__": "ui"})
C = bpy.context.scene.arm_ctl; MIR = Matrix(L.rig_mirror("ArmRig_R", "ArmRig_L").tolist())
def vox(o):
    dg = bpy.context.evaluated_depsgraph_get(); e = o.evaluated_get(dg); m = e.to_mesh()
    V = np.array([v.co for v in m.vertices]) * 1000; F = np.array([p.vertices[:] for p in m.polygons]); e.to_mesh_clear()
    M = np.array(o.matrix_world); V = V @ M[:3, :3].T + M[:3, 3] * 1000
    g = L.level_set(V, F, 3.0); lo = np.floor(V.min(0) / L.H) - 4; hi = np.ceil(V.max(0) / L.H) + 4
    a = L.dense(g, lo, tuple((hi - lo + 1).astype(int))); return float((a < 0).sum() * L.H ** 3 / 1000)
tests = {}
for m in ("TricepsMedialHead", "FlexorCarpiRadialis", "PronatorTeresHumeralHead", "Brachialis"):
    oR = ob["M_%s_R" % m]; me = oR.data.copy(); me.transform(MIR @ oR.matrix_world); me.flip_normals()
    o = bpy.data.objects.new("TEST_" + m, me); bpy.context.scene.collection.objects.link(o)
    for g in oR.vertex_groups: o.vertex_groups.new(name=g.name)
    for md in oR.modifiers:
        if md.type == "ARMATURE":
            a = o.modifiers.new(md.name, "ARMATURE"); a.object = ob[md.object.name.replace("_R", "_L")]; a.use_deform_preserve_volume = md.use_deform_preserve_volume
    tests[m] = o
for e in (0, 90, 142):
    for s in "RL": setattr(C, "elbow_" + s, e)
    bpy.context.view_layer.update()
    for m, o in tests.items():
        r = ob["M_%s_R" % m]; l = ob["M_%s_L" % m]
        for md in list(r.modifiers) + list(l.modifiers): md.show_viewport = md.type == "ARMATURE"
        bpy.context.view_layer.update()
        print("elbow", e, m, "R %.2f | L(own build) %.2f | mirrored-R-on-ArmRig_L %.2f" % (vox(r), vox(l), vox(o)), flush=True)
        for md in list(r.modifiers) + list(l.modifiers): md.show_viewport = True
