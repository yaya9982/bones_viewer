"""Stage 1: arm + shoulder-girdle muscles (right built, left = mirror) on the final skeleton.
  D:/blender.exe -b --factory-startup ../../testing_25_11_2026_9_full/human_skeleton_full.blend --python build_arms.py
Saves ../human_skeleton_muscles.blend (new file). Log: ../logs/build_arms.txt, ../logs/build_arms.json."""
import bpy, sys, os, time, json, numpy as np
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__))]
import mlib as L
sys.path[:0] = [L.B_ + "testing_25_11_2026_5_torso/scripts", L.B_ + "testing_25_11_2026_6_arms/scripts"]
import build_torso as BT, arms_pose as AP

os.makedirs(L.HERE + "logs", exist_ok=True); L.LOGF = open(L.HERE + "logs/build_arms.txt", "w"); T0 = time.time(); RES = {}
OUTFILE = L.HERE + "human_skeleton_muscles.blend"

# name: FJ files (right side). Names follow research/a1 (verified ids) + shoulder-girdle muscles from research/a3 inventory.
MUS = {"DeltoidClavicular": ["FJ1468"], "DeltoidAcromial": ["FJ1467"], "DeltoidSpinal": ["FJ1513"],
       "PectoralisMajorClavicular": ["FJ1447"], "PectoralisMajorSternocostal": ["FJ1464"], "PectoralisMajorAbdominal": ["FJ1446"],
       "Supraspinatus": ["FJ1506"], "Infraspinatus": ["FJ1500"], "TeresMinor": ["FJ1508"], "TeresMajor": ["FJ1507"], "Subscapularis": ["FJ1504"],
       "Coracobrachialis": ["FJ1488"], "BicepsLongHead": ["FJ1478"], "BicepsShortHead": ["FJ1512"], "Brachialis": ["FJ1486"],
       "TricepsLongHead": ["FJ1479"], "TricepsLateralHead": ["FJ1477"], "TricepsMedialHead": ["FJ1480"], "Anconeus": ["FJ1485"],
       "Brachioradialis": ["FJ1487"], "ExtensorCarpiRadialisLongus": ["FJ1490"], "ExtensorCarpiRadialisBrevis": ["FJ1489"],
       "ExtensorCarpiUlnaris": ["FJ1472", "FJ1517"], "ExtensorDigitorum": ["FJ1492"], "ExtensorDigitiMinimi": ["FJ1491"], "ExtensorIndicis": ["FJ1493"],
       "ExtensorPollicisBrevis": ["FJ1494"], "ExtensorPollicisLongus": ["FJ1495"], "AbductorPollicisLongus": ["FJ1484"], "Supinator": ["FJ1505"],
       "PronatorTeresHumeralHead": ["FJ1474"], "PronatorTeresUlnarHead": ["FJ1516"], "FlexorCarpiRadialis": ["FJ1496"], "PalmarisLongus": ["FJ1502"],
       "FlexorCarpiUlnarisHumeralHead": ["FJ1473"], "FlexorCarpiUlnarisUlnarHead": ["FJ1518"], "FlexorDigitorumSuperficialis": ["FJ1475", "FJ1499"],
       "FlexorDigitorumProfundus": ["FJ1497"], "FlexorPollicisLongus": ["FJ1498"], "PronatorQuadratus": ["FJ1503"],
       "AbductorPollicisBrevis": ["FJ1483"], "FlexorPollicisBrevisSuperficialHead": ["FJ1514"], "FlexorPollicisBrevis": ["FJ1469"],
       "OpponensPollicis": ["FJ1501"], "AdductorPollicisOblique": ["FJ1481"], "AdductorPollicisTransverse": ["FJ1515"],
       "AbductorDigitiMinimi": ["FJ1466"], "FlexorDigitiMinimiBrevis": ["FJ1470"], "OpponensDigitiMinimi": ["FJ1482"],
       "DorsalInterossei": ["FJ1509"], "PalmarInterossei": ["FJ1511"], "Lumbricals": ["FJ1510"],
       "PectoralisMinor": ["FJ1456"], "SerratusAnterior": ["FJ1459"], "Subclavius": ["FJ1460"], "LevatorScapulae": ["FJ1532"],
       "RhomboidMajor": ["FJ1536"], "RhomboidMinor": ["FJ1537"]}
