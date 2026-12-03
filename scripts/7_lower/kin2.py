"""Joint solver + rig helpers on top of kin.Scene."""
import bpy, numpy as np, math
from mathutils import Matrix, Euler


class Hinges:
    """pure-numpy joint solver on a Scene at its rest pose. R0 = 3x3 bone axes (x hinge, y along child, z up)."""
    def __init__(self, sc, gap=0.8): self.sc, self.M0, self.gap = sc, sc.mats(), gap
    def rotated(self, R0, piv, eul, s=0.0):
        Rw = R0 @ np.array(Euler([math.radians(a) for a in eul]).to_matrix()) @ R0.T
        T = np.eye(4); T[:3, :3] = Rw; T[:3, 3] = piv - Rw @ piv + Rw @ R0 @ np.array([0, s / 1000, 0]); return T
    def gap_at(self, parents, movers, R0, piv, eul, s=0.0):
        T = self.rotated(R0, piv, eul, s); M = dict(self.M0)
        for m in movers: M[m] = T @ self.M0[m]
        return min(self.sc.pair(p, m, M, reach=10) for p in parents for m in movers)
    def slide(self, parents, movers, R0, piv, eul, lo=-6, hi=9, it=8):
        for _ in range(it):
            m = (lo + hi) / 2
            if self.gap_at(parents, movers, R0, piv, eul, m) < self.gap: lo = m
            else: hi = m
        return hi
    def best_pivot(self, parents, movers, R0, start, angs, P, Q, it=6):
        best = None
        for p in P:
            for q in Q:
                piv = start + R0 @ np.array([0, p, q]) / 1000
                s = [self.slide(parents, movers, R0, piv, (a, 0, 0), it=it) for a in angs]; c = max(map(abs, s))
                if best is None or c < best[0] - .05: best = (c, p, q, piv, s)
        return best


def axes(y, up):
    """3x3 (columns x,y,z) with y along the bone and z nearest to `up`."""
    y = np.array(y, float) / np.linalg.norm(y); z = np.array(up, float); z = z - y * (z @ y); z /= np.linalg.norm(z)
    return np.stack([np.cross(y, z), y, z], 1)


def add_bone(eb, name, R0, piv, length, parent=None):
    b = eb.new(name); M = np.eye(4); M[:3, :3] = R0; M[:3, 3] = piv
    b.head = (0, 0, 0); b.tail = (0, length, 0); b.matrix = Matrix(M.tolist()); b.length = length
    b.parent = parent; b.use_connect = False; return b


def limit(rig, bone, x=(0, 0), y=(0, 0), z=(0, 0)):
    pb = rig.pose.bones[bone]; pb.rotation_mode = "XYZ"; pb.lock_location = (True,) * 3; pb.lock_scale = (True,) * 3
    c = pb.constraints.get("Limit Rotation") or pb.constraints.new("LIMIT_ROTATION")
    c.owner_space = "LOCAL"; c.use_transform_limit = True; c.use_limit_x = c.use_limit_y = c.use_limit_z = True
    for a, (lo, hi) in zip("xyz", (x, y, z)): setattr(c, "min_" + a, math.radians(lo)); setattr(c, "max_" + a, math.radians(hi))
    return c


def parent_meshes(rig, mapping, objs):
    bpy.context.view_layer.update()
    for n, b in mapping.items():
        o = objs[n]; mw = o.matrix_world.copy(); o.parent = rig; o.parent_type = "BONE"; o.parent_bone = b
        bpy.context.view_layer.update(); o.matrix_world = mw
    bpy.context.view_layer.update()


def add_follower(rig, name, src, objs, k, axis=0, parent=None):
    """bone `name` at bone `src`'s frame, turning k x src's local rotation about `axis` (sesamoids, patella)."""
    mw = [o.matrix_world.copy() for o in objs]; bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="EDIT"); eb = rig.data.edit_bones; b = eb.new(name); p = eb[src]
    b.head, b.tail, b.roll = p.head, p.tail, p.roll; b.parent = eb[parent] if parent else p.parent; b.use_connect = False; b.hide_select = True
    bpy.ops.object.mode_set(mode="OBJECT")
    pb = rig.pose.bones[name]; pb.rotation_mode = "XYZ"; fc = pb.driver_add("rotation_euler", axis); d = fc.driver; d.type = "SUM"
    v = d.variables.new(); v.type = "TRANSFORMS"; t = v.targets[0]; t.id = rig; t.bone_target = src
    t.transform_type = "ROT_" + "XYZ"[axis]; t.transform_space = "LOCAL_SPACE"
    for m in list(fc.modifiers): fc.modifiers.remove(m)
    while len(fc.keyframe_points): fc.keyframe_points.remove(fc.keyframe_points[0])
    for a in (-3.0, 0.0, 3.0): fc.keyframe_points.insert(a, a * k).interpolation = "LINEAR"
    fc.update()
    for o in objs: o.parent = rig; o.parent_type = "BONE"; o.parent_bone = name
    bpy.context.view_layer.update()
    for o, m in zip(objs, mw): o.matrix_world = m
    bpy.context.view_layer.update()


