"""Read-only fact-check: per muscle (rest pose), which bones it touches (<=1.5 mm), at which end, and side sanity.
D:/blender.exe -b --factory-startup ../../human_skeleton_muscles_stage1_arms.blend --python measure.py   (never saves)"""
import bpy, sys, os, json, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(HERE, "..", "..", "scripts")]
import mlib as L
ob = bpy.data.objects
for t in ("arm_controls_ui.py", "hand_controls_R.py", "hand_controls_L.py"):
    if t in bpy.data.texts: exec(bpy.data.texts[t].as_string(), {"__name__": "ui"})
L.rest_all()
dg = bpy.context.evaluated_depsgraph_get()
def ev(o):
    e = o.evaluated_get(dg); m = e.to_mesh(); V = np.empty(len(m.vertices) * 3); m.vertices.foreach_get("co", V)
    F = np.array([tuple(p.vertices) for p in m.polygons]); e.to_mesh_clear(); M = np.array(o.matrix_world)
    return (V.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]) * 1000, F
skip = ("M_", "P_", "Proxy")
BON = [o for o in ob if o.type == "MESH" and not o.name.startswith(skip) and not any(c.name.startswith(("Muscles", "MuscleProx")) for c in o.users_collection)]
print("bone objects", len(BON))
B = [L.Bone(o) for o in BON]
GH = {s: B[[b.n for b in B].index("Humerus_" + s)] for s in "RL"}
res = {}
for s in "RL":
    head = GH[s].W[np.argmax(GH[s].W[:, 2])]          # top of humerus = shoulder reference
    for o in sorted(bpy.data.collections["Muscles_Arm_" + s].objects, key=lambda o: o.name):
        V, F = ev(o); sd, arg, _, _ = L.sd_all(V, B, 6.0); d = np.abs(sd)
        r = dict(nv=len(V), cx=float(V[:, 0].mean()), vol_cm3=abs(L.tri_vol(V, F)) / 1000)
        con = {}
        for bn in set(arg[d <= 1.5]):
            k = (arg == bn) & (d <= 1.5); con[bn] = dict(n=int(k.sum()), dsh=float(np.linalg.norm(V[k].mean(0) - head)))
        r["contacts"] = dict(sorted(con.items(), key=lambda x: x[1]["dsh"]))
        dsh = np.linalg.norm(V - head, axis=1); lo, hi = np.percentile(dsh, [4, 96])
        for nm, k in (("prox_end", dsh <= lo), ("dist_end", dsh >= hi)):
            bb = {}
            for bn, dd in zip(arg[k], d[k]):
                if bn: bb[bn] = min(bb.get(bn, 99), float(dd))
            r[nm] = dict(sorted(bb.items(), key=lambda x: x[1])[:3])
        r["inside_verts"] = int((sd < -0.3).sum()); r["inside_by"] = {bn: int(((arg == bn) & (sd < -0.3)).sum()) for bn in set(arg[sd < -0.3])}
        r["wrong_side_bones"] = [bn for bn in con if bn.endswith("_" + ("L" if s == "R" else "R"))]
        res[o.name] = r
        print(o.name, round(r["vol_cm3"], 1), list(r["contacts"])[:8], r["prox_end"], r["dist_end"], r["inside_verts"], flush=True)
json.dump(res, open(os.path.join(HERE, "measure.json"), "w"), indent=1)
print("DONE")
