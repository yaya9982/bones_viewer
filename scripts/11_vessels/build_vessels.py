"""Blood vessels: every artery and vein surface in BodyParts3D 4.0 (is-a set, CC BY 4.0), moved onto the built skeleton the same
way the muscles were (10_muscles/scripts/mlib.py): per-bone rigid fits raw BP3D -> built bones, thin-plate-spline field per limb.
  D:/blender.exe -b --factory-startup ../../testing_25_11_2026_10_muscles/human_skeleton_muscles.blend --python build_vessels.py
Saves ../human_skeleton_vessels.blend (new file; the muscles file is not changed) and ../logs/vessels.json.
Trunk, head and neck bones were not re-posed, so vessels there stay in place. Limb vessels follow a TPS field per limb
(right arm/leg from the muscle builds' fits; left = mirrored right fit refined by ICP onto the built left bones), blended
to no move between 60 and 120 mm from the limb bones. Vessels are NOT rigged: they stay at rest pose when sliders move."""
import bpy, sys, os, time, json, csv, collections, zipfile, numpy as np
from mathutils.kdtree import KDTree
B_ = "C:/Users/USER/Desktop/coding/claude_code_project/blender/"
sys.path[:0] = [B_ + "testing_25_11_2026_10_muscles/scripts", B_ + "testing_25_11_2026_5_torso/scripts", B_ + "testing_25_11_2026_6_arms/scripts"]
import mlib as L, build_torso as BT, arms_pose as AP

HERE = B_ + "testing_25_11_2026_11_vessels/"
os.makedirs(HERE + "logs", exist_ok=True); L.LOGF = open(HERE + "logs/build_vessels.txt", "w"); T0 = time.time()
ob = bpy.data.objects
L.rest_all()

# right-side bone files, copied from build_arms.py / build_legs.py
HANDFJ = {"Scaphoid": "FJ3383", "Lunate": "FJ3374", "Triquetrum": "FJ3390", "Pisiform": "FJ3382", "Trapezium": "FJ3388", "Trapezoid": "FJ3389",
          "Capitate": "FJ3361", "Hamate": "FJ3367", "MC1": "FJ3350", "MC2": "FJ3352", "MC3": "FJ3354", "MC4": "FJ3356", "MC5": "FJ3358",
          "PP1": "FJ3327", "PP2": "FJ3322", "PP3": "FJ3325", "PP4": "FJ3326", "PP5": "FJ3323", "MP2": "FJ3303", "MP3": "FJ3306", "MP4": "FJ3292",
          "MP5": "FJ3304", "DP1": "FJ3198", "DP2": "FJ3193", "DP3": "FJ3196", "DP4": "FJ3197", "DP5": "FJ3194"}
CARPAL = ("Scaphoid", "Lunate", "Triquetrum", "Pisiform", "Trapezium", "Trapezoid", "Capitate", "Hamate")
LEGFJ = {"HipBone": "FJ3152", "Femur": "FJ3365", "Patella": "FJ3381", "Tibia": "FJ3387", "Fibula": "FJ3366"}
FOOTFJ = {"Talus": "FJ3385", "Calcaneus": "FJ3360", "Navicular": "FJ3308", "Cuboid": "FJ3364", "MedCuneiform": "FJ3377",
          "IntCuneiform": "FJ3370", "LatCuneiform": "FJ3373", "MT1": "FJ3351", "MT2": "FJ3353", "MT3": "FJ3355", "MT4": "FJ3357",
          "MT5": "FJ3359", "PP1": "FJ3310", "PP2": "FJ3319", "PP3": "FJ3320", "PP4": "FJ3321", "PP5": "FJ3324",
          "MP2": "FJ3300", "MP3": "FJ3301", "MP4": "FJ3302", "MP5": "FJ3305", "DP1": "FJ3192", "DP2": "FJ3189", "DP3": "FJ3190",
          "DP4": "FJ3191", "DP5": "FJ3195"}
TARSAL = ("Talus", "Calcaneus", "Navicular", "Cuboid", "MedCuneiform", "IntCuneiform", "LatCuneiform")

# ---------- BP3D names: most specific concept per element file ----------
rows = list(csv.reader(open(L.ZIP.rsplit("/", 1)[0] + "/isa_element_parts.txt", encoding="utf-8"), delimiter="\t"))[1:]
by, nm, fil = collections.defaultdict(set), {}, collections.defaultdict(set)
for c, n, f in rows: by[c].add(f); nm[c] = n; fil[f].add(c)
leaf = {f: nm[min(cs, key=lambda c: (len(by[c]), c))] for f, cs in fil.items()}
bylabel = collections.defaultdict(list)
for f, n in leaf.items(): bylabel[n].append(f)
def left_fj(fj):
    c = sorted(bylabel.get(leaf[fj].replace("right", "left"), [])); return c[0] if c else None
