"""Build skull, hyoid, teeth, ossicles as separate closed bones in the body frame:
  blender -b ../testing_25_11_2026_7_lower/human_skeleton.blend --python build_skull.py   -> human_skeleton_stage3.blend
One lattice (h=.25 built mm) for all parts: blurred SDF, then every pair split on its bisector (or the winner keeps its surface)."""
import bpy, sys, os, time, math, json, numpy as np, openvdb as vdb
B_ = r"C:/Users/USER/Desktop/coding/claude_code_project/blender/"; D_ = B_ + "testing_25_11_2026_8_skull/"
sys.path[:0] = [B_ + "testing_25_11_2026_5_torso/scripts", B_ + "testing_25_11_2026_7_lower/scripts", D_ + "scripts"]
import build_torso as BT, skull_load as SL, kin, carve
from mathutils import Vector
from mathutils.bvhtree import BVHTree
OUT = D_ + "human_skeleton_stage3.blend"; LOG = D_ + "build_log.txt"; H = .25; CLOSE = .9
open(LOG, "w").write("start %s\n" % time.ctime())


def log(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); open(LOG, "a").write(s + "\n")


bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True)
BT.prepare(); o, sc = BT.ST["o"], BT.ST["sc"]; MX = (SL.MX - o[0]) * sc
toB = lambda V: (np.asarray(V, float) - o) * sc                            # native mm -> built mm
P0, R0 = SL.load_all(CLOSE); P = {n: (toB(V), F) for n, (V, F) in P0.items()}
FINE = ("Ethmoid", "InfConcha", "Vomer", "Lacrimal", "Hyoid"); BIG = 200000
SIG = lambda n: .18 if n.startswith(FINE) else .2 if n.startswith("Tooth") else .27
isT = lambda n: n.startswith("Tooth"); UP = lambda n: n.startswith(("Tooth_1", "Tooth_2"))


def tri(F): return np.array([[f[0], f[i], f[i + 1]] for f in F for i in range(1, len(f) - 1)])


def field(V, T, sig, pad=14):
    x = V[T]
    if np.einsum("ij,ij->i", x[:, 0], np.cross(x[:, 1], x[:, 2])).sum() < 0: T = T[:, ::-1]
    g = vdb.FloatGrid.createLevelSetFromPolygons(V.astype(np.float64), triangles=T.astype(np.uint32), transform=vdb.createLinearTransform(H), halfWidth=9.0)
    l = np.floor(V.min(0) / H).astype(int) - pad; u = np.ceil(V.max(0) / H).astype(int) + pad
    a = np.empty(tuple(u - l + 1), np.float32); g.copyToArray(a, ijk=tuple(map(int, l)))
    return l, BT.blur(a, sig / H).astype(np.float32)


def over(A, Bb):
    """(slice in A, slice in B) of two lattice fields, or None"""
    (la, a), (lb, b) = A, Bb; lo = np.maximum(la, lb); hi = np.minimum(la + a.shape, lb + b.shape)
    if np.any(hi <= lo): return None
    return tuple(slice(lo[k] - la[k], hi[k] - la[k]) for k in range(3)), tuple(slice(lo[k] - lb[k], hi[k] - lb[k]) for k in range(3))


def pts(l, sh): return np.stack(np.meshgrid(*[(np.arange(sh[k]) + l[k]) * H for k in range(3)], indexing="ij"), -1)


def closed(d, r):
    """morphological closing (pinholes narrower than 2r)"""
    g = vdb.FloatGrid(float(d.max())); g.copyFromArray(d - r, ijk=(0, 0, 0)); p, t, q = g.convertToPolygons(isovalue=0.); q = np.asarray(q); T_ = np.vstack([np.asarray(t).reshape(-1, 3), q[:, [0, 1, 2]], q[:, [0, 2, 3]]])
    x = np.asarray(p)[T_]
    if np.einsum("ij,ij->i", x[:, 0], np.cross(x[:, 1], x[:, 2])).sum() < 0: T_ = T_[:, ::-1]
    G = vdb.FloatGrid.createLevelSetFromPolygons(np.asarray(p, np.float64) * H, triangles=T_.astype(np.uint32), transform=vdb.createLinearTransform(H), halfWidth=9.0); a = np.empty(d.shape, np.float32); G.copyToArray(a, ijk=(0, 0, 0)); return np.minimum(d, a + r)


