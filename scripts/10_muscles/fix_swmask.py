"""one-off: widen the shrinkwrap vertex masks (SWv_<bone>) to vertices within 60 mm of the bone at rest (was reach+10 mm: bone penetration
rose to 14.8 mm at knee 135 and 6.8 mm in pronation because vertices that reach a bone only in a pose were masked out)."""
import bpy, sys, os, numpy as np
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__))]
import mlib as L
L.rest_all(); ob = bpy.data.objects; n = 0
for o in [o for o in ob if o.type == "MESH" and o.name.startswith("M_")]:
    P = None
    for md in o.modifiers:
        if md.type != "SHRINKWRAP" or not md.vertex_group: continue
        bn = md.name[3:]
        if bn not in ob: continue
        if P is None: P, _ = L.mesh_world_mm(o)
        d = np.nan_to_num(np.abs(L.Bone(ob[bn]).query(P, 60.0)[0]), nan=99.0)
        vg = o.vertex_groups[md.vertex_group]; vg.remove(list(range(len(P)))); vg.add([int(i) for i in np.nonzero(d < 60.0)[0]], 1.0, "REPLACE"); n += 1
print("MASKS", n); bpy.ops.wm.save_as_mainfile(filepath=bpy.data.filepath, compress=True)
