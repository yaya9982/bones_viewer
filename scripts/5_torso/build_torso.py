"""Upper-body axial skeleton (C1-T12 + discs, 24 ribs, costal cartilages, sternum, clavicles, scapulae).
Geometry: BodyParts3D 4.0 per-part meshes (DBCLS, CC BY 4.0; MRI-derived, one adult male, supine).
Same pipeline as the foot: every part = smoothed signed distance to its source surface, then every
touching pair is split along its SDF bisector with a joint gap, and slivers are dropped.
Frame: native BP3D, mm (+Z up, -Y anterior, -X subject's right); objects in metres, origin moved so
the T12 inferior endplate centre sits at x=y=0 and the lowest point at z=0.
Run in batches (MCP times out at ~2 min):  BT.prepare(); BT.build(names); save; ... BT.finish()"""
import bpy, numpy as np, math, sys, importlib, time
from mathutils import Vector
from mathutils.bvhtree import BVHTree
SCR = r"C:/Users/USER/Desktop/coding/claude_code_project/blender/testing_25_11_2026_5_torso/scripts"
sys.path.insert(0, SCR)
import sdf_lib as S, bones_lib as B, torso_load as TL
importlib.reload(S); importlib.reload(B); importlib.reload(TL)

# uniform scale: least squares to VERIFIED male lengths (research a1/a3)
LIT = {"Clavicle": 152.9,        # Qiu 2016 CT, Chinese males
       "Manubrium": 50.5, "SternumBody": 108.1,   # Vatzia 2025 CT, Greek males
       "Scapula": 151.0}         # Nasr El-Din 2015 dry bone, superior->inferior angle
XIPHOID_LEN = 40.0  # mm; BP3D's is 20.5 (ossified tip only?) vs male CT 39.1+-11.3 (Atesoglu 2018) / 45.5+-12.9 (Vatzia 2025)
SYNOVIAL = 0.8       # mm joint space (facets, costovertebral, sternoclavicular, acromioclavicular)
BONDED = 0.3         # mm: disc<->endplate, rib<->costal cartilage, cartilage<->sternum (fibrous/cartilaginous)
SCAPULOTHORACIC = 2.5  # mm: blade must clear the ribs (serratus anterior/subscapularis lie between; fact-check fc1/fc3)
CARTILAGE = ("Disc_", "CC")

ST = {}              # module state between batched MCP calls: parts, scale, fields


def is_cart(n): return n.startswith(CARTILAGE)


def gap_for(a, b):
    if {a[:3], b[:3]} == {"Rib", "Sca"}:
        return SCAPULOTHORACIC
    if is_cart(a) or is_cart(b): return BONDED
    if {a, b} <= {"Manubrium", "SternumBody", "Xiphoid"}: return BONDED     # symphyses
    return SYNOVIAL


def length_of(n, V):
    """lengths as the papers define them."""
    if n == "Scapula":                       # superior angle -> inferior angle (both on the medial border)
        P = V["Scapula_R"]; med = P[P[:, 0] > P[:, 0].mean()]          # right side: medial = +x
        return float(np.linalg.norm(med[med[:, 2].argmax()] - P[P[:, 2].argmin()]))
    if n == "Clavicle":
        P = V["Clavicle_R"]; c = P.mean(0); a = np.linalg.svd(P - c, full_matrices=False)[2][0]
        return float(np.ptp((P - c) @ a))
    P = V[n]; P = P[np.abs(P[:, 0]) < 4][:, 1:]                          # sternum: midline, sagittal axis
    c = P.mean(0); a = np.linalg.svd(P - c, full_matrices=False)[2][0]; return float(np.ptp((P - c) @ a))


def prepare():
    parts = TL.load_all()
    V = {n: v for n, (v, f) in parts.items()}
    ref = np.array([length_of(k, V) for k in LIT]); lit = np.array(list(LIT.values()))
    sc = float(ref @ lit / (ref @ ref))
    # origin: below the T12 body, lowest point on z=0 (z-floor is the T12 inferior endplate region)
    t12 = V["T12"]; o = np.array((0.0, t12[t12[:, 1] < np.percentile(t12[:, 1], 35)].mean(0)[1], 0.0))
    o[2] = min(P[:, 2].min() for P in V.values())
    ST.update(parts={n: ((v - o) * sc, f) for n, (v, f) in parts.items()}, sc=sc, ref=dict(zip(LIT, ref)), o=o)
    stretch_xiphoid()
    ST["bvh"] = {}
    return sc


