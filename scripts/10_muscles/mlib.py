"""Shared muscle-build library (run inside headless Blender). Methods chosen from research a1-a3 (see ../research/SYNTHESIS.md):
read BP3D 4.0 is-a muscle OBJ -> body frame (v-o)*sc -> thin-plate-spline field fitted to per-bone rigid moves (a1: lowest strain)
-> SDF rebuild minus bones dilated by MARGIN, overlapping muscles split on the SDF bisector -> decimate -> rig (armature + shrinkwrap OUTSIDE).
Units: mm in numpy, m in Blender."""
import bpy, os, sys, zipfile, time, json, numpy as np, bmesh
import openvdb as vdb
from mathutils import Vector
from mathutils.bvhtree import BVHTree

B_ = "C:/Users/USER/Desktop/coding/claude_code_project/blender/"
ZIP = B_ + "testing_25_11_2026_8_skull/refs/a1/bp3d/isa_BP3D_4.0_obj_99.zip"
HERE = B_ + "testing_25_11_2026_10_muscles/"
_Z = None
LOGF = None


def log(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True)
    if LOGF: LOGF.write(s + "\n"); LOGF.flush()


def read_fj(fj):
    """BP3D OBJ (mm, native frame), vertices welded (files repeat a vertex per normal)."""
    global _Z
    _Z = _Z or zipfile.ZipFile(ZIP); V, F = [], []
    for ln in _Z.read("isa_BP3D_4.0_obj_99/%s.obj" % fj).decode().splitlines():
        if ln.startswith("v "): V.append([float(x) for x in ln.split()[1:4]])
        elif ln.startswith("f "):
            f = [int(x.split("/")[0]) - 1 for x in ln.split()[1:]]; F += [[f[0], f[i], f[i + 1]] for i in range(1, len(f) - 1)]
    u, inv = np.unique(np.array(V).round(4), axis=0, return_inverse=True); F = inv.ravel()[np.array(F)]
    return u, F[(F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])]


def kabsch(A, B):
    ca, cb = A.mean(0), B.mean(0); U, _, Wt = np.linalg.svd((B - cb).T @ (A - ca)); D = np.diag([1, 1, np.sign(np.linalg.det(U @ Wt))])
    R = U @ D @ Wt; return R, cb - R @ ca


def ang(R): return float(np.degrees(np.arccos(np.clip((np.trace(R) - 1) / 2, -1, 1))))
def sub(V, n=3000, seed=0): return V[np.random.default_rng(seed).choice(len(V), min(n, len(V)), replace=False)]


def mesh_world_mm(o):
    me = o.data; V = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", V); M = np.array(o.matrix_world)
    F = np.array([(p.vertices[0], p.vertices[i], p.vertices[i + 1]) for p in me.polygons for i in range(1, len(p.vertices) - 1)], np.int64)
    if np.linalg.det(M[:3, :3]) < 0: F = F[:, ::-1].copy()            # mirrored (scale -1) objects: keep normals outward in world space
    return (V.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]) * 1000, F


