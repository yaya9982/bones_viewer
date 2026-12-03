"""Ear bones + ear cavity + foramina for build_skull. Cavities/foramina are CONSTRUCTED from anatomy, not scan data."""
import bpy, os, sys, numpy as np, openvdb as vdb
HERE = os.path.dirname(os.path.abspath(__file__)); EPS = os.path.join(HERE, "..", "refs", "a3", "openear", "EPSILON"); K, MXN, RAISE = 0.97834, -0.65, 1.0
import kin, build_torso as BT
from mathutils import Vector
from mathutils.bvhtree import BVHTree
R = np.array([[.2297, -.2358, -.9442], [-.3585, .8815, -.3074], [.9049, .4091, .1179]]); T = np.array([73.683, -80.704, 1476.689])     # fc1 refit (pitch); checked by oss_chk.py
ROLL = 0.0      # -14 (r2_fc1, drum 45 -> 55 deg) broke the cavity into the jaw socket and left stray tunnels; kept 0, drum ~45 deg disclosed
h = .06


def ply(nm):
    bpy.ops.wm.ply_import(filepath=os.path.join(EPS, nm + ".ply")); o = bpy.context.object; V, F = kin.mesh_arrays(o); V = np.array([o.matrix_world @ Vector(v) for v in V])
    bpy.data.objects.remove(o); u, inv = np.unique(V.round(4), axis=0, return_inverse=True); inv = inv.ravel()
    F = [tuple(int(inv[a]) for a in f) for f in F]; F = [f for f in F if len(set(f)) == len(f)]; return u, F


def ossicles(toB):
    S = {n: ply(f) for n, f in (("Malleus", "Malleus"), ("Incus", "Incus"), ("Stapes", "Stapes"), ("_tm", "Tympanic_Membrane"))}
    S = {n: (V @ R.T + T, F) for n, (V, F) in S.items()}; c = S["_tm"][0].mean(0); a = np.radians(ROLL); ry = np.array([[np.cos(a), 0, np.sin(a)], [0, 1, 0], [-np.sin(a), 0, np.cos(a)]])
    S = {n: (toB((V - c) @ ry.T / K + c + (0, 0, RAISE)), F) for n, (V, F) in S.items()}                       # /K then *K = true size
    g = {}; lo = np.floor(min(V.min() for V in [np.min([S[n][0].min(0) for n in S], 0)]) / h)
    lo = np.floor(np.min([S[n][0].min(0) for n in S], 0) / h).astype(int) - 8; hi = np.ceil(np.max([S[n][0].max(0) for n in S], 0) / h).astype(int) + 8
    for n in ("Malleus", "Incus", "Stapes"):
        V, F = S[n]; tr = np.array([[f[0], f[i], f[i + 1]] for f in F for i in range(1, len(f) - 1)]); x = V[tr]
        if np.einsum("ij,ij->i", x[:, 0], np.cross(x[:, 1], x[:, 2])).sum() < 0: tr = tr[:, ::-1]
        G = vdb.FloatGrid.createLevelSetFromPolygons(V.astype(np.float64), triangles=tr.astype(np.uint32), transform=vdb.createLinearTransform(h), halfWidth=6.)
        A = np.empty(tuple(hi - lo + 1), np.float32); G.copyToArray(A, ijk=tuple(map(int, lo))); g[n] = BT.blur(A, .05 / h).astype(np.float32)
    out = {"_tm": S["_tm"]}; mx = toB((MXN, 0, 0))[0]
    for n in g:
        e = g[n].copy()
        for m in g:
            if m != n: e = np.maximum(e, .5 * (g[n] - g[m]) + .05)
        G = vdb.FloatGrid(float(e.max())); G.copyFromArray(e, ijk=(0, 0, 0)); p, t, q = G.convertToPolygons(isovalue=0.)
        V = (np.asarray(p) + lo) * h; F = [tuple(x) for x in np.asarray(t).reshape(-1, 3).tolist()] + [tuple(x) for x in np.asarray(q).tolist()]
        V, F, k = kin.keep_largest(V, F); tr = np.array([[f[0], f[i], f[i + 1]] for f in F for i in range(1, len(f) - 1)]); x = V[tr]
        if np.einsum("ij,ij->i", x[:, 0], np.cross(x[:, 1], x[:, 2])).sum() < 0: F = [f[::-1] for f in F]
        out[n + "_L"] = (V, F); W = V.copy(); W[:, 0] = 2 * mx - W[:, 0]; out[n + "_R"] = (W, [f[::-1] for f in F])
    return out


