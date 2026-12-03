"""Shared joint tools: closed-mesh SDF helpers, signed min-distance between posed meshes, and 'guided joints'
(a hinge whose moving bone slides along its own axis so the joint gap stays constant while it turns; the
slide is stored as native Blender driver curves, so it needs no script to run)."""
import bpy, numpy as np, math, random
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
SKIP = {"Floor", "REF_BP3D"}


def mesh_arrays(o, evaluated=False):
    me = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh() if evaluated else o.data
    V = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", V)
    return V.reshape(-1, 3).astype(np.float64), [tuple(p.vertices) for p in me.polygons]


def islands(V, F):
    par = list(range(len(V)))
    def f(i):
        while par[i] != i: par[i] = par[par[i]]; i = par[i]
        return i
    for t in F:
        for a in t[1:]:
            x, y = f(t[0]), f(a)
            if x != y: par[x] = y
    return np.array([f(i) for i in range(len(V))])


def keep_largest(V, F):
    r = islands(V, F); u, c = np.unique(r, return_counts=True); k = r == u[c.argmax()]
    m = -np.ones(len(V), int); m[k] = np.arange(k.sum())
    return V[k], [tuple(int(m[a]) for a in t) for t in F if k[t[0]]], len(u)


def sd(b, P, maxd=None):
    """signed distance to a closed outward-normal mesh BVH."""
    out = np.empty(len(P)); f = b.find_nearest
    for i, p in enumerate(P):
        v = Vector(p); c, n, _, d = f(v) if maxd is None else f(v, maxd)
        out[i] = maxd if c is None else (d if (v - c).dot(n) >= 0 else -d)
    return out


class Scene:
    """bones' meshes cached in local coords; poses read from Blender's matrix_world. Distances in mm."""
    def __init__(self, objs, step=3, reach=6.0):
        self.o = {o.name: o for o in objs}; self.R = reach / 1000; self.V = {}; self.B = {}
        for o in objs:
            V, F = mesh_arrays(o); self.B[o.name] = BVHTree.FromPolygons([Vector(v) for v in V], F)
            self.V[o.name] = V[::step]
    def mats(self):
        bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
        return {n: np.array(o.evaluated_get(dg).matrix_world) for n, o in self.o.items()}
    def world(self, n, M): return self.V[n] @ M[n][:3, :3].T + M[n][:3, 3]
    def pair(self, a, b, M, W=None, reach=None):
        R = self.R if reach is None else reach / 1000; best = R * 1000 + 1
        W = W or {a: self.world(a, M), b: self.world(b, M)}
        for p, q in ((a, b), (b, a)):
            lo, hi = W[q].min(0) - R, W[q].max(0) + R; w = W[p]; w = w[((w > lo) & (w < hi)).all(1)]
            if not len(w): continue
            Mi = np.linalg.inv(M[q]); l = w @ Mi[:3, :3].T + Mi[:3, 3]
            best = min(best, sd(self.B[q], l, R).min() * 1000)
        return best
    def all_pairs(self, within=None):
        M = self.mats(); W = {n: self.world(n, M) for n in self.o}; D = {}
        bb = {n: (w.min(0), w.max(0)) for n, w in W.items()}; N = sorted(self.o)
        for i, a in enumerate(N):
            for b in N[i + 1:]:
                if within and not (a in within or b in within): continue
                if (bb[a][0] - self.R > bb[b][1]).any() or (bb[b][0] - self.R > bb[a][1]).any(): continue
                d = self.pair(a, b, M, W)
                if d < self.R * 1000: D[a, b] = round(float(d), 2)
        return D


def floating(D, names, thr):
    adj = {n: set() for n in names}
    for (a, b), d in D.items():
        if d <= thr: adj[a].add(b); adj[b].add(a)
    seen = set(); comps = []
    for n in names:
        if n in seen: continue
        st = [n]; c = set()
        while st:
            x = st.pop()
            if x not in c: c.add(x); st += adj[x]
        seen |= c; comps.append(sorted(c))
    return sorted(comps, key=len)[:-1]


def add_slide_bones(rig, names):
    """per joint bone X a child 'X.slide' with the same frame: X turns, X.slide shifts along its own Y (driven).
    Children of X and the meshes parented to X move under X.slide (world placement kept)."""
    bpy.context.view_layer.objects.active = rig
    bpy.context.view_layer.update(); kids = [o for o in rig.children if o.parent_bone in names]
    mw = {o.name: o.matrix_world.copy() for o in kids}
    bpy.ops.object.mode_set(mode="EDIT"); eb = rig.data.edit_bones
    for n in names:
        b = eb[n]; s = eb.new(n + ".slide"); s.head, s.tail, s.roll = b.head, b.tail, b.roll
        for c in list(b.children):
            if c != s: c.use_connect = False; c.parent = s
        s.parent = b; s.use_connect = False; s.hide_select = True
    bpy.ops.object.mode_set(mode="OBJECT"); bpy.context.view_layer.update()
    for o in kids: o.parent_bone = o.parent_bone + ".slide"
    bpy.context.view_layer.update()
    for o in kids: o.matrix_world = mw[o.name]
    bpy.context.view_layer.update()


def drive_slide(rig, bone, table, axis="X"):
    """location.y of bone.slide = curve(table) of the bone's final (limit-clamped) local rotation.
    table: [(angle rad, slide mm)]"""
    pb = rig.pose.bones[bone + ".slide"]; pb.driver_remove("location", 1)
    fc = pb.driver_add("location", 1); dr = fc.driver; dr.type = "SUM"
    for v in list(dr.variables): dr.variables.remove(v)
    v = dr.variables.new(); v.type = "TRANSFORMS"; t = v.targets[0]; t.id = rig; t.bone_target = bone
    t.transform_type = "ROT_" + axis; t.transform_space = "LOCAL_SPACE"; t.rotation_mode = "XYZ"
    for m in list(fc.modifiers): fc.modifiers.remove(m)
    while len(fc.keyframe_points): fc.keyframe_points.remove(fc.keyframe_points[0])
    for a, s in table:
        k = fc.keyframe_points.insert(a, s / 1000); k.interpolation = "LINEAR"
    fc.extrapolation = "CONSTANT"; fc.update()


def facing(sc, a, b, M, thr=3.0):
    """how much surface of a and b face each other closer than thr mm (vertex count; grids are near uniform)."""
    n = 0
    for p, q in ((a, b), (b, a)):
        w = sc.world(p, M); wq = sc.world(q, M); t = thr / 1000; w = w[((w > wq.min(0) - t) & (w < wq.max(0) + t)).all(1)]
        if len(w):
            Mi = np.linalg.inv(M[q]); l = w @ Mi[:3, :3].T + Mi[:3, 3]; f = sc.B[q].find_nearest; n += sum(f(Vector(v), t)[0] is not None for v in l)
    return n
