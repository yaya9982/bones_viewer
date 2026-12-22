"""Neck muscles that do not follow the jaw (deny list in build_trunk) get a Shrinkwrap against the mandible: opening the mouth 34 deg
swung the mandible 4-5 mm into omohyoid/sternohyoid/thyrohyoid/SCM (test_trunk v2, 873 verts). Rerun-safe. Saves the main file."""
import bpy, sys, os, time, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mlib as L
L.LOGF = open(L.HERE + "logs/fix_jaw.txt", "w"); ob = bpy.data.objects; T0 = time.time(); dg = bpy.context.evaluated_depsgraph_get
exec(bpy.data.texts["head_controls_ui.py"].as_string(), {"__name__": "ui"}); C = bpy.context.scene.head_ctl
MUS = sorted([o for c in ("Muscles_Trunk_R", "Muscles_Trunk_L", "Muscles_Trunk_Mid") for o in bpy.data.collections[c].objects], key=lambda o: o.name)
for o in MUS:                                                       # rerun-safe
    for m in [m for m in o.modifiers if m.name.startswith("SWJ_") or m.name == "SW_Mandible"]: o.modifiers.remove(m)
    for g in [g for g in o.vertex_groups if g.name.startswith("SWj_")]: o.vertex_groups.remove(g)
def ev(o):
    m = o.evaluated_get(dg()).to_mesh(); V = np.empty(len(m.vertices) * 3); m.vertices.foreach_get("co", V)
    V = V.reshape(-1, 3) @ np.array(o.matrix_world)[:3, :3].T * 1000 + np.array(o.matrix_world)[:3, 3] * 1000; o.evaluated_get(dg()).to_mesh_clear(); return V
# the mandible mesh has hollow tooth sockets: lower-teeth roots are colliders too (v3: SCM 295 verts in Tooth_32-37)
JAW = ["Mandible"] + sorted(x.name for x in ob if x.type == "MESH" and x.name.startswith(("Tooth_3", "Tooth_4")))
BB = {n: L.Bone(ob[n]) for n in JAW}; hit = {}
for pv in [dict(jaw=j, nod=n, turn=t) for j in (17, 34) for n in (-4.5, 0, 9) for t in (-38, 0, 38)]:   # full grid (more1: SCM_R at jaw34 turn-38)
    for k, v in pv.items(): setattr(C, k, v)
    bpy.context.view_layer.update()
    for b in BB.values(): b.update()
    for o in MUS:
        V = ev(o)
        for bn, b in BB.items():
            sd = np.nan_to_num(b.query(V, 10.0)[0], nan=99); c = np.nonzero(sd < 0)[0]
            if len(c) and (n := int(b.parity_inside(V[c]).sum())): hit[(o.name, bn)] = max(hit.get((o.name, bn), 0), n)
for k in ("jaw", "nod", "turn"): setattr(C, k, 0)
bpy.context.view_layer.update()
for b in BB.values(): b.update()
for (n, bn) in sorted(hit, key=lambda k: JAW.index(k[1])):          # mandible first, then teeth
    o = ob[n]; V = ev(o); D = np.nan_to_num(np.abs(BB[bn].query(V, 80.0)[0]), nan=99); P = L.proxy(ob[bn], bpy.data.collections["MuscleProxies"]); P.hide_set(True)
    g = o.vertex_groups.new(name="SWj_" + bn); g.add([int(i) for i in np.nonzero(D < 60.0)[0]], 1.0, "REPLACE")
    sw = o.modifiers.new("SWJ_" + bn, "SHRINKWRAP"); sw.target = P; sw.wrap_method = "NEAREST_SURFACEPOINT"; sw.wrap_mode = "OUTSIDE"; sw.offset = 0.0005
    sw.vertex_group = g.name
L.log("jaw shrinkwraps added", len(hit), sorted(hit.items(), key=lambda x: -x[1]))
bpy.ops.wm.save_as_mainfile(filepath=L.HERE + "human_skeleton_muscles.blend", compress=True); L.log("saved DONE %.0fs" % (time.time() - T0))
