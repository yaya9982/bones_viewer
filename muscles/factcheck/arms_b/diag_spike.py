import bpy, numpy as np
ob = bpy.data.objects; sc = bpy.context.scene
for t in ("arm_controls_ui.py", "hand_controls_R.py", "hand_controls_L.py"): exec(bpy.data.texts[t].as_string(), {"__name__": "ui"})
bpy.context.view_layer.update()
def evv(o):
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); m = e.to_mesh(); V = np.empty(len(m.vertices) * 3); m.vertices.foreach_get("co", V); e.to_mesh_clear(); return V.reshape(-1, 3)
for n in ("M_PectoralisMajorSternocostal_L", "M_PectoralisMajorAbdominal_L", "M_SerratusAnterior_L", "M_Infraspinatus_R", "M_PectoralisMajorSternocostal_R"):
    o = ob[n]; B = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get("co", B); B = B.reshape(-1, 3)
    for m in o.modifiers:
        if m.type == "SHRINKWRAP": m.show_viewport = False
    bpy.context.view_layer.update(); A = evv(o); M3 = np.array(o.matrix_world)[:3, :3]
    sw = [m for m in o.modifiers if m.type == "SHRINKWRAP"]; full = None
    for m in sw: m.show_viewport = True
    bpy.context.view_layer.update(); full = evv(o); d = np.linalg.norm((full - A) @ M3.T, axis=1) * 1000
    i = int(d.argmax()); big = int((d > 3).sum())
    culprit = []
    for m in sw:
        for m2 in sw: m2.show_viewport = (m2 == m)
        bpy.context.view_layer.update(); dd = np.linalg.norm((evv(o)[i] - A[i]) @ M3.T) * 1000
        if dd > 3: culprit.append((m.name, round(float(dd), 1)))
    for m in sw: m.show_viewport = True
    print(n, "shrinkwrap shift max %.1f mm, verts >3mm: %d of %d, worst vert %d, culprits %s, sw targets %d" % (d.max(), big, len(d), i, culprit, len(sw)))
