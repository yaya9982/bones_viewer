"""Tests for the leg muscles (same checks as test_arms.py).
  D:/blender.exe -b --factory-startup ../human_skeleton_muscles.blend --python test_legs.py -- tag"""
import bpy, sys, os, time, json, random, numpy as np
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__))]
import mlib as L
TAG = sys.argv[-1] if "--" in sys.argv else "run"
L.LOGF = open(L.HERE + "logs/test_legs_%s.txt" % TAG, "w"); RES = {}; ob = bpy.data.objects; T0 = time.time()
dg = lambda: bpy.context.evaluated_depsgraph_get()
def ev_mm(o):
    e = o.evaluated_get(dg()); m = e.to_mesh(); V = np.empty(len(m.vertices) * 3); m.vertices.foreach_get("co", V)
    F = np.array([tuple(p.vertices) for p in m.polygons]); e.to_mesh_clear(); M = np.array(o.matrix_world)
    return (V.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]) * 1000, F
def vol(V, F): return L.vox_vol(V, F)   # voxel volume: signed volume broke on self-intersection (fact-check C)
MUS = {s: sorted(bpy.data.collections["Muscles_Leg_" + s].objects, key=lambda o: o.name) for s in "RL"}
GROUP = {"BicepsFemoris": ("BicepsFemorisLongHead", "BicepsFemorisShortHead"), "Gastrocnemius": ("GastrocnemiusMedialHead", "GastrocnemiusLateralHead"),
         "TricepsSurae": ("GastrocnemiusMedialHead", "GastrocnemiusLateralHead", "Soleus", "CalcanealTendon"), "SoleusTendon": ("Soleus", "CalcanealTendon"),
         "FlexorHallucisBrevis": ("FlexorHallucisBrevisMedialHead", "FlexorHallucisBrevisLateralHead"),
         "AdductorHallucis": ("AdductorHallucisOblique", "AdductorHallucisTransverse"), "Lumbricals": tuple("Lumbrical%dFoot" % i for i in range(1, 5)),
         "PlantarInterossei": tuple("PlantarInterosseous%d" % i for i in range(1, 4))}
