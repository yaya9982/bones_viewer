"""2026-11-29: joint motion repair on human_hand_stage1.blend -> human_hand.blend
 - every hinge: pivot re-searched near the old one (least slide needed), then a guided slide keeps a 0.8 mm gap
 - thumb CMC: pivot moved into the MC1 base, ROM = CMC arcs (about 50 deg flex/ext, 45 abd/add), trapezium
   carved by the swept MC1 base (gives it a real saddle)
 - rest pose meshes are untouched except the trapezium / hamate saddle carve
 - control script: direction sign no longer flips on the mirrored hand; thumb opposition path re-done"""
import bpy, sys, math, numpy as np, re
B_ = r"C:/Users/USER/Desktop/coding/claude_code_project/blender/"
sys.path[:0] = [B_ + "testing_25_11_2026_7_lower/scripts", B_ + "testing_25_11_2026_5_torso/scripts"]
import kin, sdf_lib as S, bones_lib as BL
from build_torso import blur, sample
from mathutils import Vector, Euler
from mathutils.bvhtree import BVHTree
rig = bpy.data.objects["HandRig"]; R = math.radians
objs = {o.name: o for o in bpy.data.collections["Hand"].all_objects if o.type == "MESH" and o.name not in kin.SKIP}
bpy.context.view_layer.objects.active = rig
for pb in rig.pose.bones: pb.rotation_euler = (0, 0, 0); pb.location = (0, 0, 0)
sc = kin.Scene(objs.values(), step=8); M0 = sc.mats()
BM = {b.name: np.array(b.matrix_local) for b in rig.data.bones}
GAP = 0.8


def rotated(bone, piv, eul, s=0.0):
    R0 = BM[bone][:3, :3]; Rw = R0 @ np.array(Euler([R(a) for a in eul]).to_matrix()) @ R0.T
    T = np.eye(4); T[:3, :3] = Rw; T[:3, 3] = piv - Rw @ piv + Rw @ R0 @ np.array([0, s / 1000, 0]); return T


def gap_at(bone, parents, piv, eul, s):
    M = dict(M0); M[bone] = rotated(bone, piv, eul, s) @ M0[bone]
    return min(sc.pair(p, bone, M, reach=10) for p in parents)


def slide(bone, parents, piv, eul, lo=-5, hi=8, it=8):
    for _ in range(it):
        m = (lo + hi) / 2
        if gap_at(bone, parents, piv, eul, m) < GAP: lo = m
        else: hi = m
    return hi


def limits(bone):
    c = next(c for c in rig.pose.bones[bone].constraints if c.type == "LIMIT_ROTATION"); return c


# ---- pivots ----
PARENT = {}
for k in range(1, 6):
    ch = ["MC%d" % k, "PP%d" % k] + (["MP%d" % k] if k > 1 else []) + ["DP%d" % k]
    for a, b in zip(ch, ch[1:]): PARENT[b] = [a]
PARENT.update(MC4=["Hamate"], MC5=["Hamate"])
newpiv = {}; table = {}
for bone, par in PARENT.items():
    c = limits(bone); h = BM[bone][:3, 3]; R0 = BM[bone][:3, :3]
    if bone in ("MC4", "MC5"): c.min_x = -R(8 if bone == "MC4" else 15); c.min_z = c.max_z = 0.0
    lo, hi = math.degrees(c.min_x), math.degrees(c.max_x)
    ang = [a for a in np.linspace(lo, hi, 4) if abs(a) > 1]; best = None
    P = (0, 6, 10) if bone.startswith("MC") else (-3, -1.5, 0, 1.5, 3); Q = (-3, 0, 3) if bone.startswith("MC") else (-2, 0, 2)
    for p in P:
        for q in Q:
            piv = h + R0 @ np.array([0, p, q]) / 1000
            s = [slide(bone, par, piv, (a, 0, 0), it=6) for a in ang]; cost = max(abs(x) for x in s)
            if best is None or cost < best[0] - .05: best = (cost, p, q, piv, s)
    newpiv[bone] = best[3]
    print("%-4s pivot shift (%.1f, %.1f) max slide %.1f  %s" % (bone, best[1], best[2], best[0], [round(x, 1) for x in best[4]]), flush=True)
newpiv["MC1"] = BM["MC1"][:3, 3] + BM["MC1"][:3, :3] @ np.array([0, 12, -3]) / 1000

