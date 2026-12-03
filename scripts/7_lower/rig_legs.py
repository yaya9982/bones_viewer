"""Feet attached + leg rigs:  blender -b human_skeleton_stage1.blend --python rig_legs.py -> human_skeleton.blend
Right leg solved, left = mirrored rig sharing the right meshes (exact mirror about the torso's pair plane).
Hip: ball at the femoral head centre. Knee: posterior-condyle axis + contact-keeping shift (rollback). Patella: follows
0.72 x knee flexion (PMC3740383) at constant patellar-tendon length. Ankle: axis 8 deg off transverse (Inman).
+X hip = flexion, -X knee = flexion, +X ankle = dorsiflexion; hip -Z = abduction."""
import bpy, sys, math, numpy as np
B_ = r"C:/Users/USER/Desktop/coding/claude_code_project/blender/"
sys.path[:0] = [B_ + "testing_25_11_2026_5_torso/scripts", B_ + "testing_25_11_2026_7_lower/scripts"]
import build_torso as BT, lower_load as LL, kin, kin2
from mathutils import Vector, Matrix
R_ = math.radians; OB = bpy.data.objects
BT.prepare(); o, sc = BT.ST["o"], BT.ST["sc"]; MX = LL.MX * sc / 1000
low = {n: ((V - o) * sc / 1000, F) for n, (V, F) in LL.load_all().items() if n in ("Talus_R", "Tibia_R")}
COLL = bpy.data.collections["LowerBody"]

for ob in list(bpy.data.collections["Arms"].all_objects): bpy.data.objects.remove(ob)
bpy.data.collections.remove(bpy.data.collections["Arms"])
for t in list(bpy.data.texts):
    if t.name.startswith("arm_controls"): bpy.data.texts.remove(t)
with bpy.data.libraries.load(B_ + "testing_25_11_2026_6_arms/human_upper_body_rigged.blend") as (src, dst):
    dst.collections = ["Arms"]; dst.texts = ["arm_controls_ui.py"]
bpy.context.scene.collection.children.link(bpy.data.collections["Arms"]); bpy.data.texts["arm_controls_ui.py"].use_module = True
assert {"Humerus_R", "Radius_L", "ArmRig_R", "ArmRig_L"} <= set(o_.name for o_ in bpy.data.objects)

# ---------------- right foot: append, scale 0.962, ICP on the talus ----------------
with bpy.data.libraries.load(B_ + "testing_25_11_2026_4_foot/human_foot.blend") as (src, dst):
    dst.collections = ["Foot"]; dst.texts = ["foot_controls_ui.py"]
fc = bpy.data.collections["Foot"]; fc.name = "Foot_R"; bpy.context.scene.collection.children.link(fc)
for ob in list(fc.all_objects):
    if ob.name.startswith("REF") or ob.name.startswith("Floor"): bpy.data.objects.remove(ob)
frig = next(ob for ob in fc.all_objects if ob.type == "ARMATURE"); frig.name = "FootRig_R"
FO = {ob.name.split(".")[0]: ob for ob in fc.all_objects if ob.type == "MESH"}
for n, ob in FO.items(): ob.name = n + "_R"
for pb in frig.pose.bones: pb.rotation_euler = (0, 0, 0)
bpy.context.view_layer.update()
V, _ = kin.mesh_arrays(FO["Talus"]); m = np.array(FO["Talus"].matrix_world); A = (V @ m[:3, :3].T + m[:3, 3])[::10] * 0.962
Vt, Ft = low["Talus_R"]; tree = kin.BVHTree.FromPolygons([Vector(v) for v in Vt], Ft); best = None
for deg in range(120, 241, 10):
    a = R_(deg); Rk = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]]); t = Vt.mean(0) - A.mean(0) @ Rk.T
    for _ in range(60):
        P = A @ Rk.T + t; Q = np.array([tree.find_nearest(Vector(p))[0] for p in P]); e = np.linalg.norm(P - Q, axis=1)
        cp, cq = A.mean(0), Q.mean(0); U, S_, Wt = np.linalg.svd((A - cp).T @ (Q - cq)); D = np.diag([1, 1, np.linalg.det(Wt.T @ U.T)]); Rk = Wt.T @ D @ U.T; t = cq - cp @ Rk.T
    r = math.sqrt((e ** 2).mean()) * 1000
    if best is None or r < best[0]: best = (r, Rk, t, deg)