LS = ["T12", "L1", "L2", "L3", "L4", "L5"]
# Gray's Anatomy 1918 IV.7 (muscles of the lower extremity): (origin bones, insertion bones), any-of
EXP = {"Psoas": (LS, ["Femur"]), "Iliacus": (["HipBone"], ["Femur"]), "GluteusMaximus": (["HipBone", "Sacrum", "Coccyx"], ["Femur"]),
       "GluteusMedius": (["HipBone"], ["Femur"]), "GluteusMinimus": (["HipBone"], ["Femur"]), "TensorFasciaeLatae": (["HipBone"], []),
       "Piriformis": (["Sacrum"], ["Femur"]), "GemellusSuperior": (["HipBone"], ["Femur"]), "GemellusInferior": (["HipBone"], ["Femur"]),
       "ObturatorInternus": (["HipBone"], ["Femur"]), "ObturatorExternus": (["HipBone"], ["Femur"]), "QuadratusFemoris": (["HipBone"], ["Femur"]),
       "Sartorius": (["HipBone"], ["Tibia"]), "RectusFemoris": (["HipBone"], ["Patella"]), "VastusLateralis": (["Femur"], ["Patella"]),
       "VastusMedialis": (["Femur"], ["Patella"]), "VastusIntermedius": (["Femur"], ["Patella"]), "Pectineus": (["HipBone"], ["Femur"]),
       "AdductorLongus": (["HipBone"], ["Femur"]), "AdductorBrevis": (["HipBone"], ["Femur"]), "AdductorMagnus": (["HipBone"], ["Femur"]),
       "AdductorMinimus": (["HipBone"], ["Femur"]), "Gracilis": (["HipBone"], ["Tibia"]), "BicepsFemoris": (["HipBone"], ["Fibula"]),
       "BicepsFemorisShortHead": (["Femur"], ["Fibula"]), "Semitendinosus": (["HipBone"], ["Tibia"]), "Semimembranosus": (["HipBone"], ["Tibia"]),
       "TibialisAnterior": (["Tibia"], ["MedCuneiform", "MT1"]), "ExtensorHallucisLongus": (["Fibula"], ["DP1"]),
       "ExtensorDigitorumLongus": (["Tibia", "Fibula"], ["MP2", "MP3", "MP4", "MP5", "DP2", "DP3", "DP4", "DP5"]), "FibularisTertius": (["Fibula"], ["MT5"]),
       "FibularisLongus": (["Fibula"], ["MedCuneiform", "MT1"]), "FibularisBrevis": (["Fibula"], ["MT5"]), "Gastrocnemius": (["Femur"], []),
       "TricepsSurae": (["Femur", "Tibia", "Fibula"], ["Calcaneus"]), "IliotibialTract": (["HipBone"], ["Tibia"]), "Plantaris": (["Femur"], ["Calcaneus"]), "SoleusTendon": (["Tibia", "Fibula"], ["Calcaneus"]), "Popliteus": (["Femur"], ["Tibia"]),
       "TibialisPosterior": (["Tibia", "Fibula"], ["Navicular"]), "FlexorDigitorumLongus": (["Tibia"], ["DP2", "DP3", "DP4", "DP5"]),
       "FlexorHallucisLongus": (["Fibula"], ["DP1"]), "ExtensorHallucisBrevis": (["Calcaneus"], ["PP1"]), "AbductorHallucis": (["Calcaneus"], ["PP1"]),
       "FlexorDigitorumBrevis": (["Calcaneus"], ["MP2", "MP3", "MP4", "MP5"]), "AbductorDigitiMinimiFoot": (["Calcaneus"], ["PP5"]),
       "QuadratusPlantae": (["Calcaneus"], []), "Lumbricals": ([], ["PP2", "PP3", "PP4", "PP5"]),
       "FlexorHallucisBrevis": (["Cuboid", "LatCuneiform", "MedCuneiform"], ["PP1", "Sesamoid_med", "Sesamoid_lat"]),
       "AdductorHallucis": (["MT2", "MT3", "MT4"], ["PP1", "Sesamoid_lat"]), "FlexorDigitiMinimiBrevisFoot": (["MT5"], ["PP5"]),
       "OpponensDigitiMinimiFoot": ([], ["MT5"]), "PlantarInterossei": (["MT3", "MT4", "MT5"], ["PP3", "PP4", "PP5"])}
def bone_obj(b, s):
    for n in (b + "_" + s, b):
        if n in ob: return ob[n]
exec(bpy.data.texts["leg_controls_ui.py"].as_string(), {"__name__": "ui"}); C = bpy.context.scene.leg_ctl
NM = ("hipf", "hipa", "hipt", "knee", "ank", "sub", "toe", "curl")
for s in "RL":
    for k_ in NM: setattr(C, k_ + "_" + s, 0)
bpy.context.view_layer.update()
REST = {o.name: ev_mm(o) for s in "RL" for o in MUS[s]}; BV = {}
def bvh_of(o):
    if o.name not in BV: BV[o.name] = L.Bone(o)
    return BV[o.name]
fails, gaps = [], {}
def mind(bl):
    bs = [bone_obj(b, "R") for b in bl if bone_obj(b, "R")]
    return (lambda X: min(float(np.nanmin(np.nan_to_num(np.abs(bvh_of(x).query(X, 60.0)[0]), nan=99))) for x in bs)) if bs else None
for g in sorted(EXP):                                  # per END (mlib.end_gaps), not the closest vertex of the whole muscle
    parts = GROUP.get(g, (g,)); P = np.vstack([REST["M_%s_R" % p][0] for p in parts if "M_%s_R" % p in REST])
    for end, best in zip(("origin", "insertion"), L.end_gaps(P, mind(EXP[g][0]), mind(EXP[g][1]))):
        if best is None: continue
        gaps["%s %s" % (g, end)] = round(best, 2)
        if best > 3.0: fails.append("%s %s %.1f mm" % (g, end, best))