mw = {n: o.matrix_world.copy() for n, o in objs.items()}
bpy.ops.object.mode_set(mode="EDIT")
for b in rig.data.edit_bones: b.use_connect = False
for n, p in newpiv.items():
    b = rig.data.edit_bones[n]; d = Vector(p) - b.head; b.head += d; b.tail += d
bpy.ops.object.mode_set(mode="OBJECT"); bpy.context.view_layer.update()
for n, o in objs.items(): o.matrix_world = mw[n]
bpy.context.view_layer.update()
assert max(np.abs(np.array(o.matrix_world) - np.array(mw[n])).max() for n, o in objs.items()) < 1e-4
BM = {b.name: np.array(b.matrix_local) for b in rig.data.bones}; M0 = sc.mats()
kin.add_slide_bones(rig, list(PARENT))
for bone, par in PARENT.items():
    c = limits(bone); piv = BM[bone][:3, 3]
    # angles past the limits included so clamped values still interpolate
    T = [(R(a), slide(bone, par, piv, (a, 0, 0), it=10)) for a in sorted(set(np.linspace(math.degrees(c.min_x), math.degrees(c.max_x), 7)) | {0.0})]
    T = [(a, 0.0 if a == 0 else s) for a, s in T]; kin.drive_slide(rig, bone, T)
    print(bone, "slides", [(round(math.degrees(a)), round(s, 1)) for a, s in T], flush=True)

# ---- thumb CMC: carve the trapezium (and what else the base touches) by the swept MC1 ----
c = limits("MC1"); c.min_x, c.max_x, c.min_z, c.max_z, c.min_y, c.max_y = -R(25), R(20), -R(12), R(30), 0, 0
kin_piv = BM["MC1"][:3, 3]
def mm(n):
    V, F = kin.mesh_arrays(objs[n]); M = np.array(objs[n].matrix_world); return (V @ M[:3, :3].T + M[:3, 3]) * 1000, F
Vm, Fm = mm("MC1"); bm = BVHTree.FromPolygons([Vector(v) for v in Vm], Fm)
SW = [rotated("MC1", kin_piv, (x, 0, z)) for x in (-25, -18, -10, 0, 10, 20) for z in (-12, 0, 15, 30)]
for host in ("Trapezium", "Trapezoid", "MC2"):
    V, F = mm(host); g = BL.grid_for(V, 3, .3); P = np.stack([g.X.ravel(), g.Y.ravel(), g.Z.ravel()], 1).astype(float)
    b = BVHTree.FromPolygons([Vector(v) for v in V], F); near = np.linalg.norm(P - Vm.mean(0), axis=1) < 45
    d0 = kin.sd(b, P, 5.0); d = d0.copy()
    idx = np.nonzero(near & (d0 < .6))[0]
    for T in SW:
        Q = (P[idx] / 1000 - T[:3, 3]) @ T[:3, :3] * 1000; ok = ((Q > Vm.min(0) - 2) & (Q < Vm.max(0) + 2)).all(1)
        if ok.any(): j = idx[ok]; d[j] = np.maximum(d[j], GAP * .6 - kin.sd(bm, Q[ok], 3.0))
    rem = ((d0 < 0) & (d > 0)).sum() * .027
    print("carve", host, "%.0f of %.0f mm3" % (rem, (d0 < 0).sum() * .027), flush=True)
    if rem < 1: continue
    f = d.reshape(g.X.shape).astype(np.float32); f = np.maximum(blur(f, 1.0), f - .15)
    t = S.to_object(g, f, "_tmp", coll=bpy.context.scene.collection); V, F = kin.mesh_arrays(t); V, F, k = kin.keep_largest(V, F)
    o = objs[host]; Mi = np.linalg.inv(np.array(o.matrix_world)); V = V / 1000 if np.abs(V).max() > 1 else V
    V = V @ Mi[:3, :3].T + Mi[:3, 3]; mats = list(o.data.materials); me = bpy.data.meshes.new(host); me.from_pydata(V.tolist(), [], F); me.update()
    for m in mats: me.materials.append(m)
    for p in me.polygons: p.use_smooth = True
    o.data = me; bpy.data.objects.remove(t)

# ---- side-to-side limits: a finger stops before it runs into its neighbour ----
for n, lo, hi in (("PP2", -10, 20), ("PP3", -6, 6), ("PP4", -12, 6), ("PP5", -20, 8), ("PP1", -6, 6)):
    c = limits(n); c.min_z, c.max_z = R(lo), R(hi)
