"""read-only: why does the LEFT pronator teres (humeral head) collapse at elbow 142 while the right does not?"""
import bpy, sys, numpy as np
sys.path.insert(0, "C:/Users/USER/Desktop/coding/claude_code_project/blender/testing_25_11_2026_10_muscles/scripts")
import mlib as L
ob = bpy.data.objects
for t in ("arm_controls_ui.py", "hand_controls_R.py", "hand_controls_L.py"): exec(bpy.data.texts[t].as_string(), {"__name__": "ui"})
C = bpy.context.scene.arm_ctl
def vol(o):
    dg = bpy.context.evaluated_depsgraph_get(); e = o.evaluated_get(dg); m = e.to_mesh()
    V = np.array([v.co for v in m.vertices]) * 1000; F = np.array([p.vertices[:] for p in m.polygons]); e.to_mesh_clear(); return abs(L.tri_vol(V, F)) / 1000
M = ["PronatorTeresHumeralHead", "PronatorTeresUlnarHead", "Brachialis", "TricepsMedialHead", "FlexorCarpiRadialis"]
for e in (0, 90, 142):
    for s in "RL": setattr(C, "elbow_" + s, e)
    bpy.context.view_layer.update()
    for m in M:
        r = []
        for s in "RL":
            o = ob["M_%s_%s" % (m, s)]; full = vol(o)
            for md in o.modifiers:
                if md.type == "SHRINKWRAP": md.show_viewport = False
            bpy.context.view_layer.update(); nosw = vol(o)
            for md in o.modifiers: md.show_viewport = True
            r.append("%s full %.2f noSW %.2f" % (s, full, nosw))
        print("elbow", e, m, " | ".join(r), flush=True)
o = ob["M_PronatorTeresHumeralHead_L"]
print("L mods", [(md.name, md.type, getattr(md, "target", None) and md.target.name, getattr(md, "offset", None)) for md in o.modifiers])
o = ob["M_PronatorTeresHumeralHead_R"]
print("R mods", [(md.name, md.type, getattr(md, "target", None) and md.target.name, getattr(md, "offset", None)) for md in o.modifiers])
for s in "RL":
    p = ob.get("Proxy_Humerus_" + s); b = ob["Humerus_" + s]
    if p:
        Wp, Fp = L.mesh_world_mm(p); Wb, Fb = L.mesh_world_mm(b)
        print(s, "proxy det", round(p.matrix_world.determinant(), 3), "bone det", round(b.matrix_world.determinant(), 3), "proxy vol", round(L.tri_vol(Wp, Fp) / 1000, 1), "bone vol", round(L.tri_vol(Wb, Fb) / 1000, 1))
