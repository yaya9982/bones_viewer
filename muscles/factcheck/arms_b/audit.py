"""Independent arm-muscle audit (read-only; never saves). blender -b --factory-startup <stage1.blend> --python audit.py
Inside-bone = 3-ray parity majority vote on EVERY muscle vertex in the bone's box (no nearest-normal prefilter), bones incl. vertebrae.
Writes audit.json + audit.txt next to this script."""
import bpy, sys, os, json, time, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
HERE = os.path.dirname(os.path.abspath(__file__)) + "/"
sys.path.insert(0, HERE + "../../scripts"); import mlib as L
OUT = open(HERE + "audit.txt", "w")
def log(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); OUT.write(s + "\n"); OUT.flush()
ob = bpy.data.objects; sc = bpy.context.scene; dg = lambda: bpy.context.evaluated_depsgraph_get()
for t in ("arm_controls_ui.py", "hand_controls_R.py", "hand_controls_L.py"): exec(bpy.data.texts[t].as_string(), {"__name__": "ui"})
C = sc.arm_ctl; HC = {"R": sc.hand_ctl_r, "L": sc.hand_ctl_l}
# EXP / GROUP / bone_obj from the project test (text before the first test section only)
src = open(HERE + "../../scripts/test_arms.py").read(); src = src[src.index("MUS = {"):src.index("# ---------- 1.")]
G = {"bpy": bpy, "ob": ob, "np": np}; exec(src, G); EXP, GROUP, bone_obj = G["EXP"], G["GROUP"], G["bone_obj"]

def ev(o):
    e = o.evaluated_get(dg()); m = e.to_mesh(); V = np.empty(len(m.vertices) * 3); m.vertices.foreach_get("co", V)
    F = np.array([tuple(p.vertices) for p in m.polygons]); e.to_mesh_clear(); M = np.array(o.matrix_world)
    return (V.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]) * 1000, F
def svol(V, F): return L.tri_vol(V, F)
def boundary_edges(F):
    E = np.sort(np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1); _, c = np.unique(E, axis=0, return_counts=True); return int((c == 1).sum()), int((c > 2).sum())

DIRS = [Vector(d).normalized() for d in ((0.5773, 0.5774, 0.5774), (-0.31, 0.83, -0.46), (0.12, -0.41, 0.90))]
def parity3(b, P):
    """majority of 3 ray directions, bone-local frame."""
    Lp = b.local(P); votes = np.zeros(len(P), int)
    for d in DIRS:
        for i, p in enumerate(Lp):
            q = Vector(p); k = 0
            for _ in range(80):
                h = b.bvh.ray_cast(q, d)
                if h[0] is None: break
                k += 1; q = h[0] + d * 1e-4
            votes[i] += k & 1
    return votes >= 2

def set_pose(arm, hand, sides="RL"):
    for s in "RL":
        for k in ("fwd", "side", "twist", "elbow", "palm"): setattr(C, k + "_" + s, arm.get(k, 0) if s in sides else 0)
        for k in ("curl_index", "curl_middle", "curl_ring", "curl_little", "spread", "thumb_curl", "thumb_opposition"): setattr(HC[s], k, hand.get(k, 0) if s in sides else 0)
    bpy.context.view_layer.update()

MUS = {s: sorted(bpy.data.collections["Muscles_Arm_" + s].objects, key=lambda o: o.name) for s in "RL"}
MID = [n for n in ("Manubrium", "SternumBody", "Xiphoid", "C1", "C2", "C3", "C4", "C5", "C6", "C7", "T1", "T2", "T3", "T4", "T5", "T6", "T7", "T8") if n in ob]
BON = {s: [o for o in ob if o.type == "MESH" and o.name.endswith("_" + s) and o.name.startswith(("Humerus", "Ulna", "Radius", "Scapula", "Clavicle", "Hand_", "Rib", "CC"))] + [ob[n] for n in MID] for s in "RL"}
THEIRS = {s: {o.name for o in BON[s] if not (o.name[:1] in "CT" and o.name[1:].isdigit())} for s in "RL"}  # test_arms set: no vertebrae
T0 = time.time(); BV = {}
for s in "RL":
    for o in BON[s]:
        if o.name not in BV: BV[o.name] = L.Bone(o); assert not o.modifiers, o.name
