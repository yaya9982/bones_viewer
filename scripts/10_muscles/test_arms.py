"""Tests for the arm muscles in human_skeleton_muscles.blend.
  D:/blender.exe -b --factory-startup ../human_skeleton_muscles.blend --python test_arms.py [-- tag]
1 rest: attachments per muscle group (Gray 1918 bones, closest point <= 3 mm), left = exact mirror of right, muscle-muscle overlap.
2 poses through the real slider panels (arm + hand, both sides): vertices inside bone (nearest-normal sign confirmed by ray parity),
  max depth, per-muscle volume ratio vs rest, edge-strain p95, evaluation time. Writes ../logs/test_arms_<tag>.json."""
import bpy, sys, os, time, json, random, numpy as np
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__))]
import mlib as L
TAG = sys.argv[-1] if "--" in sys.argv else "run"
L.LOGF = open(L.HERE + "logs/test_arms_%s.txt" % TAG, "w"); RES = {}; ob = bpy.data.objects; T0 = time.time()
dg = lambda: bpy.context.evaluated_depsgraph_get()

def ev_mm(o):
    e = o.evaluated_get(dg()); m = e.to_mesh(); V = np.empty(len(m.vertices) * 3); m.vertices.foreach_get("co", V)
    F = np.array([tuple(p.vertices) for p in m.polygons]); e.to_mesh_clear(); M = np.array(o.matrix_world)
    return (V.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]) * 1000, F
def vol(V, F): return L.vox_vol(V, F)   # voxel volume: signed volume broke on self-intersection (fact-check C)

MUS = {s: sorted([o for o in bpy.data.collections["Muscles_Arm_" + s].objects], key=lambda o: o.name) for s in "RL"}
GROUP = {"Biceps": ("BicepsLongHead", "BicepsShortHead"), "FlexorCarpiUlnaris": ("FlexorCarpiUlnarisHumeralHead", "FlexorCarpiUlnarisUlnarHead"),
         "PronatorTeres": ("PronatorTeresHumeralHead", "PronatorTeresUlnarHead"), "FlexorPollicisBrevisAll": ("FlexorPollicisBrevis", "FlexorPollicisBrevisSuperficialHead"),
         "AdductorPollicis": ("AdductorPollicisOblique", "AdductorPollicisTransverse")}
