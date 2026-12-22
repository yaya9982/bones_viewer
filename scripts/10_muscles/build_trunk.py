"""Stage 3: back, thorax, abdomen wall, neck, suboccipital, eye and pelvic-floor muscles.
  D:/blender.exe -b --factory-startup ../human_skeleton_muscles.blend --python build_trunk.py -- sdf      (writes logs/trunk_sdf.pkl)
  D:/blender.exe -b --factory-startup ../human_skeleton_muscles.blend --python build_trunk.py -- rig R|L|Mid  (one collection, saves)
Split into separate processes because one process for everything was killed twice for low system memory.
Torso, spine and skull bones were not re-posed (ICP < 0.6 deg / 0.6 mm, research a1), so muscles are used in place,
except near the rebuilt hip bones (TPS field from their ICP moves). Where BP3D has a real donor-left mesh it is used for
the left side; otherwise the left is the mirror (BP3D 'M' file). Laryngeal, pharyngeal, tongue and palate muscles are left
out (their cartilages / soft tissue are not in the model). Not in BodyParts3D at all: latissimus dorsi, rectus abdominis,
internal oblique, transversus abdominis, quadratus lumborum, multifidus, masseter, temporalis, pterygoids, facial muscles."""
import bpy, sys, os, time, json, zipfile, pickle, numpy as np
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__))]
import mlib as L
MODE = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else ["sdf"]
L.LOGF = open(L.HERE + "logs/build_trunk_%s.txt" % "_".join(MODE), "w"); T0 = time.time(); RES = {}
OUTFILE = L.HERE + "human_skeleton_muscles.blend"
ob = bpy.data.objects
L.rest_all()                                             # build at the rigs' rest pose (see mlib.rest_all)
if MODE[0] == "sdf":
    TRUE_LR = {  # name: (right files, donor-left files)
        "Sternocleidomastoid": (["FJ1595"], ["FJ1573"]), "ScalenusAnterior": (["FJ1592"], ["FJ1570"]), "ScalenusMedius": (["FJ1593"], ["FJ1571"]),
        "ScalenusPosterior": (["FJ1594"], ["FJ1572"]), "Sternohyoid": (["FJ1596"], ["FJ1574"]), "Sternothyroid": (["FJ1597"], ["FJ1575"]),
        "Stylohyoid": (["FJ1598"], ["FJ1576"]), "Thyrohyoid": (["FJ1599"], ["FJ1577"]), "Omohyoid": (["FJ1586"], ["FJ1565"]),
        "Digastric": (["FJ1579", "FJ1556", "FJ1581"], ["FJ1578", "FJ1560", "FJ1555"]), "Mylohyoid": (["FJ1583"], ["FJ1562"]), "Geniohyoid": (["FJ1580"], ["FJ1559"]),
        "Platysma": (["FJ1587"], ["FJ1558"]), "LongusCapitis": (["FJ1582"], ["FJ1561"]), "ObliquusCapitisInferior": (["FJ1584"], ["FJ1563"]),
        "ObliquusCapitisSuperior": (["FJ1585"], ["FJ1564"]), "RectusCapitisAnterior": (["FJ1588"], ["FJ1566"]), "RectusCapitisLateralis": (["FJ1591"], ["FJ1569"]),
        "RectusCapitisPosteriorMajor": (["FJ1589"], ["FJ1567"]), "RectusCapitisPosteriorMinor": (["FJ1590"], ["FJ1568"]),
        "InferiorOblique": (["FJ1345"], ["FJ1294"]), "InferiorRectus": (["FJ1346"], ["FJ1295"]), "LateralRectus": (["FJ1355"], ["FJ1304"]),
        "LevatorPalpebraeSuperioris": (["FJ1357"], ["FJ1306"]), "MedialRectus": (["FJ1359"], ["FJ1308"]), "SuperiorOblique": (["FJ1373"], ["FJ1322"]),
        "SuperiorRectus": (["FJ1374"], ["FJ1323"]), "Coccygeus": (["FJ2547"], ["FJ2542"]), "Iliococcygeus": (["FJ2549"], ["FJ2544"]),
        "Pubococcygeus": (["FJ2550"], ["FJ2545"]), "Puborectalis": (["FJ2551"], ["FJ2546"]),
        "LongusColli": (["FJ1557M", "FJ1600M", "FJ1601M"], ["FJ1557", "FJ1600", "FJ1601"])}
    MIRRORED = {  # name: right files (left = the same files with M)
        "TrapeziusDescending": ["FJ1521"], "TrapeziusTransverse": ["FJ1554"], "TrapeziusAscending": ["FJ1520"],
        "SerratusPosteriorSuperior": ["FJ1542"], "SerratusPosteriorInferior": ["FJ1541"], "SpleniusCapitis": ["FJ1545"], "SpleniusCervicis": ["FJ1546"],
        "SemispinalisCapitis": ["FJ1538"], "SemispinalisCervicis": ["FJ1539"], "SemispinalisThoracis": ["FJ1540"], "IliocostalisCervicis": ["FJ1526"],
        "IliocostalisThoracis": ["FJ1528"], "IliocostalisLumborum": ["FJ1527"], "LongissimusCapitis": ["FJ1533"], "LongissimusCervicis": ["FJ1534"],
        "LongissimusThoracis": ["FJ1535"], "SpinalisThoracis": ["FJ1544"], "Spinalis": ["FJ1543"], "RotatoresLumborum": ["FJ1522"],
        "RotatoresCervicis": ["FJ1524"], "RotatoresThoracis": ["FJ1525"], "InterspinalisThoracis": ["FJ1551"], "InterspinalesLumborum": ["FJ1550"],
        "InterspinalesCervicis": ["FJ1552"], "IntertransversariiLumborumLateral": ["FJ1547"], "IntertransversariiLumborumMedial": ["FJ1548"],
        "IntertransversariiCervicisAnterior": ["FJ1549"], "IntertransversariiCervicisPosterior": ["FJ1553"], "LevatoresCostarumBreves": ["FJ1462"],
        "LevatoresCostarumLongi": ["FJ1463"], "ExternalIntercostals": ["FJ1451"], "InternalIntercostals": ["FJ1455"], "InnermostIntercostals": ["FJ1454"],
        "ExternalOblique": ["FJ1452"], "TransversusThoracis": ["FJ1461"]}
    MIDLINE = {"Diaphragm": ["FJ3131"]}

    sys.path[:0] = [L.B_ + "testing_25_11_2026_5_torso/scripts"]
    import build_torso as BT
    BT.prepare(); o, sc = BT.ST["o"], BT.ST["sc"]; ZN = set(n.split("/")[-1][:-4] for n in zipfile.ZipFile(L.ZIP).namelist())
    MIR = L.rig_mirror("ArmRig_R", "ArmRig_L"); XM = MIR[0, 3] * 1000 / 2                    # body mirror plane x (built mm): x' = -x + 2*XM

    def load(fjs):
        Vs, Fs, k = [], [], 0
        for fj in fjs:
            if fj not in ZN: L.log("MISSING file", fj); continue
            V, F = L.read_fj(fj); Vs.append(V); Fs.append(F + k); k += len(V)
        return ((np.vstack(Vs) - o) * sc, np.vstack(Fs)) if Vs else None
    def side_of(V): return "L" if V[:, 0].mean() > XM else "R"                           # +X = subject's left
    RAW = {}
    for m, (r, l) in TRUE_LR.items():
        a, b = load(r), load(l)
        if a is None and b is not None and side_of(b[0]) == "L":     # only a left mesh in BP3D (longus colli): right = mirrored left
            L.log("no right for", m, "-> mirror of left"); Mi = np.linalg.inv(MIR); a = ((b[0] / 1000 @ Mi[:3, :3].T + Mi[:3, 3]) * 1000, b[1][:, ::-1].copy())
        if a is None: L.log("SKIPPED muscle (no mesh):", m); continue
        if side_of(a[0]) != "R": a, b = b, a
        if b is None or side_of(b[0]) != "L":
            L.log("no true left for", m, "-> mirror"); b = ((a[0] / 1000 @ MIR[:3, :3].T + MIR[:3, 3]) * 1000, a[1][:, ::-1].copy())
        RAW[m + "_R"], RAW[m + "_L"] = a, b
    for m, r in MIRRORED.items():
        a = load(r); b = load([f + "M" for f in r])
        if a is None: continue
        if side_of(a[0]) != "R": a, b = b, a
        if b is None: b = ((a[0] / 1000 @ MIR[:3, :3].T + MIR[:3, 3]) * 1000, a[1][:, ::-1].copy())
        RAW[m + "_R"], RAW[m + "_L"] = a, b
    for m, r in MIDLINE.items():
        a = load(r)
        if a is not None: RAW[m] = a
    L.log("loaded", len(RAW), "meshes %.0fs" % (time.time() - T0))

    # hip bones were rebuilt (right = mirror of left): TPS field from their ICP moves, anchored by the spine/sacrum/ribs (L4-coccyx lowered 3 mm by lower_load, fact-check C)
    HIP = {"HipBone_R": "FJ3152", "HipBone_L": "FJ3288"}   # FJ3288 = donor LEFT hip (model hips built from it, 7_lower/lower_load.py)
    TR, SRC = {}, {}
    for n, fj in HIP.items():                                     # each side's own donor hip, so true-left pelvic-floor muscles follow the real left move
        A = (L.read_fj(fj)[0] - o) * sc
        b = L.Bone(ob[n]); R, t, rms = L.icp(b, L.sub(A), np.eye(3), np.zeros(3), 40, 40.0); TR[n] = (R, t); SRC[n] = A
        L.log("icp", n, "%.2f deg %.2f mm rms %.2f" % (L.ang(R), np.linalg.norm(A.mean(0) @ R.T + t - A.mean(0)), rms))
    for n in ("Sacrum", "Coccyx", "L3", "L4", "L5", "T12", "Rib11_R", "Rib12_R", "Rib11_L", "Rib12_L", "PubicSymphysis"):
        if n not in ob: continue
        b = L.Bone(ob[n]); t = np.array([0, 0, -3.0]) * sc if n in ("Sacrum", "Coccyx", "L4", "L5") else np.zeros(3)   # lower_load DROP34: below L3 lowered 3 mm
        TR[n] = (np.eye(3), t); SRC[n] = b.W[::7] - t
    lo_h = np.min([ob_.W.min(0) for ob_ in [L.Bone(ob["HipBone_R"]), L.Bone(ob["HipBone_L"])]], 0) - 60
    hi_h = np.max([ob_.W.max(0) for ob_ in [L.Bone(ob["HipBone_R"]), L.Bone(ob["HipBone_L"])]], 0) + 60
    near_hip = [m for m, (V, F) in RAW.items() if np.mean(np.all((V > lo_h) & (V < hi_h), 1)) > 0.05]
    if near_hip:
        ALLV = np.vstack([RAW[m][0] for m in near_hip]); cs = np.cumsum([0] + [len(RAW[m][0]) for m in near_hip])
        X = L.tps_field(SRC, TR, ALLV, dense_n=600, sparse_n=80, sparse_prefix=("Rib", "T1", "L", "Pubic", "Coccyx"))
        for m, a, b in zip(near_hip, cs[:-1], cs[1:]): RAW[m] = (X[a:b], RAW[m][1])
    L.log("TPS near hip bones:", near_hip)


