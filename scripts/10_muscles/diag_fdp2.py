import bpy, sys, os, numpy as np
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__))]
import mlib as L
ob = bpy.data.objects; Z = np.load(L.HERE + "logs/reg_arms.npz")
REG = {m: (Z[m + "__V"], Z[m + "__F"]) for m in ("FlexorDigitorumProfundus", "FlexorDigitorumSuperficialis")}
DP3 = L.Bone(ob["Hand_DP3_R"]); MP3 = L.Bone(ob["Hand_MP3_R"])
def gap(V, b): d = b.query(V, 80.0)[0]; return round(float(np.nanmin(np.abs(d))), 2)
for m, (V, F) in REG.items(): print("raw", m, "DP3", gap(V, DP3), "MP3", gap(V, MP3), "verts", len(V), flush=True)
HB = [L.Bone(o) for o in ob if o.name.startswith("Hand_") and o.name.endswith("_R")]
R2 = L.tendons_out(REG, HB)
for m, (V, F) in R2.items(): print("tendons_out", m, "DP3", gap(V, DP3), flush=True)
for tag, mus, bones in (("alone_nobones", {"FlexorDigitorumProfundus": R2["FlexorDigitorumProfundus"]}, []),
                        ("alone_handbones", {"FlexorDigitorumProfundus": R2["FlexorDigitorumProfundus"]}, [b.o for b in HB]),
                        ("pair_handbones", R2, [b.o for b in HB])):
    S = L.sdf_rebuild(mus, bones)
    P, T, info = S["FlexorDigitorumProfundus"]; print(tag, "DP3", gap(P, DP3), "MP3", gap(P, MP3), "tris", len(T), flush=True)
    if tag == "pair_handbones":
        o = L.make_object("t", P, T, bpy.context.scene.collection, None, target_tris=max(2 * info["src_tris"], 1500))
        print("decimated DP3", gap(L.mesh_world_mm(o)[0], DP3), flush=True)