T = np.eye(4); T[:3, :3] = best[1] * 0.962; T[:3, 3] = best[2]
print("FOOT ICP rms %.2f mm, start %d, toe-out %.1f deg" % (best[0], best[3], math.degrees(math.atan2(-T[0, 1], -T[1, 1]))), flush=True)
frig.matrix_world = Matrix(T.tolist()) @ frig.matrix_world; bpy.context.view_layer.update()

# ---------------- solver scene (right side) ----------------
names = ["HipBone_R", "Femur_R", "Patella_R", "Tibia_R", "Fibula_R", "Talus_R", "Calcaneus_R"]
s = kin.Scene([OB[n] for n in names], step=6); H = kin2.Hinges(s); M0 = H.M0; W = {n: s.world(n, M0) for n in names}
print("REST gaps", {(a, b): round(float(s.pair(a, b, M0)), 2) for a, b in (("Talus_R", "Tibia_R"), ("Talus_R", "Fibula_R"), ("Femur_R", "Tibia_R"), ("Femur_R", "Patella_R"), ("Patella_R", "Tibia_R"), ("Femur_R", "HipBone_R"))}, flush=True)


def sphere(P, keep=75):
    for _ in range(10):
        A_ = np.c_[2 * P, np.ones(len(P))]; x = np.linalg.lstsq(A_, (P ** 2).sum(1), rcond=None)[0]; c = x[:3]; r = math.sqrt(x[3] + c @ c)
        e = np.abs(np.linalg.norm(P - c, axis=1) - r); P = P[e <= np.percentile(e, keep)] if len(P) > 300 else P
    return c, r


F_ = W["Femur_R"]; top = F_[F_[:, 2] > F_[:, 2].max() - .045]; med = top[top[:, 0] > np.percentile(top[:, 0], 55)]; hc, hr = sphere(med)
bot = F_[F_[:, 2] < F_[:, 2].min() + .035]; post = bot[bot[:, 1] > np.percentile(bot[:, 1], 55)]; mid = (bot[:, 0].min() + bot[:, 0].max()) / 2
cl, rl = sphere(post[post[:, 0] < mid - .008]); cm, rm = sphere(post[post[:, 0] > mid + .008]); 
# condyle circle centres measured by research a3 (native right leg), carried through the same moves as the bones
cm, cl = [((np.array(c) + (LL.MX - LL.HEAD[0], LL.HEAD[1], -LL.DROP34)) - o) * sc / 1000 for c in ((-51.0, -74.7, 392.9), (-96.1, -79.7, 398.2))]
kc = (cl + cm) / 2
print("HEAD", (hc * 1000).round(1), "r %.1f" % (hr * 1000), "condyles r %.1f %.1f" % (rl * 1000, rm * 1000), flush=True)
TW = W["Tibia_R"]; ankle_c = W["Talus_R"][W["Talus_R"][:, 2] > W["Talus_R"][:, 2].max() - .012].mean(0); ankle_c[2] -= .012
xk = cl - cm; xk /= np.linalg.norm(xk); yk = ankle_c - kc; yk -= xk * (yk @ xk); yk /= np.linalg.norm(yk); Rk = np.stack([xk, yk, np.cross(xk, yk)], 1)
assert Rk[1, 2] < -.9, "knee z must be anterior"