# expected bones (Gray's Anatomy 1918, sections IV.6.c-e; research/a1.md, a3.md tables): (origin bones, insertion bones), any-of within each list
EXP = {"DeltoidClavicular": (["Clavicle"], ["Humerus"]), "DeltoidAcromial": (["Scapula"], ["Humerus"]), "DeltoidSpinal": (["Scapula"], ["Humerus"]),
       "PectoralisMajorClavicular": (["Clavicle"], ["Humerus"]), "PectoralisMajorSternocostal": (["SternumBody", "Manubrium", "CC"], ["Humerus"]),
       "PectoralisMajorAbdominal": ([], ["Humerus"]), "Supraspinatus": (["Scapula"], ["Humerus"]), "Infraspinatus": (["Scapula"], ["Humerus"]),
       "TeresMinor": (["Scapula"], ["Humerus"]), "TeresMajor": (["Scapula"], ["Humerus"]), "Subscapularis": (["Scapula"], ["Humerus"]),
       "Coracobrachialis": (["Scapula"], ["Humerus"]), "Biceps": (["Scapula"], ["Radius"]), "Brachialis": (["Humerus"], ["Ulna"]),
       "TricepsLongHead": (["Scapula"], ["Ulna"]), "TricepsLateralHead": (["Humerus"], ["Ulna"]), "TricepsMedialHead": (["Humerus"], ["Ulna"]),
       "Anconeus": (["Humerus"], ["Ulna"]), "Brachioradialis": (["Humerus"], ["Radius"]), "ExtensorCarpiRadialisLongus": (["Humerus"], ["Hand_MC2"]),
       "ExtensorCarpiRadialisBrevis": (["Humerus"], ["Hand_MC3"]), "ExtensorCarpiUlnaris": (["Humerus", "Ulna"], ["Hand_MC5"]),
       "ExtensorDigitorum": (["Humerus"], ["Hand_MP3", "Hand_DP3"]), "ExtensorDigitiMinimi": (["Humerus"], ["Hand_PP5", "Hand_MP5"]),
       "ExtensorIndicis": (["Ulna"], ["Hand_PP2", "Hand_MP2"]), "ExtensorPollicisBrevis": (["Radius"], ["Hand_PP1"]),
       "ExtensorPollicisLongus": (["Ulna"], ["Hand_DP1"]), "AbductorPollicisLongus": (["Ulna", "Radius"], ["Hand_MC1", "Hand_Trapezium"]),
       "Supinator": (["Humerus", "Ulna"], ["Radius"]), "PronatorTeres": (["Humerus"], ["Radius"]), "FlexorCarpiRadialis": (["Humerus"], ["Hand_MC2", "Hand_MC3"]),
       "PalmarisLongus": (["Humerus"], []), "FlexorCarpiUlnaris": (["Humerus", "Ulna"], ["Hand_Pisiform"]),
       "FlexorDigitorumSuperficialis": (["Humerus", "Radius"], ["Hand_MP3"]), "FlexorDigitorumProfundus": (["Ulna"], ["Hand_DP3"]),
       "FlexorPollicisLongus": (["Radius"], ["Hand_DP1"]), "PronatorQuadratus": (["Ulna"], ["Radius"]),
       "AbductorPollicisBrevis": (["Hand_Scaphoid", "Hand_Trapezium"], ["Hand_PP1"]), "FlexorPollicisBrevisAll": (["Hand_Trapezium"], ["Hand_PP1"]),
       "OpponensPollicis": (["Hand_Trapezium"], ["Hand_MC1"]), "AdductorPollicis": (["Hand_Capitate", "Hand_MC2", "Hand_MC3"], ["Hand_PP1"]),
       "AbductorDigitiMinimi": (["Hand_Pisiform"], ["Hand_PP5"]), "FlexorDigitiMinimiBrevis": (["Hand_Hamate"], ["Hand_PP5"]),
       "OpponensDigitiMinimi": (["Hand_Hamate"], ["Hand_MC5"]), "DorsalInterossei": (["Hand_MC2", "Hand_MC3", "Hand_MC4"], ["Hand_PP2", "Hand_PP3", "Hand_PP4"]),
       "PalmarInterossei": (["Hand_MC2", "Hand_MC4", "Hand_MC5"], ["Hand_PP2", "Hand_PP4", "Hand_PP5"]), "Lumbricals": ([], []),
       "PectoralisMinor": (["Rib3", "Rib4", "Rib5"], ["Scapula"]), "SerratusAnterior": (["Rib1", "Rib2", "Rib3", "Rib4", "Rib5", "Rib6", "Rib7", "Rib8"], ["Scapula"]),
       "Subclavius": (["Rib1", "CC1"], ["Clavicle"]), "LevatorScapulae": (["C1", "C2", "C3", "C4"], ["Scapula"]),
       "RhomboidMajor": (["T2", "T3", "T4", "T5"], ["Scapula"]), "RhomboidMinor": (["C7", "T1"], ["Scapula"])}
def bname(b, s): return b + "_" + s if not b.startswith(("SternumBody", "Manubrium", "C", "T")) or b.startswith("CC") or b.startswith("Clav") else b
def bone_obj(b, s):
    for n in (b + "_" + s, b):
        if n in ob: return ob[n]

