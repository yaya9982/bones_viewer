"""Tiny numpy SDF toolkit -> openvdb mesh, for building the skull inside Blender.
Units: millimetres. Frame: Frankfurt horizontal = z 0, porion midpoint = origin,
face toward -Y, +Z up, +X = skull's left.
"""
import numpy as np, openvdb as vdb, bpy


class Grid:
    def __init__(self, lo, hi, h):
        self.lo = np.array(lo, np.float32); self.h = h
        n = np.ceil((np.array(hi) - self.lo) / h).astype(int) + 1
        ax = [self.lo[i] + np.arange(n[i], dtype=np.float32) * h for i in range(3)]
        self.X, self.Y, self.Z = np.meshgrid(*ax, indexing="ij")
        self.shape = tuple(n)


# ---------- primitives (approximate where exact is costly) ----------
def ellipsoid(g, c, r):
    """Quilez' bounded ellipsoid approximation."""
    px, py, pz = (g.X - c[0]) / r[0], (g.Y - c[1]) / r[1], (g.Z - c[2]) / r[2]
    k0 = np.sqrt(px * px + py * py + pz * pz)
    k1 = np.sqrt((px / r[0]) ** 2 + (py / r[1]) ** 2 + (pz / r[2]) ** 2)
    return k0 * (k0 - 1.0) / np.maximum(k1, 1e-6)


def capsule(g, a, b, r):
    a = np.array(a, np.float32); b = np.array(b, np.float32); ba = b - a
    px, py, pz = g.X - a[0], g.Y - a[1], g.Z - a[2]
    t = np.clip((px * ba[0] + py * ba[1] + pz * ba[2]) / ba.dot(ba), 0, 1)
    if np.ndim(r) == 0:
        rr = r
    else:
        rr = r[0] + (r[1] - r[0]) * t  # tapered capsule (approx)
    return np.sqrt((px - t * ba[0]) ** 2 + (py - t * ba[1]) ** 2 + (pz - t * ba[2]) ** 2) - rr


def rbox(g, c, half, r=0.0):
    qx = np.abs(g.X - c[0]) - half[0] + r
    qy = np.abs(g.Y - c[1]) - half[1] + r
    qz = np.abs(g.Z - c[2]) - half[2] + r
    out = np.sqrt(np.maximum(qx, 0) ** 2 + np.maximum(qy, 0) ** 2 + np.maximum(qz, 0) ** 2)
    return out + np.minimum(np.maximum(qx, np.maximum(qy, qz)), 0) - r


def halfspace(g, p, n):
    n = np.array(n, np.float32); n /= np.linalg.norm(n)
    return (g.X - p[0]) * n[0] + (g.Y - p[1]) * n[1] + (g.Z - p[2]) * n[2]