ZN = set(n.split("/")[-1][:-4] for n in zipfile.ZipFile(L.ZIP).namelist())
VES = sorted((by["FMA50722"] | by["FMA50720"] | by["FMA50723"]) & ZN)
def kind(f):
    if f in by["FMA50720"]: return "artery"
    if f in by["FMA50723"]: return "vein"
    return "vein" if any(k in leaf[f] for k in ("vein", "venous", "vena", "sinus")) else "artery"
L.log("vessel files", len(VES), collections.Counter(kind(f) for f in VES))

# ---------- per-bone rigid moves raw -> built, per limb ----------
BT.prepare(); o, sc = BT.ST["o"], BT.ST["sc"]
def nat(fj): return (L.read_fj(fj)[0] - o) * sc
MIR = L.rig_mirror("ArmRig_R", "ArmRig_L"); D, d = MIR[:3, :3], MIR[:3, 3] * 1000       # body mirror (mm), an involution
def conj(R, t): return D @ R @ D, D @ R @ d + D @ t + d                                   # S o T o S
raw = AP.load(o, sc); P = dict(raw); AP.straighten_humerus(P, "R"); P, _ = AP.pose(P, "R")
FITS = {}


def fit(n, A, R, t, it=30, maxd=15.0, label=""):
    R2, t2, rms = L.icp(L.Bone(ob[n]), L.sub(A, 1500), R, t, it, maxd)
    L.log("  fit %-22s %5.1f deg from init, rms %.2f mm %s" % (n, L.ang(R2 @ R.T), rms, label)); FITS[n] = rms
    return (R2, t2) if rms < 2.0 else (R, t)


def region(side, limb, TRR=None):
    s = "_" + side; TR, SRC, LIMB = {}, {}, []
    fj = (lambda f: f) if side == "R" else left_fj
    if limb == "arm":
        for n in ("Humerus", "Ulna", "Radius"):
            A = raw[n + s][0]
            if side == "R": TR[n + s] = L.kabsch(A, P[n + s][0])
            else: TR[n + s] = fit(n + s, A, *conj(*TRR[n + "_R"]), label="(mirrored right init)")
            SRC[n + s] = A; LIMB.append(A)
        anchors = (["Scapula" + s, "Clavicle" + s, "Manubrium", "SternumBody", "Xiphoid", "CC8_10" + s, "Occipital", "Temporal" + s] +
                   ["Rib%d%s" % (i, s) for i in range(1, 13)] + ["CC%d%s" % (i, s) for i in range(1, 8)] +
                   ["C%d" % i for i in range(1, 8)] + ["T%d" % i for i in range(1, 13)])
        for n in anchors:
            if n not in ob: continue
            if n in BT.ST["parts"]:
                A = BT.ST["parts"][n][0]; R, t, _ = L.icp(L.Bone(ob[n]), L.sub(A), np.eye(3), np.zeros(3), 25); TR[n] = (R, t); SRC[n] = A
            else: TR[n] = (np.eye(3), np.zeros(3)); SRC[n] = L.Bone(ob[n]).W[::7]
        small, start, carpal, prefix = {"Hand_%s%s" % (h, s): nat(fj(f)) for h, f in HANDFJ.items()}, TR["Radius" + s], ["Hand_%s%s" % (h, s) for h in CARPAL], \
            ("Hand_", "Rib", "CC", "T", "Manub", "Stern", "Xiph", "Occ", "Temp") + tuple("C%d" % i for i in range(1, 8))
    else:
        for n, f in LEGFJ.items():                                # legs barely moved: ICP from identity (as build_legs)
            A = nat(f if side == "R" else ("FJ3288" if n == "HipBone" else fj(f)))
            R, t, rms = L.icp(L.Bone(ob[n + s]), L.sub(A), np.eye(3), np.zeros(3), 40, 40.0); TR[n + s] = (R, t); SRC[n + s] = A; LIMB.append(A)
            L.log("  fit %-22s %5.1f deg rms %.2f mm" % (n + s, L.ang(R), rms)); FITS[n + s] = rms
        for n in ("Sacrum", "Coccyx", "L1", "L2", "L3", "L4", "L5", "T11", "T12", "Rib11" + s, "Rib12" + s, "PubicSymphysis",
                  "Disc_L1", "Disc_L2", "Disc_L3", "Disc_L4", "Disc_L5", "HipBone" + ("_L" if side == "R" else "_R")):
            if n in ob: TR[n] = (np.eye(3), np.zeros(3)); SRC[n] = L.Bone(ob[n]).W[::7]
        small, start, carpal, prefix = {n + s: nat(fj(f)) for n, f in FOOTFJ.items()}, TR["Tibia" + s], [n + s for n in TARSAL], \
            tuple(n + s for n in FOOTFJ) + ("Disc", "T1", "Rib", "Pubic", "Coccyx", "Sacrum", "L", "HipBone" + ("_L" if side == "R" else "_R"))
    small = {n: v for n, v in small.items() if n in ob}
    A = np.vstack([L.sub(small[n], 300) for n in carpal if n in small])
    R, t, rms = L.group_icp([L.Bone(ob[n]) for n in carpal if n in small], A, *start)
    L.log("  %s%s group fit rms %.2f mm" % ("carpus" if limb == "arm" else "tarsus", s, rms))
    for n, V in small.items():
        SRC[n] = V; LIMB.append(V); TR[n] = (R, t)
        if n not in carpal: TR[n] = fit(n, V, R, t)
    return TR, SRC, np.vstack([L.sub(x, 2000) for x in LIMB]), prefix


