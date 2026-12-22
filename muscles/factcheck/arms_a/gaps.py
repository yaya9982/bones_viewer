"""Read-only: min distance (mm, rest) from chosen muscles to chosen bones, plus subscapularis contact fractions. Never saves."""
import bpy, sys, os, json, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(HERE, "..", "..", "scripts")]
import mlib as L
ob = bpy.data.objects; L.rest_all(); dg = bpy.context.evaluated_depsgraph_get()
def ev(n):
    o = ob[n]; e = o.evaluated_get(dg); m = e.to_mesh(); V = np.empty(len(m.vertices) * 3); m.vertices.foreach_get("co", V); e.to_mesh_clear()
    M = np.array(o.matrix_world); return (V.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]) * 1000
BC = {}
def bone(n):
    if n not in BC: BC[n] = L.Bone(ob[n])
    return BC[n]
Q = {"BicepsShortHead": ["Radius_R"], "ExtensorDigitorum": ["Hand_DP2_R", "Hand_DP3_R", "Hand_DP4_R", "Hand_DP5_R"],
     "RhomboidMajor": ["T1", "T2", "T3", "T4", "T5", "T6"], "RhomboidMinor": ["C6", "C7", "T1", "T2"], "SerratusAnterior": ["Rib1_R", "Rib9_R", "Rib10_R"],
     "AbductorPollicisBrevis": ["Hand_PP1_R", "Radius_R"], "FlexorPollicisBrevisSuperficialHead": ["Hand_PP1_R", "Hand_Trapezium_R"],
     "FlexorPollicisBrevis": ["Hand_PP1_R"], "AdductorPollicisOblique": ["Hand_PP1_R"], "AdductorPollicisTransverse": ["Hand_PP1_R"],
     "FlexorCarpiRadialis": ["Hand_MC2_R", "Hand_MC3_R"], "FlexorCarpiUlnarisUlnarHead": ["Hand_Pisiform_R"], "PalmarisLongus": ["Hand_MC3_R"],
     "Subscapularis": ["Scapula_R"], "PectoralisMinor": ["Rib2_R"], "LevatorScapulae": ["C5"]}
out = {}
for m, bl in Q.items():
    for s in "RL":
        V = ev("M_%s_%s" % (m, s))
        for b in bl:
            bn = b[:-2] + "_" + s if b.endswith("_R") else b
            sd = bone(bn).query(V, 80.0)[0]; out["%s_%s -> %s" % (m, s, bn)] = round(float(np.nanmin(np.abs(sd))), 2) if np.isfinite(sd).any() else ">80"
V = ev("M_Subscapularis_R"); sd = np.abs(bone("Scapula_R").query(V, 80)[0])
out["Subscapularis_R frac verts within 2/5/10 mm of scapula"] = [round(float(np.mean(np.nan_to_num(sd, nan=99) < x)), 3) for x in (2, 5, 10)]
V2 = ev("M_SerratusAnterior_R"); B = L.arr_bone("sa", V2, np.array([tuple(p.vertices) for p in ob["M_SerratusAnterior_R"].data.polygons]))
# vertebra order check: centroid z of C5..T6
out["vert_centroid_z"] = {n: round(float(bone(n).W[:, 2].mean()), 1) for n in ["C5", "C6", "C7", "T1", "T2", "T3", "T4", "T5", "T6"]}
for k, v in out.items(): print(k, v)
json.dump(out, open(os.path.join(HERE, "gaps.json"), "w"), indent=1); print("DONE", flush=True)
