"""Right foot skeleton. Layout (positions, axes, bone volumes) measured from the CT-derived BodyParts3D
foot bones (refs/stl, CC BY-SA 2.1 JP), uniformly scaled to Morandini 2026 dry-bone male lengths
(PMC12808299, VERIFIED by research agent a3). Every surface is rebuilt here as an SDF:
  - all tarsals, metatarsals and phalanges: signed distance to the CT bone surface, gaussian-blurred to
    remove the low-poly facets (the procedural long-bone shapes failed fact-check round 1)
  - sesamoids: ellipsoids, Zhang 2020 sizes
  - finally EVERY pair of touching bones is split along its mutual SDF bisector with a joint gap
    (WBCT 0.6-1.0 mm), so joint surfaces conform and nothing interpenetrates.
Frame: toes +Y, up +Z, medial -X, ground z=0, mm (objects in metres)."""
import bpy, numpy as np, math, sys, importlib
from mathutils import Vector
from mathutils.bvhtree import BVHTree
SCR = r"C:/Users/USER/Desktop/coding/claude_code_project/blender/testing_25_11_2026_4_foot/scripts"
sys.path.insert(0, SCR)
import sdf_lib as S, bones_lib as B, foot_layout as FL
importlib.reload(S); importlib.reload(B); importlib.reload(FL)

# Morandini 2026 male max lengths (VERIFIED, agent a3) - used only for the uniform scale
LIT = {"Talus": 60.4, "Calcaneus": 82.4, "MT1": 64.6, "MT2": 77.3, "MT3": 72.0, "MT4": 70.7, "MT5": 71.5}
HVA_TARGET = 10.0     # hallux valgus angle, normal 5-15 deg (Gentili 1996, VERIFIED a2/a3); BP3D donor had ~25
HVA_PCA_BIAS = -3.6   # deg: built-mesh HVA minus CT-island HVA at the same pose (measured: built 6.4 at a 14.9 deg turn)
GAP = 0.8             # tarsal joint space, mm (WBCT controls 0.61-1.03 mm median, PMC13187360, VERIFIED a3)


def load():
    me = bpy.data.objects["REF_BP3D"].data
    co = np.array([v.co[:] for v in me.vertices]); ed = np.array([e.vertices[:] for e in me.edges])
    L, vidx, T = FL.layout(co, ed)
    ref = np.array([FL.pca(L[k])[2][0] for k in LIT]); lit = np.array(list(LIT.values()))
    sc = float(ref @ lit / (ref @ ref))
    allv = T(co) * sc
    lab = np.full(len(co), -1); names = list(L)
    for k, nm in enumerate(names): lab[vidx[nm]] = k
    tris = {nm: [] for nm in names}
    remap = {nm: {int(v): i for i, v in enumerate(vidx[nm])} for nm in names}
    for p in me.polygons:
        k = lab[p.vertices[0]]
        if k >= 0:
            nm = names[k]; tris[nm].append([remap[nm][v] for v in p.vertices])
    V = {nm: allv[vidx[nm]] for nm in names}
    return V, tris, sc


def rot_z_about(P, pivot, deg):
    a = math.radians(deg); c, s = math.cos(a), math.sin(a)
    R = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
    return (P - pivot) @ R.T + pivot


def ang2(a, b):
    return math.degrees(math.atan2(a[0]*b[1] - a[1]*b[0], a[0]*b[0] + a[1]*b[1]))


def axis(P):
    a = FL.pca(P)[1][0]; return a if a[1] > 0 else -a


def correct_hallux(V):
    hva = ang2(axis(V["MT1"])[:2], axis(V["PP1"])[:2])           # negative = toe points lateral (valgus)
    # the CT island's vertices are unevenly spaced, which can bias its PCA axis vs the rebuilt mesh
    turn = -HVA_TARGET - hva + HVA_PCA_BIAS if hva < 0 else 0.0
    a = axis(V["MT1"]); c = V["MT1"].mean(0); t = (V["MT1"] - c) @ a
    pivot = c + a*(t.max() - 9.0)                                   # MT1 head centre, ~9 mm behind the tip
    for nm in ("PP1", "DP1"):
        V[nm] = rot_z_about(V[nm], pivot, turn)
    return hva, turn


