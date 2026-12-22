"""Which part of the stack changes muscle volume? LBS/DQS x shrinkwrap on/off, a few bad poses, a few muscles (right arm)."""
import bpy, sys, os, json, numpy as np
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__))]
import mlib as L
dg = lambda: bpy.context.evaluated_depsgraph_get()
def ev(o):
    e = o.evaluated_get(dg()); m = e.to_mesh(); V = np.empty(len(m.vertices) * 3); m.vertices.foreach_get("co", V)
    F = np.array([tuple(p.vertices) for p in m.polygons]); e.to_mesh_clear(); return V.reshape(-1, 3) * 1000, F
for t in ("arm_controls_ui.py", "hand_controls_R.py"): exec(bpy.data.texts[t].as_string(), {"__name__": "ui"})
C = bpy.context.scene.arm_ctl
M = [bpy.data.objects["M_%s_R" % n] for n in ("TricepsLongHead", "BicepsShortHead", "ExtensorDigitorum", "FlexorCarpiRadialis", "PronatorTeresHumeralHead", "DeltoidSpinal")]
POSES = {"zero": {}, "side100_elbow90": dict(side=100, elbow=90), "fwd110_elbow142": dict(fwd=110, elbow=142), "palm140_elbow90": dict(elbow=90, palm=140)}
def setp(p):
    for k in ("fwd", "side", "twist", "elbow", "palm"): setattr(C, k + "_R", p.get(k, 0))
    bpy.context.view_layer.update()
out = {}
for dqs in (False, True):
    for sw in (False, True):
        for o in M:
            for md in o.modifiers:
                if md.type == "ARMATURE": md.use_deform_preserve_volume = dqs
                if md.type == "SHRINKWRAP": md.show_viewport = sw
        setp({}); base = {o.name: abs(L.tri_vol(*ev(o))) for o in M}
        for pn, p in POSES.items():
            setp(p); r = {o.name[2:-2]: round(abs(L.tri_vol(*ev(o))) / base[o.name], 2) for o in M}
            out["%s%s %s" % ("DQS" if dqs else "LBS", "+SW" if sw else "", pn)] = r; print("%s%s %-18s" % ("DQS" if dqs else "LBS", "+SW" if sw else "   ", pn), r, flush=True)
o = M[0]; print("triceps modifiers", [(m.type, m.name) for m in o.modifiers], "groups", [g.name for g in o.vertex_groups])
json.dump(out, open(L.HERE + "logs/diag_deform.json", "w"), indent=1)