def caps(X, a, b, ra, rb=None):
    a, b = np.asarray(a, float), np.asarray(b, float); ab = b - a; t = np.clip(((X - a) @ ab) / (ab @ ab), 0, 1); rb = ra if rb is None else rb
    return np.linalg.norm(X - a - t[..., None] * ab, axis=-1) - (ra + (rb - ra) * t)


def box(l, sh, H, lo, hi):
    a = np.maximum(np.floor(lo / H).astype(int) - l, 0); b = np.minimum(np.ceil(hi / H).astype(int) - l, sh); return tuple(slice(int(x), int(y)) for x, y in zip(a, b))


def temporal(LD, OSS, s, MX, H, pts, toB, log):
    l, d = LD; sg = 1 if s == "L" else -1
    flip = lambda V: V if s == "L" else np.c_[2 * MX - V[:, 0], V[:, 1:]]
    tm = flip(OSS["_tm"][0]); ch = np.vstack([OSS[n + "_" + s][0] for n in ("Malleus", "Incus", "Stapes")] + [tm]); sl = box(l, d.shape, H, ch.min(0) - 9, ch.max(0) + 11)
    X = (np.stack(np.meshgrid(*[np.arange(q.start, q.stop) for q in sl], indexing="ij"), -1) + l) * H; Y = X.reshape(-1, 3); Y = Y if s == "L" else np.c_[2 * MX - Y[:, 0], Y[:, 1:]]      # work in the left frame
    dist = {}
    for n in ("Malleus_L", "Incus_L", "Stapes_L", "_tm"):
        V, F = OSS[n]; b = BVHTree.FromPolygons([Vector(v) for v in V], F); lo, hi = V.min(0) - 2.5, V.max(0) + 2.5; ok = ((Y > lo) & (Y < hi)).all(1); q = np.full(len(Y), 3.); q[ok] = kin.sd(b, Y[ok], 3.0); dist[n] = np.abs(q) if n == "_tm" else q
    st, inc = OSS["Stapes_L"][0], OSS["Incus_L"][0]; c = st.mean(0); a = np.linalg.svd(st - c, full_matrices=False)[2][0]; a = a if a @ (c - inc.mean(0)) > 0 else -a; fp = ((st - c) @ a).max(); plane = (Y - c) @ a - fp - .12
    chain = np.minimum.reduce([dist["Malleus_L"] - 1.0, dist["Incus_L"] - 1.0, dist["_tm"] - 1.0])
    cc = (OSS["_tm"][0].mean(0) + OSS["Stapes_L"][0].mean(0)) / 2 + (0, 0, 1.5); r = np.array((2.0, 4.8, 5.4)); k0 = np.linalg.norm((Y - cc) / r, axis=1); ell = k0 * (k0 - 1) / np.maximum(np.linalg.norm((Y - cc) / r ** 2, axis=1), 1e-6)
    w_ = np.maximum(1.0 - np.abs(chain - ell), 0); cav = np.maximum(np.minimum(chain, ell) - w_ * w_ / 4, plane); orig = d[sl].ravel(); eam0 = caps(Y, OSS["_tm"][0].mean(0), toB((53.5, -85.0, 1506.0)), 3.4, 4.0); cav = np.where(eam0 < 2.0, cav, np.maximum(cav, orig + .8))      # keep a 0.8 mm bony shell everywhere
    clear = np.minimum.reduce([dist["Malleus_L"], dist["Incus_L"]]) - .35; clear = np.minimum(clear, np.maximum(dist["Stapes_L"] - .35, plane))
    brk = ((clear < 0) & (orig > -.5) & (eam0 >= 2.0)); log("ossicle clearance would break out at %d voxels, centre" % brk.sum(), Y[brk].mean(0).round(1) if brk.any() else '-'); clear = np.where(eam0 < 2.0, clear, np.maximum(clear, orig + .5))
    tc = OSS["_tm"][0].mean(0); mouth = toB((53.5, -85.0, 1506.0)); eam = caps(Y, tc, mouth, 3.4, 4.0)
    vol = ((cav < 0) & (orig < 0)).sum() * H ** 3 / 1000
    allc = np.minimum.reduce([cav, clear, eam]).reshape(d[sl].shape).astype(np.float32); d[sl] = np.maximum(d[sl], -allc)
    if s == "L": log("ear cavity %.2f cm3 (norm .47-.49); drum centre" % vol, tc.round(1))