class Bone:
    """signed distance (mm, world) to one bone object. The BVH lives in the object's LOCAL frame and is built once; after a pose
    change call update() (just re-reads matrix_world). Inside/outside is decided in the local frame, so mirrored objects need no
    winding fix. Sign from the nearest normal; ray parity on request (nearest-normal sign lies at thin/acute edges)."""
    def __init__(s, o):
        s.n = o.name; s.o = o; me = o.data; V = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", V); s.V = V.reshape(-1, 3) * 1000
        s.F = np.array([(p.vertices[0], p.vertices[i], p.vertices[i + 1]) for p in me.polygons for i in range(1, len(p.vertices) - 1)], np.int64)
        s.bvh = BVHTree.FromPolygons(s.V.tolist(), s.F.tolist()); s.update(); s.W = s.world(s.V)

    def update(s, M=None):
        M = np.array(s.o.matrix_world if M is None else M); s.M3 = M[:3, :3]; s.t = M[:3, 3] * 1000; s.Mi3 = np.linalg.inv(s.M3)
        s.k = abs(np.linalg.det(s.M3)) ** (1 / 3); W = s.world(s.V[::25]); pad = 2.0 * s.k; s.lo, s.hi = W.min(0) - pad, W.max(0) + pad

    def world(s, X): return X @ s.M3.T + s.t
    def local(s, P): return (P - s.t) @ s.Mi3.T

    def query(s, P, maxd=40.0):
        sd = np.full(len(P), np.nan); near = np.zeros_like(P)
        idx = np.nonzero(np.all((P > s.lo - maxd) & (P < s.hi + maxd), 1))[0]; f = s.bvh.find_nearest; Lp = s.local(P[idx]); md = maxd / s.k
        for j, i in enumerate(idx):
            v = Vector(Lp[j]); c, n, _, d = f(v, md)
            if c is None: continue
            sd[i] = d * s.k * (1 if (v - c).dot(n) >= 0 else -1); near[i] = c
        near[idx] = s.world(near[idx]); return sd, near, None

    def parity_inside(s, P):
        out = []; d = Vector((0.5773, 0.5774, 0.5774))
        for p in s.local(np.asarray(P).reshape(-1, 3)):
            q = Vector(p); k = 0
            for _ in range(60):
                h = s.bvh.ray_cast(q, d)
                if h[0] is None: break
                k += 1; q = h[0] + d * 1e-4
            out.append(k % 2 == 1)
        return np.array(out, bool)


def arr_bone(name, W, F):
    """Bone from world-space arrays (mm), e.g. an evaluated (posed) muscle mesh."""
    b = Bone.__new__(Bone); b.n = name; b.o = None; b.V = np.asarray(W, float); b.F = np.asarray(F)
    b.bvh = BVHTree.FromPolygons(b.V.tolist(), b.F.tolist()); b.update(np.eye(4)); b.W = b.V; return b


def sd_all(P, bones, maxd=40.0):
    best = np.full(len(P), maxd); arg = np.full(len(P), "", dtype=object); near = np.zeros_like(P)
    for b in bones:
        sd, ne, _ = b.query(P, maxd); m = ~np.isnan(sd) & (sd < best); best[m] = sd[m]; arg[m] = b.n; near[m] = ne[m]
    return best, arg, near, None


def icp(bone, A, R, t, it=40, maxd=30.0):
    for _ in range(it):
        sd, ne, _ = bone.query(A @ R.T + t, maxd); m = ~np.isnan(sd); e = np.abs(sd[m]); k = e <= np.percentile(e, 90); R, t = kabsch(A[m][k], ne[m][k])
    sd = bone.query(A @ R.T + t, maxd)[0]; return R, t, float(np.sqrt(np.nanmean(sd ** 2)))


def group_icp(bones, A, R, t, it=40, maxd=30.0):
    for _ in range(it):
        sd, _a, ne, _n = sd_all(A @ R.T + t, bones, maxd); m = sd < maxd; e = np.abs(sd[m]); k = e <= np.percentile(e, 90); R, t = kabsch(A[m][k], ne[m][k])
    sd = sd_all(A @ R.T + t, bones, maxd)[0]; return R, t, float(np.sqrt(np.mean(sd ** 2)))