REGIONS = {}
for limb in ("arm", "leg"):
    L.log(limb, "R"); REGIONS[limb + "_R"] = region("R", limb)
    L.log(limb, "L"); REGIONS[limb + "_L"] = region("L", limb, REGIONS[limb + "_R"][0])
L.log("fits done %.0fs" % (time.time() - T0))

# ---------- vessels: read, assign each file to its nearest limb, warp with a soft falloff ----------
RAW = {f: L.read_fj(f) for f in VES}
for f in RAW: RAW[f] = ((RAW[f][0] - o) * sc, RAW[f][1])
TREES = {}
for r, (_, _, pts, _) in REGIONS.items():
    k = KDTree(len(pts))
    for i, p in enumerate(pts): k.insert(p, i)
    k.balance(); TREES[r] = k
OUT, REG = {}, {}
for r in REGIONS: REG[r] = []
for f, (V, F) in RAW.items():
    dist = {r: np.array([k.find(p)[2] for p in V]) for r, k in TREES.items()}
    r = min(dist, key=lambda r: np.median(dist[r])); w = np.clip((120.0 - dist[r]) / 60.0, 0, 1)
    OUT[f] = [V.copy(), F, r if w.max() > 0 else "trunk"]
    if w.max() > 0: REG[r].append((f, w))
for r, items in REG.items():
    if not items: continue
    TR, SRC, _, prefix = REGIONS[r]
    idx = [(f, np.nonzero(w > 0)[0], w) for f, w in items]
    ALLV = np.vstack([RAW[f][0][i] for f, i, _ in idx]); cs = np.cumsum([0] + [len(i) for _, i, _ in idx])
    X = L.tps_field(SRC, TR, ALLV, dense_n=500, sparse_n=40, sparse_prefix=prefix)
    for (f, i, w), a, b in zip(idx, cs[:-1], cs[1:]):
        V = RAW[f][0]; OUT[f][0][i] = V[i] + w[i, None] * (X[a:b] - V[i])
    L.log("region", r, len(items), "vessels", len(ALLV), "verts %.0fs" % (time.time() - T0))

# ---------- thickness to scale: offset each tube along its normals so its mean diameter matches the reference table ----------
import re
def tube_r(V, F):
    """mean radius of a closed tube from area A and volume V: A = 2V/r + 2 pi r^2 (side + 2 end caps); also face normals
    (x2 area), flipped to point outward if the file is wound inward."""
    a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]; cr = np.cross(b - a, c - a)
    A = np.linalg.norm(cr, axis=1).sum() / 2; sv = np.einsum("ij,ij->i", a, np.cross(b, c)).sum() / 6; Vol = abs(sv)
    rts = np.roots([2 * np.pi, 0, -A, 2 * Vol]); rts = rts[(abs(rts.imag) < 1e-9) & (rts.real > 0)].real
    r = rts.min() if len(rts) else 3 * Vol / A                          # smaller root = the long thin tube; no root: blob, use the sphere value
    return r, (cr if sv >= 0 else -cr)
def vnormals(V, F, cr):
    N = np.zeros_like(V)
    for k in range(3): np.add.at(N, F[:, k], cr)
    return N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)
REF = json.load(open(os.path.dirname(os.path.abspath(__file__)) + "/vessel_diameters.json")); FAM = REF.pop("_FAMILY"); REF.pop("_about")
base = lambda n: re.sub(r"\b(right|left) ", "", n)
def direct(n):
    for k in (n, base(n)):
        if k in REF: return k
    return next((k for k in REF if k.startswith("~") and k[1:] in base(n)), None)
