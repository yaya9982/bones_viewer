"""coccyx/sacrum recut on the SDF grid (clean caps) and pubic symphysis disc."""
import bpy, sys, numpy as np, bmesh
B_ = r"C:/Users/USER/Desktop/coding/claude_code_project/blender/"
sys.path[:0] = [B_ + "testing_25_11_2026_5_torso/scripts", B_ + "testing_25_11_2026_7_lower/scripts"]
import build_torso as BT, lower_load as LL, kin
from mathutils import Vector
from mathutils.bvhtree import BVHTree
BT.prepare(); o, sc = BT.ST["o"], BT.ST["sc"]; zc = (LL.COCCYX_Z - o[2]) * sc
coll = bpy.data.collections["LowerBody"]; _, cart = BT.materials(); bone = bpy.data.objects["L1"].data.materials[0]
def put(n, g, d, mat):
    t = BT.S.to_object(g, d.astype(np.float32), "_t"); V, F = kin.mesh_arrays(t); V, F, k = kin.keep_largest(V, F); bpy.data.objects.remove(t)
    me = bpy.data.meshes.new(n); me.from_pydata(V.tolist(), [], F); me.update(); me.materials.append(mat)
    for p in me.polygons: p.use_smooth = True
    ob = bpy.data.objects.get(n)
    if ob is None: ob = bpy.data.objects.new(n, me); coll.objects.link(ob)
    ob.data = me; print("PUT", n, "pieces", k, (np.ptp(V, 0) * 1000).round(1), "z", (V[:, 2].min() * 1000).round(1), (V[:, 2].max() * 1000).round(1))
if "--sac" in sys.argv:
    # rebuild the coccyx end from the source field (the mesh sacrum was already bisected)
    S_, F_ = LL.load_all()["Sacrum"]; BT.ST["parts"]["Sacrum"] = ((S_ - o) * sc, F_)
    BT.res_for = lambda n: (0.4, 0.5); g, d = BT.field("Sacrum")
    put("Coccyx", g, np.maximum(d, (g.Z - (zc - .5))), bone)
    V, F = kin.mesh_arrays(bpy.data.objects["Sacrum"]); V = V * 1000; k = V[:, 2] < zc + 25          # only the cut zone is re-fielded
    b = BVHTree.FromPolygons([Vector(v) for v in V], F); print("sacrum z min", V[:, 2].min(), "cut", zc)
# ---- pubic symphysis disc ----
mx = LL.MX * sc; Vl, Fl = kin.mesh_arrays(bpy.data.objects["HipBone_L"]); Vl = Vl * 1000
P = Vl[(Vl[:, 0] - mx) < 6.0]; print("symphysis face points", len(P), P.min(0).round(1), P.max(0).round(1))
yz = P[:, 1:]; g = BT.B.grid_for(np.vstack([P, P * [-1, 1, 1] + [2 * mx, 0, 0]]), 3, .35)
from mathutils.geometry import convex_hull_2d
h = [yz[i] for i in convex_hull_2d([Vector(p) for p in yz.tolist()])]
d = np.maximum(BT.S.poly2d(g.Y, g.Z, h) + 1.0, np.abs(g.X - mx) - 5.5)
for n in ("HipBone_L", "HipBone_R"):
    V, F = kin.mesh_arrays(bpy.data.objects[n]); b = BVHTree.FromPolygons([Vector(v * 1000) for v in V], F); s = np.argwhere(d < 1); q = g.lo + s * g.h
    d[tuple(s.T)] = np.maximum(d[tuple(s.T)], .35 - kin.sd(b, q.astype(float), 8.0))
d = np.maximum(BT.blur(d.astype(np.float32), 1.2), d - .05); put("PubicSymphysis", g, d, cart)
bpy.ops.wm.save_mainfile(); print("DONE")