def tps_field(SRC, TR, X, near_mm=60.0, dense_n=500, sparse_n=40, sparse_prefix=()):
    """thin-plate-spline displacement fitted to bone-surface samples moved by their bone's rigid move; applied to points X."""
    C, U = [], []; Xs = X[::max(1, len(X) // 4000)]
    for n, (R, t) in TR.items():
        A = sub(SRC[n], sparse_n if n.startswith(sparse_prefix) else dense_n)
        d = np.min(np.linalg.norm(A[:, None, :] - Xs[None], axis=2), 1); A = A[d < near_mm]
        if len(A): C.append(A); U.append(A @ R.T + t - A)
    C = np.vstack(C); U = np.vstack(U); N = len(C)
    K = np.linalg.norm(C[:, None] - C[None], axis=2); Pm = np.c_[np.ones(N), C]
    L = np.block([[K + 1e-3 * np.eye(N), Pm], [Pm.T, np.zeros((4, 4))]]); sol = np.linalg.solve(L, np.vstack([U, np.zeros((4, 3))]))
    out = np.empty_like(X)
    for i in range(0, len(X), 2000):
        Y = X[i:i + 2000]; out[i:i + 2000] = Y + np.linalg.norm(Y[:, None] - C[None], axis=2) @ sol[:N] + np.c_[np.ones(len(Y)), Y] @ sol[N:]
    log("tps centres", N); return out


# ---------------- SDF rebuild ----------------
H = 0.5                                                              # voxel mm
XF = vdb.createLinearTransform(voxelSize=H)


def level_set(V, F, hw):
    return vdb.FloatGrid.createLevelSetFromPolygons(np.ascontiguousarray(V, np.float32), triangles=np.ascontiguousarray(F, np.uint32), transform=XF, halfWidth=hw)


def dense(g, lo, shape):
    a = np.empty(shape, np.float32); a.fill(g.background); g.copyToArray(a, ijk=tuple(int(x) for x in lo)); return a


def tri_vol(V, F):
    A, B, C = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]; return float(np.einsum("ij,ij->i", A, np.cross(B, C)).sum() / 6)


SMALL = ("Hand_", "PP", "MP", "DP", "MT", "Sesamoid", "Talus", "Calcaneus", "Navicular", "Cuboid", "MedCun", "IntCun", "LatCun")


def sdf_rebuild(MUS, bone_objs, margin=0.5, gap=0.2, pad=6.0, keep_mm3=0.5, soft_objs=(), soft_margin=0.2, small_margin=0.25):
    """MUS: {name: (V mm, F)} registered. Returns {name: (P mm, quads/tris list, info)}.
    muscle minus (bones dilated by margin); every overlapping muscle pair split on the bisector (d_a - d_b)/2 with a gap."""
    t0 = time.time(); BG = {}
    for o in bone_objs:
        W, F = mesh_world_mm(o); BG[o.name] = (level_set(W, F, 4.0), W.min(0), W.max(0), small_margin if o.name.startswith(SMALL) else margin)
    for o in soft_objs:                                                # muscles built in earlier stages: the new ones give way to them
        W, F = mesh_world_mm(o); BG[o.name] = (level_set(W, F, 4.0), W.min(0), W.max(0), soft_margin)
    MG = {n: (level_set(V, F, 24.0), V.min(0), V.max(0)) for n, (V, F) in MUS.items()}
    VOL = {n: abs(tri_vol(V, F)) for n, (V, F) in MUS.items()}    # wide band (12 mm) so the bisector is defined inside
    log("level sets: bones %d muscles %d %.0fs" % (len(BG), len(MG), time.time() - t0)); out = {}
    for n, (V, F) in MUS.items():
        t = time.time(); lo = np.floor((V.min(0) - pad) / H); hi = np.ceil((V.max(0) + pad) / H); shape = tuple((hi - lo + 1).astype(int))
        dm = thicken(dense(MG[n][0], lo, shape)); d = dm.copy(); used = []; ovl = {}
        for bn, (g, blo, bhi, mg) in BG.items():
            if np.any(bhi < V.min(0) - pad) or np.any(blo > V.max(0) + pad): continue
            d = np.maximum(d, mg - dense(g, lo, shape)); used.append(bn)
        for m2, (g2, lo2, hi2) in MG.items():
            if m2 == n or np.any(hi2 < V.min(0)) or np.any(lo2 > V.max(0)): continue
            d2 = dense(g2, lo, shape); both = (dm < 0) & (d2 < 0)
            if not both.any(): continue
            ovl[m2] = round(float(both.sum() * H ** 3 / 1000), 3)               # cm3 of source overlap
            d = np.maximum(d, (dm - d2) / 2 + gap / 2)                     # bisector (a tie-break for coincident tendons was tried: worse)
        cut = float(((dm < 0) & (d >= 0)).sum() / max((dm < 0).sum(), 1))
        g = vdb.FloatGrid(); g.background = float(H * 24); g.copyFromArray(np.ascontiguousarray(d)); pts, tris, quads = g.convertToPolygons(isovalue=0.0, adaptivity=0.0)
        P = (pts + lo) * H; T = np.vstack([np.asarray(tris).reshape(-1, 3), np.asarray(quads)[:, [0, 1, 2]], np.asarray(quads)[:, [0, 2, 3]]]).astype(np.int64)
        P, T = keep_shells(P, T, keep_mm3)
        out[n] = (P, T, dict(src_tris=len(F), sdf_tris=len(T), vol_src=round(abs(tri_vol(V, F)) / 1000, 2), vol_sdf=round(abs(tri_vol(P, T)) / 1000, 2),
                             cut_frac=round(cut, 4), bones=used, overlap_cm3=ovl, s=round(time.time() - t, 1)))
        log("sdf", n, json.dumps({k: v for k, v in out[n][2].items() if k != "bones"}))
    return out


def maxfilt(a, r):
    """separable max filter, window 2r+1 voxels per axis (no scipy in Blender)."""
    for ax in range(3):
        b = a.copy(); n = a.shape[ax]
        for k in range(1, r + 1):
            sl = [slice(None)] * 3; sl2 = [slice(None)] * 3
            sl[ax] = slice(k, n); sl2[ax] = slice(0, n - k); np.maximum(b[tuple(sl)], a[tuple(sl2)], out=b[tuple(sl)])
            sl[ax] = slice(0, n - k); sl2[ax] = slice(k, n); np.maximum(b[tuple(sl)], a[tuple(sl2)], out=b[tuple(sl)])
        a = b
    return a


def thicken(dm, add=0.35, thin=0.6, r_mm=1.0):
    """tendons thinner than ~1 voxel (lumbricals 0.19-1.33 mm, finger extensor slips) vanished or broke into pieces at 0.5 mm voxels
    (fact-check C). Where the deepest interior point within r_mm is shallower than `thin`, grow the surface by `add` mm; bellies untouched."""
    depth = maxfilt(np.minimum(-dm, 5.0).astype(np.float32), max(1, int(round(r_mm / H))))
    return np.where(depth < thin, dm - add, dm).astype(np.float32)


def vox_vol(V, F):
    """volume in mm3 by voxel count (0.5 mm): unlike the signed volume, it stays right when a posed mesh intersects itself."""
    g = level_set(V, F, 2.0); a, b = g.evalActiveVoxelBoundingBox()
    if any(x > y for x, y in zip(a, b)): return 0.0
    d = dense(g, a, tuple(np.array(b) - np.array(a) + 1)); return float((d < 0).sum() * H ** 3)


def sync_lr(colR, colL, MIR):
    """left muscles take the weights of the mirrored right mesh (nearest vertex): the left's own diffusion gave different
    deformation (FCR at elbow 142: R 21.7 vs L 12.5 cm3, fact-check C) although the rigs mirror exactly."""
    from mathutils.kdtree import KDTree
    n_ = 0
    for oL in colL.objects:
        oR = bpy.data.objects.get(oL.name[:-2] + "_R")
        if oR is None or oR.type != "MESH" or not oR.vertex_groups or oR.data is oL.data: continue
        PR, _ = mesh_world_mm(oR); PL, _ = mesh_world_mm(oL); PLm = (PL / 1000 @ MIR[:3, :3].T + MIR[:3, 3]) * 1000
        kd = KDTree(len(PR))
        for i, p in enumerate(PR): kd.insert(p, i)
        kd.balance(); idx = np.array([kd.find(p)[1] for p in PLm])
        W = {g.name: np.zeros(len(PR)) for g in oR.vertex_groups if not g.name.startswith("SWv_")}
        for v in oR.data.vertices:
            for ge in v.groups:
                gn = oR.vertex_groups[ge.group].name
                if gn in W: W[gn][v.index] = ge.weight
        for g in list(oL.vertex_groups):
            if not g.name.startswith("SWv_"): oL.vertex_groups.remove(g)      # shrinkwrap masks stay per side (own bones)
        for gname, w in W.items():
            if gname.startswith("SWv_"): continue
            vg = oL.vertex_groups.new(name=gname[:-2] + "_L" if gname.startswith("Mus_") else gname); wl = w[idx]
            for i in np.nonzero(wl > 1e-3)[0]: vg.add([int(i)], float(wl[i]), "REPLACE")
        n_ += 1
    log("sync_lr: %d left muscles took mirrored right weights" % n_)


def end_gaps(P, fo, fi, frac=0.2):
    """attachment gaps per END (fact-check A: the closest vertex of the whole muscle hid ends that miss their bone).
    Ends = the outer `frac` of the points along the principal axis; fo/fi(X) -> min distance (mm) to origin/insertion bones or None.
    The orientation (which end is the origin) with the smaller total gap is used."""
    c = P - P.mean(0); ax = np.linalg.svd(c[::max(1, len(c) // 5000)], full_matrices=False)[2][0]; t = c @ ax; t = (t - t.min()) / (t.max() - t.min())
    A, B = P[t < frac], P[t > 1 - frac]
    def g(f, X): return f(X) if f else None
    r1, r2 = (g(fo, A), g(fi, B)), (g(fo, B), g(fi, A))
    return r1 if sum(x or 0 for x in r1) <= sum(x or 0 for x in r2) else r2


def keep_shells(P, T, keep_mm3):
    """drop specks (< keep_mm3) left by the bisector / bone cut; tendon pieces are kept (a fraction of the belly volume dropped them)."""
    a = np.concatenate([T[:, 0], T[:, 1]]); b = np.concatenate([T[:, 1], T[:, 2]]); lab = np.arange(len(P))
    while True:                                                       # min-label propagation with pointer jumping
        m = np.minimum(lab[a], lab[b]); new = lab.copy(); np.minimum.at(new, a, m); np.minimum.at(new, b, m)
        for _ in range(4): new = new[new]
        if np.array_equal(new, lab): break
        lab = new
    tl = lab[T[:, 0]]
    vols = {l: abs(tri_vol(P, T[tl == l])) for l in np.unique(tl)}
    keep = np.isin(tl, [l for l, v in vols.items() if v >= keep_mm3]); T = T[keep]
    u, inv = np.unique(T, return_inverse=True); return P[u], inv.reshape(-1, 3)


def make_object(name, P, T, col, mat=None, target_tris=None):
    me = bpy.data.meshes.new(name); me.from_pydata((P / 1000).tolist(), [], T.tolist()); me.update()
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); col.objects.link(ob)
    if target_tris and target_tris < len(me.polygons):
        d = ob.modifiers.new("dec", "DECIMATE"); d.ratio = target_tris / len(me.polygons); d.use_collapse_triangulate = True
        bpy.context.view_layer.update(); me2 = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        ob.modifiers.remove(d); ob.data = me2; bpy.data.meshes.remove(me); me2.name = name
    for p in ob.data.polygons: p.use_smooth = True
    if mat: ob.data.materials.append(mat)
    return ob


def muscle_material():
    m = bpy.data.materials.get("Muscle")
    if m: return m
    m = bpy.data.materials.new("Muscle"); m.use_nodes = True; b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (0.55, 0.09, 0.08, 1); b.inputs["Roughness"].default_value = 0.45
    m.diffuse_color = (0.55, 0.09, 0.08, 1); return m


def proxy(bone_obj, col, faces=20000):
    """decimated child copy of a bone, used as the Shrinkwrap target (full bones are 100-380k verts: too slow live)."""
    n = "Proxy_" + bone_obj.name; ob = bpy.data.objects.get(n)
    if ob: return ob
    ob = bpy.data.objects.new(n, bone_obj.data); col.objects.link(ob)
    d = ob.modifiers.new("dec", "DECIMATE"); d.ratio = min(1.0, faces / max(len(bone_obj.data.polygons), 1))
    bpy.context.view_layer.update(); me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    ob.modifiers.remove(d); ob.data = me; me.name = n
    ob.parent = bone_obj; ob.matrix_parent_inverse.identity(); ob.matrix_basis.identity()
    if bone_obj.matrix_world.determinant() < 0:                     # mirrored bone: mirror the proxy mesh back + local scale -1, so the
        from mathutils import Matrix                                 # proxy's world matrix is not negative and Shrinkwrap normals point out
        me.transform(Matrix.Diagonal((-1, 1, 1, 1))); me.flip_normals(); ob.matrix_basis = Matrix.Diagonal((-1, 1, 1, 1))
    ob.hide_render = True; ob.display_type = "WIRE"; return ob


# ---------------- generic rigging (legs onward; arms use the same logic inline in build_arms.py) ----------------
def add_static(rig, anchor):
    """a never-posed deform bone: Blender normalises weights, so trunk-side weight needs a real bone (research a1)."""
    if "Static" in rig.data.bones: return
    for o in bpy.context.selected_objects: o.select_set(False)
    bpy.context.view_layer.objects.active = rig; rig.select_set(True); bpy.ops.object.mode_set(mode="EDIT")
    b = rig.data.edit_bones.new("Static"); hb = rig.data.edit_bones[anchor]; b.head = hb.head; b.tail = hb.head + (hb.tail - hb.head) * 0.25
    b.use_deform = True; bpy.ops.object.mode_set(mode="OBJECT")


def side_name(n, s): return n[:-2] + "_" + s if n.endswith("_R") else n


def mirror_reg(REG, MIR):
    """registered right meshes (mm) -> left: apply the rig mirror matrix, flip winding."""
    return {m: ((V / 1000) @ MIR[:3, :3].T * 1000 + MIR[:3, 3] * 1000, F[:, ::-1].copy()) for m, (V, F) in REG.items()}


def build_side(REG, s, bone_names, cols, main, child, child_root, dqs=True, tau=8.0, sw_reach=12.0, offset=0.0005, RES=None):
    """one side: SDF rebuild against THIS side's bones (midline bones are asymmetric, so left meshes are not shared mirrors),
    objects, weights, modifiers. cols = (muscle collection, proxy collection)."""
    ob = bpy.data.objects
    BONES = {n: Bone(ob[side_name(n, s)]) for n in bone_names if side_name(n, s) in ob}
    REG = tendons_out(REG, [b for b in BONES.values() if b.n.startswith(SMALL)])
    SDF = sdf_rebuild(REG, [b.o for b in BONES.values()])
    return make_and_rig(SDF, {m: "M_%s_%s" % (m, s) for m in SDF}, BONES, cols, main % s, child % s if child else None, child_root, dqs, tau, sw_reach, offset, RES)


def make_and_rig(SDF, NAMES, BONES, cols, main, child, child_root, dqs=True, tau=8.0, sw_reach=12.0, offset=0.0005, RES=None, deny=None):
    """objects from SDF results, weights = softmin distance to nearby bones -> parent bones of main (and child) rig, modifiers."""
    ob = bpy.data.objects; col, colP = cols; mat = muscle_material(); rig = ob[main] if main else None; crig = ob[child] if child else None
    BY = {b.o.name: b for b in BONES.values()}
    def groups_of(o_):
        p = o_.parent
        if p == rig: return o_.parent_bone, None
        if crig is not None and p == crig: return crig.parent_bone, o_.parent_bone
        return "Static", None
    out = {}
    for m, (P, T, info) in SDF.items():
        n = NAMES[m]; old = ob.get(n)
        if old: bpy.data.objects.remove(old)
        o_ = make_object(n, P, T, col, mat, target_tris=max(2 * info["src_tris"], 1500)); out[m] = o_; info["final_tris"] = len(o_.data.polygons)
        near = [BY[b] for b in info["bones"] if b in BY]
        info["pushed_out"] = push_out(o_, near) if near else 0
        P_, F_ = mesh_world_mm(o_)
        if not near or rig is None: info.update(moving=False); RES is not None and RES.__setitem__(n, info); continue
        D = np.vstack([np.where(np.isnan(d := b.query(P_, 60.0)[0]), 60.0, np.maximum(d, 0)) for b in near])
        wk = np.array([not b.n.startswith(tuple((deny or {}).get(m, ()))) for b in near])   # deny: bones a muscle does not attach to
        if not wk.any(): wk[:] = True                                                     # (jaw weight leaked into omohyoid, trunk fact-check)
        Dw = np.where(wk[:, None], D, 1e6); W = np.exp(-(Dw - Dw.min(0)) / tau); W /= W.sum(0)
        sm = np.array([b.n.startswith(SMALL) for b in near])                  # finger/toe tendons: pin within 4 mm of small bones (the
        pin = (D.min(0) < 1.5) | ((D[sm].min(0) < 4.0) if sm.any() else False)  # pulleys); diffusion made them bowstring in a fist (fact-check B)
        W = diffuse(W, F_, pin) * wk[:, None]; W /= np.maximum(W.sum(0), 1e-9); G1, G2 = {}, {}
        for b, w in zip(near, W):
            g1, g2 = groups_of(b.o); G1[g1] = G1.get(g1, 0) + w
            if g2: G2[g2] = G2.get(g2, 0) + w
        if G2: G2[child_root] = G2.get(child_root, 0) + 1 - sum(G2.values())
        for g, w in list(G1.items()) + list(G2.items()):
            vg = o_.vertex_groups.get(g) or o_.vertex_groups.new(name=g)
            for i in np.nonzero(w > 1e-3)[0]: vg.add([int(i)], float(w[i]), "REPLACE")
        moving = sum(w.max() for g, w in G1.items() if g != "Static") > 0.01
        info.update(groups=sorted(G1) + sorted(G2), moving=bool(moving))
        if RES is not None: RES[n] = info
        if not moving: continue
        a = o_.modifiers.new("Rig", "ARMATURE"); a.object = rig; a.use_deform_preserve_volume = dqs
        if G2:
            h = o_.modifiers.new("ChildRig", "ARMATURE"); h.object = crig; h.use_deform_preserve_volume = dqs
        for b, Db in zip(near, D):                                     # long bones: 20 mm (radius-side muscles swing over the ulna in pronation)
            reach = sw_reach if b.n.startswith(SMALL) else 20.0
            if Db.min() > reach: continue
            sw = o_.modifiers.new("SW_" + b.n, "SHRINKWRAP"); sw.target = proxy(b.o, colP); sw.wrap_method = "NEAREST_SURFACEPOINT"
            sw.wrap_mode = "OUTSIDE"; sw.offset = offset
            vg = o_.vertex_groups.new(name="SWv_" + b.n); sw.vertex_group = vg.name    # only vertices near this bone: a far vertex judged
            vg.add([int(i) for i in np.nonzero(Db < 60.0)[0]], 1.0, "REPLACE")  # 'inside' a proxy was thrown 133 mm (fact-check B); 60 mm, not reach+10: vertices that only come near the bone in a pose need it (knee 135, pronation)
    for pr in colP.objects: pr.hide_set(True)
    log("%s: %d muscles, %d tris" % (col.name, len(out), sum(len(o_.data.polygons) for o_ in out.values())))
    return out


def diffuse(W, F, pin, it=300):
    """spread the bone weights along the muscle (Laplacian diffusion over mesh edges); vertices touching a bone stay pinned to it.
    A softmin switch over 8 mm collapsed muscles in pronation (FCR volume 0.06) - diffused + DQS kept 0.5-2.2 (diag_weights.py)."""
    E = np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]); E = np.vstack([E, E[:, ::-1]]); deg = np.maximum(np.bincount(E[:, 0], minlength=W.shape[1]), 1)
    A = W.T.copy(); A0 = A.copy()
    if not pin.any(): return W
    for _ in range(it):
        S = np.zeros_like(A); np.add.at(S, E[:, 0], A[E[:, 1]]); A = np.where(pin[:, None], A0, S / deg[:, None])
    A /= A.sum(1, keepdims=True); return A.T


def tendons_out(REG, small, clear=0.4):
    """hand/foot bones come from another scan: the ends of long tendons run INSIDE them (FDP's last 13 mm in the finger bones),
    and the bone cut deleted them. Move vertices inside a small bone onto its surface first."""
    out = {}
    for m, (V, F) in REG.items():
        V = V.copy(); sd, arg, nr, _ = sd_all(V, small, 6.0); k = np.nonzero(sd < clear)[0]
        if len(k):
            ins = np.zeros(len(k), bool)
            for bn in set(arg[k]):
                j = arg[k] == bn; ins[j] = next(b for b in small if b.n == bn).parity_inside(V[k[j]])
            d = V[k] - nr[k]; d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9); d[ins] *= -1; V[k] = nr[k] + d * clear
            if ins.sum(): log("tendons_out", m, "moved", int(ins.sum()), "inside small bones")
        out[m] = (V, F)
    return out


