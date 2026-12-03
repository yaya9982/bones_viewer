"""Corrections after fact-check fc1/fc3:  blender -b human_skeleton_stage1.blend --python fix1.py  -> stage2
 - sacral canal (S1 dip -> sacral hiatus) with branches to the foramina (donor sacrum was solid)
 - patella a further +5 z / -3 y mm; sacrococcygeal disc; pubic disc fills the whole symphysis
 - lumbar discs: outline follows the two real endplate rims (+0.8 bulge), so no lip past S1 or into the canal"""
import bpy, sys, numpy as np
B_ = r"C:/Users/USER/Desktop/coding/claude_code_project/blender/"
sys.path[:0] = [B_ + "testing_25_11_2026_5_torso/scripts", B_ + "testing_25_11_2026_7_lower/scripts"]
import build_torso as BT, lower_load as LL, kin
from mathutils import Vector
from mathutils.geometry import convex_hull_2d
OB = bpy.data.objects; BT.prepare(); o, sc = BT.ST["o"], BT.ST["sc"]; _, cart = BT.materials(); bone = OB["L1"].data.materials[0]
coll = bpy.data.collections["LowerBody"]; mx = LL.MX * sc


def arr(n): V, F = kin.mesh_arrays(OB[n]); return V * 1000, F
def tree(n): V, F = arr(n); return kin.BVHTree.FromPolygons([Vector(v) for v in V], F)
def genus(me): return (2 - (len(me.vertices) - len(me.edges) + len(me.polygons))) / 2
def put(n, V, F, mat):
    me = bpy.data.meshes.new(n); me.from_pydata(V.tolist(), [], F); me.update(); me.materials.append(mat)
    for p in me.polygons: p.use_smooth = True
    ob = OB.get(n)
    if ob is None: ob = bpy.data.objects.new(n, me); coll.objects.link(ob)
    ob.data = me; return me
def mesh(g, d):
    t = BT.S.to_object(g, d.astype(np.float32), "_t"); V, F = kin.mesh_arrays(t); bpy.data.objects.remove(t); return kin.keep_largest(V, F)
def pts(g): return np.stack([g.X.ravel(), g.Y.ravel(), g.Z.ravel()], 1).astype(float)


# ---- patella ----
for s in "LR":
    V, F = arr("Patella_" + s); put("Patella_" + s, (V + (0, -3.0, 5.0)) / 1000, F, bone)
# ---- sacral canal ----
Vs, Fs = arr("Sacrum"); zcap = Vs[:, 2].min(); g = BT.B.grid_for(Vs, 3, .45); b = tree("Sacrum"); d = np.full(g.X.size, 9.0, np.float32); P = pts(g)
gc = BT.S.Grid(g.lo, g.lo + (np.array(g.shape) - 1) * g.h + 2, 2.0); d = BT.sample(gc, kin.sd(b, pts(gc)).reshape(gc.X.shape).astype(np.float32), g.X, g.Y, g.Z)
nr = np.abs(d) < 5.5; d[nr] = kin.sd(b, np.stack([g.X[nr], g.Y[nr], g.Z[nr]], 1).astype(float)); d = np.maximum(d, zcap - g.Z)
K = np.array([(-94, 27, 13, 7), (-104, 28.5, 13, 6.5), (-114, 37.5, 12, 6), (-120, 43, 10.5, 5.5), (-126, 48.5, 9, 5), (-132, 53.5, 8.5, 4.5), (-138, 58.5, 8, 4.5),
              (-144, 63.5, 7, 4), (-150, 65.5, 6.5, 4), (-156, 67, 5.5, 3.5), (-162, 69, 5, 3.2), (-168, 71.5, 4.5, 3.2), (-174, 76, 4, 3.2), (-178, 80, 4, 3.0)])
yc, aa, bb = (np.interp(-g.Z, -K[:, 0], K[:, i]) for i in (1, 2, 3))
tube = (np.sqrt(((g.X - mx) / aa) ** 2 + ((g.Y - yc) / bb) ** 2) - 1) * bb * .8
tube = np.maximum(tube, np.maximum(g.Z + 92, -178 - g.Z))
for sx in (1, -1):
    for p0, p1, r in (((6, 47, -125), (19, 31, -123), 3.0), ((5, 65, -150), (16, 63, -150), 2.6), ((3, 70, -167), (12, 64, -169), 1.6)):
        q0, q1 = (np.array((mx + sx * p[0], p[1], p[2])) for p in (p0, p1)); tube = BT.S.smin(tube, BT.S.capsule(g, q0, q1, r), 1.5)
