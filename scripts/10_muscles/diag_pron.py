import bpy, sys, os, numpy as np
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__))]
import mlib as L
ob = bpy.data.objects; dg = lambda: bpy.context.evaluated_depsgraph_get()
for t in ("arm_controls_ui.py", "hand_controls_R.py"): exec(bpy.data.texts[t].as_string(), {"__name__": "ui"})
C = bpy.context.scene.arm_ctl
BON = [L.Bone(ob[n]) for n in ("Humerus_R", "Ulna_R", "Radius_R")] + [L.Bone(o) for o in ob if o.name.startswith("Hand_") and o.name.endswith("_R")]
for k in ("fwd", "side", "twist", "elbow", "palm"): setattr(C, k + "_R", 0)
C.elbow_R = 90; C.palm_R = 140; bpy.context.view_layer.update()
for b in BON: b.update()
for n in ("Brachioradialis", "FlexorCarpiRadialis", "PronatorQuadratus"):
    o = ob["M_%s_R" % n]; e = o.evaluated_get(dg()); m = e.to_mesh(); V = np.array([v.co for v in m.vertices]) * 1000; e.to_mesh_clear()
    sd, arg, _, _ = L.sd_all(V, BON, 15.0); k = sd < -0.2
    print(n, "inside", int(k.sum()), {b: int((arg[k] == b).sum()) for b in set(arg[k])}, "mods", [(md.type, getattr(md, "target", None) and md.target.name) for md in o.modifiers], flush=True)
