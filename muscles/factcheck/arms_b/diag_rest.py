import bpy, numpy as np, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) + "/../../scripts"); import mlib as L
ob = bpy.data.objects; sc = bpy.context.scene
for t in ("arm_controls_ui.py", "hand_controls_R.py", "hand_controls_L.py"): exec(bpy.data.texts[t].as_string(), {"__name__": "ui"})
print("saved slider values:", {k: round(getattr(sc.arm_ctl, k), 2) for k in sc.arm_ctl.bl_rna.properties.keys() if k not in ("rna_type", "name")},
      {k: round(getattr(sc.hand_ctl_l, k), 2) for k in sc.hand_ctl_l.bl_rna.properties.keys() if k not in ("rna_type", "name")})
for pg in (sc.arm_ctl, sc.hand_ctl_r, sc.hand_ctl_l):
    for k in pg.bl_rna.properties.keys():
        if k not in ("rna_type", "name"): setattr(pg, k, 0.0)
bpy.context.view_layer.update()
for o in ob:
    if o.type == "ARMATURE":
        bad = [(pb.name, round(float(np.abs(np.array(pb.matrix_basis) - np.eye(4)).max()), 3)) for pb in o.pose.bones if np.abs(np.array(pb.matrix_basis) - np.eye(4)).max() > 1e-4]
        if bad: print("ARM", o.name, bad[:8])
dg = bpy.context.evaluated_depsgraph_get()
for s in "RL":
    res = []
    for o in bpy.data.collections["Muscles_Arm_" + s].objects:
        e = o.evaluated_get(dg); m = e.to_mesh(); V = np.empty(len(m.vertices) * 3); m.vertices.foreach_get("co", V); e.to_mesh_clear()
        B = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get("co", B)
        d = np.linalg.norm((V - B).reshape(-1, 3) @ np.array(o.matrix_world)[:3, :3].T, axis=1) * 1000
        res.append((round(float(d.max()), 2), round(float(np.percentile(d, 95)), 2), o.name))
    res.sort(reverse=True); print(s, "rest shift max/p95 mm top:", res[:8], " n>1mm:", sum(r[0] > 1 for r in res))
# with shrinkwrap off: is it skinning?
o = ob["M_PectoralisMajorSternocostal_L"]; print([(m.type, m.name, m.show_viewport) for m in o.modifiers], o.vertex_groups.keys())
for m in o.modifiers:
    if m.type == "SHRINKWRAP": m.show_viewport = False
bpy.context.view_layer.update(); e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); mm = e.to_mesh(); V = np.empty(len(mm.vertices) * 3); mm.vertices.foreach_get("co", V)
B = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get("co", B); print("PecSC_L no-shrinkwrap shift max mm", float(np.abs(V - B).max() * 1000))
