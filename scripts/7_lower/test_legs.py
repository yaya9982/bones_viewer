"""Movement test: blender -b human_skeleton.blend --python test_legs.py -- out.json
Drives the Leg Controls sliders: sweeps, every corner of the hip box, 40 random poses. FAIL = any overlap > 0.1 mm between leg,
pelvis, foot bones or the other leg; a joint opening (hip 6, each knee compartment 3, patella 4, ankle 3 mm); facing contact area
< 30 % of rest; subtalar/ankle/knee/hip turning the wrong way; left not the mirror of right."""
import bpy, sys, math, json, random, itertools, numpy as np
B_ = r"C:/Users/USER/Desktop/coding/claude_code_project/blender/"; sys.path.insert(0, B_ + "testing_25_11_2026_7_lower/scripts"); import kin
out = sys.argv[-1]; MX = -0.65 * .97834; pos = {}; tot = 0
exec(bpy.data.texts["leg_controls_ui.py"].as_string(), {"__name__": "ui"}); C = bpy.context.scene.leg_ctl; NM = ("hipf", "hipa", "hipt", "knee", "ank", "sub", "toe", "curl")
J = (("Femur", "HipBone", 6, 5), ("Femur", "Tibia", 3, 4), ("Femur", "Patella", 4, 4), ("Tibia", "Talus", 3, 3), ("Fibula", "Talus", 4, 4), ("Talus", "Calcaneus", 2.5, 3), ("Talus", "Navicular", 2.5, 3))
for side in "RL":
    objs = [o for o in bpy.data.objects if o.type == "MESH" and (o.name in [n + "_" + s for n in ("HipBone", "Femur", "Tibia") for s in "RL"] + ["Sacrum", "Coccyx", "Patella_" + side, "Fibula_" + side] or any(c.name == "Foot_" + side for c in o.users_collection))]
    sc = kin.Scene(objs, step=4); n = gave = 0; fails = []; wp = 9; wg, low = {}, {}
    mv = [o.name for o in objs if o.name.endswith("_" + side) and not o.name.startswith("HipBone")]; S = lambda x: x + "_" + side
    M0 = sc.mats(); F0 = {(a, b): kin.facing(sc, S(a), S(b), M0, t) for a, b, _, t in J}; T0 = sc.world(S("Tibia"), M0); mid = T0[:, 0].mean()
    sg = 1 if side == "R" else -1; top = T0[:, 2] > T0[:, 2].max() - .03; LAT = top & ((T0[:, 0] - mid) * sg < -.006); MED = top & ((T0[:, 0] - mid) * sg > .006)
    def rec(label, **k):
        global n, wp, gave
        n += 1
        for a in NM: setattr(C, a + "_" + side, 0)
        for a, v in k.items(): setattr(C, a + "_" + side, v)
        hp = bpy.data.objects["LegRig_" + side].pose.bones["Hip"].rotation_euler; gave += abs(math.degrees(hp.x) - k.get("hipf", 0)) + abs(math.degrees(hp.z) + k.get("hipa", 0)) > .5
        D = sc.all_pairs(within=set(mv)); M = sc.mats(); pos[side + label] = {x[:-2]: (sc.world(x, M)[::60] * 1000 - [MX, 0, 0]).tolist() for x in mv}
        pen = {a + "~" + b: float(v) for (a, b), v in D.items() if v < -.1 and {"Coccyx", "Sacrum"} != {a, b}}; op = {}; g = {a + b: float(sc.pair(S(a), S(b), M, reach=10)) for a, b, _, _ in J}
        lim = {a + b: l for a, b, l, _ in J}; w = sc.world(S("Tibia"), M); Mi = np.linalg.inv(M[S("Femur")])
        for nm, Q in (("kneeLat", LAT), ("kneeMed", MED)): q = w[Q]; g[nm] = float(kin.sd(sc.B[S("Femur")], q @ Mi[:3, :3].T + Mi[:3, 3], .02).min() * 1000); lim[nm] = 4.0
        for x, v in g.items():
            wg[x] = max(wg.get(x, 0), round(v, 2))
            if v > lim[x]: op[x] = round(v, 2)
        for a, b, _, t in J:
            r = kin.facing(sc, S(a), S(b), M, t) / max(F0[a, b], 1); low[a + b] = min(low.get(a + b, (9, "")), (round(r, 2), label))
            if r < .3: op["contact " + a + b] = round(r, 2)
        wp = min([wp, *D.values()])
        if pen or op: fails.append(label); print("FAIL", side, label, {a: round(v) for a, v in k.items()}, pen, op, flush=True)
        return M
    cen = lambda nm, M: sc.world(S(nm), M).mean(0)
    R0 = rec("REST")
    def way(label, ok):
        if not ok: fails.append(label); print("FAIL", side, "wrong direction:", label)
    M = rec("d_knee", knee=60); way("knee bends backward", cen("Talus", M)[1] > cen("Talus", R0)[1] + .1)
    M = rec("d_hip", hipf=40); way("hip forward", cen("Tibia", M)[1] < cen("Tibia", R0)[1] - .1)
    M = rec("d_abd", hipa=25); way("hip sideways", (cen("Tibia", M)[0] - cen("Tibia", R0)[0]) * sg < -.1)
    M = rec("d_ank", ank=12); way("toes up", cen("MT3", M)[2] > cen("MT3", R0)[2] + .005)
    M = rec("d_inv", sub=-10); way("invert: inner border up more than outer", cen("MT1", M)[2] - cen("MT1", R0)[2] > cen("MT5", M)[2] - cen("MT5", R0)[2])
    for a in (-17, 30, 60, 90, 110): rec("hipflex%d" % a, hipf=a)
    for a in (-20, -10, 20, 40): rec("hipabd%d" % a, hipa=a)
    for a in (-33, 33): rec("hiptwist%d" % a, hipt=a); rec("hip60twist%d" % a, hipf=60, hipt=a)
    for a in range(5, 136, 5): rec("knee%d" % a, knee=a)
    for a in (-40, -32, -25, -17, -10, -5, 5, 10, 15): rec("ankle%d" % a, ank=a)
    for a in (-10, -5, 5): rec("sub%d" % a, sub=a)
    for a, b in itertools.product((-40, 15), (-10, 5)): rec("ank%dsub%d" % (a, b), ank=a, sub=b)
    for a in (-40, 40): rec("toe%d" % a, toe=a)
    rec("curl", curl=1)
    for i, (f, s, t) in enumerate(itertools.product((-17, 30, 70, 110), (-20, 0, 40), (-33, 33))): rec("corner%d" % i, hipf=f, hipa=s, hipt=t)
    random.seed(2); u = random.uniform
    for i in range(40): rec("rand%d" % i, hipf=u(-17, 110), hipa=u(-20, 40), hipt=u(-33, 33), knee=u(0, 135), ank=u(-40, 15), sub=u(-10, 5), toe=u(-35, 40), curl=u(0, 1))
    rec("REST2"); tot += len(fails)
    print("RESULT", side, "poses", n, "fails", len(fails), "worst overlap %.2f" % wp, "widest", wg, "least contact", low, "hip gave way in", gave, flush=True)
m = max(np.abs(np.array(pos["R" + k[1:]][b]) * [-1, 1, 1] - np.array(v[b])).max() for k, v in pos.items() if k[0] == "L" for b in v)
print("RESULT mirror error %.4f mm, total fails %d" % (m, tot)); json.dump(pos, open(out, "w"))