d = BT.S.smax(d, -tube, 1.0); V, F, k = mesh(g, np.maximum(BT.blur(d.astype(np.float32), .7), d - .1)); me = put("Sacrum", V, F, bone)
print("FIX sacrum pieces", k, "genus", genus(me), "volume", round((d < 0).sum() * g.h ** 3 / 1000, 1), "cm3", flush=True)
# ---- sacrococcygeal disc ----
Vc, Fc = arr("Coccyx"); Vc = Vc - (0, 0, 1.2); put("Coccyx", Vc / 1000, Fc, bone)
top = Vc[Vc[:, 2] > Vc[:, 2].max() - 1.0]; bot = arr("Sacrum")[0]; bot = bot[bot[:, 2] < bot[:, 2].min() + 1.0]; pp = np.vstack([top, bot])
g = BT.B.grid_for(pp, 3, .25); h = [pp[i, :2] for i in convex_hull_2d([Vector(p) for p in pp[:, :2].tolist()])]
d = np.maximum(BT.S.poly2d(g.X, g.Y, h) + .6, np.abs(g.Z - (top[:, 2].max() + bot[:, 2].min()) / 2) - (bot[:, 2].min() - top[:, 2].max()) / 2 + .3)
V, F, k = mesh(g, d); me = put("Disc_SacroCoccygeal", V, F, cart); print("FIX sacrococcygeal gap %.2f genus %s" % (bot[:, 2].min() - top[:, 2].max(), genus(me)))
# ---- pubic disc ----
Vl = arr("HipBone_L")[0]; Pq = Vl[(Vl[:, 0] - mx < 8.0)]; h = [Pq[i, 1:] for i in convex_hull_2d([Vector(p) for p in Pq[:, 1:].tolist()])]
g = BT.B.grid_for(np.vstack([Pq, Pq * [-1, 1, 1] + [2 * mx, 0, 0]]), 4, .35); d = np.maximum(BT.S.poly2d(g.Y, g.Z, h) + .4, np.abs(g.X - mx) - 8)
for n in ("HipBone_L", "HipBone_R"):
    s = np.argwhere(d < 1.5); d[tuple(s.T)] = np.maximum(d[tuple(s.T)], .5 - kin.sd(tree(n), (g.lo + s * g.h).astype(float), 8.0))
d = np.maximum(BT.blur(d.astype(np.float32), 2.0), d - .15); V, F, k = mesh(g, d); me = put("PubicSymphysis", V, F, cart); print("FIX pubic disc pieces", k, "genus", genus(me), (np.ptp(V, 0) * 1000).round(1))
# ---- lumbar discs ----
UPDOWN = {"Disc_T12": ("T12", "L1"), "Disc_L1": ("L1", "L2"), "Disc_L2": ("L2", "L3"), "Disc_L3": ("L3", "L4"), "Disc_L4": ("L4", "L5"), "Disc_L5": ("L5", "Sacrum")}
low = {n: ((v - o) * sc, f) for n, (v, f) in LL.load_all().items() if n.startswith("Disc")}; GAP, H, nb = .35, .4, 72


def smooth2(A, W, s):
    r = int(3 * s); k = np.exp(-np.arange(-r, r + 1) ** 2 / (2 * s * s)); k /= k.sum()
    def c(M):
        for ax in (0, 1): M = np.apply_along_axis(lambda v: np.convolve(v, k, "same"), ax, M)
        return M
    return c(A * W) / np.maximum(c(W.astype(float)), 1e-6)


def radii(th, r, q):
    R = np.array([np.percentile(r[m], q) if (m := np.abs((th - (i - nb / 2) * 2 * np.pi / nb + np.pi) % (2 * np.pi) - np.pi) < .06).any() else np.nan for i in range(nb)])
    R = np.where(np.isnan(R), np.nanmedian(R), R); return sum(np.roll(R, s) for s in (-2, -1, 0, 1, 2)) / 5


