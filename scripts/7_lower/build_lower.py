"""Build the lower body into a copy of human_upper_body_rigged.blend (torso pipeline, same frame and scale):
  blender -b testing_25_11_2026_6_arms/human_upper_body_rigged.blend --python build_lower.py
-> human_skeleton_stage1.blend. Saves after every part."""
import bpy, sys, time, math, numpy as np, traceback
B_ = r"C:/Users/USER/Desktop/coding/claude_code_project/blender/"
sys.path[:0] = [B_ + "testing_25_11_2026_5_torso/scripts", B_ + "testing_25_11_2026_7_lower/scripts"]
import build_torso as BT, lower_load as LL, kin
from mathutils import Vector
from mathutils.bvhtree import BVHTree
OUT = B_ + "testing_25_11_2026_7_lower/human_skeleton_stage1.blend"; LOG = B_ + "testing_25_11_2026_7_lower/build_log.txt"
bpy.ops.wm.save_as_mainfile(filepath=OUT)
open(LOG, "w").write("start %s\n" % time.ctime())


def log(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); open(LOG, "a").write(s + "\n")


BT.prepare(); o, sc = BT.ST["o"], BT.ST["sc"]; up = dict(BT.ST["parts"])
low = {n: ((V - o) * sc, F) for n, (V, F) in LL.load_all().items()}
BT.ST["parts"].update(low)
BONE = ["L1", "L2", "L3", "L4", "L5", "Sacrum", "HipBone_L", "Femur_L", "Patella_L", "Tibia_L", "Fibula_L", "HipBone_R"]
# the finished torso/arm meshes are the neighbours; arms are not in BT parts (far away), only T12 and the last ribs matter
FIN = tuple(n for n in up if n in bpy.data.objects)


def coll_for(n):
    c = bpy.data.collections.get("LowerBody") or bpy.data.collections.new("LowerBody")
    if c.name not in bpy.context.scene.collection.children: bpy.context.scene.collection.children.link(c)
    return c


BT.coll_for = coll_for
rf = BT.res_for
BT.res_for = lambda n: (0.6, 0.9) if n.startswith(("HipBone", "Femur", "Tibia", "Fibula")) else (0.4, 0.7) if n.startswith("Patella") else (0.45, 0.5) if n in ("Sacrum",) or (n[0] == "L" and n[1:].isdigit()) else rf(n)
gf = BT.gap_for


def gap_for(a, b):
    if "Sacrum" in (a, b) and (a.startswith("HipBone") or b.startswith("HipBone")): return 1.0        # SI joint: fibrocartilage, ~1-2 mm
    return gf(a, b)


BT.gap_for = gap_for
# left leg only is built; the mirrored right source would only slow the neighbour search
for n in list(BT.ST["parts"]):
    if n.endswith("_R") and n[:-2] in ("Femur", "Patella", "Tibia", "Fibula", "Talus"): BT.ST["parts"].pop(n)
for n in BONE:
    if n == "HipBone_R": continue                         # mirror, below
    try: log(*BT.build([n], built=FIN)); bpy.ops.wm.save_mainfile()
    except Exception: log("ERROR", n, traceback.format_exc())


def mirror(n, mx):
    """right = exact mirror of the finished left mesh."""
    src = bpy.data.objects[n + "_L"]; V, F = kin.mesh_arrays(src); V = V.copy(); V[:, 0] = 2 * mx - V[:, 0]
    me = bpy.data.meshes.new(n + "_R"); me.from_pydata(V.tolist(), [], [t[::-1] for t in F]); me.update()
    for m in src.data.materials: me.materials.append(m)
    for p in me.polygons: p.use_smooth = True
    ob = bpy.data.objects.get(n + "_R") or bpy.data.objects.new(n + "_R", me); ob.data = me
    if ob.name not in coll_for(n).objects: coll_for(n).objects.link(ob)


MX = LL.MX * sc / 1000
for n in ("HipBone", "Femur", "Patella", "Tibia", "Fibula"): mirror(n, MX)
bpy.ops.wm.save_mainfile(); log("bones + mirrors saved", time.ctime())