RES["attach"] = dict(n=len(gaps), fails=fails, gaps=gaps); L.log("attachments: %d of %d ends > 3 mm" % (len(fails), len(gaps)), fails)
mir = np.array(ob["LegRig_L"].matrix_world) @ np.linalg.inv(np.array(ob["LegRig_R"].matrix_world)); mm = {}
for o in MUS["R"]:                                  # left meshes are rebuilt against the left bones, so compare surfaces, not vertex lists
    W = ((REST[o.name][0] / 1000) @ mir[:3, :3].T + mir[:3, 3]) * 1000; d = np.abs(L.arr_bone("l", *REST[o.name[:-2] + "_L"]).query(W[::3], 30.0)[0])
    mm[o.name[2:-2]] = (round(float(np.nanpercentile(d, 95)), 2), round(vol(*REST[o.name[:-2] + "_L"]) / vol(*REST[o.name]), 3))
RES["mirror_p95mm_volratio"] = mm; L.log("left vs mirrored right: worst p95 %.2f mm, vol ratio %.3f-%.3f" % (max(v[0] for v in mm.values()), min(v[1] for v in mm.values()), max(v[1] for v in mm.values())),
                                         sorted(mm.items(), key=lambda x: -x[1][0])[:5])
ovl = {}
for i, a in enumerate(MUS["R"]):
    Va = REST[a.name][0]
    for b in MUS["R"][i + 1:]:
        Vb = REST[b.name][0]
        if np.any(Va.max(0) < Vb.min(0)) or np.any(Vb.max(0) < Va.min(0)): continue
        k = np.all((Va > Vb.min(0)) & (Va < Vb.max(0)), 1)
        if not k.any(): continue
        Bb = L.arr_bone(b.name, *(REST[b.name] if b.name in REST else L.mesh_world_mm(b))); c = np.nan_to_num(Bb.query(Va[k], 5.0)[0], nan=9) < -0.05
        if c.any() and (n := int(Bb.parity_inside(Va[k][c]).sum())): ovl["%s|%s" % (a.name, b.name)] = n
RES["muscle_overlap_pairs"] = ovl; L.log("muscle-muscle pairs", len(ovl), sorted(ovl.items(), key=lambda x: -x[1])[:8])

LEGB = {s: [o for o in ob if o.type == "MESH" and o.name.endswith("_" + s) and o.name.startswith(("HipBone", "Femur", "Patella", "Tibia", "Fibula", "Talus", "Calcaneus",
            "Navicular", "Cuboid", "MedCun", "IntCun", "LatCun", "MT", "PP", "MP", "DP", "Sesamoid"))] + [ob[n] for n in ["Sacrum", "Coccyx"] + LS] for s in "RL"}
Z = {n: 0 for n in NM}
POSES = [("rest", Z), ("hipf90", {**Z, "hipf": 90}), ("hipf110_knee135", {**Z, "hipf": 110, "knee": 135}), ("hipf-17", {**Z, "hipf": -17}),
         ("knee90", {**Z, "knee": 90}), ("knee135", {**Z, "knee": 135}), ("hipa40", {**Z, "hipa": 40}), ("hipa-20", {**Z, "hipa": -20}),
         ("hipt33", {**Z, "hipt": 33}), ("hipt-33_hipf60", {**Z, "hipt": -33, "hipf": 60}), ("ank15", {**Z, "ank": 15}), ("ank-40", {**Z, "ank": -40}),
         ("sub-10", {**Z, "sub": -10}), ("toe40", {**Z, "toe": 40}), ("toe-40_curl1", {**Z, "toe": -40, "curl": 1}),
         ("squat", {**Z, "hipf": 100, "knee": 130, "ank": 15})]
