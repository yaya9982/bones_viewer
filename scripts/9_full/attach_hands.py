"""All bones in one file:  blender -b ../testing_25_11_2026_8_skull/human_skeleton.blend --python attach_hands.py
-> human_skeleton_full.blend. Right hand placed through the scan source: hand file -> BodyParts3D right-hand STL (ICP,
similarity) -> body frame (v-o)*0.97834 -> the same rigid move the arm build gave the donor radius (elbow straightened,
carrying angle) -> slid along the forearm axis until the wrist is 0.8 mm clear. HandRig_R hangs from ArmRig_R's
Forearm bone (follows pronation); the left hand is the same rig mirrored under ArmRig_L (scale.x = -1), like the arm."""
import bpy, sys, math, numpy as np
B_ = r"C:/Users/USER/Desktop/coding/claude_code_project/blender/"; D_ = B_ + "testing_25_11_2026_9_full/"
sys.path[:0] = [B_ + "testing_25_11_2026_5_torso/scripts", B_ + "testing_25_11_2026_7_lower/scripts", B_ + "testing_25_11_2026_6_arms/scripts"]
import build_torso as BT, kin, arms_pose as AP
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
OUT = D_ + "human_skeleton_full.blend"; bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True); LOG = open(D_ + "attach_log.txt", "w")


def log(*a): s = " ".join(str(x) for x in a); print(s, flush=True); LOG.write(s + "\n"); LOG.flush()


def kabsch(A, B, scale=False):
    ca, cb = A.mean(0), B.mean(0); U, S_, Wt = np.linalg.svd((B - cb).T @ (A - ca)); Dg = np.diag([1, 1, np.sign(np.linalg.det(U @ Wt))]); R = U @ Dg @ Wt
    s = (S_ * np.diag(Dg)).sum() / ((A - ca) ** 2).sum() if scale else 1.0; return s, R, cb - s * R @ ca


def icp(A, tree, s, R, t, it=50, scale=True):
    for _ in range(it):
        P = s * A @ R.T + t; Q = np.array([tree.find_nearest(Vector(p))[0] for p in P]); e = np.linalg.norm(P - Q, axis=1); k = e <= np.percentile(e, 90)
        s, R, t = kabsch(A[k], Q[k], scale)
    return s, R, t, float(np.sqrt((e ** 2).mean()))


BT.prepare(); o, sc = BT.ST["o"], BT.ST["sc"]
with bpy.data.libraries.load(B_ + "testing_25_11_2026_3_hand/human_hand.blend") as (src, dst): dst.collections = ["Hand"]; dst.texts = ["hand_controls_ui.py"]; dst.objects = ["REF_BP3D"]
HC = bpy.data.collections["Hand"]; HC.name = "Hand_R"; bpy.context.scene.collection.children.link(HC)
rig = next(x for x in HC.all_objects if x.type == "ARMATURE"); rig.name = "HandRig_R"
ref = bpy.data.objects["REF_BP3D"]
RV = np.array([v.co for v in ref.data.vertices], float); RF = [tuple(p.vertices) for p in ref.data.polygons]
for x in list(HC.all_objects) + [ref]:
    if x.name.startswith(("REF", "Floor")): bpy.data.objects.remove(x)
H = {x.name.split(".")[0]: x for x in HC.all_objects if x.type == "MESH"}
for n, x in H.items(): x.name = "Hand_" + n + "_R"; x.data.name = x.name
for pb in rig.pose.bones: pb.rotation_euler = (0, 0, 0)
bpy.context.view_layer.update()
A = np.vstack([np.array([x.matrix_world @ v.co for v in list(x.data.vertices)[::30]]) for x in H.values()]) * 1000

# 1. hand file (mm) -> native STL mm: PCA starts x 4 sign choices, similarity ICP
tree = BVHTree.FromPolygons([Vector(v) for v in RV], RF); ca, cb = A.mean(0), RV.mean(0)
Ua = np.linalg.svd(A - ca, full_matrices=False)[2]; Ub = np.linalg.svd(RV - cb, full_matrices=False)[2]; best = None
for sg in ((1, 1, 1), (1, -1, -1), (-1, 1, -1), (-1, -1, 1)):
    R0 = Ub.T @ np.diag(sg) @ Ua; s0 = np.sqrt(((RV - cb) ** 2).sum(1).mean() / ((A - ca) ** 2).sum(1).mean())
    r = icp(A, tree, s0, R0, cb - s0 * R0 @ ca, it=25)
    if best is None or r[3] < best[3]: best = r
s1, R1, t1, rms = icp(A, tree, *best[:3], it=40); log("hand -> STL: scale %.4f rms %.2f mm" % (s1, rms))
assert rms < 1.5, "hand does not match its source STL"

