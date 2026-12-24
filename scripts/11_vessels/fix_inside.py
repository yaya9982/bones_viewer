"""Move vessel vertices that sit inside (or within 0.3 mm of) a bone to 0.3 mm outside it (mlib.push_out: ray-parity inside test),
then re-measure the share of vertices inside bone by ray parity. Saves the vessels file in place and logs/inside_after.json.
  D:/blender.exe -b --factory-startup ../human_skeleton_vessels.blend --python fix_inside.py"""
import bpy, sys, json, numpy as np
B_ = "C:/Users/USER/Desktop/coding/claude_code_project/blender/"
sys.path[:0] = [B_ + "testing_25_11_2026_10_muscles/scripts"]
import mlib as L
HERE = B_ + "testing_25_11_2026_11_vessels/"
L.LOGF = open(HERE + "logs/fix_inside.txt", "w")
ves = [o for c in ("Arteries", "Veins") for o in bpy.data.collections[c].objects]
skip = {"Muscles", "Vessels", "Arteries", "Veins", "MuscleProxies"}
BONES = [L.Bone(x) for x in bpy.data.objects if x.type == "MESH" and not x.name.startswith(("M_", "Proxy_"))
         and not any(c.name in skip or c.name.startswith("Muscles") for c in x.users_collection)]
L.log("bones", len(BONES), "vessels", len(ves))
def shift_out(o, near, clear=0.3, cap=4.0):
    """small vessels lying partly inside a bone (basilar on the clivus) are moved as a whole, up to `cap` mm, instead of being
    flattened onto the bone surface by push_out. Kept only if it at least halves the inside vertices."""
    assert np.allclose(np.array(o.matrix_world), np.eye(4))
    W = L.mesh_world_mm(o)[0]; T = np.zeros(3)
    def inside(P):
        sd, arg, nr, _ = L.sd_all(P, near, 6.0); k = np.nonzero(sd < 0.3)[0]; ins = np.zeros(len(k), bool)
        for bn in set(arg[k]):
            j = arg[k] == bn; ins[j] = next(b for b in near if b.n == bn).parity_inside(P[k[j]])
        return k[ins], nr
    k0, nr = inside(W)
    if len(k0) < max(5, 0.05 * len(W)): return 0.0          # only vessels with >5% of vertices in bone
    k = k0
    for _ in range(4):
        P = W + T; d = nr[k] - P[k]; d *= (1 + clear / np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9))
        T = T + d.mean(0); n = np.linalg.norm(T)
        if n > cap: T *= cap / n
        k, nr = inside(W + T)
        if len(k) < 5: break
    if len(k) > len(k0) / 2: return 0.0
    me = o.data; me.vertices.foreach_set("co", ((W + T) / 1000).ravel()); me.update(); return float(np.linalg.norm(T))

out, moved, shifted = [], 0, []
for o in ves:
    W = L.mesh_world_mm(o)[0]; lo, hi = W.min(0) - 5, W.max(0) + 5
    near = [b for b in BONES if np.all(b.lo < hi) and np.all(b.hi > lo)]
    if not near: out.append((o["label"], 0.0, 0)); continue
    t = shift_out(o, near)
    if t: shifted.append((o["label"], round(t, 2)))
    n = L.push_out(o, near, 0.3); moved += n
    S = L.mesh_world_mm(o)[0][::3]; sd, arg, _, _ = L.sd_all(S, near, 2.0); k = np.nonzero(sd < 0.2)[0]; ins = 0
    for bn in set(arg[k]):
        j = k[arg[k] == bn]; ins += int(next(b for b in near if b.n == bn).parity_inside(S[j]).sum())
    out.append((o["label"], round(ins / len(S), 4), n))
bad = sorted([x for x in out if x[1] > 0.01], key=lambda x: -x[1])
L.log("shifted %d vessels whole" % len(shifted), shifted[:40])
L.log("moved %d vertices; vessels still >1%% inside bone: %d" % (moved, len(bad)), bad[:20])
json.dump(out, open(HERE + "logs/inside_after.json", "w"), indent=0)
bpy.ops.wm.save_as_mainfile(filepath=HERE + "human_skeleton_vessels.blend", compress=True); L.log("saved")
