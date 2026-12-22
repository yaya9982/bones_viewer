"""Weight variants on 6 problem muscles (right arm): volume ratio + vertices inside bone at 4 poses.
A base: softmin tau 8 mm (current) | B diffused: Laplacian diffusion of A over the mesh, vertices within PIN mm of a bone pinned
C: B + Corrective Smooth | D: B with DQS. Prints a table; writes logs/diag_weights.json."""
import bpy, sys, os, json, numpy as np
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__))]
import mlib as L
ob = bpy.data.objects; dg = lambda: bpy.context.evaluated_depsgraph_get()
def ev(o):
    e = o.evaluated_get(dg()); m = e.to_mesh(); V = np.empty(len(m.vertices) * 3); m.vertices.foreach_get("co", V)
    F = np.array([tuple(p.vertices) for p in m.polygons]); e.to_mesh_clear(); return V.reshape(-1, 3) * 1000, F
for t in ("arm_controls_ui.py", "hand_controls_R.py"): exec(bpy.data.texts[t].as_string(), {"__name__": "ui"})
C = bpy.context.scene.arm_ctl
NAMES = ("TricepsLongHead", "BicepsShortHead", "ExtensorDigitorum", "FlexorCarpiRadialis", "PronatorTeresHumeralHead", "DeltoidSpinal", "Brachialis", "Supinator")
M = [ob["M_%s_R" % n] for n in NAMES]
BON = [L.Bone(ob[n]) for n in ("Humerus_R", "Ulna_R", "Radius_R", "Scapula_R", "Clavicle_R")] + [L.Bone(o) for o in ob if o.name.startswith("Hand_") and o.name.endswith("_R")]
POSES = {"side100_elbow90": dict(side=100, elbow=90), "fwd110_elbow142": dict(fwd=110, elbow=142), "palm140_elbow90": dict(elbow=90, palm=140), "elbow142": dict(elbow=142)}
def setp(p):
    for k in ("fwd", "side", "twist", "elbow", "palm"): setattr(C, k + "_R", p.get(k, 0))
    bpy.context.view_layer.update()
setp({})
ORIG = {}
for o in M:
    n = len(o.data.vertices); ORIG[o.name] = {g.name: np.zeros(n) for g in o.vertex_groups}
    for v in o.data.vertices:
        for ge in v.groups: ORIG[o.name][o.vertex_groups[ge.group].name][v.index] = ge.weight
def write(o, W):
    for g, w in W.items():
        vg = o.vertex_groups[g]; vg.remove(list(range(len(w))))
        k = np.nonzero(w > 1e-3)[0]
        for i in k: vg.add([int(i)], float(w[i]), "REPLACE")
def diffuse(o, W, pin_mm=1.5, it=300):
    V, F = L.mesh_world_mm(o); E = np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]); E = np.vstack([E, E[:, ::-1]])
    deg = np.bincount(E[:, 0], minlength=len(V)).astype(float)
    sd = L.sd_all(V, BON, 10.0)[0]; pin = sd < pin_mm
    keys = list(W); A = np.vstack([W[k] for k in keys]).T; A0 = A.copy()
    for _ in range(it):
        S = np.zeros_like(A); np.add.at(S, E[:, 0], A[E[:, 1]]); A = np.where(pin[:, None], A0, S / np.maximum(deg, 1)[:, None])
    A /= A.sum(1, keepdims=True); return {k: A[:, i] for i, k in enumerate(keys)}, float(pin.mean())
def setmods(o, dqs, cs):
    for md in o.modifiers:
        if md.type == "ARMATURE": md.use_deform_preserve_volume = dqs
    c = o.modifiers.get("CS")
    if cs and not c:
        c = o.modifiers.new("CS", "CORRECTIVE_SMOOTH"); c.rest_source = "ORCO"; c.iterations = 10; c.smooth_type = "LENGTH_WEIGHTED"
        bpy.ops.object.select_all(action="DESELECT"); bpy.context.view_layer.objects.active = o
        while o.modifiers.find("CS") > 1: bpy.ops.object.modifier_move_up(modifier="CS")
    if c: c.show_viewport = cs
DIFF = {}
for o in M: DIFF[o.name], pf = diffuse(o, ORIG[o.name]); print(o.name, "pinned frac %.2f" % pf, flush=True)
out = {}
for var, (wts, dqs, cs) in {"F_base+CS": ("o", False, True), "G_base+DQS+CS": ("o", True, True), "C_diff+CS": ("d", False, True), "D_diff+DQS": ("d", True, False), "E_diff+DQS+CS": ("d", True, True)}.items():
    for o in M: write(o, ORIG[o.name] if wts == "o" else DIFF[o.name]); setmods(o, dqs, cs)
    setp({}); base = {o.name: abs(L.tri_vol(*ev(o))) for o in M}
    for pn, p in POSES.items():
        setp(p)
        for b in BON: b.update()
        r = {}
        for o in M:
            V, F = ev(o); sd = L.sd_all(V, BON, 10.0)[0]; r[o.name[2:-2]] = (round(abs(L.tri_vol(V, F)) / base[o.name], 2), int((sd < -0.2).sum()))
        out[var + " " + pn] = r; print("%-14s %-16s" % (var, pn), r, flush=True)
json.dump(out, open(L.HERE + "logs/diag_weights.json", "w"), indent=1)