def smin(a, b, k): h = np.maximum(k - np.abs(a - b), 0) / k; return np.minimum(a, b) - h * h * k / 4


D = {n: field(V, tri(F), SIG(n)) for n, (V, F) in P.items()}; log("fields", len(D), "%.1f GB" % (sum(d.nbytes for _, d in D.values()) / 1e9))

# ---- jaws: fill the too-long source sockets, give every root a bone wall, rebuild the infraorbital rim ----
WALL = 1.0
for n in [x for x in D if isT(x)]:
    q = int(n[6:]); jaw = "Mandible" if q > 30 else ("Maxilla_R" if q < 20 else "Maxilla_L")
    Vo, Fo, cr, _ = R0[n]; p, a, _ = SL.tooth_axis(q, Vo); p, cr = toB(p), cr * sc
    for src, grow, start in ((field(toB(Vo), tri(Fo), .2), .35, -.2), (D[n], WALL, -.2)):
        s = over(D[jaw], src)
        if s is None: continue
        X = pts(src[0], src[1].shape)[s[1]]; t = (X - p) @ a
        if grow == .35 and jaw == "Mandible": continue                     # the mandible has no sockets to fill
        D[jaw][1][s[0]] = smin(D[jaw][1][s[0]], np.maximum(src[1][s[1]] - grow, cr + start - t), 1.2)
for n in [x for x in D if isT(x)]:                                       # alveolar crest capped 1.8 mm past each CEJ (bevelled over 3 mm)
    q = int(n[6:]); jaw = "Mandible" if q > 30 else ("Maxilla_R" if q < 20 else "Maxilla_L"); p, a, _ = SL.tooth_axis(q, R0[n][0]); p, cr = toB(p), R0[n][2] * sc; s = over(D[jaw], D[n])
    if s is None: continue
    t = (pts(D[n][0], D[n][1].shape)[s[1]] - p) @ a; dt = D[n][1][s[1]]; D[jaw][1][s[0]] = np.maximum(D[jaw][1][s[0]], np.where(dt < 2.1, cr - .2 - t - np.maximum(dt - 1.2, 0) * 1.5, -9))
l, d = D["Vomer"]; z = (np.arange(d.shape[2]) + l[2]) * H; d[:] = np.maximum(d, (1479.6 + SL.RAISE - o[2]) * sc - z[None, None, :])     # it hung through the palate
for nm_, pt_ in (("Frontal", (-.9, -95, 512.7)), ("Parietal_L", (-1.6, 71.3, 580.6)), ("Sphenoid", (-1, -47.5, 499))):     # r2_fc2 pinholes / slit: local closing
    l, d = D[nm_]; c_ = (np.array(pt_) / H).astype(int) - l; sl_ = tuple(slice(max(int(v) - 24, 0), int(v) + 24) for v in c_); cl_ = closed(d[sl_].copy(), .8); g_ = np.stack(np.meshgrid(*[np.arange(x.start, x.stop) for x in sl_], indexing='ij'), -1)[:cl_.shape[0], :cl_.shape[1], :cl_.shape[2]]; w_ = np.linalg.norm(g_ - c_, axis=-1) < 16; d[sl_] = np.where(w_, np.minimum(d[sl_], cl_), d[sl_])
D["InfConcha_R"] = (D["InfConcha_R"][0], closed(D["InfConcha_R"][1], .8));
for s in "LR":
    l, d = D["Palatine_" + s]; y = ((np.arange(d.shape[1]) + l[1]) * H)[None, :, None]; z = ((np.arange(d.shape[2]) + l[2]) * H)[None, None, :]
    d[:] = np.maximum(d, np.minimum(y - (-114 - o[1]) * sc, z - (1496 - o[2]) * sc))     # oversized sphenoidal process clipped (fc3)