def push_out(o_, near, clear=0.3):
    """after decimation a few vertices can sit inside a bone again (serratus: 45 at rest); move them to `clear` mm outside."""
    me = o_.data; V = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", V); V = V.reshape(-1, 3) * 1000
    sd, arg, nr, _ = sd_all(V, near, 5.0); k = np.nonzero(sd < clear)[0]
    if not len(k): return 0
    ins = np.zeros(len(k), bool)
    for bn in set(arg[k]):
        j = arg[k] == bn; ins[j] = next(b for b in near if b.n == bn).parity_inside(V[k[j]])
    d = V[k] - nr[k]; d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9); d[ins] *= -1
    V[k] = nr[k] + d * clear; me.vertices.foreach_set("co", (V / 1000).ravel()); me.update(); return int(len(k))


def collections(*names):
    root = bpy.data.collections.get("Muscles") or bpy.data.collections.new("Muscles")
    if root.name not in bpy.context.scene.collection.children: bpy.context.scene.collection.children.link(root)
    out = []
    for n in names:
        c = bpy.data.collections.get(n) or bpy.data.collections.new(n)
        if c.name not in root.children: root.children.link(c)
        out.append(c)
    return out


def rig_mirror(rigR, rigL):
    ob = bpy.data.objects; return np.array(ob[rigL].matrix_world) @ np.linalg.inv(np.array(ob[rigR].matrix_world))


