"""Movement test: blender -b <file with ArmRig_R/L> --python test_arms.py -- out.json
Drives the sliders (Arm Controls): sweeps, every corner of the shoulder box, 40 random poses. FAIL = arm bones entering each
other / scapula / clavicle / ribs (> 0.1 mm), joint opening > 3 mm (DRUJ measured separately), facing contact area < 30 % of
rest, or a left pose that is not the mirror of the right."""
import bpy, sys, math, json, random, itertools, numpy as np
B_ = r"C:/Users/USER/Desktop/coding/claude_code_project/blender/"
sys.path.insert(0, B_ + "testing_25_11_2026_7_lower/scripts"); import kin
out = sys.argv[-1]; MX = -0.65; pos = {}; tot = 0
exec(bpy.data.texts["arm_controls_ui.py"].as_string(), {"__name__": "ui"}); C = bpy.context.scene.arm_ctl
for side in "RL":
    A = [n + side for n in ("Humerus_", "Ulna_", "Radius_", "Scapula_", "Clavicle_")]
    ribs = [o for o in bpy.data.objects if o.type == "MESH" and (o.name.startswith(("Rib", "CC")) and o.name.endswith("_" + side))]
    sc = kin.Scene([bpy.data.objects[n] for n in A] + ribs, step=4)
    J = [("Humerus_", "Scapula_", 5), ("Humerus_", "Ulna_", 3), ("Humerus_", "Radius_", 3), ("Ulna_", "Radius_", 3)]
    n = 0; fails = []; wp, wg, low, gave = 9, {}, {}, 0; M0 = sc.mats(); F0 = {(a, b): kin.facing(sc, a + side, b + side, M0, t) for a, b, t in J}
    w = sc.world("Radius_" + side, M0); hw = sc.world("Humerus_" + side, M0).mean(0); dd = np.linalg.norm(w - hw, axis=1); DIST = dd > dd.max() - .035
    def rec(label, **k):
        global n, wp, gave
        n += 1
        for a in ("fwd", "side", "twist", "elbow", "palm"): setattr(C, a + "_" + side, 0)
        for a, v in k.items(): setattr(C, a + "_" + side, v)
        sh = bpy.data.objects["ArmRig_" + side].pose.bones["Shoulder"].rotation_euler; gave += abs(math.degrees(sh.x) - k.get("fwd", 0)) > .5
        M = sc.mats(); pos[side + label] = {x: (sc.world(x + side, M)[::40] * 1000 - [MX, 0, 0]).tolist() for x in ("Humerus_", "Ulna_", "Radius_")}
        g = {a + b: sc.pair(a + side, b + side, M, reach=8) for a, b, _ in J}; g2 = {a + b: sc.pair(a + side, b + side, M, reach=8) for a, b in (("Radius_", "Scapula_"), ("Humerus_", "Clavicle_"))}
        q = sc.world("Radius_" + side, M)[DIST]; Mi = np.linalg.inv(M["Ulna_" + side]); g["DRUJ"] = kin.sd(sc.B["Ulna_" + side], q @ Mi[:3, :3].T + Mi[:3, 3], .02).min() * 1000
        pen = {x: round(float(v), 2) for x, v in {**g, **g2}.items() if v < -.1}; op = {x: round(float(v), 2) for x, v in g.items() if v > 3}
        for x, v in g.items(): wg[x] = max(wg.get(x, 0), round(float(v), 2))
        wp = min([wp, *g.values(), *g2.values()])
        for a, b, t in J[1:3]:
            r = kin.facing(sc, a + side, b + side, M, t) / max(F0[a, b], 1); low[a + b] = min(low.get(a + b, (9, "")), (round(r, 2), label))
            if r < .3: op["contact " + a + b] = round(r, 2)
        t = [b.name for b in ribs for a in A[:3] if sc.pair(a, b.name, M) < -.1]
        if pen or op or t: fails.append(label); print("FAIL", side, label, k, pen, op, t[:3], flush=True)
    rec("REST")
    for a in range(0, 143, 8): rec("elbow%d" % a, elbow=a)
    rec("elbow142", elbow=142)
    for a in list(range(0, 140, 15)) + [140]:
        rec("forearm%d" % a, palm=a)
        for el in (45, 90, 140): rec("forearm%d_el%d" % (a, el), palm=a, elbow=el)
    for a in (-40, -20, 30, 60, 90, 110): rec("flex%d" % a, fwd=a)
    for a in (-8, 25, 50, 75, 100): rec("abd%d" % a, side=a)
    for a in (-60, -30, 25, 45): rec("twist%d" % a, twist=a); rec("abd60twist%d" % a, twist=a, side=60)
    for i, (f, s, t) in enumerate(itertools.product((-40, 0, 60, 110), (-8, 50, 100), (-60, 0, 45))): rec("corner%d" % i, fwd=f, side=s, twist=t)
    random.seed(1); u = random.uniform
    for i in range(40): rec("rand%d" % i, fwd=u(-40, 110), side=u(-8, 100), twist=u(-60, 45), elbow=u(0, 142), palm=u(0, 140))
    rec("REST2"); tot += len(fails)
    print("RESULT", side, "poses", n, "fails", len(fails), "worst overlap %.2f widest" % wp, wg, "least contact", low, "shoulder gave way in", gave, flush=True)
m = max(np.abs(np.array(pos["R" + k[1:]][b]) * [-1, 1, 1] - np.array(v[b])).max() for k, v in pos.items() if k[0] == "L" for b in v)
print("RESULT mirror error %.4f mm, total fails %d" % (m, tot)); json.dump(pos, open(out, "w"))