RIM = (0, 1.2, -.3) + np.array([(15.5, -167, 1503), (20, -164.3, 1501.9), (26, -162.3, 1500.8), (30, -160.9, 1499.8), (34.5, -156, 1499), (38, -153, 1501.5), (41, -150, 1504)]) + (0, 0, SL.RAISE)
for s in "LR":
  for bn in ("Maxilla_", "Zygomatic_"):
    l, d = D[bn + s]; R_ = RIM.copy()
    if s == "R": R_[:, 0] = 2 * SL.MX - R_[:, 0]
    R_ = toB(R_); lo = np.floor((R_.min(0) - 6) / H).astype(int) - l; hi = np.ceil((R_.max(0) + 6) / H).astype(int) - l; sl = tuple(slice(max(a, 0), b) for a, b in zip(lo, hi))
    X = pts(l, d.shape)[sl] if d.size < 4e7 else None; c = np.full(X.shape[:3], 9., np.float32)
    for a, b in (zip(R_[:4], R_[1:5]) if bn[0] == "M" else zip(R_[4:-1], R_[5:])):
        ab = b - a; t = np.clip(((X - a) @ ab) / (ab @ ab), 0, 1); c = np.minimum(c, np.linalg.norm(X - a - t[..., None] * ab, axis=-1) - (1.7 if a[1] < toB((0, -160.5, 0))[1] else 1.2 if bn[0] == "Z" else 1.4))
    d[sl] = smin(d[sl], c, 5.0) if bn[0] == "M" else smin(d[sl], c, 3.0)
log("jaws + rim + palate done")

# ---- ossicles (OpenEar EPSILON, CC BY 4.0), true size; cavity, ear canal and foramina carved in the source fields ----
OSS = carve.ossicles(toB)                                                  # {"Malleus_L": (V mm built, F)...}, plus "_tm"
for s in "LR": carve.temporal(D["Temporal_" + s], OSS, s, MX, H, pts, toB, log)
def gen(d, l):
    g = vdb.FloatGrid(float(d.max())); g.copyFromArray(d, ijk=(0, 0, 0)); p_, t_, q_ = g.convertToPolygons(isovalue=0.); F_ = [tuple(x) for x in np.asarray(t_).reshape(-1, 3).tolist()] + [tuple(x) for x in np.asarray(q_).tolist()]
    V_, F_, _ = kin.keep_largest(np.asarray(p_), F_); E_ = len({tuple(sorted((f[i], f[(i + 1) % len(f)]))) for f in F_ for i in range(len(f))}); return (2 - (len(V_) - E_ + len(F_))) / 2
log("GENUS Temporal_L after ear carve", gen(*D["Temporal_L"][::-1]), "R", gen(*D["Temporal_R"][::-1]))
carve.foramina(D, H, pts, toB, MX, log)
log("GENUS Temporal_L after canals", gen(*D["Temporal_L"][::-1]), "R", gen(*D["Temporal_R"][::-1]))

GAPT = {"J": .2, "T": .12}


def gap(a, b):
    if isT(a) and isT(b): return .1
    if isT(a) or isT(b): return .2
    if "Mandible" in (a, b): return 1.5
    return .3


def wins(n, m):
    """n keeps its surface against m"""
    if isT(n) != isT(m): return isT(n)
    if n.startswith("Vomer") and m.startswith(("Maxilla", "Palatine")): return False
    if m.startswith("Vomer") and n.startswith(("Maxilla", "Palatine")): return True      # the vomer stands on the palate, it does not cut it
    if n.startswith(("Vomer", "InfConcha")) and not m.startswith(("Vomer", "InfConcha")): return True
    if n.startswith("Palatine") and m.startswith("Maxilla"): return True
    return n == "Mandible" and m.startswith("Temporal")


c1 = bpy.data.objects["C1"]; V, F = kin.mesh_arrays(c1); c1b = BVHTree.FromPolygons([Vector(v * 1000) for v in V], F)
coll = bpy.data.collections.get("Skull") or bpy.data.collections.new("Skull")
if coll.name not in bpy.context.scene.collection.children: bpy.context.scene.collection.children.link(coll)
subs = {}
for k in ("Cranium", "Face", "Jaw", "Teeth", "Ossicles", "HyoidBone"):
    subs[k] = bpy.data.collections.get("Skull_" + k) or bpy.data.collections.new("Skull_" + k)
    if subs[k].name not in coll.children: coll.children.link(subs[k])
