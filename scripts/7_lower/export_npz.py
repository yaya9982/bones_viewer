import bpy, sys, numpy as np
B_ = r"C:/Users/USER/Desktop/coding/claude_code_project/blender/"; sys.path.insert(0, B_ + "testing_25_11_2026_7_lower/scripts"); import kin
for rn in ("LegRig_", "FootRig_", "ArmRig_"):
    for s in "RL":
        for p in bpy.data.objects[rn + s].pose.bones:
            if not (p.name.endswith(".slide") or p.name in ("Patella", "Sesamoids", "PatellaTilt", "RadiusShift")): p.rotation_euler = (0, 0, 0)
bpy.context.view_layer.update(); out = {}
for o in bpy.data.objects:
    if o.type != "MESH" or not o.users_collection[0].name in ("LowerBody", "Foot_R", "Foot_L") and o.name not in ("T12", "T11"): continue
    V, F = kin.mesh_arrays(o); M = np.array(o.matrix_world); F = F if np.linalg.det(M[:3, :3]) > 0 else [t[::-1] for t in F]; out[o.name + "__v"] = ((V @ M[:3, :3].T + M[:3, 3]) * 1000).astype(np.float32); out[o.name + "__f"] = np.array([list(t) + [t[-1]] * (4 - len(t)) for t in F], np.int32)
np.savez_compressed(B_ + "testing_25_11_2026_7_lower/built_meshes_mm.npz", **out); print("NPZ", len(out) // 2)