# ---------- 1. rest (sliders at zero first: the saved file may hold another pose) ----------
for t in ("arm_controls_ui.py", "hand_controls_R.py", "hand_controls_L.py"): exec(bpy.data.texts[t].as_string(), {"__name__": "ui"})
C = bpy.context.scene.arm_ctl; HC = {s: getattr(bpy.context.scene, "hand_ctl_" + s.lower()) for s in "RL"}
for s in "RL":
    for k_ in ("fwd", "side", "twist", "elbow", "palm"): setattr(C, k_ + "_" + s, 0)
    for k_ in ("curl_index", "curl_middle", "curl_ring", "curl_little", "spread", "thumb_curl", "thumb_opposition"): setattr(HC[s], k_, 0)
bpy.context.view_layer.update()
REST = {o.name: ev_mm(o) for s in "RL" for o in MUS[s]}
BV = {}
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
mir = np.array(ob["ArmRig_L"].matrix_world) @ np.linalg.inv(np.array(ob["ArmRig_R"].matrix_world)); mm = {}
for o in MUS["R"]:                                  # left meshes are rebuilt against the left bones, so compare surfaces, not vertex lists
    W = ((REST[o.name][0] / 1000) @ mir[:3, :3].T + mir[:3, 3]) * 1000; d = np.abs(L.arr_bone("l", *REST[o.name[:-2] + "_L"]).query(W[::3], 30.0)[0])
    mm[o.name[2:-2]] = (round(float(np.nanpercentile(d, 95)), 2), round(vol(*REST[o.name[:-2] + "_L"]) / vol(*REST[o.name]), 3))
RES["mirror_p95mm_volratio"] = mm; L.log("left vs mirrored right: worst p95 %.2f mm, vol ratio %.3f-%.3f" % (max(v[0] for v in mm.values()), min(v[1] for v in mm.values()), max(v[1] for v in mm.values())),
                                         sorted(mm.items(), key=lambda x: -x[1][0])[:5])
# muscle-muscle overlap at rest: vertices of A inside B (parity), for pairs with overlapping boxes
ovl = {}
for i, a in enumerate(MUS["R"]):
    Va = REST[a.name][0]
    for b in MUS["R"][i + 1:]:
        Vb = REST[b.name][0]
        if np.any(Va.max(0) < Vb.min(0)) or np.any(Vb.max(0) < Va.min(0)): continue
        k = np.all((Va > Vb.min(0)) & (Va < Vb.max(0)), 1)
        if not k.any(): continue
        Bb = L.arr_bone(b.name, *(REST[b.name] if b.name in REST else L.mesh_world_mm(b))); sd = Bb.query(Va[k], 5.0)[0]; c = np.nan_to_num(sd, nan=9) < -0.05
        if c.any():
            n = int(Bb.parity_inside(Va[k][c]).sum())
            if n: ovl["%s|%s" % (a.name, b.name)] = n
RES["muscle_overlap_pairs"] = ovl; L.log("muscle-muscle: pairs with vertices inside another muscle", len(ovl), sorted(ovl.items(), key=lambda x: -x[1])[:8])

# ---------- 2. poses via the slider panels ----------
ARMB = {s: [o for o in ob if o.type == "MESH" and o.name.endswith("_" + s) and o.name.startswith(("Humerus", "Ulna", "Radius", "Scapula", "Clavicle", "Hand_", "Rib", "CC"))] +
        [ob[n] for n in ("Manubrium", "SternumBody", "Xiphoid")] for s in "RL"}
