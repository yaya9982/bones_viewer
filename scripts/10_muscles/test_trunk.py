"""Tests for the trunk/neck/head muscles: attachments (Gray 1918), bone penetration at rest and in head/jaw poses, muscle overlap.
  D:/blender.exe -b --factory-startup ../human_skeleton_muscles.blend --python test_trunk.py -- tag"""
import bpy, sys, os, time, json, numpy as np
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__))]
import mlib as L
TAG = sys.argv[-1] if "--" in sys.argv else "run"
L.LOGF = open(L.HERE + "logs/test_trunk_%s.txt" % TAG, "w"); RES = {}; ob = bpy.data.objects; T0 = time.time()
dg = lambda: bpy.context.evaluated_depsgraph_get()
def ev_mm(o):
    e = o.evaluated_get(dg()); m = e.to_mesh(); V = np.empty(len(m.vertices) * 3); m.vertices.foreach_get("co", V)
    F = np.array([tuple(p.vertices) for p in m.polygons]); e.to_mesh_clear(); M = np.array(o.matrix_world)
    return (V.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]) * 1000, F
def vol(V, F): return L.vox_vol(V, F)   # voxel volume: signed volume broke on self-intersection (fact-check C)
exec(bpy.data.texts["head_controls_ui.py"].as_string(), {"__name__": "ui"}); C = bpy.context.scene.head_ctl
for k in ("jaw", "nod", "turn"): setattr(C, k, 0)
bpy.context.view_layer.update()
MUS = sorted([o for c in ("Muscles_Trunk_R", "Muscles_Trunk_L", "Muscles_Trunk_Mid") for o in bpy.data.collections[c].objects], key=lambda o: o.name)
REST = {o.name: ev_mm(o) for o in MUS}
CV = ["C%d" % i for i in range(1, 8)]; TV = ["T%d" % i for i in range(1, 13)]; LV = ["L%d" % i for i in range(1, 6)]
RIBS = ["Rib%d" % i for i in range(1, 13)]; SK = ["Occipital", "Temporal", "Sphenoid", "Frontal", "Ethmoid", "Maxilla", "Zygomatic", "Palatine"]
# Gray 1918 IV.4-5 + IV.8-9 (neck, back, thorax, abdomen, eye): (origin bones, insertion bones); "" = no bony end in this model
EXP = {"Sternocleidomastoid": (["Manubrium", "Clavicle"], ["Temporal", "Occipital"]), "ScalenusAnterior": (CV, ["Rib1"]), "ScalenusMedius": (CV, ["Rib1"]),
       "ScalenusPosterior": (CV, ["Rib2"]), "Sternohyoid": (["Manubrium", "Clavicle"], ["Hyoid"]), "Sternothyroid": (["Manubrium", "CC1"], []),
       "Stylohyoid": (["Temporal"], ["Hyoid"]), "Thyrohyoid": ([], ["Hyoid"]), "Omohyoid": (["Scapula"], ["Hyoid"]), "Digastric": (["Temporal"], ["Mandible"]),
       "Mylohyoid": (["Mandible"], ["Hyoid"]), "Geniohyoid": (["Mandible"], ["Hyoid"]), "Platysma": ([], ["Mandible"]), "LongusCapitis": (CV, ["Occipital"]),
       "ObliquusCapitisInferior": (["C2"], ["C1"]), "ObliquusCapitisSuperior": (["C1"], ["Occipital"]), "RectusCapitisAnterior": (["C1"], ["Occipital"]),
       "RectusCapitisLateralis": (["C1"], ["Occipital"]), "RectusCapitisPosteriorMajor": (["C2"], ["Occipital"]), "RectusCapitisPosteriorMinor": (["C1"], ["Occipital"]),
       "InferiorOblique": (["Maxilla"], []), "InferiorRectus": (["Sphenoid"], []), "LateralRectus": (["Sphenoid"], []), "MedialRectus": (["Sphenoid"], []),
       "SuperiorRectus": (["Sphenoid"], []), "SuperiorOblique": (["Sphenoid"], []), "LevatorPalpebraeSuperioris": (["Sphenoid"], []),
       "Coccygeus": (["HipBone"], ["Sacrum", "Coccyx"]), "Iliococcygeus": (["HipBone"], ["Coccyx"]), "Pubococcygeus": (["HipBone"], ["Coccyx"]),
       "Puborectalis": (["HipBone"], []), "LongusColli": (CV[2:] + ["T1", "T2", "T3"], CV[:6]), "TrapeziusDescending": (["Occipital"] + CV, ["Clavicle"]),
       "TrapeziusTransverse": (["C7", "T1", "T2", "T3"], ["Scapula"]), "TrapeziusAscending": (TV, ["Scapula"]), "SerratusPosteriorSuperior": (["C7", "T1", "T2"], ["Rib2", "Rib3", "Rib4", "Rib5"]),
       "SerratusPosteriorInferior": (["T11", "T12", "L1", "L2"], ["Rib9", "Rib10", "Rib11", "Rib12"]), "SpleniusCapitis": (CV + ["T1", "T2", "T3"], ["Temporal", "Occipital"]),
       "SpleniusCervicis": (["T3", "T4", "T5", "T6"], ["C1", "C2", "C3"]), "SemispinalisCapitis": (CV + TV[:7], ["Occipital"]), "SemispinalisCervicis": (TV[:7], ["C2", "C3", "C4", "C5"]),
       "SemispinalisThoracis": (TV, CV[5:] + TV[:4]), "IliocostalisLumborum": (["Sacrum", "HipBone"] + LV, RIBS[5:]), "IliocostalisThoracis": (RIBS[5:], RIBS[:6] + ["C7"]),
       "IliocostalisCervicis": (RIBS[2:6], ["C4", "C5", "C6"]), "LongissimusThoracis": (LV + ["Sacrum"], TV + RIBS), "LongissimusCervicis": (TV[:6], CV[1:6]),
       "LongissimusCapitis": (TV[:5] + CV[3:], ["Temporal"]), "SpinalisThoracis": (["T11", "T12", "L1", "L2"], TV[:8]), "ExternalIntercostals": (RIBS, RIBS),
       "InternalIntercostals": (RIBS, RIBS), "InnermostIntercostals": (RIBS, RIBS), "ExternalOblique": (RIBS[4:], ["HipBone"]), "TransversusThoracis": (["SternumBody", "Xiphoid"], ["CC2", "CC3", "CC4", "CC5", "CC6"]),
       "LevatoresCostarumBreves": (CV[6:] + TV[:11], RIBS), "Diaphragm": (["Xiphoid"] + RIBS[6:] + ["CC8_10"] + ["L1", "L2", "L3"], []),   # all origins; insertion = central tendon (not bone)
       "Spinalis": (["C6", "C7", "T1", "T2"], CV[1:4]), "RotatoresLumborum": (LV, LV + ["T12"]), "RotatoresThoracis": (TV, TV + ["C7"]), "RotatoresCervicis": (CV[2:] + ["T1"], CV[1:]),
       "InterspinalesLumborum": (LV + ["T12"], LV + ["Sacrum"]), "InterspinalisThoracis": (TV + ["C7"], TV + ["L1"]), "InterspinalesCervicis": (CV[1:] + ["T1"], CV[1:] + ["T1"]),
       "IntertransversariiLumborumLateral": (LV + ["T12"], LV + ["Sacrum"]), "IntertransversariiLumborumMedial": (LV + ["T12"], LV + ["Sacrum"]),
       "IntertransversariiCervicisAnterior": (CV + ["T1"], CV + ["T1"]), "IntertransversariiCervicisPosterior": (CV + ["T1"], CV + ["T1"]),
       "LevatoresCostarumLongi": (TV, RIBS)}
