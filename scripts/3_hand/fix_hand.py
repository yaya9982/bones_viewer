"""2026-11-29 fix: (1) bones overlapped at rest -> split every overlapping pair on its bisector (0.8 mm gap) and
drop stray shells; (2) sesamoids moved clear of the heads. Keeps the existing rig. Run on human_hand.blend."""
import bpy, sys, math, numpy as np, time
B_ = r"C:/Users/USER/Desktop/coding/claude_code_project/blender/"
sys.path[:0] = [B_ + "testing_25_11_2026_7_lower/scripts", B_ + "testing_25_11_2026_5_torso/scripts"]
import kin, sdf_lib as S, bones_lib as BL
from build_torso import blur, sample
from mathutils import Vector
from mathutils.bvhtree import BVHTree
GAP, H = 0.8, 0.3
rig = bpy.data.objects["HandRig"]
for pb in rig.pose.bones: pb.rotation_euler = (0, 0, 0); pb.location = (0, 0, 0)
bpy.context.view_layer.update()
objs = [o for o in bpy.data.collections["Hand"].all_objects if o.type == "MESH" and o.name not in kin.SKIP]
G = {}; MW = {o.name: np.array(o.matrix_world) for o in objs}
def tree(V, F): return BVHTree.FromPolygons([Vector(v) for v in V], F)
for o in objs:
    V, F = kin.mesh_arrays(o, evaluated=True); V, F, k = kin.keep_largest(V, F)
    if k > 1: print("dropped stray shells from", o.name, k - 1)
    V = (V @ MW[o.name][:3, :3].T + MW[o.name][:3, 3]) * 1000
    G[o.name] = [V, F, tree(V, F)]
# sesamoids: slide straight away from the metacarpal head, and proximally off the phalanx, until GAP clear
for n in [n for n in G if n.startswith("Ses")]:
    host = n.split("_")[1]; pp = "PP" + host[-1]; V, F, _ = G[n]
    L = G[host][0]; c = V.mean(0); head = L[np.linalg.norm(L - c, axis=1) < 14].mean(0)
    ax = np.linalg.svd(L - L.mean(0), full_matrices=False)[2][0]; u = c - head; u -= ax * (u @ ax); u /= np.linalg.norm(u)
    ax = ax if ax @ (G[pp][0].mean(0) - L.mean(0)) > 0 else -ax
    k = m = 0
    while kin.sd(G[host][2], V).min() < GAP and k < 60: V = V + u * .15; k += 1
    while kin.sd(G[pp][2], V).min() < GAP and m < 60:
        V = V - ax * .15; m += 1
        while kin.sd(G[host][2], V).min() < GAP and k < 90: V = V + u * .15; k += 1
    print(n, "moved out %.1f back %.1f mm" % (k * .15, m * .15)); G[n] = [V, F, tree(V, F)]
fld = {}
for n, (V, F, b) in G.items():
    g = BL.grid_for(V, 3, H); gc = S.Grid(g.lo, g.lo + (np.array(g.shape) - 1) * H + 2, 2.0)
    P = np.stack([gc.X.ravel(), gc.Y.ravel(), gc.Z.ravel()], 1).astype(float)
    d = sample(gc, kin.sd(b, P).reshape(gc.X.shape).astype(np.float32), g.X, g.Y, g.Z)
    nr = np.abs(d) < 5.5
    d[nr] = kin.sd(b, np.stack([g.X[nr], g.Y[nr], g.Z[nr]], 1)); fld[n] = (g, d.astype(np.float32))
print("fields done", flush=True)
for o in objs:
    n = o.name; g, d0 = fld[n]; d = d0.copy(); cut = []
    for m, (g2, d2) in fld.items():
        if m == n or n.startswith("Ses"): continue
        if (G[m][0].min(0) > G[n][0].max(0) + 2).any() or (G[n][0].min(0) > G[m][0].max(0) + 2).any(): continue
        db = sample(g2, d2, g.X, g.Y, g.Z)
        if not ((d0 < 0) & (db < GAP)).any(): continue
        d = np.maximum(d, GAP - db if m.startswith("Ses") else 0.5 * (d0 - db) + GAP / 2); cut.append(m)
    if cut: d = np.maximum(blur(d, 0.8), d - 0.15)            # soften the cut rim; never grows the bone by > 0.15
    t = S.to_object(g, d, "_tmp", coll=bpy.context.scene.collection); V, F = kin.mesh_arrays(t)
    V, F, k = kin.keep_largest(V, F); Mi = np.linalg.inv(MW[n]); V = V @ Mi[:3, :3].T + Mi[:3, 3]
    mats = list(o.data.materials); me = bpy.data.meshes.new(n); me.from_pydata(V.tolist(), [], F); me.update()
    for mt in mats: me.materials.append(mt)
    for p in me.polygons: p.use_smooth = True
    o.modifiers.clear(); o.data = me
    print("%-16s pieces %d volume %.0f -> %.0f mm3 cut:%s" % (n, k, (d0 < 0).sum() * H**3, (d < 0).sum() * H**3, ",".join(cut)), flush=True)
bpy.data.objects.remove(bpy.data.objects["_tmp"])
sc = kin.Scene(objs, step=2); D = sc.all_pairs()
print("REST overlaps", {k: v for k, v in D.items() if v < 0}); print("separate pieces @1.5", kin.floating(D, list(sc.o), 1.5))
print("small gaps", {k: v for k, v in D.items() if v < .5})
bpy.ops.wm.save_as_mainfile(filepath=B_ + "testing_25_11_2026_3_hand/human_hand_stage1.blend"); print("DONE")
