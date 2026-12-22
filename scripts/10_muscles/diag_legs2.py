"""Leg weight variants: A current | B pin only at the muscle ENDS (15% of length) | C as B with 1000 iterations | D as C + DQS off.
Volume ratio and vertices > 0.2 mm inside bone, right leg, 4 poses."""
import bpy, sys, os, json, numpy as np
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__))]
import mlib as L
ob = bpy.data.objects; dg = lambda: bpy.context.evaluated_depsgraph_get()
def ev(o):
    e = o.evaluated_get(dg()); m = e.to_mesh(); V = np.empty(len(m.vertices) * 3); m.vertices.foreach_get("co", V)
    F = np.array([tuple(p.vertices) for p in m.polygons]); e.to_mesh_clear(); return V.reshape(-1, 3) * 1000, F
exec(bpy.data.texts["leg_controls_ui.py"].as_string(), {"__name__": "ui"}); C = bpy.context.scene.leg_ctl
def setp(p):
    for k in ("hipf", "hipa", "hipt", "knee", "ank", "sub", "toe"): setattr(C, k + "_R", p.get(k, 0))
    bpy.context.view_layer.update()
setp({})
NAMES = ("Semitendinosus", "BicepsFemorisLongHead", "GastrocnemiusMedialHead", "AdductorLongus", "QuadratusFemoris", "Gracilis", "RectusFemoris", "Sartorius", "VastusLateralis")
M = [ob["M_%s_R" % n] for n in NAMES]
BN = [n for n in ("HipBone_R", "Femur_R", "Tibia_R", "Fibula_R", "Patella_R", "Sacrum", "Coccyx", "PubicSymphysis", "L5") if n in ob]
BON = {n: L.Bone(ob[n]) for n in BN}; rig = ob["LegRig_R"]
POSES = {"knee90": dict(knee=90), "hipf110_knee135": dict(hipf=110, knee=135), "hipf90": dict(hipf=90), "squat": dict(hipf=100, knee=130, ank=15)}
ORIG = {}
for o in M:
    n = len(o.data.vertices); ORIG[o.name] = {g.name: np.zeros(n) for g in o.vertex_groups}
    for v in o.data.vertices:
        for ge in v.groups: ORIG[o.name][o.vertex_groups[ge.group].name][v.index] = ge.weight
def weights(o, ends=0.15, it=300, conf=None, tau=8.0):
    P, F = L.mesh_world_mm(o); dm = {k: float(np.nanmin(np.nan_to_num(np.abs(b.query(P, 20.0)[0]), nan=99))) for k, b in BON.items()}; near = [BON[k] for k in BON if dm[k] < 20]
    D = np.vstack([np.where(np.isnan(d := b.query(P, 60.0)[0]), 60.0, np.maximum(d, 0)) for b in near])
    W = np.exp(-(D - D.min(0)) / tau); W /= W.sum(0)
    c = P - P.mean(0); ax = np.linalg.svd(c, full_matrices=False)[2][0]; t = c @ ax; t = (t - t.min()) / (t.max() - t.min())
    pin = (D.min(0) < 1.5) & ((t < ends) | (t > 1 - ends))
    if conf is not None: pin = (D.min(0) < 1.5) | (W.max(0) > conf)
    W = L.diffuse(W, F, pin, it); G = {}
    for b, w in zip(near, W):
        g = b.o.parent_bone if b.o.parent == rig else "Static"; G[g] = G.get(g, 0) + w
    return G
def write(o, W):
    for g in list(o.vertex_groups): g.remove(list(range(len(o.data.vertices))))
    for g, w in W.items():
        vg = o.vertex_groups.get(g) or o.vertex_groups.new(name=g)
        for i in np.nonzero(w > 1e-3)[0]: vg.add([int(i)], float(w[i]), "REPLACE")
VAR = {"F_conf90": dict(conf=0.9), "G_conf97": dict(conf=0.97), "H_conf90_tau15": dict(conf=0.9, tau=15.0)}
out = {}
for var, kw in VAR.items():
    for o in M: write(o, ORIG[o.name] if kw is None else weights(o, **kw))
    setp({}); base = {o.name: abs(L.tri_vol(*ev(o))) for o in M}
    for pn, p in POSES.items():
        setp(p)
        for b in BON.values(): b.update()
        r = {}
        for o in M:
            V, F = ev(o); sd = L.sd_all(V, list(BON.values()), 10.0)[0]; r[o.name[2:-2]] = (round(abs(L.tri_vol(V, F)) / base[o.name], 2), int((sd < -0.2).sum()))
        out[var + " " + pn] = r; print("%-16s %-16s" % (var, pn), r, flush=True)
    setp({})
    for b in BON.values(): b.update()
json.dump(out, open(L.HERE + "logs/diag_legs2.json", "w"), indent=1)