# ---------------- tarsals: smoothed signed distance to the CT surface ----------------
def mesh_sdf(Vb, tb, g):
    """signed distance (mm) from grid points to the CT bone surface; sign from the nearest face normal."""
    bvh = BVHTree.FromPolygons([Vector(v) for v in Vb], tb)
    far = Vector(Vb.max(0) + 5.0); loc, n, _, _ = bvh.find_nearest(far)
    flip = -1.0 if (far - loc).dot(n) < 0 else 1.0                 # make normals outward
    P = np.stack([g.X.ravel(), g.Y.ravel(), g.Z.ravel()], 1).astype(np.float64)
    out = np.empty(len(P), np.float32); f = bvh.find_nearest
    for i, p in enumerate(P):
        v = Vector(p); loc, n, _, dist = f(v)
        out[i] = dist if flip * (v - loc).dot(n) >= 0 else -dist
    return out.reshape(g.X.shape)


def blur(d, sigma_cells):
    """separable gaussian blur (numpy only): rounds off the low-poly CT facets."""
    r = int(math.ceil(sigma_cells * 2.5)); x = np.arange(-r, r + 1)
    k = np.exp(-x**2 / (2 * sigma_cells**2)); k /= k.sum()
    for ax in range(3):
        p = np.pad(d, [(r, r) if i == ax else (0, 0) for i in range(3)], mode="edge")
        acc = np.zeros_like(d)
        for j, w in enumerate(k):
            sl = [slice(None)] * 3; sl[ax] = slice(j, j + d.shape[ax]); acc += w * p[tuple(sl)]
        d = acc
    return d


def sample(g, d, X, Y, Z, outside=50.0):
    """trilinear sample of field d (on grid g) at arbitrary points; 'outside' beyond the box."""
    f = [(A - g.lo[i]) / g.h for i, A in enumerate((X, Y, Z))]
    i0 = [np.floor(fi).astype(int) for fi in f]; t = [fi - ii for fi, ii in zip(f, i0)]
    n = d.shape; ok = np.ones(X.shape, bool)
    for a in range(3): ok &= (i0[a] >= 0) & (i0[a] < n[a] - 1)
    ii = [np.clip(i0[a], 0, n[a] - 2) for a in range(3)]
    res = np.zeros(X.shape, np.float32)
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = (t[0] if dx else 1 - t[0]) * (t[1] if dy else 1 - t[1]) * (t[2] if dz else 1 - t[2])
                res += w * d[ii[0] + dx, ii[1] + dy, ii[2] + dz]
    return np.where(ok, res, outside)


def build_tarsals(V, tris, h=0.5, sigma_mm=0.7):
    raw = {}
    for nm in FL.TARSALS:
        g = B.grid_for(V[nm], 4, h)
        raw[nm] = (g, blur(mesh_sdf(V[nm], tris[nm], g), sigma_mm / h))
        print(nm, g.shape)
    return raw


# ---------------- long bones ----------------
def build_long(V, tris, h=0.3):
    """metatarsals and phalanges from the smoothed CT surface. (The procedural long_bone version gave
    knob-shaped MT bases, spool/box hallux phalanges and spiky condyles - fact-check round 1.)"""
    out = {}
    for k, chain in FL.RAYS.items():
        for nm in chain:
            hs = 0.2 if np.ptp(V[nm], 0).max() < 18 else (0.25 if nm[:2] != "MT" else h)
            g = B.grid_for(V[nm], 3, hs)
            out[nm] = (g, blur(mesh_sdf(V[nm], tris[nm], g), (0.45 if hs < 0.3 else 0.6) / hs))
    return out