def bone_objs(b, s):
    return [ob[n] for n in ([b + "_" + s, b] if s else [b, b + "_R", b + "_L"]) if n in ob]
BV = {}
def bvh_of(o):
    if o.name not in BV: BV[o.name] = L.Bone(o)
    return BV[o.name]
fails, gaps = [], {}
def mind(bl, s):
    bs = [x for b in bl for x in bone_objs(b, s)]
    return (lambda X: min(float(np.nanmin(np.nan_to_num(np.abs(bvh_of(x).query(X, 60.0)[0]), nan=99))) for x in bs)) if bs else None
names = {o.name for o in MUS}
missing = [b for b in EXP if not any(n in names for n in ("M_" + b, "M_%s_R" % b, "M_%s_L" % b))]
noexp = sorted({o.name for o in MUS if ((o.name[2:-2] if o.name.endswith(("_R", "_L")) else o.name[2:]) not in EXP)})
L.log("EXPECTED BUT NOT BUILT:", missing, "| built but untested:", noexp)
for o in MUS:                                          # per END (mlib.end_gaps), like the limb tests (trunk fact-check A/B/C)
    base, s = (o.name[2:-2], o.name[-1]) if o.name.endswith(("_R", "_L")) else (o.name[2:], "")
    if base not in EXP: continue
    for end, best in zip(("origin", "insertion"), L.end_gaps(REST[o.name][0], mind(EXP[base][0], s), mind(EXP[base][1], s))):
        if best is None: continue
        gaps["%s %s" % (o.name, end)] = round(best, 2)
        if best > 3.0: fails.append("%s %s %.1f mm" % (o.name, end, best))
