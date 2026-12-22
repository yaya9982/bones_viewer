"""Stage 2: hip, thigh, leg and foot muscles (right built from the donor's right muscles, left = mirror under LegRig_L scale -1).
  D:/blender.exe -b --factory-startup ../human_skeleton_muscles.blend --python build_legs.py [-- --lbs]
The built right leg is the mirrored donor LEFT leg (7_lower), so every bone move is found by ICP: donor right bone (BP3D is-a) -> built bone.
Saves over ../human_skeleton_muscles.blend (the stage-1 copy is kept as human_skeleton_muscles_stage1_arms.blend by run order)."""
import bpy, sys, os, time, json, numpy as np
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__))]
import mlib as L
L.LOGF = open(L.HERE + "logs/build_legs.txt", "w"); T0 = time.time(); RES = {}
OUTFILE = L.HERE + "human_skeleton_muscles.blend"

MUS = {"Psoas": ["FJ1431"], "Iliacus": ["FJ1422"], "GluteusMaximus": ["FJ1418"], "GluteusMedius": ["FJ1419"], "GluteusMinimus": ["FJ1420"],
       "TensorFasciaeLatae": ["FJ1438"], "Piriformis": ["FJ1428"], "GemellusSuperior": ["FJ1417"], "GemellusInferior": ["FJ1416"],
       "ObturatorInternus": ["FJ1426"], "ObturatorExternus": ["FJ1425"], "QuadratusFemoris": ["FJ1432"],
       "Sartorius": ["FJ1434"], "RectusFemoris": ["FJ1433"], "VastusLateralis": ["FJ1442"], "VastusMedialis": ["FJ1443"], "VastusIntermedius": ["FJ1441"],
       "Pectineus": ["FJ1427"], "AdductorLongus": ["FJ1402"], "AdductorBrevis": ["FJ1401"], "AdductorMagnus": ["FJ1403"], "AdductorMinimus": ["FJ1404"],
       "Gracilis": ["FJ1421"], "BicepsFemorisLongHead": ["FJ1395"], "BicepsFemorisShortHead": ["FJ1444"], "Semitendinosus": ["FJ1436"],
       "Semimembranosus": ["FJ1435"], "TibialisAnterior": ["FJ1439"], "ExtensorHallucisLongus": ["FJ1408"], "ExtensorDigitorumLongus": ["FJ1406"],
       "FibularisTertius": ["FJ1411"], "FibularisLongus": ["FJ1410"], "FibularisBrevis": ["FJ1409"], "GastrocnemiusMedialHead": ["FJ1397"],
       "GastrocnemiusLateralHead": ["FJ1394"], "Soleus": ["FJ1437"], "Plantaris": ["FJ1429"], "Popliteus": ["FJ1430"],
       "TibialisPosterior": ["FJ1440"], "FlexorDigitorumLongus": ["FJ1414"], "FlexorHallucisLongus": ["FJ1415"],
       "ExtensorHallucisBrevis": ["FJ1407"], "AbductorHallucis": ["FJ1400"], "FlexorDigitorumBrevis": ["FJ1413"], "AbductorDigitiMinimiFoot": ["FJ1390"],
       "QuadratusPlantae": ["FJ1412"], "Lumbrical1Foot": ["FJ1383"], "Lumbrical2Foot": ["FJ1385"], "Lumbrical3Foot": ["FJ1387"], "Lumbrical4Foot": ["FJ1389"],
       "FlexorHallucisBrevisMedialHead": ["FJ1396"], "FlexorHallucisBrevisLateralHead": ["FJ1393"], "AdductorHallucisOblique": ["FJ1398"],
       "AdductorHallucisTransverse": ["FJ1445"], "FlexorDigitiMinimiBrevisFoot": ["FJ1391"], "OpponensDigitiMinimiFoot": ["FJ1399"],
       "PlantarInterosseous1": ["FJ1384"], "PlantarInterosseous2": ["FJ1386"], "PlantarInterosseous3": ["FJ1388"],
       "CalcanealTendon": ["FJ1405"], "IliotibialTract": ["FJ1423"]}  # tendon + fascia files (not "muscle" in BP3D is-a; found 2026-12-04)
LEGFJ = {"HipBone_R": "FJ3152", "Femur_R": "FJ3365", "Patella_R": "FJ3381", "Tibia_R": "FJ3387", "Fibula_R": "FJ3366",
         "L1": "FJ3157", "L2": "FJ3159", "L3": "FJ3162", "L4": "FJ3165", "L5": "FJ3168"}
FOOTFJ = {"Talus_R": "FJ3385", "Calcaneus_R": "FJ3360", "Navicular_R": "FJ3308", "Cuboid_R": "FJ3364", "MedCuneiform_R": "FJ3377",
          "IntCuneiform_R": "FJ3370", "LatCuneiform_R": "FJ3373", "MT1_R": "FJ3351", "MT2_R": "FJ3353", "MT3_R": "FJ3355", "MT4_R": "FJ3357",
          "MT5_R": "FJ3359", "PP1_R": "FJ3310", "PP2_R": "FJ3319", "PP3_R": "FJ3320", "PP4_R": "FJ3321", "PP5_R": "FJ3324",
          "MP2_R": "FJ3300", "MP3_R": "FJ3301", "MP4_R": "FJ3302", "MP5_R": "FJ3305", "DP1_R": "FJ3192", "DP2_R": "FJ3189", "DP3_R": "FJ3190",
          "DP4_R": "FJ3191", "DP5_R": "FJ3195"}