def stretch_xiphoid():
    """lengthen the xiphoid along the sternal body's axis (the xiphoid is ~20x15x20 mm, so its own PCA
    axis is ambiguous), keeping its xiphisternal (top) end fixed."""
    V, F = ST["parts"]["Xiphoid"]; c = V.mean(0); W = ST["parts"]["SternumBody"][0]
    a = np.linalg.svd(W - W.mean(0), full_matrices=False)[2][0]
    if a[2] < 0: a = -a                                    # a points up
    t = (V - c) @ a; top = t.max(); k = XIPHOID_LEN / np.ptp(t)
    ST["parts"]["Xiphoid"] = (V + np.outer((t - top) * (k - 1), a), F)


def bvh(n):
    """(BVH, flip, triangle array, face-touches-a-hole mask) for part n's source surface."""
    if n not in ST["bvh"]:
        V, F = ST["parts"][n]
        b = BVHTree.FromPolygons([Vector(v) for v in V], F)
        far = Vector(V.max(0) + 5.0); loc, nn, _, _ = b.find_nearest(far)
        tri = np.array([[f[0], f[i], f[i + 1]] for f in F for i in range(1, len(f) - 1)])
        from collections import Counter
        ec = Counter(tuple(sorted((f[i], f[(i + 1) % len(f)]))) for f in F for i in range(len(f)))
        bnd = {v for e, c in ec.items() if c != 2 for v in e}
        hole = np.array([any(v in bnd for v in f) for f in F])
        ST["bvh"][n] = (b, -1.0 if (far - loc).dot(nn) < 0 else 1.0, V[tri], hole)
    return ST["bvh"][n]


def winding(T, P):
    """generalised winding number of points P w.r.t. triangles T (k,3,3): ~1 inside, ~0 outside,
    and robust to the holes in the BP3D source meshes (Jacobson 2013)."""
    w = np.zeros(len(P))
    for i in range(0, len(P), 256):
        A = T[None, :, 0] - P[i:i + 256, None]; Bv = T[None, :, 1] - P[i:i + 256, None]; Cv = T[None, :, 2] - P[i:i + 256, None]
        la, lb, lc = (np.linalg.norm(X, axis=2) for X in (A, Bv, Cv))
        num = np.einsum("ijk,ijk->ij", A, np.cross(Bv, Cv))
        den = la * lb * lc + np.einsum("ijk,ijk->ij", A, Bv) * lc + np.einsum("ijk,ijk->ij", Bv, Cv) * la + np.einsum("ijk,ijk->ij", Cv, A) * lb
        w[i:i + 256] = np.abs(2 * np.arctan2(num, den).sum(1) / (4 * np.pi))
    return w


def built_bvh(n):
    """BVH of an already-built (closed, manifold) object, in mm - reliable sign, unlike the source
    meshes, whose discs/sternum have holes."""
    o = bpy.data.objects[n]; me = o.data; sc = 1000.0
    b = BVHTree.FromPolygons([o.matrix_world @ v.co * sc for v in me.vertices], [p.vertices[:] for p in me.polygons])
    return b, 1.0


def exact(n, P, maxd=None, built=False):
    """signed distance from points P (k,3) to part n's surface (sign from nearest face normal)."""
    if built:
        key = "built:" + n
        if key not in ST["bvh"]: ST["bvh"][key] = built_bvh(n)
        b, flip = ST["bvh"][key]; hole = None
    else:
        b, flip, T, hole = bvh(n)
    out = np.empty(len(P), np.float32); f = b.find_nearest; redo = []
    for i, p in enumerate(P):
        v = Vector(p); r = f(v) if maxd is None else f(v, maxd)
        if r[0] is None: out[i] = maxd; continue
        loc, nn, fi, dist = r
        out[i] = dist if flip * (v - loc).dot(nn) >= 0 else -dist
        if hole is not None and hole[fi]: redo.append(i)
    if redo:                                   # nearest face borders a hole: normal sign unreliable
        redo = np.array(redo); w = winding(T, np.asarray(P, np.float64)[redo])
        out[redo] = np.where(w > 0.5, -np.abs(out[redo]), np.abs(out[redo]))
    return out


def sample(g, d, X, Y, Z, outside=50.0):
    f = [(A - g.lo[i]) / g.h for i, A in enumerate((X, Y, Z))]
    i0 = [np.floor(fi).astype(int) for fi in f]; t = [fi - ii for fi, ii in zip(f, i0)]
    n = d.shape; ok = np.ones(np.shape(X), bool)
    for a in range(3): ok &= (i0[a] >= 0) & (i0[a] < n[a] - 1)
    ii = [np.clip(i0[a], 0, n[a] - 2) for a in range(3)]
    res = np.zeros(np.shape(X), np.float32)
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = (t[0] if dx else 1 - t[0]) * (t[1] if dy else 1 - t[1]) * (t[2] if dz else 1 - t[2])
                res += w * d[ii[0] + dx, ii[1] + dy, ii[2] + dz]
    return np.where(ok, res, outside)