Z = dict(fwd=0, side=0, twist=0, elbow=0, palm=0); HZ = dict(curl_index=0, curl_middle=0, curl_ring=0, curl_little=0, spread=0, thumb_curl=0, thumb_opposition=0)
FIST = dict(curl_index=1, curl_middle=1, curl_ring=1, curl_little=1, spread=0, thumb_curl=1, thumb_opposition=1)
POSES = [("rest", Z, HZ), ("elbow45", {**Z, "elbow": 45}, HZ), ("elbow90", {**Z, "elbow": 90}, HZ), ("elbow142", {**Z, "elbow": 142}, HZ),
         ("palm140_elbow90", {**Z, "elbow": 90, "palm": 140}, HZ), ("palm0_elbow90", {**Z, "elbow": 90, "palm": 0}, HZ),
         ("fwd90", {**Z, "fwd": 90}, HZ), ("fwd110_elbow142", {**Z, "fwd": 110, "elbow": 142}, HZ), ("side90", {**Z, "side": 90}, HZ),
         ("side100_elbow90", {**Z, "side": 100, "elbow": 90}, HZ), ("back-40", {**Z, "fwd": -40}, HZ), ("twist-60", {**Z, "twist": -60}, HZ),
         ("twist45_side50", {**Z, "twist": 45, "side": 50}, HZ), ("fist", Z, FIST), ("fist_elbow90_palm70", {**Z, "elbow": 90, "palm": 70}, FIST),
         ("spread", Z, {**HZ, "spread": 1})]
random.seed(7); u = random.uniform
for i in range(8):
    POSES.append(("rand%d" % i, dict(fwd=u(-40, 110), side=u(-8, 100), twist=u(-60, 45), elbow=u(0, 142), palm=u(0, 140)),
                  dict(curl_index=random.random(), curl_middle=random.random(), curl_ring=random.random(), curl_little=random.random(), spread=u(-.3, 1), thumb_curl=random.random(), thumb_opposition=u(-1, 1))))
if os.environ.get("MORE"):                       # harder set: extreme combinations + new random seed (user: "try more positions")
    OPP = dict(HZ, thumb_opposition=1, thumb_curl=1); FING = [dict(HZ, **{f: 1}) for f in ("curl_index", "curl_middle", "curl_ring", "curl_little")]
    POSES = [("rest", Z, HZ)] + [(n, {**Z, **a}, h) for n, a, h in [
        ("fwd110_tw-60", dict(fwd=110, twist=-60), HZ), ("fwd110_tw45", dict(fwd=110, twist=45), HZ), ("side100_tw-60", dict(side=100, twist=-60), HZ),
        ("side100_tw45_el142", dict(side=100, twist=45, elbow=142), HZ), ("back-40_el142", dict(fwd=-40, elbow=142), HZ), ("back-40_tw-60", dict(fwd=-40, twist=-60), HZ),
        ("fwd110_side100", dict(fwd=110, side=100), HZ), ("fwd110_side100_el142_p140", dict(fwd=110, side=100, elbow=142, palm=140), HZ),
        ("tw-60_el142_p140", dict(twist=-60, elbow=142, palm=140), HZ), ("p140_el0", dict(palm=140), HZ), ("side-8_tw45", dict(side=-8, twist=45), HZ),
        ("fwd60_el142_fist", dict(fwd=60, elbow=142, palm=70), FIST), ("spread-0.3", {}, dict(HZ, spread=-0.3)), ("thumb_out", {}, dict(HZ, thumb_opposition=-1)),
        ("thumb_across", {}, OPP), ("idx", {}, FING[0]), ("mid", {}, FING[1]), ("ring", {}, FING[2]), ("little", {}, FING[3]),
        ("fist_p140_el142", dict(elbow=142, palm=140), FIST)]]
    random.seed(23)
    for i in range(16):
        POSES.append(("rnd%d" % i, dict(fwd=u(-40, 110), side=u(-8, 100), twist=u(-60, 45), elbow=u(0, 142), palm=u(0, 140)),
                      dict(curl_index=random.random(), curl_middle=random.random(), curl_ring=random.random(), curl_little=random.random(), spread=u(-.3, 1), thumb_curl=random.random(), thumb_opposition=u(-1, 1))))
EDG = {}
for k, (V, F) in REST.items():
    EDG[k] = np.unique(np.sort(np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1), axis=0)
