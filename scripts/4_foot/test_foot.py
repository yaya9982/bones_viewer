"""Movement test: blender -b <foot.blend> --python test_foot.py -- <out.json>
Sliders, every joint limit, 40 random poses. Fails on overlap > 0.1 mm, joint opening > 2.5 mm, floating bone."""
import bpy, sys, math, json, random, numpy as np
B_ = r"C:/Users/USER/Desktop/coding/claude_code_project/blender/"
sys.path.insert(0, B_ + "testing_25_11_2026_7_lower/scripts"); import kin
out = sys.argv[-1]
objs = [o for o in bpy.data.collections["Foot"].all_objects if o.type == "MESH" and o.name not in kin.SKIP]
rig = bpy.data.objects["FootRig"]; sc = kin.Scene(objs, step=4)
exec(bpy.data.texts["foot_controls_ui.py"].as_string(), {"__name__": "ui"}); s = bpy.context.scene.foot_ctl
J = [("Talus", "Calcaneus"), ("Talus", "Navicular")]
for k in range(1, 6):
    ch = [n for n in ("MT%d" % k, "PP%d" % k, "MP%d" % k, "DP%d" % k) if n in sc.o]; J += list(zip(ch, ch[1:]))
fails = []; pos = {}; worst = {"pen": 9, "gap": 0}; n = 0


def zero():
    for p in rig.pose.bones: p.rotation_euler = (0, 0, 0)


def rec(label):
    global n; n += 1; D = sc.all_pairs(); M = sc.mats(); pos[label] = {k: sc.world(k, M)[::25].tolist() for k in sc.o}
    pen = {"-".join(k): v for k, v in D.items() if v < -.1}
    gap = {a + "-" + b: round(float(D.get((a, b), D.get((b, a), 9.))), 2) for a, b in J}; op = {k: v for k, v in gap.items() if v > 2.5}
    worst["gap"] = max(worst["gap"], max(gap.values())); worst["pen"] = min([worst["pen"], *D.values()])
    fl = kin.floating(D, list(sc.o), 3.0)
    for j in J:
        r = kin.facing(sc, *j, M) / max(F0[j], 1); low[j] = min(low.get(j, (9, "")), (round(r, 2), label))
        if r < .25: op[j[0] + "-" + j[1]] = "contact %.0f%%" % (100 * r)
    if pen or op or fl: fails.append(label); print("FAIL %-20s through:%s open:%s floating:%s" % (label, pen, op, fl), flush=True)


def st(**k):
    zero()
    for a, v in {**dict(big_toe=0, toes=0, curl=0, evert=0), **k}.items(): setattr(s, a, v)


zero(); M_ = sc.mats(); F0 = {j: kin.facing(sc, *j, M_) for j in J}; low = {}
zero(); rec("REST")
for a in ("big_toe", "toes", "curl", "evert"):
    for v in np.linspace(0 if a == "curl" else -1, 1, 5): st(**{a: float(v)}); rec("%s=%.2f" % (a, v))
for p in rig.pose.bones:
    c = next((c for c in p.constraints if c.type == "LIMIT_ROTATION"), None)
    if not c: continue
    for ax in "xyz":
        for v in (getattr(c, "min_" + ax), getattr(c, "max_" + ax)):
            if abs(v) > 1e-3: zero(); setattr(p.rotation_euler, ax, v); rec("%s.%s=%.0f" % (p.name, ax, math.degrees(v)))
random.seed(1); u = lambda: random.uniform(-1, 1)
for i in range(40): st(big_toe=u(), toes=u(), curl=random.random(), evert=u()); rec("random%d" % i)
json.dump(pos, open(out, "w")); print("LEAST CONTACT", {a + "-" + b: v for (a, b), v in low.items() if v[0] < .5}); print("RESULT poses %d fails %d worst overlap %.2f mm widest joint %.2f mm" % (n, len(fails), worst["pen"], worst["gap"]))