SKIP = ("M_", "Proxy_", "Tooth_")
MAND = ("Digastric", "Mylohyoid", "Geniohyoid", "Platysma")                  # only these attach to mandible / hyoid (Gray 1918 IV.5);
HYO = ("Digastric", "Mylohyoid", "Geniohyoid", "Sternohyoid", "Stylohyoid", "Thyrohyoid", "Omohyoid")  # others got jaw weight by proximity
BONEOBJ = [x for x in ob if x.type == "MESH" and not x.name.startswith(SKIP) and x.visible_get()]
SOFT = [x for c in ("Muscles_Arm_R", "Muscles_Arm_L", "Muscles_Leg_R", "Muscles_Leg_L") if c in bpy.data.collections for x in bpy.data.collections[c].objects]
PKL = L.HERE + "logs/trunk_sdf.pkl"
if MODE[0] == "sdf":
    SDF = L.sdf_rebuild(RAW, BONEOBJ, soft_objs=SOFT); pickle.dump(SDF, open(PKL, "wb"))
    json.dump({m: v[2] for m, v in SDF.items()}, open(L.HERE + "logs/build_trunk_sdf.json", "w"), indent=1, default=float)
    L.log("DONE sdf %.0fs" % (time.time() - T0)); sys.exit(0)
SDF = pickle.load(open(PKL, "rb"))