log("bones %d  built %.0fs" % (len(BV), time.time() - T0))
wt = {n: boundary_edges(b.F) for n, b in BV.items() if n.endswith("_R") or n in MID}
log("bone meshes with open/non-manifold edges (boundary, >2 faces):", {n: v for n, v in wt.items() if v != (0, 0)})

set_pose({}, {})
# rest-pose sanity: sliders 0 -> armature pose bones identity? evaluated rest vs base mesh
dev = max(float(np.abs(np.array(pb.matrix_basis) - np.eye(4)).max()) for o in ob if o.type == "ARMATURE" for pb in o.pose.bones)
REST = {o.name: ev(o) for s in "RL" for o in MUS[s]}
base_dev = {o.name: float(np.linalg.norm(REST[o.name][0] - L.mesh_world_mm(o)[0][:len(REST[o.name][0])], axis=1).max()) if len(o.data.vertices) == len(REST[o.name][0]) else -1 for s in "RL" for o in MUS[s]}
log("rest: max pose-bone dev %.2e; evaluated-vs-base vertex shift max %.3f mm (%s)" % (dev, max(base_dev.values()), max(base_dev, key=base_dev.get)))
open_m = {n: boundary_edges(F) for n, (V, F) in REST.items()}; log("muscles not closed 2-manifold:", {n: v for n, v in open_m.items() if v != (0, 0)})

# attachment vertex sets at rest: per expected end, vertices within 1.0 mm of the expected bone
ATT = {}
for s in "RL":
    for g, (ori, ins) in EXP.items():
        for end, bl in (("origin", ori), ("insertion", ins)):
            for p in GROUP.get(g, (g,)):
                mn = "M_%s_%s" % (p, s)
                if mn not in REST: continue
                for bn in bl:
                    bo = bone_obj(bn, s)
                    if bo is None or bo.name not in BV: continue
                    d = np.abs(np.nan_to_num(BV[bo.name].query(REST[mn][0], 3.0)[0], nan=99)); idx = np.nonzero(d < 1.0)[0]
                    if len(idx): ATT[(s, g, end, mn, bo.name)] = idx
log("attachment patches", len(ATT))

def selfx(V, F):
    t = BVHTree.FromPolygons(V.tolist(), F.tolist()); pr = t.overlap(t); n = 0
    for i, j in pr:
        if i < j and not (set(F[i]) & set(F[j])): n += 1
    return n
SX0 = {o.name: selfx(*REST[o.name]) for o in MUS["R"]}
log("rest self-intersecting face pairs (R):", sum(SX0.values()), sorted(SX0.items(), key=lambda x: -x[1])[:5])

def mm_overlap(X, side):
    """vertices of muscle A inside muscle B (2-ray parity both odd), any pair with overlapping boxes"""
    tot = {}; ms = MUS[side]; BB = {o.name: (X[o.name][0].min(0), X[o.name][0].max(0)) for o in ms}
    for b in ms:
        lo, hi = BB[b.name]; tb = L.arr_bone(b.name, *X[b.name]); cnt = 0
        for a in ms:
            if a == b: continue
            P = X[a.name][0]; k = np.all((P > lo) & (P < hi), 1)
            if not k.any(): continue
            ins = parity3(tb, P[k]).sum(); 
            if ins: tot["%s>%s" % (a.name[2:-2], b.name[2:-2])] = int(ins)
    return tot

Z = {}; FIST = dict(curl_index=1, curl_middle=1, curl_ring=1, curl_little=1, thumb_curl=1, thumb_opposition=1)
POSES = [("rest", {}, {}),
         ("elbow142_palm140", dict(elbow=142, palm=140), {}),
         ("elbow142_palm140_fist", dict(elbow=142, palm=140), FIST),
         ("elbow0_palm140", dict(palm=140), {}),
         ("elbow120_palm70", dict(elbow=120, palm=70), {}),
         ("side100_twist45", dict(side=100, twist=45), {}),
         ("side100_twist-60", dict(side=100, twist=-60), {}),
         ("fwd110_side100_twist-60_elbow142", dict(fwd=110, side=100, twist=-60, elbow=142), {}),
         ("fwd-40_twist-60_elbow142_palm140", dict(fwd=-40, twist=-60, elbow=142, palm=140), {}),
         ("fwd-40_side-8", dict(fwd=-40, side=-8), {}),
         ("hand_fist_spread-.3", {}, {**FIST, "spread": -0.3}),
         ("hand_thumbopp-1_spread1", {}, dict(thumb_curl=1, thumb_opposition=-1, spread=1, curl_index=0.5))]