def blur(d, s):
    r = int(math.ceil(s * 2.5)); x = np.arange(-r, r + 1); k = np.exp(-x**2 / (2 * s * s)); k /= k.sum()
    for ax in range(3):
        p = np.pad(d, [(r, r) if i == ax else (0, 0) for i in range(3)], mode="edge"); acc = np.zeros_like(d)
        for j, w in enumerate(k):
            sl = [slice(None)] * 3; sl[ax] = slice(j, j + d.shape[ax]); acc += w * p[tuple(sl)]
        d = acc
    return d


SIGMA_OVERRIDE = {"CC6_L": 0.6, "CC8_10_R": 0.6, "Disc_T6": 0.6, "Disc_T7": 0.6}   # close pinholes (fact-check fc2)


def res_for(n):
    """(grid mm, blur sigma mm). Thin parts (scapular blade, cartilage, discs) get finer grids."""
    if n in SIGMA_OVERRIDE: return 0.3, SIGMA_OVERRIDE[n]
    if n.startswith("Scapula"): return 0.35, 0.35
    if n.startswith(("Disc_", "CC", "Xiphoid", "C1", "C2")): return 0.3, 0.35
    if n.startswith("Rib"): return 0.45, 0.45
    return 0.4, 0.45


def field(n, band=3.0):
    """narrow-band signed distance: exact within `band` of the surface, coarse-grid elsewhere."""
    V, F = ST["parts"][n]; h, sig = res_for(n)
    g = B.grid_for(V, 4, h)
    gc = S.Grid(g.lo, g.lo + (np.array(g.shape) - 1) * h + 2.0, 2.0)
    dc = exact(n, np.stack([gc.X.ravel(), gc.Y.ravel(), gc.Z.ravel()], 1)).reshape(gc.X.shape)
    d = sample(gc, dc, g.X, g.Y, g.Z)
    near = np.abs(d) < band + 2.0 * math.sqrt(3)
    P = np.stack([g.X[near], g.Y[near], g.Z[near]], 1)
    d[near] = exact(n, P)
    return g, blur(d, sig / h)


def neighbours(n, margin=3.0):
    V = ST["parts"][n][0]; lo, hi = V.min(0) - margin, V.max(0) + margin; out = []
    for m, (W, _) in ST["parts"].items():
        if m != n and not (np.any(W.min(0) > hi) or np.any(lo > W.max(0))): out.append(m)
    return out


def split(n, g, d, margin=1.0, built=()):
    """d' = max(d, (d - d_m)/2 + gap/2) against each touching neighbour m (raw-surface distance)."""
    cut = []
    for m in neighbours(n):
        if n.startswith("Rib") and m.startswith("Scapula"): continue     # no joint: ribs are not carved
        if is_cart(m) and not is_cart(n) and m not in built: continue    # bones are never carved by cartilage SOURCE meshes (stray inner shells gave slits); cartilage fits bones in pass 2
        sel = d < margin
        idx = np.nonzero(sel)
        P = np.stack([g.X[idx], g.Y[idx], g.Z[idx]], 1)
        W = ST["parts"][m][0]; mg = max(margin, gap_for(n, m)) + 0.5
        ok = np.all((P > W.min(0) - mg) & (P < W.max(0) + mg), 1)
        if not ok.any(): continue
        dm = np.full(len(P), 50.0, np.float32); dm[ok] = exact(m, P[ok], maxd=10.0, built=m in built)
        if not np.any(dm < max(margin, gap_for(n, m))): continue
        gp = gap_for(n, m)
        if m in built: d[idx] = np.maximum(d[idx], gp - dm)               # stay gp clear of the finished mesh
        else: d[idx] = np.maximum(d[idx], 0.5 * (d[idx] - dm) + gp / 2)   # mutual bisector
        cut.append(m)
    return d, cut


def run_all(log_path):
    """pass 1 bones (mutual bisectors), pass 2 cartilage + discs against the finished bones,
    pass 3 scapulae against everything (rib clearance). Saves after every 6 parts."""
    import time as _t
    allp = list(ST["parts"]); scap = [n for n in allp if n.startswith("Scapula")]
    bones = [n for n in allp if not is_cart(n) and n not in scap]; carts = [n for n in allp if is_cart(n)]
    stages = [(bones, ()), (carts, tuple(bones)), (scap, tuple(bones + carts))]
    NL = chr(10)
    open(log_path, "w").write("start %s%s" % (_t.ctime(), NL))
    for k, (names, built) in enumerate(stages, 1):
        for i in range(0, len(names), 6):
            try: lines = build(names[i:i + 6], built=built)
            except Exception:
                import traceback; lines = ["ERROR " + traceback.format_exc()]
            bpy.ops.wm.save_mainfile()
            open(log_path, "a").write(NL.join(lines) + NL + "saved pass%d %d/%d %s%s" % (k, min(i + 6, len(names)), len(names), _t.ctime(), NL))
    open(log_path, "a").write("DONE" + NL)