random.seed(11); u = random.uniform
for i in range(8):
    POSES.append(("rand%d" % i, dict(hipf=u(-17, 110), hipa=u(-20, 40), hipt=u(-33, 33), knee=u(0, 135), ank=u(-40, 15), sub=u(-10, 5), toe=u(-40, 40), curl=random.random())))
if os.environ.get("MORE"):                       # harder set: extreme combinations + new random seed (user: "try more positions")
    POSES = [("rest", Z)] + [(n, {**Z, **a}) for n, a in [
        ("hipf110_hipa40", dict(hipf=110, hipa=40)), ("hipf110_hipt33", dict(hipf=110, hipt=33)), ("hipf110_hipt-33", dict(hipf=110, hipt=-33)),
        ("hipf-17_knee135", dict(hipf=-17, knee=135)), ("hipf-17_hipa40", dict(hipf=-17, hipa=40)), ("hipa-20_hipt33", dict(hipa=-20, hipt=33)),
        ("hipa40_hipt-33", dict(hipa=40, hipt=-33)), ("knee135_ank-40", dict(knee=135, ank=-40)), ("knee135_ank15", dict(knee=135, ank=15)),
        ("ank-40_toe40", dict(ank=-40, toe=40)), ("sub5", dict(sub=5)), ("sub-10_ank-40", dict(sub=-10, ank=-40)), ("sub5_ank15_toe-40", dict(sub=5, ank=15, toe=-40, curl=1)),
        ("hipf60_knee90_ank-40_sub-10", dict(hipf=60, knee=90, ank=-40, sub=-10)), ("deep_squat", dict(hipf=110, knee=135, ank=15)),
        ("lunge_back", dict(hipf=-17, knee=60, ank=-20, toe=40)), ("kick", dict(hipf=90, hipa=20, knee=0, ank=-40)), ("cross_leg", dict(hipf=80, hipa=-20, hipt=33, knee=110))]]
    random.seed(29)
    for i in range(16):
        POSES.append(("rnd%d" % i, dict(hipf=u(-17, 110), hipa=u(-20, 40), hipt=u(-33, 33), knee=u(0, 135), ank=u(-40, 15), sub=u(-10, 5), toe=u(-40, 40), curl=random.random())))
EDG = {k: np.unique(np.sort(np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1), axis=0) for k, (V, F) in REST.items()}
RES["poses"] = {}; worst = {}; BSET = {s: [L.Bone(b) for b in LEGB[s]] for s in "RL"}
def hip_k(s, pv):                                    # leg_ui scales the hip back when bones would collide: report how much was reached
    e = ob["LegRig_" + s].pose.bones["Hip"].rotation_euler; want = np.radians([pv.get("hipf", 0), pv.get("hipt", 0), -pv.get("hipa", 0)])
    n = np.abs(want).max(); return round(float(np.abs(np.array(e)).max() / n), 2) if n > 1e-6 else 1.0