# ---------- operators ----------
def smin(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
    return b + (a - b) * h - k * h * (1 - h)


def smax(a, b, k):
    return -smin(-a, -b, k)


def sub(a, b, k=0.0):
    """a minus b"""
    return smax(a, -b, k) if k else np.maximum(a, -b)


def mirror_x(fn):
    """evaluate fn on both sides (fn takes a sign s = +1/-1) and union them"""
    return np.minimum(fn(1), fn(-1))


# ---------- output ----------
def to_object(g, sdf, name, mat=None, adaptivity=0.0, coll=None, scale=0.001):
    grid = vdb.FloatGrid()
    grid.copyFromArray(np.ascontiguousarray(sdf, dtype=np.float32))
    pts, tris, quads = grid.convertToPolygons(isovalue=0.0, adaptivity=adaptivity)
    pts = pts * g.h + g.lo  # index -> mm
    me = bpy.data.meshes.get(name)
    if me is None:
        me = bpy.data.meshes.new(name)
    else:
        me.clear_geometry()
    faces = [tuple(q) for q in quads] + [tuple(t) for t in tris]
    me.from_pydata((pts * scale).tolist(), [], faces)
    me.update()
    # openvdb winding is inward for this sign convention; flip if needed
    import bmesh
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = True
    ob = bpy.data.objects.get(name) or bpy.data.objects.new(name, me)
    ob.data = me
    c = coll or bpy.context.scene.collection
    if ob.name not in c.objects:
        c.objects.link(ob)
    if mat and not me.materials:
        me.materials.append(mat)
    return ob


# ---------- swept / extruded profiles ----------
def poly2d(u, v, pts):
    """signed distance to a closed 2D polygon (negative inside), vectorised (Quilez)."""
    pts = np.asarray(pts, np.float32); n = len(pts)
    d = (u - pts[0, 0])**2 + (v - pts[0, 1])**2
    s = np.ones_like(u)
    j = n - 1
    for i in range(n):
        ex, ey = pts[j, 0] - pts[i, 0], pts[j, 1] - pts[i, 1]
        wx, wy = u - pts[i, 0], v - pts[i, 1]
        t = np.clip((wx*ex + wy*ey) / (ex*ex + ey*ey), 0, 1)
        bx, by = wx - ex*t, wy - ey*t
        d = np.minimum(d, bx*bx + by*by)
        c1 = v >= pts[i, 1]; c2 = v < pts[j, 1]; c3 = ex*wy > ey*wx
        flip = (c1 & c2 & c3) | (~c1 & ~c2 & ~c3)
        s = np.where(flip, -s, s)
        j = i
    return s * np.sqrt(d)


def extrude_x(g, pts_yz, x0, half, r=0.0):
    """polygon in the YZ plane, extruded along X around x0 with half-thickness, rounded by r"""
    d2 = poly2d(g.Y, g.Z, pts_yz) + r
    dx = np.abs(g.X - x0) - half + r
    return np.sqrt(np.maximum(d2, 0)**2 + np.maximum(dx, 0)**2) + np.minimum(np.maximum(d2, dx), 0) - r


def sweep(g, path, prof):
    """sweep a rounded rectangle along an XY polyline.
    path: list of (x, y); prof(t)->(zc, half_w, half_h, r) with t in [0,1] along the path."""
    path = np.asarray(path, np.float32)
    seg = np.diff(path, axis=0); L = np.hypot(seg[:, 0], seg[:, 1]); cum = np.concatenate([[0], np.cumsum(L)])
    best = np.full(g.X.shape, 1e3, np.float32)
    for i in range(len(seg)):
        ax, ay = path[i]; ex, ey = seg[i]
        t = np.clip(((g.X - ax)*ex + (g.Y - ay)*ey) / (L[i]**2), 0, 1)
        lat = np.hypot(g.X - (ax + t*ex), g.Y - (ay + t*ey))
        tt = (cum[i] + t*L[i]) / cum[-1]
        zc, hw, hh, r = prof(tt)
        qx = lat - hw + r; qz = np.abs(g.Z - zc) - hh + r
        dd = np.sqrt(np.maximum(qx, 0)**2 + np.maximum(qz, 0)**2) + np.minimum(np.maximum(qx, qz), 0) - r
        best = np.minimum(best, dd)
    return best


def extrude_frame(g, origin, u, v, pts_uv, half, r=0.0):
    """polygon given in a local (u, v) plane through origin, extruded along n = u x v (half-thickness)."""
    u = np.array(u, np.float32); u /= np.linalg.norm(u)
    v = np.array(v, np.float32); v -= u * u.dot(v); v /= np.linalg.norm(v)
    n = np.cross(u, v)
    px, py, pz = g.X - origin[0], g.Y - origin[1], g.Z - origin[2]
    lu = px*u[0] + py*u[1] + pz*u[2]
    lv = px*v[0] + py*v[1] + pz*v[2]
    ln = px*n[0] + py*n[1] + pz*n[2]
    d2 = poly2d(lu, lv, pts_uv) + r
    dn = np.abs(ln) - half + r
    return np.sqrt(np.maximum(d2, 0)**2 + np.maximum(dn, 0)**2) + np.minimum(np.maximum(d2, dn), 0) - r


def curved_sheet(g, outline_yz, arch_x, half_fn, r=1.5):
    """Lateral outline (Y,Z) wrapped onto a sheet whose lateral position follows x = arch_x(y) (both sides).
    half_fn(y, z) -> half thickness. Gives one continuous body+ramus surface for the mandible."""
    d2 = poly2d(g.Y, g.Z, outline_yz) + r
    n = np.abs(np.abs(g.X) - arch_x(g.Y)) - half_fn(g.Y, g.Z) + r
    return np.sqrt(np.maximum(d2, 0)**2 + np.maximum(n, 0)**2) + np.minimum(np.maximum(d2, n), 0) - r