def rest_all():
    """All slider panels to 0 and every pose bone to identity, so bones sit at the rigs' REST pose. Muscles must be built there:
    the Armature modifier deforms relative to rest, and the saved file had the fingers at curl 0.2 (tendons were moved 13 mm)."""
    sc = bpy.context.scene
    for t in ("arm_controls_ui.py", "hand_controls_R.py", "hand_controls_L.py", "leg_controls_ui.py", "head_controls_ui.py"):
        if t in bpy.data.texts: exec(bpy.data.texts[t].as_string(), {"__name__": "ui"})
    for pn in ("arm_ctl", "hand_ctl_r", "hand_ctl_l", "leg_ctl", "head_ctl"):
        pg = getattr(sc, pn, None)
        if pg is None: continue
        for k in pg.bl_rna.properties.keys():
            if k != "rna_type" and isinstance(getattr(pg, k), float): setattr(pg, k, 0.0)
    bpy.context.view_layer.update(); worst = 0.0
    for o in bpy.data.objects:
        if o.type != "ARMATURE": continue
        for pb in o.pose.bones:
            worst = max(worst, float(np.abs(np.array(pb.matrix_basis) - np.eye(4)).max()))
    log("rest_all: largest pose-bone deviation from rest after zeroing sliders %.2e" % worst)
    if worst > 1e-4:
        for o in bpy.data.objects:
            if o.type != "ARMATURE": continue
            for pb in o.pose.bones:
                pb.location = (0, 0, 0); pb.rotation_euler = (0, 0, 0); pb.rotation_quaternion = (1, 0, 0, 0); pb.scale = (1, 1, 1)
        bpy.context.view_layer.update(); log("rest_all: forced identity (drivers may still set .slide bones)")