for n, (a, b_) in UPDOWN.items():
    V, F = low[n]; c = V.mean(0); ax = np.linalg.svd(V - c, full_matrices=False)[2][2]; ax = ax if ax[2] > 0 else -ax
    e1 = np.array([1.0, 0, 0]); e1 -= ax * (e1 @ ax); e1 /= np.linalg.norm(e1); e2 = np.cross(ax, e1); R3 = np.stack([e1, e2, ax])
    T = np.array([[f[0], f[i], f[i + 1]] for f in F for i in range(1, len(f) - 1)]); rng = np.random.default_rng(0); k = rng.integers(0, len(T), 30000)
    Q = ((V[T[k]] * rng.dirichlet((1, 1, 1), 30000)[:, :, None]).sum(1) - c) @ R3.T; Rs = radii(np.arctan2(Q[:, 1], Q[:, 0]), np.hypot(Q[:, 0], Q[:, 1]), 98)
    m = Rs.max() + 3; u = np.arange(-m, m, H); U, Vv = np.meshgrid(u, u, indexing="ij"); ang = (np.arctan2(Vv, U) + np.pi) / (2 * np.pi) * nb
    i0 = np.floor(ang).astype(int) % nb; fr = ang - np.floor(ang); lerp = lambda R: R[i0] * (1 - fr) + R[(i0 + 1) % nb] * fr; rr = np.hypot(U, Vv)
    w = np.arange(-14, 14.01, H); fa, fb = tree(a), tree(b_); Z2 = {0: np.full(U.shape, np.nan), 1: np.full(U.shape, np.nan)}
    for i, j in np.argwhere(rr < lerp(Rs) + 2):
        p = c + R3.T @ np.array([U[i, j], Vv[i, j], 0.0])
        for kk, (f, sg) in enumerate(((fa, 1), (fb, -1))):
            hh = f.ray_cast(Vector(p - ax * sg * 4), Vector(ax * sg), 20)
            if hh[0] is not None and -hh[1].dot(Vector(ax * sg)) > .55: Z2[kk][i, j] = sg * (hh[3] - 4)
    rim = []
    for kk in (0, 1):                                         # endplate = hits near the fitted endplate plane, central component
        M = ~np.isnan(Z2[kk]); core = M & (rr < 9); A = np.c_[U[core], Vv[core], np.ones(core.sum())]; co = np.linalg.lstsq(A, Z2[kk][core], rcond=None)[0]
        M &= np.abs(Z2[kk] - (U * co[0] + Vv * co[1] + co[2])) < 4.5; Z2[kk][~M] = np.nan; rim.append(np.minimum(radii(np.arctan2(Vv[M], U[M]), rr[M], 98.5), Rs + 1.5))
    ok2 = ~np.isnan(Z2[0]) & ~np.isnan(Z2[1]); top = np.where(ok2, Z2[0] - GAP, 0); bot = np.where(ok2, Z2[1] + GAP, 0); ok2 &= top - bot > .8
    st, sb = smooth2(top, ok2, 1.5), smooth2(bot, ok2, 1.5)
    for _ in range(50):
        kn = smooth2(ok2.astype(float), np.ones_like(U), 1.0) > .05; grow = kn & ~ok2
        if not grow.any(): break
        tt, bt = smooth2(st, ok2, 1.5), smooth2(sb, ok2, 1.5); st[grow], sb[grow] = tt[grow], bt[grow]; ok2 |= grow
    f_ = np.clip((w[None, None] - sb[..., None]) / np.maximum(st - sb, .5)[..., None], 0, 1)
    rad = rr[..., None] - (lerp(rim[0])[..., None] * f_ + lerp(rim[1])[..., None] * (1 - f_) + .8 * 4 * f_ * (1 - f_) - .3)
    d = np.maximum(np.maximum(w[None, None] - st[..., None], sb[..., None] - w[None, None]), rad).astype(np.float32)
    lo = np.array([u[0], u[0], w[0]]); idx = np.argwhere(d < .8); Pw = (lo + idx * H) @ R3 + c
    for f in (fa, fb): d[tuple(idx.T)] = np.maximum(d[tuple(idx.T)], .3 - kin.sd(f, Pw, 6.0))
    core = np.maximum(BT.blur(d, 1.6), d - .05)                # 1.6-cell blur rounds the rim and removes slivers
    g = type("G", (), {})(); g.h, g.lo = H, lo; L, Fq, pc = mesh(g, core); me = put(n, (L * 1000 @ R3 + c) / 1000, Fq, cart)
    print("FIX", n, "pieces", pc, "genus", genus(me), "size", (np.ptp(kin.mesh_arrays(OB[n])[0], 0) * 1000).round(0), flush=True)
bpy.ops.wm.save_as_mainfile(filepath=B_ + "testing_25_11_2026_7_lower/human_skeleton_stage2.blend"); print("FIX DONE")
