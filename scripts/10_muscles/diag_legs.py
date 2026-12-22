"""Leg volume collapse: LBS/DQS x shrinkwrap on/off for the worst muscles in the worst poses (right leg); also weight spread per group."""
import bpy, sys, os, json, numpy as np
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__))]
import mlib as L
dg = lambda: bpy.context.evaluated_depsgraph_get()
def ev(o):
    e = o.evaluated_get(dg()); m = e.to_mesh(); V = np.empty(len(m.vertices) * 3); m.vertices.foreach_get("co", V)
    F = np.array([tuple(p.vertices) for p in m.polygons]); e.to_mesh_clear(); return V.reshape(-1, 3) * 1000, F
exec(bpy.data.texts["leg_controls_ui.py"].as_string(), {"__name__": "ui"}); C = bpy.context.scene.leg_ctl
M = [bpy.data.objects["M_%s_R" % n] for n in ("Semitendinosus", "BicepsFemorisLongHead", "GastrocnemiusMedialHead", "AdductorLongus", "QuadratusFemoris", "Gracilis", "RectusFemoris")]
for o in M:
    w = {}
    for v in o.data.vertices:
        for g in v.groups: w[o.vertex_groups[g.group].name] = w.get(o.vertex_groups[g.group].name, 0) + g.weight
    print(o.name, {k: round(x / len(o.data.vertices), 2) for k, x in w.items() if x > 0.01 * len(o.data.vertices)}, [(m.type, m.name) for m in o.modifiers], flush=True)
POSES = {"zero": {}, "knee90": dict(knee=90), "hipf110_knee135": dict(hipf=110, knee=135), "hipf90": dict(hipf=90)}
def setp(p):
    for k in ("hipf", "hipa", "hipt", "knee", "ank", "sub", "toe"): setattr(C, k + "_R", p.get(k, 0))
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
json.dump(out, open(L.HERE + "logs/diag_legs.json", "w"), indent=1)
