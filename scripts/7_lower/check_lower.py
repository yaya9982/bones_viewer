import bpy, sys
B_ = r"C:/Users/USER/Desktop/coding/claude_code_project/blender/"; sys.path.insert(0, B_ + "testing_25_11_2026_7_lower/scripts"); import kin
extra = {"T11", "T12", "Rib11_L", "Rib11_R", "Rib12_L", "Rib12_R", "Disc_T11"}
objs = [o for o in bpy.data.objects if o.type == "MESH" and (o.users_collection[0].name in ("LowerBody", "Foot_R", "Foot_L") or o.name in extra)]
import numpy as np
for o in objs:
    me = o.data; V, F = kin.mesh_arrays(o); k = len(np.unique(kin.islands(V, F)))
    if o.users_collection[0].name == "LowerBody": print("CHK", o.name, "shells", k, "genus", (2 * k - (len(me.vertices) - len(me.edges) + len(me.polygons))) / 2, "size", (np.ptp(V, 0) * 1000).round(0))
sc = kin.Scene(objs, step=2); D = sc.all_pairs()
print("CHK overlaps", {k: v for k, v in D.items() if v < 0}); print("CHK floating@5", kin.floating(D, list(sc.o), 5.0))
print("CHK gaps", D)