# 2. native -> body build mm; 3. donor radius move (raw loaded radius vs the posed one, same vertex order)
raw = AP.load(o, sc); posed, info = AP.pose(dict(raw), "R"); log("arm pose info", {k: (round(v, 2) if isinstance(v, float) else v) for k, v in info.items()})
_, Rr, tr = kabsch(raw["Radius_R"][0], posed["Radius_R"][0]); e = np.abs(raw["Radius_R"][0] @ Rr.T + tr - posed["Radius_R"][0]).max(); log("radius move: rigid residual %.4f mm" % e)


def place(P):                                            # hand-file mm -> body build mm
    N = s1 * P @ R1.T + t1; B = (N - o) * sc; return B @ Rr.T + tr


M = np.eye(4); Mh = np.eye(4); Mh[:3, :3] = s1 * sc * Rr @ R1; Mh[:3, 3] = (Rr @ ((t1 - o) * sc)) + tr        # mm -> mm
S1 = np.diag([.001, .001, .001, 1]); S2 = np.diag([1000, 1000, 1000, 1.]); Wm = S1 @ Mh @ S2                     # world m -> world m
assert np.allclose(place(A[:5]), (np.c_[A[:5], np.ones(5)] @ Mh.T)[:, :3])
log("hand scale into body %.4f (body bones use %.4f)" % (s1 * sc, sc))
# the hand file is built at its own scale: take out the scale so joints/rig stay exact (hand ~ 0.977 already)
U_, S_, Vt_ = np.linalg.svd(Wm[:3, :3]); Wr = np.eye(4); Wr[:3, :3] = U_ @ Vt_; Wr[:3, 3] = Wm[:3, 3]; log("dropped scale factor %.4f (hand kept at its own size)" % S_.mean())
rig.matrix_world = Matrix(Wr.tolist()) @ rig.matrix_world; bpy.context.view_layer.update()

# 4. slide along the forearm axis until the carpus is 0.8 mm off radius + ulna
rad, uln = bpy.data.objects["Radius_R"], bpy.data.objects["Ulna_R"]
Vr = np.array([rad.matrix_world @ v.co for v in rad.data.vertices]); ax = np.linalg.svd(Vr - Vr.mean(0), full_matrices=False)[2][0]; ax = ax if ax[2] < 0 else -ax      # points to the hand
car = [H[n] for n in ("Scaphoid", "Lunate", "Triquetrum", "Pisiform", "Trapezium", "Capitate", "Hamate", "Trapezoid") if n in H]
sc_ = kin.Scene([rad, uln] + car, step=3)


def gaps():
    M_ = sc_.mats(); return {c.name: round(min(sc_.pair(c.name, "Radius_R", M_, reach=12), sc_.pair(c.name, "Ulna_R", M_, reach=12)), 2) for c in car}


g = gaps(); log("wrist gaps before slide", g); m = min(g.values()); step_ = (m - .8) / 1000
for _ in range(6):
    rig.location = rig.location - Vector(ax * step_); bpy.context.view_layer.update(); g = gaps(); m = min(g.values()); step_ = (m - .8) / 1000
    if abs(m - .8) < .03: break
log("wrist gaps after slide", g, "radius-scaphoid/lunate", g.get("Hand_Scaphoid_R"), g.get("Hand_Lunate_R"))
# 4b. small rigid refit (<=12 deg, <=6 mm) so scaphoid AND lunate sit ~1 mm off the radius, triquetrum ~3 mm off the ulna (TFCC)
import kin2
M_b = rig.matrix_world.copy(); cen = np.vstack([np.array([H[n].matrix_world @ v.co for v in list(H[n].data.vertices)[::20]]) for n in ("Scaphoid", "Lunate")]).mean(0)
def setp(v):
    r = Matrix.Translation(Vector(cen)) @ (Matrix.Rotation(math.radians(v[0]), 4, "X") @ Matrix.Rotation(math.radians(v[1]), 4, "Y") @ Matrix.Rotation(math.radians(v[2]), 4, "Z")) @ Matrix.Translation(Vector(-cen))
    rig.matrix_world = Matrix.Translation(Vector(np.array(v[3:]) / 1000)) @ r @ M_b; bpy.context.view_layer.update()
def cost(v):
    setp(v); M_ = sc_.mats(); P = lambda a, b: sc_.pair(a, b, M_, reach=12)
    gs, gl, gt = P("Hand_Scaphoid_R", "Radius_R"), P("Hand_Lunate_R", "Radius_R"), P("Hand_Triquetrum_R", "Ulna_R")
    pen = sum(max(0, .8 - min(P(c.name, "Radius_R"), P(c.name, "Ulna_R"))) for c in car)
    return (gs - 1) ** 2 + (gl - 1) ** 2 + .3 * (gt - 3) ** 2 + 40 * pen + .002 * sum(x * x for x in v[:3])