CR = ("Frontal", "Parietal", "Occipital", "Temporal", "Sphenoid", "Ethmoid")
grp = lambda n: subs["Teeth" if isT(n) else "Jaw" if n == "Mandible" else "HyoidBone" if n == "Hyoid" else "Ossicles" if n.startswith(("Malleus", "Incus", "Stapes")) else "Cranium" if n.startswith(CR) else "Face"]
cr_ = bpy.data.texts.get("CREDITS") or bpy.data.texts.new("CREDITS"); cr_.clear(); cr_.write(open(D_ + "CREDITS.txt", encoding="utf8").read()); cr_.use_fake_user = True
bone, _ = BT.materials(); enamel = bpy.data.materials.get("Tooth")
if enamel is None:
    enamel = bpy.data.materials.new("Tooth"); enamel.use_nodes = True; nd = next(x for x in enamel.node_tree.nodes if x.type == "BSDF_PRINCIPLED")
    nd.inputs["Base Color"].default_value = (.86, .80, .68, 1); nd.inputs["Roughness"].default_value = .28


def put(n, V, F, pieces=1):
    """V built mm"""
    me = bpy.data.meshes.new(n); me.from_pydata((V / 1000).tolist(), [], F); me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool)); me.update()
    me.materials.append(enamel if isT(n) else bone); ob = bpy.data.objects.get(n) or bpy.data.objects.new(n, me); ob.data = me
    if ob.name not in grp(n).objects: grp(n).objects.link(ob)
    if len(me.vertices) > BIG:                                             # flat bones: thin out the near-coplanar vertices
        bpy.context.view_layer.objects.active = ob; m = ob.modifiers.new("d", "DECIMATE"); m.ratio = BIG / len(me.vertices); bpy.ops.object.modifier_apply({"object": ob}, modifier="d") if False else None
        dg = bpy.context.evaluated_depsgraph_get(); m2 = bpy.data.meshes.new_from_object(ob.evaluated_get(dg)); ob.modifiers.clear(); ob.data = m2; me = m2
        me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool))
    import bmesh
    bm = bmesh.new(); bm.from_mesh(me); bad = sum(not e.is_manifold for e in bm.edges); ge = (2 - (len(bm.verts) - len(bm.edges) + len(bm.faces))) / 2; bm.free()
    return len(me.vertices), bad, ge