TARSAL = ("Talus_R", "Calcaneus_R", "Navicular_R", "Cuboid_R", "MedCuneiform_R", "IntCuneiform_R", "LatCuneiform_R")
ob = bpy.data.objects
L.rest_all()                                             # build at the rigs' rest pose (see mlib.rest_all)
BNAMES = list(LEGFJ) + list(FOOTFJ) + ["Sacrum", "Coccyx", "T11", "T12", "Rib11_R", "Rib12_R", "HipBone_L", "PubicSymphysis",
                                       "Disc_L1", "Disc_L2", "Disc_L3", "Disc_L4", "Disc_L5", "Sesamoid_lat_R", "Sesamoid_med_R"]
BONES = {n: L.Bone(ob[n]) for n in BNAMES if n in ob}
L.log("bones", len(BONES), "missing", [n for n in BNAMES if n not in ob], "%.0fs" % (time.time() - T0))
sys.path[:0] = [L.B_ + "testing_25_11_2026_5_torso/scripts"]
import build_torso as BT
BT.prepare(); o, sc = BT.ST["o"], BT.ST["sc"]
RAWB = {n: (L.read_fj(fj)[0] - o) * sc for n, fj in {**LEGFJ, **FOOTFJ}.items()}

TR, SRC = {}, {}
for n in LEGFJ:
    R, t, rms = L.icp(BONES[n], L.sub(RAWB[n]), np.eye(3), np.zeros(3), 40, 40.0); TR[n] = (R, t); SRC[n] = RAWB[n]
    L.log("icp", n, "%.2f deg %.2f mm rms %.2f" % (L.ang(R), np.linalg.norm(RAWB[n].mean(0) @ R.T + t - RAWB[n].mean(0)), rms))
for n in BONES:                                          # midline / cartilage / unmatched: assumed unmoved
    if n not in TR and n not in FOOTFJ: TR[n] = (np.eye(3), np.zeros(3)); SRC[n] = BONES[n].W[::7]
FB = [BONES[n] for n in TARSAL]; A = np.vstack([L.sub(RAWB[n], 400) for n in TARSAL])
R, t, rms = L.group_icp(FB, A, *TR["Tibia_R"]); L.log("tarsal group ICP rms %.2f mm" % rms)
for n in FOOTFJ:
    SRC[n] = RAWB[n]; TR[n] = (R, t)
    if n in TARSAL: continue
    R2, t2, rms2 = L.icp(BONES[n], L.sub(RAWB[n], 1500), R, t, 30, 15.0); dr = L.ang(R2 @ R.T); ok = dr < 25 and rms2 < 1.5
    L.log("foot bone", n, "refit %.1f deg rms %.2f" % (dr, rms2), "kept" if ok else "REJECTED (group fit kept)")
    if ok: TR[n] = (R2, t2)

RAWM = {}
for m, fjs in MUS.items():
    Vs, Fs, k = [], [], 0
    for fj in fjs:
        V, F = L.read_fj(fj); Vs.append(V); Fs.append(F + k); k += len(V)
    RAWM[m] = ((np.vstack(Vs) - o) * sc, np.vstack(Fs))
    if RAWM[m][0][:, 0].mean() > 0: L.log("WARNING side", m)
ALLV = np.vstack([v for v, f in RAWM.values()]); split = np.cumsum([0] + [len(v) for v, f in RAWM.values()])
X = L.tps_field(SRC, TR, ALLV, dense_n=600, sparse_n=60, sparse_prefix=tuple(FOOTFJ) + ("Disc", "T1", "Rib", "Sesamoid", "Pubic", "Coccyx", "HipBone_L"))
REG = {m: (X[a:b], RAWM[m][1]) for m, a, b in zip(RAWM, split[:-1], split[1:])}
L.log("registered %d muscles %.0fs" % (len(REG), time.time() - T0))

colR, colL, colP = L.collections("Muscles_Leg_R", "Muscles_Leg_L", "MuscleProxies")
for s_ in "RL": L.add_static(ob["LegRig_" + s_], "Hip")
MIR = L.rig_mirror("LegRig_R", "LegRig_L"); L.log("mirror matrix check (femur) %.2e" % np.abs(np.array(ob["Femur_L"].matrix_world) - MIR @ np.array(ob["Femur_R"].matrix_world)).max())
DQS = "--lbs" not in sys.argv; RES["muscles"] = {}
for s_, REGs, col in (("R", REG, colR), ("L", L.mirror_reg(REG, MIR), colL)):
    L.build_side(REGs, s_, list(BONES), (col, colP), "LegRig_%s", "FootRig_%s", "Talus_root", DQS, RES=RES["muscles"])
    bpy.ops.wm.save_as_mainfile(filepath=OUTFILE, compress=True); L.log("saved side", s_, "%.0fs" % (time.time() - T0))
L.sync_lr(colR, colL, MIR); bpy.ops.wm.save_as_mainfile(filepath=OUTFILE, compress=True)
RES["dqs"] = DQS; RES["time_s"] = time.time() - T0
json.dump(RES, open(L.HERE + "logs/build_legs.json", "w"), indent=1, default=float); L.log("DONE %.0fs" % (time.time() - T0))