v, c = kin2.settle_n(cost, [0] * 6, (2, 2, 2, 1, 1, 1), (12, 12, 12, 6, 6, 6), steps=(1.0, .5, .25)); setp(v); g = gaps()
log("refit rot deg", np.round(v[:3], 2), "shift mm", np.round(v[3:], 2), "gaps", g)
# 5. parent the rig to the forearm (pronation/supination carries the hand)
ar = bpy.data.objects["ArmRig_R"]; mw = rig.matrix_world.copy(); rig.parent = ar; rig.parent_type = "BONE"; rig.parent_bone = "Forearm"; bpy.context.view_layer.update(); rig.matrix_world = mw; bpy.context.view_layer.update()

# 6. left hand: same meshes and rig data, mirrored under ArmRig_L
HL = bpy.data.collections.new("Hand_L"); bpy.context.scene.collection.children.link(HL)
rl = rig.copy(); rl.name = "HandRig_L"; HL.objects.link(rl); rl.parent = bpy.data.objects["ArmRig_L"]; rl.parent_type = "BONE"; rl.parent_bone = "Forearm"; rl.matrix_parent_inverse = rig.matrix_parent_inverse.copy()
if rl.animation_data:
    for fc in rl.animation_data.drivers:
        for v in fc.driver.variables:
            for t in v.targets:
                if t.id == rig: t.id = rl
for n, x in H.items():
    y = x.copy(); y.name = "Hand_" + n + "_L"; HL.objects.link(y); y.parent = rl
bpy.context.view_layer.update()
err = max(abs(np.array(bpy.data.objects["Hand_" + n + "_L"].matrix_world.translation) * (-1, 1, 1) - np.array(H[n].matrix_world.translation) - (2 * AP.mirror_to_left.__defaults__[0] / 1000 * (-1), 0, 0)).max() for n in H)
log("left hand mirror check (translation error, m): %.6f" % err)

# 7. two independent slider panels (Hand R / Hand L)
base = bpy.data.texts["hand_controls_ui.py"].as_string()
for s in "RL":
    t = base.replace('RIG="HandRig"', 'RIG="HandRig_%s"' % s).replace("hand_ctl", "hand_ctl_" + s.lower()).replace('"hand.pose"', '"hand.pose_%s"' % s.lower()).replace("hand.pose\"", "hand.pose_%s\"" % s.lower())
    t = t.replace('operator("hand.pose"', 'operator("hand.pose_%s"' % s.lower()).replace('bl_category="Hand"', 'bl_category="Hand %s"' % s).replace("class HandCtl", "class HandCtl%s" % s).replace("class HAND_OT_pose", "class HAND_OT_pose_%s" % s).replace("class HAND_PT_panel", "class HAND_PT_panel_%s" % s)
    t = t.replace("classes=(HandCtl, HAND_OT_pose, HAND_PT_panel)", "classes=(HandCtl%s, HAND_OT_pose_%s, HAND_PT_panel_%s)" % (s, s, s)).replace("type=HandCtl)", "type=HandCtl%s)" % s)
    t = t.replace("O[n].data", "O['Hand_'+n+'_%s'].data" % s).replace("O[q].matrix_world.inverted() @ O[p].matrix_world", "O['Hand_'+q+'_%s'].matrix_world.inverted() @ O['Hand_'+p+'_%s'].matrix_world" % (s, s)).replace("_cache={}", "_cache={}  # side %s" % s)
    t = t.replace('bl_label="Hand Controls"', 'bl_label="Hand Controls (%s)"' % ("right" if s == "R" else "left"))
    x = bpy.data.texts.new("hand_controls_%s.py" % s); x.write(t); x.use_module = True; x.use_fake_user = True
    exec(t, {"__name__": "ui"})
bpy.data.texts.remove(bpy.data.texts["hand_controls_ui.py"])
for s in "RL":
    c = getattr(bpy.context.scene, "hand_ctl_" + s.lower()); c.curl_index = .5; c.curl_index = .2
sys.path.insert(0, D_ + "scripts"); import arm_ui_patch
ta = bpy.data.texts["arm_controls_ui.py"]; t2 = arm_ui_patch.patch(ta.as_string()); ta.clear(); ta.write(t2); exec(t2, {"__name__": "ui"})
cr = bpy.data.texts.get("CREDITS")
if cr: cr.clear(); cr.write(open(B_ + "testing_25_11_2026_8_skull/CREDITS.txt", encoding="utf8").read())
bpy.ops.wm.save_mainfile(compress=True); log("SAVED", OUT)