for n in D:
    t = time.time(); l, d = D[n]; e = d.copy(); v0 = (d < 0).sum(); cut = []
    for m in D:
        if m == n or wins(n, m) or (n == "Hyoid") or (m == "Hyoid"): continue
        if n.startswith(('Maxilla', 'Palatine')) and m.startswith(('Maxilla', 'Palatine')) and n[-1] != m[-1]:      # palate halves meet on the midline plane
            x_ = ((np.arange(d.shape[0]) + l[0]) * H - MX) * (1 if n[-1] == 'L' else -1); e = np.maximum(e, (.15 - x_)[:, None, None].astype(np.float32)); continue
        s = over(D[n], D[m])
        if s is None: continue
        A, Bm = d[s[0]], D[m][1][s[1]]; g = gap(n, m)
        new = np.maximum(e[s[0]], (g - Bm) if wins(m, n) else .5 * (A - Bm) + g / 2); k = ((e[s[0]] < 0) & (new >= 0)).sum()
        if k: cut.append((m, round(float(k * H ** 3)))); e[s[0]] = new
    if n == "Occipital":                                                   # atlas is finished: stay 0.8 mm off it
        ix = np.argwhere(np.abs(e) < 2.); W = (ix + l) * H; V = kin.mesh_arrays(c1)[0] * 1000; ok = ((W > V.min(0) - 2) & (W < V.max(0) + 2)).all(1); ix, W = ix[ok], W[ok]
        dc = kin.sd(c1b, W, 3.0); a = tuple(ix.T); e[a] = np.maximum(e[a], .8 - dc)
    if n.startswith("Temporal"):                                           # deeper fossa roof (superior space 2.5 mm) + medial wall cleared along the jaw's path (sweep.json from rig_head.py)
        if n.startswith("Temporal"): log("GENUS", n, "after split", gen(e, l))
        lm, dm_ = D["Mandible"]; s = over(D[n], (lm + (0, 0, 3), dm_)); e[s[0]] = np.maximum(e[s[0]], 1.5 - dm_[s[1]])
        if n.startswith("Temporal"): log("GENUS", n, "after roof", gen(e, l))
        if os.path.exists(D_ + "scripts/sweep.json"):
            S_ = json.load(open(D_ + "scripts/sweep.json")); ix = np.argwhere(e < .6); W = (ix + l) * H; c_ = (np.array(S_["cond"]) - (0, 0, 0)); sgx = 1 if n.endswith("L") else -1
            ok = (np.abs((W[:, 0] - MX) * sgx - S_["xmid"]) < 14) & (np.abs(W[:, 1] - c_[1]) < 24) & (np.abs(W[:, 2] - c_[2]) < 18); ix, W = ix[ok], W[ok]; med = np.clip((S_["xmed"] - (W[:, 0] - MX) * sgx) / 1.5 + 1, 0, 1); m_ = np.full(len(W), 9.)
            for M_ in S_["mats"]:
                Mi = np.linalg.inv(np.array(M_)); Q = (W / 1000 @ Mi[:3, :3].T + Mi[:3, 3]) * 1000; m_ = np.minimum(m_, BT.sample(type('g', (), dict(lo=lm * H, h=H)), dm_, Q[:, 0], Q[:, 1], Q[:, 2], outside=9.))
            add = 1.5 - m_; cutv = (add > 0) & (med > 0); v_ = e[tuple(ix.T)]; e[tuple(ix.T)] = np.where(cutv, np.maximum(v_, add - 3 * (1 - med)), v_); near_ = (np.abs(add) < 1.2) & (med > 0) & (W[:, 1] < c_[1] - 2); b_ = BT.blur(e, .5 / H); t_ = tuple(ix[near_].T); e[t_] = b_[t_]
    if n == "Temporal_L": log("GENUS Temporal_L after split + fossa sweep", gen(e, l))
    if n in ("Mandible", "Maxilla_L", "Maxilla_R"):                            # thin blades left between sockets are blurred away, sockets re-cut
        T_ = [x for x in D if isT(x) and ((x[6] in "34") if n == "Mandible" else (x[6] == ("2" if n.endswith("L") else "1")))]; b_ = BT.blur(e, .35 / H).astype(np.float32)
        for x in T_:
            s = over(D[n], D[x])
            if s: e[s[0]] = np.where(D[x][1][s[1]] < 2.1, np.maximum(b_[s[0]], e[s[0]] * 0 + .2 - D[x][1][s[1]]), e[s[0]])
        for x in T_:
            s = over(D[n], D[x])
            if s: e[s[0]] = np.maximum(e[s[0]], .2 - D[x][1][s[1]])
    g2 = vdb.FloatGrid(float(e.max())); g2.copyFromArray(e, ijk=(0, 0, 0)); p, tr, qd = g2.convertToPolygons(isovalue=0.)
    p = (np.asarray(p) + l) * H; F = [tuple(x) for x in np.asarray(tr).reshape(-1, 3).tolist()] + [tuple(x) for x in np.asarray(qd).tolist()]
    r_ = kin.islands(p, F); _, cc = np.unique(r_, return_counts=True); V, F, k = kin.keep_largest(p, F); Tt = tri(F); x = V[Tt]
    if np.einsum("ij,ij->i", x[:, 0], np.cross(x[:, 1], x[:, 2])).sum() < 0: F = [f[::-1] for f in F]
    nv, bad, ge = put(n, V, F); log("%-13s verts %d pieces %s nonmanifold %d genus %.0f vol kept %.1f%% cut %s %.0fs" % (n, nv, sorted(cc.tolist())[::-1][:4], bad, ge, 100 * (e < 0).sum() / v0, sorted(cut, key=lambda q: -q[1])[:4], time.time() - t))
for n, (V, F) in OSS.items():
    if n[0] != "_": log(n, put(n, V, F))
bpy.ops.wm.save_mainfile(compress=True); log("DONE", time.ctime())
