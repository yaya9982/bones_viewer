"""Lumbar discs as a height field between the two finished endplates (always one shell, genus 0).
blender -b human_skeleton_stage1.blend --python discs.py"""
import bpy, sys, numpy as np
B_ = r"C:/Users/USER/Desktop/coding/claude_code_project/blender/"
sys.path[:0] = [B_ + "testing_25_11_2026_5_torso/scripts", B_ + "testing_25_11_2026_7_lower/scripts"]
import build_torso as BT, lower_load as LL, kin
from mathutils import Vector
BT.prepare(); o, sc = BT.ST["o"], BT.ST["sc"]
low = {n: ((V - o) * sc, F) for n, (V, F) in LL.load_all().items() if n.startswith("Disc")}
UPDOWN = {"Disc_T12": ("T12", "L1"), "Disc_L1": ("L1", "L2"), "Disc_L2": ("L2", "L3"), "Disc_L3": ("L3", "L4"), "Disc_L4": ("L4", "L5"), "Disc_L5": ("L5", "Sacrum")}
_, cart = BT.materials(); GAP = 0.35; H = 0.4


def smooth2(A, W, s):
    r = int(3 * s); k = np.exp(-np.arange(-r, r + 1) ** 2 / (2 * s * s)); k /= k.sum()
    def c(M):
        for ax in (0, 1): M = np.apply_along_axis(lambda v: np.convolve(v, k, "same"), ax, M)
        return M
    return c(A * W) / np.maximum(c(W.astype(float)), 1e-6)


for n, (a, b) in UPDOWN.items():
    V, F = low[n]; c = V.mean(0); ax = np.linalg.svd(V - c, full_matrices=False)[2][2]; ax = ax if ax[2] > 0 else -ax
    e1 = np.array([1.0, 0, 0]); e1 -= ax * (e1 @ ax); e1 /= np.linalg.norm(e1); e2 = np.cross(ax, e1); R3 = np.stack([e1, e2, ax])
    T = np.array([[f[0], f[i], f[i + 1]] for f in F for i in range(1, len(f) - 1)]); rng = np.random.default_rng(0); k = rng.integers(0, len(T), 30000)
    Q = ((V[T[k]] * rng.dirichlet((1, 1, 1), 30000)[:, :, None]).sum(1) - c) @ R3.T; th = np.arctan2(Q[:, 1], Q[:, 0]); r = np.hypot(Q[:, 0], Q[:, 1]); nb = 72
    Rr = np.array([np.percentile(r[np.abs((th - (i - nb / 2) * 2 * np.pi / nb + np.pi) % (2 * np.pi) - np.pi) < .06], 98) for i in range(nb)])
    Rr = sum(np.roll(Rr, s) for s in (-2, -1, 0, 1, 2)) / 5; m = Rr.max() + 3; u = np.arange(-m, m, H); U, Vv = np.meshgrid(u, u, indexing="ij")
    ang = (np.arctan2(Vv, U) + np.pi) / (2 * np.pi) * nb; i0 = np.floor(ang).astype(int) % nb; fr = ang - np.floor(ang)
    rad = np.hypot(U, Vv) - (Rr[i0] * (1 - fr) + Rr[(i0 + 1) % nb] * fr); w = np.arange(-14, 14.01, H)
    fa, fb = BT.built_bvh(a)[0], BT.built_bvh(b)[0]; sel = np.argwhere(rad < 1.0); top = np.zeros_like(U); bot = np.zeros_like(U); ok = np.zeros(U.shape, bool)
    for i, j in sel:
        # march from the mid-plane to each endplate with rays (first hit)
        P = c + R3.T @ np.array([U[i, j], Vv[i, j], 0.0]); t = []
        for f, sg in ((fa, 1), (fb, -1)):
            h = f.ray_cast(Vector(P - ax * sg * 4), Vector(ax * sg), 22)                 # start 4 mm on the far side: the plane may lie inside the bone
            t.append(h[3] - 4 if h[0] is not None and h[1].dot(Vector(ax * sg)) < 0 else np.nan)
        if not np.isnan(t).any() and t[0] + t[1] > 1.0 and max(t) < 14: top[i, j], bot[i, j], ok[i, j] = t[0] - GAP, -t[1] + GAP, True
    ok2 = ok & (rad < -.5)
    st, sb = smooth2(top, ok2, 1.5), smooth2(bot, ok2, 1.5)
    # columns past the endplate rim: extend the smoothed rim values outward
    for _ in range(40):
        kn = smooth2(ok2.astype(float), np.ones_like(U), 1.0) > .05; grow = kn & ~ok2
        if not grow.any(): break
        tt, bb = smooth2(st, ok2, 1.5), smooth2(sb, ok2, 1.5); st[grow], sb[grow] = tt[grow], bb[grow]; ok2 |= grow
    d = np.maximum(np.maximum(w[None, None] - st[..., None], sb[..., None] - w[None, None]), (rad + .4)[..., None]).astype(np.float32)
    # final clearance from the finished bones (and facets)
    lo = np.array([u[0], u[0], w[0]]); idx = np.argwhere(d < .8); P = (lo + idx * H) @ R3 + c
    for f in (fa, fb):
        dm = kin.sd(f, P, 6.0); d[tuple(idx.T)] = np.maximum(d[tuple(idx.T)], .3 - dm)
    d = np.maximum(BT.blur(d, 1.2), d - .05)
    g = type("G", (), {})(); g.h, g.lo = H, lo
    ob = BT.S.to_object(g, d.astype(np.float32), "_d"); L, Fq = kin.mesh_arrays(ob); L, Fq, pc = kin.keep_largest(L, Fq)
    L = (L * 1000 @ R3 + c) / 1000; me = bpy.data.meshes.new(n); me.from_pydata(L.tolist(), [], Fq); me.update(); me.materials.append(cart)
    for p in me.polygons: p.use_smooth = True
    bpy.data.objects[n].data = me; bpy.data.objects.remove(ob)
    print("DISC", n, "pieces", pc, "genus", (2 - (len(me.vertices) - len(me.edges) + len(me.polygons))) / 2, "mid height %.1f ant %.1f post %.1f" % tuple(float(np.median((st - sb)[M])) for M in (np.hypot(U, Vv) < 4, (np.abs(U) < 4) & (Vv < -10) & (rad < -3), (np.abs(U) < 4) & (Vv > 8) & (rad < -3))), flush=True)
bpy.ops.wm.save_mainfile(); print("DONE")