L.add_static(ob["SkullRig"], "Head")
cR, cL, cM, cP = L.collections("Muscles_Trunk_R", "Muscles_Trunk_L", "Muscles_Trunk_Mid", "MuscleProxies")
BONES = {x.name: L.Bone(x) for x in BONEOBJ if any(x.name in v[2]["bones"] for v in SDF.values())}
RES["muscles"] = {}
SEL = {"R": (cR, [k for k in SDF if k.endswith("_R")]), "L": (cL, [k for k in SDF if k.endswith("_L")]), "Mid": (cM, [k for k in SDF if not k.endswith(("_R", "_L"))])}
for col, keys in [SEL[MODE[1]]]:
    for x in list(col.objects): bpy.data.objects.remove(x)                    # rerun-safe
    L.make_and_rig({k: SDF[k] for k in keys}, {k: "M_" + k for k in keys}, BONES, (col, cP), "SkullRig", None, None, True, RES=RES["muscles"],
                   deny={k: tuple(b for b, ok in (("Mandible", MAND), ("Hyoid", HYO)) if not k.startswith(ok)) for k in keys})
    bpy.ops.wm.save_as_mainfile(filepath=OUTFILE, compress=True); L.log("saved", col.name, "%.0fs" % (time.time() - T0))
RES["time_s"] = time.time() - T0
json.dump(RES, open(L.HERE + "logs/build_trunk_rig_%s.json" % MODE[1], "w"), indent=1, default=float); L.log("DONE %.0fs" % (time.time() - T0))
