"""read-only fact-check: final arm muscles vs registered BP3D source (logs/reg_arms.npz). Does not save."""
import bpy, sys, json, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0, "C:/Users/USER/Desktop/coding/claude_code_project/blender/testing_25_11_2026_10_muscles/scripts")
import mlib as L
OUT = L.HERE + "factcheck/arms_c/"
Z = np.load(L.HERE + "logs/reg_arms.npz"); NAMES = sorted({k[:-3] for k in Z.files})
ob = bpy.data.objects; R = {}
L.rest_all()
def base_mm(o): return L.mesh_world_mm(o)
def bvh(V, F): return BVHTree.FromPolygons(V.tolist(), F.tolist())
def dists(P, T):
    out = np.empty(len(P))
    for i, p in enumerate(P):
        c, n, _, d = T.find_nearest(Vector(p), 200.0); out[i] = d if c is not None else 200.0
    return out
def shells(F, nv):
    lab = np.arange(nv); a = np.r_[F[:, 0], F[:, 1]]; b = np.r_[F[:, 1], F[:, 2]]
    while True:
        m = np.minimum(lab[a], lab[b]); new = lab.copy(); np.minimum.at(new, a, m); np.minimum.at(new, b, m)
        for _ in range(4): new = new[new]
        if np.array_equal(new, lab): break
        lab = new
    return len(np.unique(lab[np.unique(F)]))
def boundary_edges(F):
    E = np.sort(np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1); u, c = np.unique(E, axis=0, return_counts=True); return int((c == 1).sum())
MIR = L.rig_mirror("ArmRig_R", "ArmRig_L")
for m in NAMES:
    V, F = Z[m + "__V"], Z[m + "__F"]
    for s in "RL":
        o = ob.get("M_%s_%s" % (m, s))
        if o is None: R["%s_%s" % (m, s)] = "MISSING"; continue
        Vs, Fs = (V, F) if s == "R" else ((V / 1000) @ MIR[:3, :3].T * 1000 + MIR[:3, 3] * 1000, F[:, ::-1])
        P, T = base_mm(o)
        d_sf = dists(Vs, bvh(P, T)); d_fs = dists(P, bvh(Vs, Fs))
        # principal-axis length (tendon loss shows as shorter extent)
        c = Vs.mean(0); ax = np.linalg.svd(Vs - c, full_matrices=False)[2][0]
        ls = np.ptp((Vs - c) @ ax); lf = np.ptp((P - c) @ ax)
        R["%s_%s" % (m, s)] = dict(vol_src=round(abs(L.tri_vol(Vs, Fs)) / 1000, 3), vol_fin=round(abs(L.tri_vol(P, T)) / 1000, 3),
            src_open_edges=boundary_edges(Fs), fin_open_edges=boundary_edges(T), src_shells=shells(Fs, len(Vs)), fin_shells=shells(T, len(P)),
            src_to_fin_p50=round(float(np.median(d_sf)), 2), src_to_fin_p95=round(float(np.percentile(d_sf, 95)), 2), src_to_fin_max=round(float(d_sf.max()), 2),
            frac_src_gt2mm=round(float((d_sf > 2).mean()), 4), fin_to_src_p95=round(float(np.percentile(d_fs, 95)), 2), fin_to_src_max=round(float(d_fs.max()), 2),
            len_src=round(float(ls), 1), len_fin=round(float(lf), 1))
        print(m, s, R["%s_%s" % (m, s)], flush=True)
json.dump(R, open(OUT + "fidelity.json", "w"), indent=1)

# rig checks: vertex-group name collisions between ArmRig and HandRig, weight sums, left/right weight asymmetry
W = {}
for s in "RL":
    A = {b.name for b in ob["ArmRig_" + s].data.bones}; H = {b.name for b in ob["HandRig_" + s].data.bones}
    W["collide_" + s] = sorted(A & H); W["armrig_bones_" + s] = sorted(A); W["handrig_bones_" + s] = sorted(H)
    W["handrig_parent_" + s] = [ob["HandRig_" + s].parent.name if ob["HandRig_" + s].parent else None, ob["HandRig_" + s].parent_bone]
    bad = {}
    for o in bpy.data.collections["Muscles_Arm_" + s].objects:
        mods = [(md.type, getattr(md, "object", None) and md.object.name, getattr(md, "use_deform_preserve_volume", None)) for md in o.modifiers if md.type == "ARMATURE"]
        n = len(o.data.vertices); sA = np.zeros(n); sH = np.zeros(n)
        for v in o.data.vertices:
            for g in v.groups:
                nm = o.vertex_groups[g.group].name
                if nm in A: sA[v.index] += g.weight
                if nm in H: sH[v.index] += g.weight
        has_child = any(md[1] == "HandRig_" + s for md in mods)
        r = dict(armA_min=round(float(sA.min()), 3), armA_max=round(float(sA.max()), 3), zeroA=int((sA < 1e-6).sum()))
        if has_child: r.update(handH_min=round(float(sH.min()), 3), handH_max=round(float(sH.max()), 3))
        r["mods"] = mods; r["groups"] = sorted(g.name for g in o.vertex_groups); bad[o.name] = r
    W["muscles_" + s] = bad
# left-right weight comparison per muscle: mean |w_L(mirror vertex) - w_R| via nearest vertex
for m in NAMES:
    oR, oL = ob.get("M_%s_R" % m), ob.get("M_%s_L" % m)
    if not (oR and oL): continue
    PR, _ = base_mm(oR); PL, _ = base_mm(oL); PLm = (PL / 1000 - MIR[:3, 3]) @ np.linalg.inv(MIR[:3, :3]).T * 1000
    from mathutils.kdtree import KDTree
    kd = KDTree(len(PR)); [kd.insert(Vector(p), i) for i, p in enumerate(PR)]; kd.balance()
    idx = np.array([kd.find(Vector(p))[1] for p in PLm])
    def wmat(o):
        names = sorted(g.name for g in o.vertex_groups); M = np.zeros((len(o.data.vertices), len(names)))
        for v in o.data.vertices:
            for g in v.groups: M[v.index, names.index(o.vertex_groups[g.group].name)] = g.weight
        return names, M
    nR, MR = wmat(oR); nL, ML = wmat(oL); allg = sorted(set(nR) | set(nL))
    def full(names, M): X = np.zeros((len(M), len(allg))); [X.__setitem__((slice(None), allg.index(n)), M[:, i]) for i, n in enumerate(names)]; return X
    D = np.abs(full(nL, ML) - full(nR, MR)[idx]).sum(1)
    W.setdefault("lr_weight_diff", {})[m] = dict(mean=round(float(D.mean()), 3), p95=round(float(np.percentile(D, 95)), 3), groups_R=nR, groups_L=nL)
json.dump(W, open(OUT + "rig.json", "w"), indent=1, default=str); print("DONE")
