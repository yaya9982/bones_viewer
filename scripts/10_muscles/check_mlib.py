"""self-check for mlib.thicken / maxfilt / vox_vol: D:/blender.exe -b --factory-startup --python check_mlib.py"""
import bpy, sys, os, numpy as np
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__))]
import mlib as L
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.01, segments=64, ring_count=32); o = bpy.context.object
V, F = L.mesh_world_mm(o); v = L.vox_vol(V, F); ex = 4 / 3 * np.pi * 10 ** 3
assert abs(v / ex - 1) < 0.03, (v, ex)
a = np.zeros((7, 7, 7), np.float32); a[3, 3, 3] = 1; assert L.maxfilt(a, 1).sum() == 27
z = np.arange(40) * L.H - 10; dm = np.broadcast_to(np.abs(z)[None, None, :] - 0.2, (20, 20, 40)).astype(np.float32)   # 0.4 mm slab
t = L.thicken(dm); assert (t < 0).sum() > (dm < 0).sum(), "thin slab not thickened"
dm2 = np.broadcast_to(np.abs(z)[None, None, :] - 5.0, (20, 20, 40)).astype(np.float32)                                 # 10 mm slab
assert np.array_equal(L.thicken(dm2) < 0, dm2 < 0), "thick slab changed"
print("CHECK OK vox_vol %.1f vs %.1f" % (v, ex))