def drive_vec(rig, bone, table, src=None, axis="X"):
    """bone.location (its own local frame, m) = curve of src's local rotation; table [(angle rad, (x,y,z))]."""
    pb = rig.pose.bones[bone]; src = src or bone.replace(".slide", "")
    for i in range(3):
        pb.driver_remove("location", i)
        if max(abs(v[i]) for _, v in table) < 1e-6: pb.location[i] = 0; continue
        fc = pb.driver_add("location", i); dr = fc.driver; dr.type = "SUM"; v = dr.variables.new(); v.type = "TRANSFORMS"
        t = v.targets[0]; t.id = rig; t.bone_target = src; t.transform_type = "ROT_" + axis; t.transform_space = "LOCAL_SPACE"
        for m in list(fc.modifiers): fc.modifiers.remove(m)
        while len(fc.keyframe_points): fc.keyframe_points.remove(fc.keyframe_points[0])
        for a, d in table: fc.keyframe_points.insert(a, d[i]).interpolation = "LINEAR"
        fc.extrapolation = "CONSTANT"; fc.update()


def settle(cost, v0, steps=(1.0, .5, .25, .12), cap=6.0):
    """coordinate descent on a 3-vector (mm) starting at v0."""
    v = np.array(v0, float); c = cost(v)
    for h in steps:
        moved = True
        while moved:
            moved = False
            for i in range(3):
                for sg in (h, -h):
                    w = v.copy(); w[i] += sg
                    if np.abs(w).max() > cap: continue
                    k = cost(w)
                    if k < c - 1e-4: v, c, moved = w, k, True
    return v, c


def settle_n(cost, v0, scale, cap, steps=(1.0, .5, .25, .12)):
    """coordinate descent in n dims; scale = step unit per dim, cap = max |v| per dim."""
    v = np.array(v0, float); c = cost(v); scale, cap = np.array(scale, float), np.array(cap, float)
    for h in steps:
        moved, it = True, 0
        while moved and it < 40:
            moved = False; it += 1
            for i in range(len(v)):
                for sg in (h, -h):
                    w = v.copy(); w[i] += sg * scale[i]
                    if abs(w[i]) > cap[i]: continue
                    k = cost(w)
                    if k < c - 1e-4: v, c, moved = w, k, True
    return v, c


def drive_curves(rig, bone, src, axis, table, prop="location", smooth=True):
    """bone.<prop>[i] = smooth curve of src's local rotation; table [(angle rad, 3-vector)]."""
    pb = rig.pose.bones[bone]; pb.rotation_mode = "XYZ"
    for i in range(3):
        pb.driver_remove(prop, i)
        if max(abs(v[i]) for _, v in table) < 1e-6: continue
        fc = pb.driver_add(prop, i); dr = fc.driver; dr.type = "SUM"; v = dr.variables.new(); v.type = "TRANSFORMS"
        t = v.targets[0]; t.id = rig; t.bone_target = src; t.transform_type = "ROT_" + axis; t.transform_space = "LOCAL_SPACE"; t.rotation_mode = "XYZ"
        for m in list(fc.modifiers): fc.modifiers.remove(m)
        while len(fc.keyframe_points): fc.keyframe_points.remove(fc.keyframe_points[0])
        for a, d in table:
            k = fc.keyframe_points.insert(a, d[i]); k.interpolation = "BEZIER" if smooth else "LINEAR"; k.handle_left_type = k.handle_right_type = "AUTO_CLAMPED"
        fc.extrapolation = "CONSTANT"; fc.update()


HITS = """
import bpy
_cache={}
def _tree(n):
    from mathutils.bvhtree import BVHTree
    me=bpy.data.objects[n].data
    if n not in _cache or _cache[n][0]!=me.as_pointer():
        V=[v.co.copy() for v in me.vertices]
        _cache[n]=(me.as_pointer(), V[::max(1,len(V)//700)], BVHTree.FromPolygons(V,[tuple(p.vertices) for p in me.polygons]))
    return _cache[n]
def _hits(moving, fixed, reach=0.006):
    # True if any sampled surface point of a moving bone is inside a fixed bone (or the other way round)
    bpy.context.view_layer.update(); O=bpy.data.objects
    for a in moving:
        for b in fixed:
            for p,q in ((a,b),(b,a)):
                m=O[q].matrix_world.inverted() @ O[p].matrix_world; V,t=_tree(p)[1],_tree(q)[2]
                for v in V:
                    w=m @ v; c,n,_,d=t.find_nearest(w,reach)
                    if c is not None and (w-c).dot(n)<0: return True
    return False
"""