def foramina(D, H, pts, toB, MX, log):
    """TUBES: (bone list, native path on the LEFT, radius or (r0, r1)[, wall added first]); both sides."""
    for nm, bones, path, r, *wl in TUBES:
        r0, r1 = r if isinstance(r, tuple) else (r, r); r = max(r0, r1)
        for s in "LR":
            q = toB(np.array(path) + (0, 0, RAISE))
            if s == "R": q[:, 0] = 2 * MX - q[:, 0]
            for b in bones:
                b = b.replace("#", s); l, d = D[b]; sl = box(l, d.shape, H, q.min(0) - r - 3, q.max(0) + r + 3)
                if any(x.stop <= x.start for x in sl): log("tube", nm, b, "misses"); continue
                X = (np.stack(np.meshgrid(*[np.arange(x.start, x.stop) for x in sl], indexing="ij"), -1) + l) * H
                k_ = len(q) - 1; rr = [r0 + (r1 - r0) * i / k_ for i in range(k_ + 1)]; c = np.minimum.reduce([caps(X, a, e, rr[i], rr[i + 1]) for i, (a, e) in enumerate(zip(q[:-1], q[1:]))]).astype(np.float32)
                if wl:
                    g_ = toB(np.array(wl[0]) + (0, 0, RAISE))
                    if s == 'R': g_[:, 0] = 2 * MX - g_[:, 0]
                    cw = caps(X, g_[0], g_[1], wl[1]).astype(np.float32); w_ = np.maximum(1.5 - np.abs(d[sl] - cw), 0) / 1.5; d[sl] = np.minimum(d[sl], cw) - w_ * w_ * 1.5 / 4
                n = ((c < 0) & (d[sl] < 0)).sum() * H ** 3; d[sl] = np.maximum(d[sl], -c); log("tube", nm, b, "removed %.0f mm3" % n)


TUBES = [("optic canal", ["Sphenoid"], [(6.8, -110.1, 1529), (16.6, -124.2, 1529)], 2.1, [(10.4, -115.3, 1529), (12.8, -118.7, 1529)], 3.4),
         ("hypoglossal canal", ["Occipital"], [(20, -78.5, 1491.5), (12.5, -67.5, 1492)], 2.3),
         ("jugular foramen", ["Occipital", "Temporal_#"], [(29, -80, 1493), (21.5, -69, 1503)], 3.3),
         ("carotid canal", ["Temporal_#", "Sphenoid", "Occipital"], [(29.5, -88.5, 1494), (29.5, -88.5, 1500.5), (22, -89, 1502.5), (19, -90.5, 1503), (12, -95, 1504)], (2.4, 2.1)),
         ("foramen spinosum", ["Sphenoid"], [(30, -99, 1499), (30, -99, 1511)], 1.1),
         ("stylomastoid + facial canal", ["Temporal_#"], [(41.5, -79, 1490), (41.5, -79.5, 1498), (43, -79.5, 1502)], .9),
         ("infraorbital canal", ["Maxilla_#"], [(25.5, -164, 1491), (25.2, -157, 1495), (24.5, -145, 1504.5)], (1.6, 1.1)),
         ("infraorbital groove", ["Maxilla_#"], [(25.2, -155, 1498), (24.5, -140, 1507)], 1.2),
         ("incisive canal", ["Maxilla_#"], [(-.65, -166, 1468), (2.4, -163, 1484)], (2.2, 1.2))]
