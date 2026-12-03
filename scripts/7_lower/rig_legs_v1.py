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
                return np.mean(np.minimum(np.abs(d - 1.5), 6)) + 5 * max(0, minmove - dz) + 1.0 * max(0, dz - 1.2) + .08 * np.abs(v).sum()
            v, k = kin2.settle(cost, v, cap=cap); out.append((R_(a), tuple(v / 1000)))
            M = dict(M0); Tv = T_.copy(); Tv[:3, 3] += Ra @ v / 1000
            for n in movers: M[n] = Tv @ M0[n]
            print("  %4d shift %s gaps %s" % (a, v.round(1), {p[:4] + "-" + n[:4]: round(float(s.pair(p, n, M, reach=12)), 2) for p in parents for n in movers}), flush=True)
    return sorted(out + [(0.0, (0, 0, 0))])


print("KNEE"); ktab = solve(kc, Rk, ["Femur_R"], ["Tibia_R"], list(range(-140, 0, 10)), .06, sides=True)
# ---------------- patella: constant tendon length to the tuberosity ----------------
P0 = W["Patella_R"]; apex = P0[P0[:, 2] < P0[:, 2].min() + .003].mean(0); tz = TW[(TW[:, 2] < TW[:, 2].max() - .025) & (TW[:, 2] > TW[:, 2].max() - .06)]
tub = tz[np.argmin(tz[:, 1])]; L0 = np.linalg.norm(apex - tub); ptab = [(0.0, (0, 0, 0))]; v = np.zeros(3); bF, mF = s.B["Femur_R"], M0["Femur_R"]
print("PATELLA tendon %.1f mm" % (L0 * 1000)); kd = {a: np.array(t) for a, t in ktab}; PS = P0[::3]
for a in range(-10, -141, -10):
    Tk = H.rotated(Rk, kc, (a, 0, 0)); tb = Tk[:3, :3] @ tub + Tk[:3, 3] + Tk[:3, :3] @ Rk @ kd[R_(a)]
    Tp = H.rotated(Rk, kc, (a * .72, 0, 0)); Pq = PS @ Tp[:3, :3].T + Tp[:3, 3]; ap = Tp[:3, :3] @ apex + Tp[:3, 3]
    def cost(v):
        sh = Rk @ v / 1000; d = kin.sd(bF, ((Pq + sh) - mF[:3, 3]) @ np.linalg.inv(mF[:3, :3]).T, .03).min() * 1000
        return .4 * abs(np.linalg.norm(ap + sh - tb) - L0) * 1000 + 5 * max(0, .75 - d) + .8 * max(0, d - 1.2) + .8 * abs(v[0])
    v, k = kin2.settle(cost, v, steps=(2.0, 1.0, .5, .25), cap=45); ptab.append((R_(a), tuple(v / 1000)))
    sh = Rk @ v / 1000; print("  %4d shift %s tendon err %.1f mm cost %.2f" % (a, v.round(1), (np.linalg.norm(ap + sh - tb) - L0) * 1000, k), flush=True)
# ---------------- ankle ----------------
toe = OB["DP2_R"].matrix_world @ Vector(kin.mesh_arrays(OB["DP2_R"])[0].mean(0)); yf = np.array(toe) - ankle_c; yf[2] = 0; yf /= np.linalg.norm(yf)
Ra0 = kin2.axes(yf, (0, 0, 1)); x = Ra0[:, 0]; x = x * math.cos(R_(8)) - np.array([0, 0, 1]) * math.sin(R_(8)); z = np.cross(x, yf); z /= np.linalg.norm(z); y = np.cross(z, x); Ra0 = np.stack([x, y, z], 1)
print("ANKLE"); atab = solve(ankle_c, Ra0, ["Tibia_R", "Fibula_R"], ["Talus_R"], list(range(-50, 0, 10)) + [5, 10, 15, 20], .05, near=.005)

# ---------------- rig ----------------
arm = bpy.data.armatures.new("LegRig_R"); rig = bpy.data.objects.new("LegRig_R", arm); COLL.objects.link(rig); rig.show_in_front = True; arm.display_type = "STICK"
bpy.context.view_layer.objects.active = rig; bpy.ops.object.mode_set(mode="EDIT"); eb = arm.edit_bones
xh = xk; yh = kc - hc; yh /= np.linalg.norm(yh); Rh = kin2.axes(yh, (0, -1, 0))
hip = kin2.add_bone(eb, "Hip", Rh, hc, float(np.linalg.norm(kc - hc))); kn = kin2.add_bone(eb, "Knee", Rk, kc, float(np.linalg.norm(ankle_c - kc)), hip)
kin2.add_bone(eb, "Ankle", Ra0, ankle_c, .1, kn); bpy.ops.object.mode_set(mode="OBJECT"); bpy.context.view_layer.update()
kin2.parent_meshes(rig, {"Femur_R": "Hip", "Tibia_R": "Knee", "Fibula_R": "Knee"}, OB)
kin.add_slide_bones(rig, ["Knee", "Ankle"]); kin2.drive_vec(rig, "Knee.slide", ktab); kin2.drive_vec(rig, "Ankle.slide", atab)
kin2.add_follower(rig, "Patella", "Knee", [OB["Patella_R"]], .72, parent="Hip"); kin2.drive_vec(rig, "Patella", ptab, src="Knee")
kin2.limit(rig, "Hip", x=(-20, 110), y=(-33, 33), z=(-40, 20)); kin2.limit(rig, "Knee", x=(-135, 0)); kin2.limit(rig, "Ankle", x=(-40, 15))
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