def solve(pivot, R0, parents, movers, angs, reach, minmove=.75, cap=8, near=.004, wx=.08, sides=False):
    """contact-keeping shift of `movers` (rotating about `pivot`) against `parents`."""
    BV = [(s.B[p], M0[p]) for p in parents]
    def dist(Q):
        return np.min([kin.sd(b, (Q - M[:3, 3]) @ np.linalg.inv(M[:3, :3]).T, .02) for b, M in BV], axis=0) * 1000
    Z = np.vstack([W[n][(np.linalg.norm(W[n] - pivot, axis=1) < reach)][::3] for n in movers]); d = dist(Z); C = Z[d < near * 1000][::2]; d0 = dist(C); out = []
    SD = [((Z - pivot) @ R0[:, 0]) > 0, ((Z - pivot) @ R0[:, 0]) <= 0]
    for sg in (1, -1):
        v = np.zeros(3)
        for a in [x for x in angs if (x > 0 if sg > 0 else x < 0)] if sg > 0 else sorted([x for x in angs if x < 0], reverse=True):
            T_ = H.rotated(R0, pivot, (a, 0, 0)); Q = C @ T_[:3, :3].T + T_[:3, 3]; Zq = Z @ T_[:3, :3].T + T_[:3, 3]; Ra = T_[:3, :3] @ R0
            def cost(v):
                dq = dist(Zq + Ra @ v / 1000); dz = dq.min()
                if sides:                                  # both femorotibial compartments stay in contact; no sideways drift
                    m = [dq[sd_].min() for sd_ in SD]
                    return sum(6 * max(0, minmove - q) + .6 * max(0, q - 1.0) for q in m) + 1.0 * abs(v[0]) + .12 * abs(v[2]) + .05 * abs(v[1])
                d = np.sort(dist(Q + Ra @ v / 1000))[: max(5, len(C) // 4)]
                return np.mean(np.minimum(np.abs(d - 1.5), 6)) + 5 * max(0, minmove - dz) + 1.0 * max(0, dz - 1.2) + .08 * np.abs(v).sum() + wx * (abs(v[0]) + abs(v[1]))
            v, k = kin2.settle(cost, v, cap=cap); out.append((R_(a), tuple(v / 1000)))
            M = dict(M0); Tv = T_.copy(); Tv[:3, 3] += Ra @ v / 1000
            for n in movers: M[n] = Tv @ M0[n]
            print("  %4d shift %s gaps %s" % (a, v.round(1), {p[:4] + "-" + n[:4]: round(float(s.pair(p, n, M, reach=12)), 2) for p in parents for n in movers}), flush=True)
    return sorted(out + [(0.0, (0, 0, 0))])


def local_T(T_, R0, piv, v):
    """hinge transform T_ followed by the driven child bone: v = (tx,ty,tz mm, rx,ry,rz deg) in the turned frame about piv."""
    Ra = T_[:3, :3] @ R0; Rl = np.array(kin2.Euler([R_(x) for x in v[3:]]).to_matrix()); pv = T_[:3, :3] @ piv + T_[:3, 3]
    M = np.eye(4); M[:3, :3] = Ra @ Rl @ Ra.T; M[:3, 3] = pv - M[:3, :3] @ pv + Ra @ (np.array(v[:3]) / 1000); return M @ T_


iF = np.linalg.inv(M0["Femur_R"]); dF = lambda q: kin.sd(s.B["Femur_R"], q @ iF[:3, :3].T + iF[:3, 3], .03) * 1000
pl = TW[(TW[:, 2] > TW[:, 2].max() - .03)]; pl = pl[::2]; side_ = (pl - kc) @ Rk[:, 0]; LAT, MED = side_ > .004, side_ < -.004; zt = (pl - kc) @ Rk[:, 2] * 1000
d0_ = dF(pl); cp0 = [zt[S_][d0_[S_] < d0_[S_].min() + 1.0].mean() for S_ in (LAT, MED)]
def kcost(v, a):
    th = -a; T_ = local_T(H.rotated(Rk, kc, (a, 0, 0)), Rk, kc, (v[0], v[1], v[2], 0, v[3], v[4])); d = dF(pl @ T_[:3, :3].T + T_[:3, 3]); c = 0
    for S_, roll, c0_ in ((LAT, 10.0, cp0[0]), (MED, 3.0, cp0[1])):
        q = d[S_]; m = q.min(); n_ = np.sort(q)[: max(6, len(q) // 7)].mean(); cp = zt[S_][q < m + 1.0].mean()
        c += 7 * max(0, .75 - m) + 1.2 * max(0, m - 1.0) + .25 * n_ + .08 * max(0, abs(cp - (c0_ - roll * th / 120)) - 2)
    tgt = -np.interp(th, (0, 30, 90, 140), (0, 5, 10, 15))                                    # internal rotation (unscrewing)
    return c + .8 * abs(v[0]) + .1 * abs(v[3] - tgt) + .25 * abs(v[4]) + .04 * abs(v[1]) + .04 * abs(v[2])
print("KNEE"); kv = {0: np.zeros(5)}; v = np.zeros(5); KA = list(range(-10, -136, -10)) + [-137]
for a in KA:
    best = None
    for seed in (v,) if a < -120 else (v, np.zeros(5), np.array((0, 0, -4, -8, 1.0)), np.array((0, -2, -6, -10, 2.0))):
        w_, c_ = kin2.settle_n(lambda x: kcost(x, a), seed, (1, 1, 1, 2, 1), (2, 8, 10, 18, 4), steps=(1, .5, .25))
        if best is None or c_ < best[1]: best = (w_, c_)
    v = best[0]; kv[a] = v
# light smoothing of the curves, re-solving only the sliding along the shaft afterwards
for _ in range(2):
    for a in KA[:-2]: kv[a] = np.r_[kv[a][:3], .5 * kv[a][3:] + .25 * (kv[a + 10][3:] + kv[a - 10][3:])]
for a in KA:
    w_, c_ = kin2.settle_n(lambda x: kcost(np.r_[x, kv[a][3:]], a), kv[a][:3], (1, 1, 1), (2, 8, 10), steps=(.5, .25, .12)); kv[a] = np.r_[w_, kv[a][3:]]
    T_ = local_T(H.rotated(Rk, kc, (a, 0, 0)), Rk, kc, (*kv[a][:3], 0, *kv[a][3:])); d = dF(pl @ T_[:3, :3].T + T_[:3, 3])
    print("  %4d shift %s IR %.1f varus %.1f  lat %.2f med %.2f  contact AP lat %.1f med %.1f (rest %.1f %.1f)" % (a, kv[a][:3].round(1), -kv[a][3], kv[a][4], d[LAT].min(), d[MED].min(), *[zt[S_][d[S_] < d[S_].min() + 1].mean() for S_ in (LAT, MED)], *cp0), flush=True)
kloc = sorted((R_(a), tuple(x[:3] / 1000)) for a, x in kv.items()); krot = sorted((R_(a), (0.0, R_(x[3]), R_(x[4]))) for a, x in kv.items())
# ---------------- patella: tendon length constant, both facets on the trochlea, tilt/spin free ----------------
P0 = W["Patella_R"]; apex = P0[P0[:, 2] < P0[:, 2].min() + .003].mean(0); tz = TW[(TW[:, 2] < TW[:, 2].max() - .025) & (TW[:, 2] > TW[:, 2].max() - .06)]
tub = tz[np.argmin(tz[:, 1])]; L0 = np.linalg.norm(apex - tub); pc = P0.mean(0); PS = P0[P0[:, 1] > np.percentile(P0[:, 1], 35)]          # posterior (articular) half
dr_ = dF(PS); x_ = (PS - pc) @ Rk[:, 0]; ridge = x_[np.argsort(PS[:, 1])[-40:]].mean(); PL, PM = x_ > ridge + .002, x_ < ridge - .002; print("PATELLA tendon %.1f mm, facet gaps lat %.2f med %.2f" % (L0 * 1000, dr_[PL].min(), dr_[PM].min()))
def pT(v, a): return local_T(H.rotated(Rk, kc, (a * .72, 0, 0)), Rk, pc, v)
def pcost(v, a):
    Tk = local_T(H.rotated(Rk, kc, (a, 0, 0)), Rk, kc, (*kv[a][:3], 0, *kv[a][3:])); tb = Tk[:3, :3] @ tub + Tk[:3, 3]; T_ = pT(v, a)
    d = dF(PS @ T_[:3, :3].T + T_[:3, 3]); ap = T_[:3, :3] @ apex + T_[:3, 3]; c = 1.0 * abs(np.linalg.norm(ap - tb) - L0) * 1000
    for S_ in (PL, PM):
        m = d[S_].min(); c += 5 * max(0, .75 - m) + .6 * max(0, m - 1.3) + .35 * np.sort(d[S_])[: len(d[S_]) // 3].mean()
    return c + .03 * np.abs(v[3:]).sum() + .05 * abs(v[0]) + .05 * max(0, abs(v[3]) - 12)
pv_ = {0: np.zeros(6)}; v = np.zeros(6)
for a in KA:
    best = None
    for seed in (v, np.r_[v[:3], 0, 0, 0], np.r_[-4, v[1:3], 10, 0, 0], np.r_[-4, v[1:3], 8, 8, -4], np.r_[4, v[1:3], 8, -8, 4]):
        w_, c_ = kin2.settle_n(lambda x: pcost(x, a), seed, (1, 1, 1, 2, 2, 2), (8, 40, 40, 20, 14, 12), steps=(2, 1, .5, .25))
        if best is None or c_ < best[1]: best = (w_, c_)
    v = best[0]; pv_[a] = v
for _ in range(2):
    for a in KA[:-2]: pv_[a] = np.r_[pv_[a][:3], .5 * pv_[a][3:] + .25 * (pv_[a + 10][3:] + pv_[a - 10][3:])]
for a in KA:
    w_, c_ = kin2.settle_n(lambda x: pcost(np.r_[x, pv_[a][3:]], a), pv_[a][:3], (1, 1, 1), (8, 40, 40), steps=(1, .5, .25, .12)); pv_[a] = np.r_[w_, pv_[a][3:]]
    T_ = pT(pv_[a], a); d = dF(PS @ T_[:3, :3].T + T_[:3, 3]); Tk = local_T(H.rotated(Rk, kc, (a, 0, 0)), Rk, kc, (*kv[a][:3], 0, *kv[a][3:]))
    print("  %4d patella %s tendon err %.1f facets lat %.2f med %.2f area<4 %.0f%%" % (a, pv_[a].round(1), (np.linalg.norm(T_[:3, :3] @ apex + T_[:3, 3] - Tk[:3, :3] @ tub - Tk[:3, 3]) - L0) * 1000, d[PL].min(), d[PM].min(), 100 * (d < 4).sum() / (dr_ < 4).sum()), flush=True)
ploc = sorted((R_(a), tuple(x[:3] / 1000)) for a, x in pv_.items()); prot = sorted((R_(a), tuple(R_(q) for q in x[3:])) for a, x in pv_.items())
# ---------------- ankle ----------------
toe = OB["DP2_R"].matrix_world @ Vector(kin.mesh_arrays(OB["DP2_R"])[0].mean(0)); yf = np.array(toe) - ankle_c; yf[2] = 0; yf /= np.linalg.norm(yf)
Ra0 = kin2.axes(yf, (0, 0, 1)); x = Ra0[:, 0]; x = x * math.cos(R_(8)) - np.array([0, 0, 1]) * math.sin(R_(8)); z = np.cross(x, yf); z /= np.linalg.norm(z); y = np.cross(z, x); Ra0 = np.stack([x, y, z], 1)
print("ANKLE"); atab = solve(ankle_c, Ra0, ["Tibia_R", "Fibula_R"], ["Talus_R"], list(range(-50, 0, 10)) + [5, 10, 15, 20], .05, near=.005, wx=.3)

# ---------------- rig ----------------
arm = bpy.data.armatures.new("LegRig_R"); rig = bpy.data.objects.new("LegRig_R", arm); COLL.objects.link(rig); rig.show_in_front = True; arm.display_type = "STICK"
bpy.context.view_layer.objects.active = rig; bpy.ops.object.mode_set(mode="EDIT"); eb = arm.edit_bones
xh = xk; yh = kc - hc; yh /= np.linalg.norm(yh); Rh = kin2.axes(yh, (0, -1, 0))
hip = kin2.add_bone(eb, "Hip", Rh, hc, float(np.linalg.norm(kc - hc))); kn = kin2.add_bone(eb, "Knee", Rk, kc, float(np.linalg.norm(ankle_c - kc)), hip)
kin2.add_bone(eb, "Ankle", Ra0, ankle_c, .1, kn); bpy.ops.object.mode_set(mode="OBJECT"); bpy.context.view_layer.update()
kin2.parent_meshes(rig, {"Femur_R": "Hip", "Tibia_R": "Knee", "Fibula_R": "Knee"}, OB)
kin.add_slide_bones(rig, ["Knee", "Ankle"]); kin2.drive_curves(rig, "Knee.slide", "Knee", "X", kloc); kin2.drive_curves(rig, "Knee.slide", "Knee", "X", krot, prop="rotation_euler"); kin2.drive_curves(rig, "Ankle.slide", "Ankle", "X", atab)
kin2.add_follower(rig, "Patella", "Knee", [], .72, parent="Hip")
bpy.ops.object.mode_set(mode="EDIT"); pt = kin2.add_bone(rig.data.edit_bones, "PatellaTilt", Rk, pc, .04, rig.data.edit_bones["Patella"]); pt.hide_select = True; bpy.ops.object.mode_set(mode="OBJECT")
kin2.parent_meshes(rig, {"Patella_R": "PatellaTilt"}, OB)
kin2.drive_curves(rig, "PatellaTilt", "Knee", "X", ploc); kin2.drive_curves(rig, "PatellaTilt", "Knee", "X", prot, prop="rotation_euler")
kin2.limit(rig, "Hip", x=(-17, 110), y=(-33, 33), z=(-40, 20)); rig.pose.bones["Hip"].rotation_mode = "YZX"; kin2.limit(rig, "Knee", x=(-135, 0)); kin2.limit(rig, "Ankle", x=(-40, 15))
kin2.parent_meshes(rig, {"FootRig_R": "Ankle.slide"}, OB)
# ---------------- left = mirrored copies sharing meshes ----------------
fl = bpy.data.collections.new("Foot_L"); bpy.context.scene.collection.children.link(fl); cp = {}


def dup(ob, name, coll):
    c = ob.copy(); c.name = name
    if ob.type == "ARMATURE": c.data = ob.data.copy()
    coll.objects.link(c); cp[ob.name] = c; return c


dup(rig, "LegRig_L", COLL); dup(frig, "FootRig_L", fl)
for n in ("Femur", "Tibia", "Fibula", "Patella"): bpy.data.objects.remove(OB[n + "_L"]); dup(OB[n + "_R"], n + "_L", COLL)
for n, ob in FO.items(): dup(ob, n + "_L", fl)
for c in cp.values():
    if c.parent and c.parent.name in cp: c.parent = cp[c.parent.name]
    if c.animation_data:
        for fcv in c.animation_data.drivers:
            for var in fcv.driver.variables: var.targets[0].id = c
for rn in ("LegRig_R", "FootRig_R"):                         # copies keep parent inverse (same bone, same matrices)
    for r_ in [OB[rn]]: pass
for on, c in list(cp.items()):
    c.matrix_parent_inverse = OB[on].matrix_parent_inverse.copy()
cp["LegRig_R"].scale.x = -1; cp["LegRig_R"].location.x = 2 * MX
bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=B_ + "testing_25_11_2026_7_lower/human_skeleton.blend"); print("DONE")