HANDFJ = {"Scaphoid": "FJ3383", "Lunate": "FJ3374", "Triquetrum": "FJ3390", "Pisiform": "FJ3382", "Trapezium": "FJ3388", "Trapezoid": "FJ3389",
          "Capitate": "FJ3361", "Hamate": "FJ3367", "MC1": "FJ3350", "MC2": "FJ3352", "MC3": "FJ3354", "MC4": "FJ3356", "MC5": "FJ3358",
          "PP1": "FJ3327", "PP2": "FJ3322", "PP3": "FJ3325", "PP4": "FJ3326", "PP5": "FJ3323", "MP2": "FJ3303", "MP3": "FJ3306", "MP4": "FJ3292",
          "MP5": "FJ3304", "DP1": "FJ3198", "DP2": "FJ3193", "DP3": "FJ3196", "DP4": "FJ3197", "DP5": "FJ3194"}
CARPAL = ("Scaphoid", "Lunate", "Triquetrum", "Pisiform", "Trapezium", "Trapezoid", "Capitate", "Hamate")

ob = bpy.data.objects
L.rest_all()                                             # build at the rigs' rest pose (see mlib.rest_all)
BNAMES = (["Humerus_R", "Ulna_R", "Radius_R", "Scapula_R", "Clavicle_R", "Manubrium", "SternumBody", "Xiphoid"] +
          ["Rib%d_R" % i for i in range(1, 13)] + ["CC%d_R" % i for i in range(1, 8)] + ["CC8_10_R"] + ["C%d" % i for i in range(1, 8)] +
          ["T%d" % i for i in range(1, 13)] + ["Hand_%s_R" % h for h in HANDFJ] + ["Occipital", "Temporal_R"])
BONES = {n: L.Bone(ob[n]) for n in BNAMES if n in ob}
L.log("bones", len(BONES), [n for n in BNAMES if n not in ob], "%.0fs" % (time.time() - T0))

# ---------- per-bone rigid moves: raw BP3D (body frame, mm) -> built ----------
BT.prepare(); o, sc = BT.ST["o"], BT.ST["sc"]
raw = AP.load(o, sc); P = dict(raw); AP.straighten_humerus(P, "R"); P, info = AP.pose(P, "R")
TR, SRC = {}, {}
for n in ("Humerus_R", "Ulna_R", "Radius_R"):
    R, t = L.kabsch(raw[n][0], P[n][0]); TR[n] = (R, t); SRC[n] = raw[n][0]
    sd = BONES[n].query(L.sub(raw[n][0]) @ R.T + t, 30)[0]; L.log("arm move", n, "%.2f deg" % L.ang(R), "|sd| to built mean %.2f mm" % np.nanmean(np.abs(sd)))
for n in BONES:
    if n in TR or n.startswith("Hand_"): continue
    if n in BT.ST["parts"]:
        A = BT.ST["parts"][n][0]; R, t, rms = L.icp(BONES[n], L.sub(A), np.eye(3), np.zeros(3), 25)
        TR[n] = (R, t); SRC[n] = A; L.log("icp", n, "%.2f deg %.2f mm rms %.2f" % (L.ang(R), np.linalg.norm(A.mean(0) @ R.T + t - A.mean(0)), rms))
    else:
        TR[n] = (np.eye(3), np.zeros(3)); SRC[n] = BONES[n].W[::7]; L.log("identity (no raw source)", n)