R = {"poses": {}}; VR = {}
for name, arm, hand in POSES:
    t = time.time(); set_pose(arm, hand); X = {o.name: ev(o) for s in "RL" for o in MUS[s]}
    for o in BV.values(): o.update()
    res = {}
    for s in "RL":
        allins = {}; theirs = {}; depth = 0.0; deepest = None
        for o in MUS[s]:
            P = X[o.name][0]
            for bo in BON[s]:
                b = BV[bo.name]; k = np.nonzero(np.all((P > b.lo) & (P < b.hi), 1))[0]
                if not len(k): continue
                ins = parity3(b, P[k])
                if ins.any():
                    allins[o.name] = allins.get(o.name, 0) + int(ins.sum())
                    dd = np.abs(np.nan_to_num(b.query(P[k][ins], 60.0)[0], nan=60)).max()
                    if dd > depth: depth, deepest = float(dd), "%s in %s" % (o.name, bo.name)
        # project method on the same pose (nearest sign < 0 within 20 mm, then 1-ray parity; bone set without vertebrae)
        Pall = np.vstack([X[o.name][0] for o in MUS[s]]); bl = [BV[n] for n in THEIRS[s]]
        sd, arg, _, _ = L.sd_all(Pall, bl, 20.0); cand = np.nonzero(sd < 0)[0]; ti = 0
        for bn in set(arg[cand]):
            kk = cand[arg[cand] == bn]; ti += int(BV[bn].parity_inside(Pall[kk]).sum())
        vr = {o.name: svol(*X[o.name]) / svol(*REST[o.name]) for o in MUS[s]}
        for k_, v in vr.items(): VR[k_] = (min(VR.get(k_, (9, -9))[0], v), max(VR.get(k_, (9, -9))[1], v), )
        det = {}
        for key, idx in ATT.items():
            if key[0] != s: continue
            b = BV[key[4]]; d = np.abs(np.nan_to_num(b.query(X[key[3]][0][idx], 80.0)[0], nan=80))
            det["%s %s %s->%s" % (key[1], key[2], key[3][2:], key[4])] = (round(float(np.median(d)), 2), round(float(np.percentile(d, 95)), 2), round(float(d.max()), 2), len(idx))
        bad = {k_: v for k_, v in det.items() if v[1] > 3.0}
        res[s] = dict(inside_3ray=sum(allins.values()), project_method=ti, depth_max=round(depth, 2), deepest=deepest,
                      worst_inside=sorted(allins.items(), key=lambda x: -x[1])[:6],
                      vol_lo=sorted(((k_, round(v, 3)) for k_, v in vr.items()), key=lambda x: x[1])[:4],
                      vol_hi=sorted(((k_, round(v, 3)) for k_, v in vr.items()), key=lambda x: -x[1])[:3],
                      detached_p95_gt3mm=len(bad), detached_worst=sorted(bad.items(), key=lambda x: -x[1][1])[:8])
    sx = {o.name: selfx(*X[o.name]) - SX0[o.name] for o in MUS["R"]}
    res["R"]["new_selfx_pairs"] = sum(v for v in sx.values() if v > 0); res["R"]["selfx_worst"] = sorted(sx.items(), key=lambda x: -x[1])[:5]
    if name in ("rest", "elbow142_palm140", "elbow120_palm70", "side100_twist-60"):
        mo = mm_overlap(X, "R"); res["R"]["muscle_in_muscle_verts"] = sum(mo.values()); res["R"]["mm_worst"] = sorted(mo.items(), key=lambda x: -x[1])[:8]
    res["s"] = round(time.time() - t, 1); R["poses"][name] = res; log(name, json.dumps(res))
R["vol_range"] = {k: (round(a, 3), round(b, 3)) for k, (a, b) in VR.items()}
R["vol_flagged"] = {k: v for k, v in R["vol_range"].items() if v[0] < 0.8 or v[1] > 1.25}
R["sign_flip"] = [k for k, v in VR.items() if v[0] <= 0]
log("volume outside 0.8-1.25: %d of %d; sign flips %s" % (len(R["vol_flagged"]), len(VR), R["sign_flip"]))
log(json.dumps(sorted(R["vol_flagged"].items(), key=lambda x: x[1][0])))
json.dump(R, open(HERE + "audit.json", "w"), indent=1); log("DONE %.0fs" % (time.time() - T0))