# ---- sesamoids glide: 75% of the MCP angle, about the MCP pivot, carried by the metacarpal ----
for host, pp, k in (("MC1", "PP1", .75),):      # MC5 sesamoid simply rides on PP5
    ses = [o for n, o in objs.items() if n.startswith("Sesamoid_" + host)]; mw = [o.matrix_world.copy() for o in ses]
    bpy.ops.object.mode_set(mode="EDIT"); eb = rig.data.edit_bones; b = eb.new("Ses" + host); p = eb[pp]
    b.head, b.tail, b.roll = p.head, p.tail, p.roll; b.parent = p.parent; b.use_connect = False; b.hide_select = True
    bpy.ops.object.mode_set(mode="OBJECT")
    pb = rig.pose.bones["Ses" + host]; pb.rotation_mode = "XYZ"
    fc = pb.driver_add("rotation_euler", 0); d = fc.driver; d.type = "SUM"; v = d.variables.new(); v.type = "TRANSFORMS"
    t = v.targets[0]; t.id = rig; t.bone_target = pp; t.transform_type = "ROT_X"; t.transform_space = "LOCAL_SPACE"
    for m in list(fc.modifiers): fc.modifiers.remove(m)
    while len(fc.keyframe_points): fc.keyframe_points.remove(fc.keyframe_points[0])
    for a in (-2.0, 0.0, 2.0): fc.keyframe_points.insert(a, a * k).interpolation = "LINEAR"
    fc.update()
    for o in ses: o.parent_bone = "Ses" + host
    bpy.context.view_layer.update()
    for o, m in zip(ses, mw): o.matrix_world = m
    bpy.context.view_layer.update()

# ---- control script ----
tx = bpy.data.texts["hand_controls_ui.py"]; s = tx.as_string()
s = re.sub(r"def _side_sign\(pb\):.*?return .*?\n", '''def _side_sign(pb):
    # +1 if a +Z rotation swings this bone toward the thumb side. Rest-bone (armature) space only: the left hand
    # is the same armature mirrored by scale.x = -1, so the same local angles give the mirrored motion.
    return 1.0 if pb.bone.matrix_local.to_3x3().col[0].x > 0 else -1.0
''', s, flags=re.S)
a, b = s.index("    if o >= 0:"), s.index("    for seg,amt in")
s = s[:a] + '''    # opposition: palmar abduction + flexion (positive); extension back into the palm plane (negative)
    P["MC1"].rotation_euler.x=math.radians(-25*o if o>=0 else -18*o)
    P["MC1"].rotation_euler.z=math.radians(18*o if o>=0 else 8*o)
''' + s[b:]
s = s.replace("(1-0.7*c)", "(1-c)")
s = s.replace("def apply(scene, context=None):", """_cache={}
def _thumb_hits(scene):
    # True if the thumb's sampled surface points are inside any finger bone (bones never pass through each other)
    from mathutils.bvhtree import BVHTree
    bpy.context.view_layer.update()
    O=bpy.data.objects; F=[x+k for k in "2345" for x in ("MC","PP","MP","DP")]
    for n in F+["PP1","DP1"]:
        if n not in _cache or _cache[n][0] != O[n].data.as_pointer():
            me=O[n].data; V=[v.co.copy() for v in me.vertices]
            _cache[n]=(me.as_pointer(), V[::max(1,len(V)//500)], BVHTree.FromPolygons(V,[tuple(p.vertices) for p in me.polygons]))
    for a in ("DP1","PP1"):
        for f in F:
            for p,q in ((a,f),(f,a)):
                m=O[q].matrix_world.inverted() @ O[p].matrix_world; t=_cache[q][2]
                for v in _cache[p][1]:
                    w=m @ v; c,n,_,d=t.find_nearest(w,0.006)
                    if c is not None and ((w-c).dot(n)<0 or d<0.0004): return True
    return False

def apply(scene, context=None):
    _pose(scene, 1.0)
    for f in (0.85,0.7,0.55,0.4,0.25,0.1,0.0,-0.3,-0.6):   # thumb gives way instead of entering a finger
        if not _thumb_hits(scene): break
        _pose(scene, f)

def _pose(scene, give):""")
s = s.replace("t=s.thumb_curl; o=s.thumb_opposition", "t=s.thumb_curl*max(give,0); o=s.thumb_opposition*give if give>=0 else give")
s = s.replace("for this right hand", "for the right hand"); tx.clear(); tx.write(s)
bpy.ops.wm.save_as_mainfile(filepath=B_ + "testing_25_11_2026_3_hand/human_hand_stage2.blend"); print("DONE")