def drop_fragments(o, frac=0.05):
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


def materials():
    bone = bpy.data.materials.get("Bone")
    cart = bpy.data.materials.get("Cartilage")
    if cart is None:
        cart = bpy.data.materials.new("Cartilage"); cart.use_nodes = True
        bsdf = next(nd for nd in cart.node_tree.nodes if nd.type == "BSDF_PRINCIPLED")
        bsdf.inputs["Base Color"].default_value = (0.72, 0.78, 0.80, 1)
        bsdf.inputs["Roughness"].default_value = 0.35
        for k in ("Subsurface Weight", "Subsurface"):
            if k in bsdf.inputs: bsdf.inputs[k].default_value = 0.2; break
    return bone, cart


def coll_for(n):
    grp = ("Spine" if n[0] in "CT" and n[1:].isdigit() else "Discs" if n.startswith("Disc_") else
           "Ribs" if n.startswith("Rib") else "Cartilage" if n.startswith("CC") else
           "Sternum" if n in ("Manubrium", "SternumBody", "Xiphoid") else "ShoulderGirdle")
    root = bpy.data.collections.get("Torso") or bpy.data.collections.new("Torso")
    if root.name not in bpy.context.scene.collection.children: bpy.context.scene.collection.children.link(root)
    c = bpy.data.collections.get(grp) or bpy.data.collections.new(grp)
    if c.name not in root.children: root.children.link(c)
    return c


def build(names, built=()):
    """built: neighbours to cut against using their finished meshes (pass 2 for cartilage)."""
    bone, cart = materials(); log = []
    for n in names:
        t = time.time(); g, d = field(n); d, cut = split(n, g, d, built=built)
        o = S.to_object(g, d, n, mat=cart if is_cart(n) else bone, coll=coll_for(n))
        fr = drop_fragments(o, frac=1.0 if is_cart(n) else 0.05)   # discs/cartilage: main piece only (source holes leave blobs)
        log.append("%s %s %.0fs cut:%s%s" % (n, g.shape, time.time() - t, ",".join(cut), " frag%d" % fr if fr else ""))
    return log



def reseat_shoulders(clear=2.7, max_mm=8.0):
    """Instead of carving the scapular blade (that punched holes - fact-check fc2): centre the scapulae
    on the same mirror plane as the other pairs (source scapulae mirror about x=0, the rest about
    x~-0.65 mm), then slide each scapula away from its finished ribs until it clears them by `clear`,
    and swing the clavicle about its sternoclavicular end so the AC joint follows."""
    out = {}
    for s in "LR":
        sn, cn = "Scapula_" + s, "Clavicle_" + s
        V, F = ST["parts"][sn]; V = V + np.array((-0.65 * ST["sc"], 0, 0))
        ribs = [n for n in ST["parts"] if n.startswith("Rib") and n.endswith(s)]
        Bs = [built_bvh(n)[0] for n in ribs]
        def dist(P):
            return np.array([min(b.find_nearest(Vector(p), 20)[3] or 20 for b in Bs) for p in P])
        d = dist(V); near = d < 6
        loc = np.array([min(((b.find_nearest(Vector(p), 20)) for b in Bs), key=lambda r: r[3] or 99)[0] for p in V[near]])
        nvec = (V[near] - loc).mean(0); nvec /= np.linalg.norm(nvec)
        k = 0.0
        while d.min() < clear and k < max_mm:
            k += 0.25; d = dist(V[near] + k * nvec)
        t = k * nvec; ST["parts"][sn] = (V + t, F)
        C, CF = ST["parts"][cn]; man = ST["parts"]["Manubrium"][0]
        sc_end = C[np.argmin(np.linalg.norm(C - man.mean(0), axis=1))]           # sternoclavicular end
        ac_end = C[np.argmax(np.linalg.norm(C - sc_end, axis=1))]
        a, b = ac_end - sc_end, ac_end + t - sc_end
        ax = np.cross(a, b); ang = math.degrees(math.atan2(np.linalg.norm(ax), a @ b))
        if ang > 1e-6:
            ax /= np.linalg.norm(ax); c, si = math.cos(math.radians(ang)), math.sin(math.radians(ang))
            K = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]]); R = np.eye(3) + si * K + (1 - c) * K @ K
            ST["parts"][cn] = ((C - sc_end) @ R.T + sc_end, CF)
        out[s] = dict(move_mm=round(k, 2), dir=nvec.round(2).tolist(), clavicle_deg=round(ang, 2))
    for k in list(ST["bvh"]):
        if "Scapula" in k or "Clavicle" in k: ST["bvh"].pop(k)
    return out
