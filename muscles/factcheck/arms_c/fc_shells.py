import bpy, sys, numpy as np
sys.path.insert(0, "C:/Users/USER/Desktop/coding/claude_code_project/blender/testing_25_11_2026_10_muscles/scripts")
import mlib as L
ob = bpy.data.objects
def shells(P, T):
    lab = np.arange(len(P)); a = np.r_[T[:, 0], T[:, 1]]; b = np.r_[T[:, 1], T[:, 2]]
    while True:
        m = np.minimum(lab[a], lab[b]); new = lab.copy(); np.minimum.at(new, a, m); np.minimum.at(new, b, m)
        for _ in range(4): new = new[new]
        if np.array_equal(new, lab): break
        lab = new
    tl = lab[T[:, 0]]; out = []
    for l in np.unique(tl):
        S = T[tl == l]; Q = P[np.unique(S)]; out.append((round(abs(L.tri_vol(P, S)), 1), round(float(np.ptp(Q, 0).max()), 1)))
    return sorted(out, reverse=True)
for o in sorted(bpy.data.collections["Muscles_Arm_R"].objects, key=lambda o: o.name):
    P, T = L.mesh_world_mm(o); s = shells(P, T)
    if len(s) > 1: print("SHELLS", o.name, len(s), "(vol mm3, extent mm):", s[:12], flush=True)