HS = {h: (L.read_fj(fj)[0] - o) * sc for h, fj in HANDFJ.items()}
HB = [BONES["Hand_%s_R" % h] for h in HANDFJ]
A = np.vstack([L.sub(v, 300) for v in HS.values()]); R, t, rms = L.group_icp(HB, A, *TR["Radius_R"])
L.log("hand group ICP rms %.2f mm, %.1f deg from radius move" % (rms, L.ang(R @ TR["Radius_R"][0].T)))
for h in HANDFJ:                                     # carpus stays with the group fit; metacarpals + phalanges refined one by one (a3)
    n = "Hand_%s_R" % h; SRC[n] = HS[h]; TR[n] = (R, t)
    if h in CARPAL: continue
    R2, t2, rms2 = L.icp(BONES[n], L.sub(HS[h], 1500), R, t, 30, 15.0); dr = L.ang(R2 @ R.T)
    ok = dr < 25 and rms2 < 1.5
    L.log("hand bone", h, "refit %.1f deg, rms %.2f" % (dr, rms2), "kept" if ok else "REJECTED (group fit kept)")
    if ok: TR[n] = (R2, t2)

# ---------- muscles: read, body frame, TPS registration ----------
RAWM = {}
for m, fjs in MUS.items():
    Vs, Fs, k = [], [], 0
    for fj in fjs:
        V, F = L.read_fj(fj); Vs.append(V); Fs.append(F + k); k += len(V)
    RAWM[m] = ((np.vstack(Vs) - o) * sc, np.vstack(Fs))
    cx = RAWM[m][0][:, 0].mean()
    if cx > 0: L.log("WARNING side: %s centroid x %.0f mm (subject's left)" % (m, cx))
ALLV = np.vstack([v for v, f in RAWM.values()]); split = np.cumsum([0] + [len(v) for v, f in RAWM.values()])
X = L.tps_field(SRC, TR, ALLV, sparse_prefix=("Hand_", "Rib", "CC", "T", "Manub") + tuple("C%d" % i for i in range(1, 8)) + ("Manub", "Stern", "Xiph", "Occ", "Temp"))
REG = {m: (X[a:b], RAWM[m][1]) for m, a, b in zip(RAWM, split[:-1], split[1:])}
L.log("registered %d muscles, %d verts, %.0fs" % (len(REG), len(X), time.time() - T0))
np.savez(L.HERE + "logs/reg_arms.npz", **{m + "__V": v for m, (v, f) in REG.items()}, **{m + "__F": f for m, (v, f) in REG.items()})
if "--dump" in sys.argv: raise SystemExit

# ---------- per side: SDF rebuild against that side's bones, objects, weights, modifiers ----------
colR, colL, colP = L.collections("Muscles_Arm_R", "Muscles_Arm_L", "MuscleProxies")
for s_ in "RL": L.add_static(ob["ArmRig_" + s_], "Shoulder")
MIR = L.rig_mirror("ArmRig_R", "ArmRig_L"); L.log("mirror matrix check (humerus) %.2e" % np.abs(np.array(ob["Humerus_L"].matrix_world) - MIR @ np.array(ob["Humerus_R"].matrix_world)).max())
DQS = "--lbs" not in sys.argv; RES["muscles"] = {}
for s_, REGs, col in (("R", REG, colR), ("L", L.mirror_reg(REG, MIR), colL)):
    L.build_side(REGs, s_, list(BONES), (col, colP), "ArmRig_%s", "HandRig_%s", "Wrist", DQS, RES=RES["muscles"])
    bpy.ops.wm.save_as_mainfile(filepath=OUTFILE, compress=True); L.log("saved side", s_, "%.0fs" % (time.time() - T0))
L.sync_lr(colR, colL, MIR); bpy.ops.wm.save_as_mainfile(filepath=OUTFILE, compress=True)
RES["dqs"] = DQS; RES["time_s"] = time.time() - T0
json.dump(RES, open(L.HERE + "logs/build_arms.json", "w"), indent=1, default=float); L.log("DONE %.0fs" % (time.time() - T0))