R0 = {f: tube_r(V, F)[0] for f, (V, F, _) in OUT.items()}
groups = collections.defaultdict(list)
for f in OUT:
    k = direct(leaf[f])
    if k: groups[k].append(f)
FACT = {k: REF[k] / 2 / max(R0[f] for f in fs) for k, fs in groups.items()}       # same-name pieces share the factor of the thickest
L.log("reference factors", {k: round(v, 2) for k, v in sorted(FACT.items())})
SCALE = {}
for f in OUT:
    n = leaf[f]; k = direct(n); how = "reference"
    if not k:
        hits = [x for x in FACT if not x.startswith("~") and re.search(r"(^| )%s( |$)" % re.escape(base(x)), n)]
        hits += [FAM[x] for x in FAM if x in n and FAM[x] in FACT]
        k = max(hits, key=len) if hits else None; how = "inherited"
    if not k: continue
    fac = FACT[k] if how == "reference" else float(np.clip(FACT[k], 0.5, 2.5))
    V, F, r = OUT[f]; r0, cr = tube_r(V, F)
    OUT[f][0] = V + vnormals(V, F, cr) * (r0 * (fac - 1))
    SCALE[f] = {"key": k, "how": how, "factor": round(fac, 3), "d_before": round(2 * r0, 2), "d_after": round(2 * tube_r(OUT[f][0], F)[0], 2)}
L.log("scaled %d vessels (%d from the table, %d inherited) %.0fs" % (len(SCALE), sum(v["how"] == "reference" for v in SCALE.values()),
      sum(v["how"] == "inherited" for v in SCALE.values()), time.time() - T0))

# ---------- check: share of vertices inside bone (nearest-normal sign, 1 in 5 vertices) ----------
BONEOBJ = [x for x in ob if x.type == "MESH" and not x.name.startswith(("M_", "Proxy_")) and not any(c.name.startswith("Muscles") for c in x.users_collection)]
BONES = [L.Bone(x) for x in BONEOBJ]
REP = []
for f, (V, F, r) in OUT.items():
    S = V[::5]; lo, hi = S.min(0) - 5, S.max(0) + 5
    near = [b for b in BONES if np.all(b.lo < hi) and np.all(b.hi > lo)]
    sd = L.sd_all(S, near, 5.0)[0] if near else np.full(len(S), 5.0)
    REP.append({"fj": f, "label": leaf[f], "kind": kind(f), "region": r, "tris": len(F),
                "inside": round(float(np.mean(sd < -0.5)), 3), "d_scan": round(2 * R0[f], 2), "scale": SCALE.get(f), "centre_mm": np.round(V.mean(0), 1).tolist()})
bad = [x for x in REP if x["inside"] > 0.1]
L.log("vessels with >10%% of vertices inside bone: %d" % len(bad), [(x["label"], x["inside"]) for x in sorted(bad, key=lambda x: -x["inside"])[:25]])

# ---------- objects ----------
root = bpy.data.collections.new("Vessels"); bpy.context.scene.collection.children.link(root)
cols, mats = {}, {}
for k, rgb in (("artery", (0.62, 0.06, 0.06)), ("vein", (0.12, 0.2, 0.6))):
    cols[k] = bpy.data.collections.new("Arteries" if k == "artery" else "Veins"); root.children.link(cols[k])
    m = bpy.data.materials.new("Artery" if k == "artery" else "Vein"); m.use_nodes = True
    next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs[0].default_value = (*rgb, 1); m.diffuse_color = (*rgb, 1); mats[k] = m
for x in REP:
    V, F, _ = OUT[x["fj"]]; me = bpy.data.meshes.new(x["fj"]); me.from_pydata((V / 1000).tolist(), [], F.tolist()); me.update()
    me.materials.append(mats[x["kind"]]); obj = bpy.data.objects.new(x["label"][:63], me)
    obj["fj"], obj["label"], obj["kind"] = x["fj"], x["label"], x["kind"]; cols[x["kind"]].objects.link(obj); x["object"] = obj.name
bpy.ops.wm.save_as_mainfile(filepath=HERE + "human_skeleton_vessels.blend", compress=True)
json.dump({"fits_rms_mm": FITS, "vessels": REP, "time_s": time.time() - T0}, open(HERE + "logs/vessels.json", "w"), indent=1)
L.log("saved %d vessels, %d tris, %.0fs" % (len(REP), sum(x["tris"] for x in REP), time.time() - T0))
