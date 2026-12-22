import bpy, sys, os, json, numpy as np
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__))]
import mlib as L
ob = bpy.data.objects; Z = np.load(L.HERE + "logs/reg_arms.npz")
names = sorted({k[:-3] for k in Z.files})
REG = {m: (Z[m + "__V"], Z[m + "__F"]) for m in names}
DP3 = L.Bone(ob["Hand_DP3_R"])
HB = [L.Bone(o) for o in ob if o.name.startswith("Hand_") and o.name.endswith("_R")]
R2 = L.tendons_out(REG, HB)
V = R2["FlexorDigitorumProfundus"][0]; lo, hi = V.min(0), V.max(0)
near = {m: v for m, v in R2.items() if m == "FlexorDigitorumProfundus" or not (np.any(v[0].max(0) < lo) or np.any(v[0].min(0) > hi))}
print("neighbours", sorted(near), flush=True)
S = L.sdf_rebuild(near, [b.o for b in HB]); P = S["FlexorDigitorumProfundus"][0]
print("with all neighbours DP3", round(float(np.nanmin(np.abs(DP3.query(P, 80)[0]))), 2), "overlaps", S["FlexorDigitorumProfundus"][2]["overlap_cm3"], flush=True)
for m in sorted(near):
    if m == "FlexorDigitorumProfundus": continue
    S = L.sdf_rebuild({"FlexorDigitorumProfundus": R2["FlexorDigitorumProfundus"], m: R2[m]}, [])
    g = float(np.nanmin(np.abs(DP3.query(S["FlexorDigitorumProfundus"][0], 80)[0]))); print("pair", m, round(g, 2), flush=True)