RES["attach"] = dict(n=len(gaps), fails=fails, gaps=gaps, missing=missing, untested=noexp); L.log("attachments: %d of %d ends > 3 mm" % (len(fails), len(gaps)), fails)
ovl = {}
ALLM = MUS + [x for c in ("Muscles_Arm_R", "Muscles_Arm_L", "Muscles_Leg_R", "Muscles_Leg_L") if c in bpy.data.collections for x in bpy.data.collections[c].objects]
BOX = {x.name: (lambda W: (W.min(0), W.max(0)))(L.mesh_world_mm(x)[0]) for x in ALLM}
for a in MUS:
    Va = REST[a.name][0]
    for b in ALLM:
        if b == a or (b in MUS and b.name < a.name): continue
        lo, hi = BOX[b.name]
        if np.any(Va.max(0) < lo) or np.any(hi < Va.min(0)): continue
        k = np.all((Va > lo) & (Va < hi), 1)
        if not k.any(): continue
        Bb = L.arr_bone(b.name, *(REST[b.name] if b.name in REST else L.mesh_world_mm(b))); c = np.nan_to_num(Bb.query(Va[k], 5.0)[0], nan=9) < -0.05
        if c.any() and (n := int(Bb.parity_inside(Va[k][c]).sum())): ovl["%s|%s" % (a.name, b.name)] = n
RES["muscle_overlap_pairs"] = ovl; L.log("muscle-muscle pairs", len(ovl), sorted(ovl.items(), key=lambda x: -x[1])[:10])
BON = [x for x in ob if x.type == "MESH" and not x.name.startswith(("M_", "Proxy_")) and x.visible_get()]
BSET = [L.Bone(x) for x in BON]
POSES = [("rest", dict(jaw=0, nod=0, turn=0)), ("jaw34", dict(jaw=34, nod=0, turn=0)), ("nod9", dict(jaw=0, nod=9, turn=0)), ("nod-4.5", dict(jaw=0, nod=-4.5, turn=0)),
         ("turn38", dict(jaw=0, nod=0, turn=38)), ("turn-38_jaw20", dict(jaw=20, nod=0, turn=-38)), ("all", dict(jaw=34, nod=9, turn=38))]
if os.environ.get("MORE"):                       # full 3x3x3 grid of jaw/nod/turn extremes (user: "try more positions")
    POSES = [("j%g_n%g_t%g" % (j, n, t), dict(jaw=j, nod=n, turn=t)) for j in (0, 17, 34) for n in (-4.5, 0, 9) for t in (-38, 0, 38)]
RES["poses"] = {}; worst = {}
ONLY = os.environ.get("ONLY", "").split(",") if os.environ.get("ONLY") else None
for name, pv in POSES:
    if ONLY and name not in ONLY: continue
    for k, v in pv.items(): setattr(C, k, v)
    t = time.time(); bpy.context.view_layer.update(); X = {o.name: ev_mm(o) for o in MUS}; dt = time.time() - t
    for x in BSET: x.update()
    Pall = np.vstack([X[o.name][0] for o in MUS]); cs = np.cumsum([0] + [len(X[o.name][0]) for o in MUS])
    sd, arg, _, _ = L.sd_all(Pall, BSET, 20.0); cand = np.nonzero(sd < 0)[0]; ins = np.zeros(len(Pall), bool)
    for bn in set(arg[cand]):
        k = cand[arg[cand] == bn]; ins[k] = next(x for x in BSET if x.n == bn).parity_inside(Pall[k])
    vr = {o.name: vol(*X[o.name]) / max(vol(*REST[o.name]), 1e-9) for o in MUS}
    per = {o.name + ">" + "/".join(sorted(set(arg[a:b][ins[a:b]]))): int(ins[a:b].sum()) for o, a, b in zip(MUS, cs[:-1], cs[1:]) if ins[a:b].any()}
    out = dict(inside=int(ins.sum()), depth_max=round(float(-sd[ins].min()) if ins.any() else 0.0, 2), vol_min=min(vr.items(), key=lambda x: x[1]),
               vol_max=max(vr.items(), key=lambda x: x[1]), worst=sorted(per.items(), key=lambda x: -x[1])[:5], eval_s=round(dt, 2))
    for k_, v in vr.items(): worst[k_] = (min(worst.get(k_, (9, 0))[0], v), max(worst.get(k_, (9, 0))[1], v))
    RES["poses"][name] = out; L.log(name, json.dumps(out, default=lambda x: round(x, 3) if isinstance(x, float) else str(x)))
bad = {k: (round(a, 3), round(b, 3)) for k, (a, b) in worst.items() if a < 0.8 or b > 1.25}; RES["vol_outside_0.8_1.25"] = bad
L.log("volume outside 0.8-1.25:", bad)
L.log("SUMMARY muscles %d, max inside verts %d, max depth %.2f mm" % (len(MUS), max(p["inside"] for p in RES["poses"].values()), max(p["depth_max"] for p in RES["poses"].values())))
json.dump(RES, open(L.HERE + "logs/test_trunk_%s.json" % TAG, "w"), indent=1, default=str); L.log("DONE %.0fs" % (time.time() - T0))