ONLY = os.environ.get("ONLY", "").split(",") if os.environ.get("ONLY") else None
for name, pv in POSES:
    if ONLY and name not in ONLY: continue
    out = {}; dt = 0.0
    for s in "RL":                                     # one leg at a time, other leg at rest (fact-check A/B: posing both made the hip give way)
        for s2 in "RL":
            for k_ in NM: setattr(C, k_ + "_" + s2, pv.get(k_, 0) if s2 == s else 0)
        t = time.time(); bpy.context.view_layer.update(); X = {o.name: ev_mm(o) for o in MUS[s]}; dt += time.time() - t
        bones = BSET[s]
        for x in bones: x.update()
        Pall = np.vstack([X[o.name][0] for o in MUS[s]]); cs = np.cumsum([0] + [len(X[o.name][0]) for o in MUS[s]])
        sd, arg, _, _ = L.sd_all(Pall, bones, 20.0); cand = np.nonzero(sd < 0)[0]; ins = np.zeros(len(Pall), bool)
        for bn in set(arg[cand]):
            k = cand[arg[cand] == bn]; ins[k] = next(x for x in bones if x.n == bn).parity_inside(Pall[k])
        vr = {o.name: vol(*X[o.name]) / max(vol(*REST[o.name]), 1e-9) for o in MUS[s]}
        st = np.concatenate([np.abs(np.log(np.linalg.norm(X[o.name][0][EDG[o.name][:, 0]] - X[o.name][0][EDG[o.name][:, 1]], axis=1) /
                                           np.maximum(np.linalg.norm(REST[o.name][0][EDG[o.name][:, 0]] - REST[o.name][0][EDG[o.name][:, 1]], axis=1), 1e-9))) for o in MUS[s]])
        r0 = np.concatenate([np.linalg.norm(REST[o.name][0][EDG[o.name][:, 0]] - REST[o.name][0][EDG[o.name][:, 1]], axis=1) for o in MUS[s]])
        stm = st[r0 > 0.2]                               # sub-0.2 mm edges (decimation slivers) give meaningless log ratios
        per = {o.name + ">" + "/".join(sorted(set(arg[a:b][ins[a:b]]))): int(ins[a:b].sum()) for o, a, b in zip(MUS[s], cs[:-1], cs[1:]) if ins[a:b].any()}
        ce = np.cumsum([0] + [len(EDG[o.name]) for o in MUS[s]]); j = int(np.argmax(np.where(r0 > 0.2, st, 0))); smus = MUS[s][np.searchsorted(ce, j, "right") - 1].name
        out[s] = dict(hip_reached=hip_k(s, pv), strain_max=round(float(stm.max()), 3), strain_mus=(smus, round(float(r0[j]), 2)), inside=int(ins.sum()), inside_frac=float(ins.mean()), depth_max=round(float(-sd[ins].min()) if ins.any() else 0.0, 2),
                      strain_p95=round(float(np.percentile(st, 95)), 3), vol_min=min(vr.items(), key=lambda x: x[1]), vol_max=max(vr.items(), key=lambda x: x[1]),
                      worst=sorted(per.items(), key=lambda x: -x[1])[:4])
        for k_, v in vr.items(): worst[k_] = (min(worst.get(k_, (9, 0))[0], v), max(worst.get(k_, (9, 0))[1], v))
    out["eval_s"] = round(dt / 2, 2); RES["poses"][name] = out
    L.log(name, json.dumps(out, default=lambda x: round(x, 3) if isinstance(x, float) else str(x)))
RES["vol_range"] = {k: (round(a, 3), round(b, 3)) for k, (a, b) in worst.items()}
bad = {k: v for k, v in RES["vol_range"].items() if v[0] < 0.8 or v[1] > 1.25}; RES["vol_outside_0.8_1.25"] = bad
L.log("volume outside 0.8-1.25:", len(bad), sorted(bad.items()))
L.log("hip reached < 0.95:", {n: {s: p[s]["hip_reached"] for s in "RL"} for n, p in RES["poses"].items() if min(p[s]["hip_reached"] for s in "RL") < 0.95})
L.log("SUMMARY max edge strain %.3f, max inside verts R/L %d/%d, max depth %.2f mm, worst strain p95 %.3f, mean eval %.2fs" % (max(max(p["R"]["strain_max"], p["L"]["strain_max"]) for p in RES["poses"].values()),
    max(p["R"]["inside"] for p in RES["poses"].values()), max(p["L"]["inside"] for p in RES["poses"].values()),
    max(max(p["R"]["depth_max"], p["L"]["depth_max"]) for p in RES["poses"].values()),
    max(max(p["R"]["strain_p95"], p["L"]["strain_p95"]) for p in RES["poses"].values()), np.mean([p["eval_s"] for p in RES["poses"].values()])))
json.dump(RES, open(L.HERE + "logs/test_legs_%s.json" % TAG, "w"), indent=1, default=str); L.log("DONE %.0fs" % (time.time() - T0))