RES["poses"] = {}; worst = {}; BSET = {s: [L.Bone(b) for b in ARMB[s]] for s in "RL"}
ONLY = os.environ.get("ONLY", "").split(",") if os.environ.get("ONLY") else None
for name, arm, hand in POSES:
    if ONLY and name not in ONLY: continue
    for s in "RL":
        for k_, v in hand.items(): setattr(HC[s], k_, v)
        for k_, v in arm.items(): setattr(C, k_ + "_" + s, v)
    t = time.time(); bpy.context.view_layer.update(); X = {o.name: ev_mm(o) for s in "RL" for o in MUS[s]}; dt = time.time() - t
    out = {}
    for s in "RL":
        bones = BSET[s]
        for x in bones: x.update()
        Pall = np.vstack([X[o.name][0] for o in MUS[s]]); cs = np.cumsum([0] + [len(X[o.name][0]) for o in MUS[s]])
        sd, arg, _, _ = L.sd_all(Pall, bones, 20.0); cand = np.nonzero(sd < 0)[0]; ins = np.zeros(len(Pall), bool)
        for bn in set(arg[cand]):
            k = cand[arg[cand] == bn]; b = next(x for x in bones if x.n == bn); ins[k] = b.parity_inside(Pall[k])
        depth = float(-sd[ins].min()) if ins.any() else 0.0
        j = int(np.argmin(np.where(ins, sd, 1e9))); deep = (MUS[s][np.searchsorted(cs, j, "right") - 1].name, arg[j]) if ins.any() else None
        vr = {o.name: vol(*X[o.name]) / max(vol(*REST[o.name]), 1e-9) for o in MUS[s]}
        st = np.concatenate([np.abs(np.log(np.linalg.norm(X[o.name][0][EDG[o.name][:, 0]] - X[o.name][0][EDG[o.name][:, 1]], axis=1) /
                                           np.maximum(np.linalg.norm(REST[o.name][0][EDG[o.name][:, 0]] - REST[o.name][0][EDG[o.name][:, 1]], axis=1), 1e-9))) for o in MUS[s]])
        per = {o.name + ">" + "/".join(sorted(set(arg[a:b][ins[a:b]]))): int(ins[a:b].sum()) for o, a, b in zip(MUS[s], cs[:-1], cs[1:]) if ins[a:b].any()}
        out[s] = dict(inside=int(ins.sum()), inside_frac=float(ins.mean()), depth_max=round(depth, 2), deep=deep, strain_p95=round(float(np.percentile(st, 95)), 3),
                      vol_min=min(vr.items(), key=lambda x: x[1]), vol_max=max(vr.items(), key=lambda x: x[1]), worst=sorted(per.items(), key=lambda x: -x[1])[:4])
        for k_, v in vr.items(): worst[k_] = (min(worst.get(k_, (9, 0))[0], v), max(worst.get(k_, (9, 0))[1], v))
    out["eval_s"] = round(dt, 2); RES["poses"][name] = out
    L.log(name, json.dumps(out, default=lambda x: round(x, 3) if isinstance(x, float) else str(x)))
RES["vol_range"] = {k: (round(a, 3), round(b, 3)) for k, (a, b) in worst.items()}
bad_vol = {k: v for k, v in RES["vol_range"].items() if v[0] < 0.8 or v[1] > 1.25}
RES["vol_outside_0.8_1.25"] = bad_vol
L.log("volume outside 0.8-1.25:", len(bad_vol), sorted(bad_vol.items())[:30])
L.log("SUMMARY max inside verts R/L %d/%d, max depth %.2f mm, worst strain p95 %.3f, mean eval %.2fs" % (
    max(p["R"]["inside"] for p in RES["poses"].values()), max(p["L"]["inside"] for p in RES["poses"].values()),
    max(max(p["R"]["depth_max"], p["L"]["depth_max"]) for p in RES["poses"].values()),
    max(max(p["R"]["strain_p95"], p["L"]["strain_p95"]) for p in RES["poses"].values()), np.mean([p["eval_s"] for p in RES["poses"].values()])))
json.dump(RES, open(L.HERE + "logs/test_arms_%s.json" % TAG, "w"), indent=1, default=str); L.log("DONE %.0fs" % (time.time() - T0))