def build_sesamoids(V, mt1, h=0.25):
    out = {}
    # Zhang 2020 (PMC7336200, VERIFIED agent C), male long x short axis: tibial 12.08 x 8.34,
    # fibular 12.23 x 9.12 mm; thickness unsourced -> keep the CT donor's
    SIZE = {"Sesamoid_med": (12.08, 8.34), "Sesamoid_lat": (12.23, 9.12)}
    for nm in ("Sesamoid_med", "Sesamoid_lat"):
        c, vt, ext = FL.pca(V[nm]); ext = np.array((SIZE[nm][0], SIZE[nm][1], ext[2]))
        # the larger published size overlapped the MT1 head and the joint split shaved it to ~9x5 mm:
        # slide it plantarward until its surface clears MT1 by the joint gap
        u = np.random.default_rng(1).normal(size=(400, 3)); u /= np.linalg.norm(u, axis=1)[:, None]
        surf = (u * (ext/2)) @ vt                                    # ellipsoid surface points (local -> world)
        for _ in range(40):
            Pp = surf + c
            dm = sample(*mt1, Pp[:, 0], Pp[:, 1], Pp[:, 2])
            if dm.min() >= GAP: break
            c = c - np.array((0, 0, 0.25))
        g = B.grid_for(np.vstack([V[nm], c + surf]), 3, h)
        out[nm] = (g, B.ell(g, c, tuple(ext/2), vt.T.astype(np.float32)))
    return out


def split_all(F, margin=1.0):
    """every pair of touching bones is split along the bisector of their ORIGINAL fields, leaving a
    GAP-wide joint space: d_a' = max(d_a, (d_a - d_b)/2 + GAP/2). Gives conforming joint surfaces."""
    box = {n: (g.lo, g.lo + (np.array(g.shape) - 1) * g.h) for n, (g, d) in F.items()}
    out = {}
    for n, (g, d) in F.items():
        inside = d < margin
        for m, (g2, d2) in F.items():
            if m == n or np.any(box[n][0] > box[m][1]) or np.any(box[m][0] > box[n][1]): continue
            db = sample(g2, d2, g.X, g.Y, g.Z)
            if not np.any(inside & (db < margin)): continue
            d = np.maximum(d, 0.5*(d - db) + GAP/2)
        out[n] = (g, d)
    return out


def drop_fragments(o, frac=0.05):
    """delete loose mesh pieces smaller than frac of the main piece (split slivers)."""
    import bmesh
    bm = bmesh.new(); bm.from_mesh(o.data); seen = set(); parts = []
    for v in bm.verts:
        if v in seen: continue
        st = [v]; seen.add(v); part = []
        while st:
            x = st.pop(); part.append(x)
            for e in x.link_edges:
                w = e.other_vert(x)
                if w not in seen: seen.add(w); st.append(w)
        parts.append(part)
    big = max(len(p) for p in parts)
    junk = [v for p in parts if len(p) < frac * big for v in p]
    if junk: bmesh.ops.delete(bm, geom=junk, context='VERTS'); bm.to_mesh(o.data)
    bm.free(); return len(junk)


def run(h_tarsal=0.5, h_long=0.3):
    V, tris, sc = load()
    hva, turn = correct_hallux(V)
    print("scale %.3f, hallux valgus %.1f deg -> turned %.1f deg medially" % (sc, -hva, turn))
    F = {**build_tarsals(V, tris, h_tarsal), **build_long(V, tris, h_long), }
    F.update(build_sesamoids(V, F["MT1"]))
    F = split_all(F)
    coll = bpy.data.collections.get("Foot") or bpy.data.collections.new("Foot")
    if coll.name not in bpy.context.scene.collection.children: bpy.context.scene.collection.children.link(coll)
    mat = bpy.data.materials.get("Bone")
    for nm, (g, d) in F.items():
        o = S.to_object(g, d, nm, mat=mat, coll=coll)
        if drop_fragments(o): print("removed fragment from", nm)
    return V, sc