# ---- coccyx: cut off the sacrum ----
zc = (LL.COCCYX_Z - o[2]) * sc / 1000
V, F = kin.mesh_arrays(bpy.data.objects["Sacrum"])
import bmesh
for nm, keep_up in (("Coccyx", False), ("Sacrum", True)):
    bm = bmesh.new(); bm.from_mesh(bpy.data.objects["Sacrum"].data) if nm == "Coccyx" else bm.from_mesh(bpy.data.objects["Sacrum"].data)
    off = 0.0004 if keep_up else -0.0004
    r = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, zc + off), plane_no=(0, 0, 1 if not keep_up else -1), clear_outer=True)
    ed = [e for e in r["geom_cut"] if isinstance(e, bmesh.types.BMEdge)]
    bmesh.ops.holes_fill(bm, edges=ed, sides=0); bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(nm); bm.to_mesh(me); log(nm, "nonmanifold", sum(not e.is_manifold for e in bm.edges)); bm.free()
    for m in bpy.data.objects["Sacrum"].data.materials: me.materials.append(m)
    for p in me.polygons: p.use_smooth = True
    if nm == "Coccyx": cme = me
    else: bpy.data.objects["Sacrum"].data = me
c = bpy.data.objects.new("Coccyx", cme); coll_for("Coccyx").objects.link(c)

# ---- discs: outline of the source disc, filled between the two finished endplates ----
UPDOWN = {"Disc_T12": ("T12", "L1"), "Disc_L1": ("L1", "L2"), "Disc_L2": ("L2", "L3"), "Disc_L3": ("L3", "L4"), "Disc_L4": ("L4", "L5"), "Disc_L5": ("L5", "Sacrum")}
_, cart = BT.materials()
for n, (a, b) in UPDOWN.items():
    t = time.time(); V, F = low[n]; c = V.mean(0)
    ax = np.linalg.svd(V - c, full_matrices=False)[2][2]; ax = ax if ax[2] > 0 else -ax
    e1 = np.array([1.0, 0, 0]); e1 -= ax * (e1 @ ax); e1 /= np.linalg.norm(e1); e2 = np.cross(ax, e1)
    T = np.array([[f[0], f[i], f[i + 1]] for f in F for i in range(1, len(f) - 1)]); rng = np.random.default_rng(0); k = rng.integers(0, len(T), 30000)
    w = rng.dirichlet((1, 1, 1), 30000); Q = (V[T[k]] * w[:, :, None]).sum(1) - c; u, v = Q @ e1, Q @ e2; th = np.arctan2(v, u); r = np.hypot(u, v)
    nb = 72; R = np.array([np.percentile(r[np.abs((th - (i - nb / 2) * 2 * np.pi / nb + np.pi) % (2 * np.pi) - np.pi) < .06], 99) for i in range(nb)])
    R = sum(np.roll(R, s) for s in (-2, -1, 0, 1, 2)) / 5
    g = BT.B.grid_for(V, 5, .35); X, Y, Z = g.X - c[0], g.Y - c[1], g.Z - c[2]
    uu, vv, ww = (X * q[0] + Y * q[1] + Z * q[2] for q in (e1, e2, ax))
    ang = (np.arctan2(vv, uu) + np.pi) / (2 * np.pi) * nb; i0 = np.floor(ang).astype(int) % nb; fr = ang - np.floor(ang)
    d = np.hypot(uu, vv) - (R[i0] * (1 - fr) + R[(i0 + 1) % nb] * fr)
    half = np.percentile(np.abs(Q @ ax), 98) + 0.5; d = np.maximum(d, np.abs(ww) - half)
    for m in (a, b):
        P = np.stack([g.X.ravel(), g.Y.ravel(), g.Z.ravel()], 1); near = (d < 2).ravel(); f, _ = BT.built_bvh(m)
        dm = np.full(len(P), 9.0); dm[near] = kin.sd(f, P[near].astype(float), 12.0)
        # keep only the side of the vertebra facing the disc: past the endplate counts as inside the bone
        d = np.maximum(d, (0.35 - dm).reshape(d.shape))
    d = np.maximum(BT.blur(d.astype(np.float32), 1.0), d - .05)
    ob = BT.S.to_object(g, d.astype(np.float32), n, mat=cart, coll=coll_for(n)); V2, F2 = kin.mesh_arrays(ob); V2, F2, k = kin.keep_largest(V2, F2)
    me = bpy.data.meshes.new(n); me.from_pydata(V2.tolist(), [], F2); me.update(); me.materials.append(cart)
    for p in me.polygons: p.use_smooth = True
    ob.data = me; ed = len(me.edges); log(n, "pieces", k, "genus", (2 - (len(me.vertices) - ed + len(me.polygons))) / 2, "extent", np.ptp(V2 * 1000, 0).round(1), "%.0fs" % (time.time() - t))
bpy.ops.wm.save_mainfile(); log("DONE", time.ctime())
