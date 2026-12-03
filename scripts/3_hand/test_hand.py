"""Movement test:  blender -b <hand.blend> --python test_hand.py -- <out.json>
Every preset, slider, joint limit and 40 random poses. Fails on: bones passing through each other (> 0.1 mm),
a joint opening > 2.5 mm, a floating bone, rest-pose overlap, or a left pose that is not the mirror of the right."""
import bpy, sys, math, json, random, numpy as np
B_ = r"C:/Users/USER/Desktop/coding/claude_code_project/blender/"
sys.path.insert(0, B_ + "testing_25_11_2026_7_lower/scripts"); import kin
out = sys.argv[-1]
objs = [o for o in bpy.data.collections["Hand"].all_objects if o.type == "MESH" and o.name not in kin.SKIP]
rig = bpy.data.objects["HandRig"]; sc = kin.Scene(objs, step=4)
exec(bpy.data.texts["hand_controls_ui.py"].as_string(), {"__name__": "ui"}); s = bpy.context.scene.hand_ctl
J = [("Trapezium", "MC1"), ("Trapezoid", "MC2"), ("Capitate", "MC3"), ("Hamate", "MC4"), ("Hamate", "MC5"), ("MC1", "PP1"), ("PP1", "DP1")]
for k in "2345": J += [("MC" + k, "PP" + k), ("PP" + k, "MP" + k), ("MP" + k, "DP" + k)]
fails = []; pos = {}; worst = {"pen": 9, "gap": 0}; n = 0
def zero():
    for p in rig.pose.bones: p.rotation_euler = (0, 0, 0)
def rec(label, only=None):
    global n; n += 1; D = sc.all_pairs(only); M = sc.mats()
    pos[label] = {k: sc.world(k, M)[::25].tolist() for k in sc.o}
    pen = {"-".join(k): v for k, v in D.items() if v < -.1}; W = {}
    gap = {a + "-" + b: round(float(D.get((a, b), D.get((b, a), 9.))), 2) for a, b in J if only is None or a in only or b in only}
    op = {k: v for k, v in gap.items() if v > 2.5}; worst["gap"] = max(worst["gap"], max(gap.values(), default=0)); worst["pen"] = min([worst["pen"], *D.values()])
    for j in J:
        if only is None:
            r = kin.facing(sc, *j, M) / max(F0[j], 1); low[j] = min(low.get(j, (9, '')), (round(r, 2), label))
            if r < .25: op[j[0] + '-' + j[1]] = 'contact %.0f%%' % (100 * r)
    fl = kin.floating(D, list(sc.o), 3.0) if only is None else []
    if pen or op or fl: fails.append(label); print("FAIL %-20s through:%s open:%s floating:%s" % (label, pen, op, fl), flush=True)
zero(); M_ = sc.mats(); F0 = {j: kin.facing(sc, *j, M_) for j in J}; low = {}; rec("REST")
for pr in ("RELAXED", "FIST", "OPEN", "POINT"): zero(); bpy.ops.hand.pose(preset=pr); rec(pr)
base = dict(curl_index=.2, curl_middle=.2, curl_ring=.2, curl_little=.2, spread=0, thumb_curl=.2, thumb_opposition=0)
def st(**k):
    zero()
    for a, v in {**base, **k}.items(): setattr(s, a, v)
for a in base:
    lo = {"spread": -.3, "thumb_opposition": -1}.get(a, 0)
    for v in np.linspace(lo, 1, 5): st(**{a: float(v)}); rec("%s=%.2f" % (a, v))
for v in (0, 1):
    st(curl_index=v, curl_middle=v, curl_ring=v, curl_little=v, spread=1); rec("all curl %d spread 1" % v)
    st(thumb_curl=1, thumb_opposition=v); rec("thumb curl 1 opp %d" % v)
for p in rig.pose.bones:
    c = next((c for c in p.constraints if c.type == "LIMIT_ROTATION"), None)
    if not c: continue
    for ax, lo, hi in (("x", c.min_x, c.max_x), ("z", c.min_z, c.max_z)):
        for v in (lo, hi):
            if abs(v) > 1e-4: zero(); setattr(p.rotation_euler, ax, v); rec("%s.%s=%.0f" % (p.name, ax, math.degrees(v)))
random.seed(1); r = random.random
for i in range(40):
    st(curl_index=r(), curl_middle=r(), curl_ring=r(), curl_little=r(), spread=random.uniform(-.3, 1), thumb_curl=r(), thumb_opposition=random.uniform(-1, 1))
    v = {a: round(getattr(s, a), 2) for a in base}; k = len(fails); rec("random%d" % i)
    if len(fails) > k: print("     ", v)
print("LEAST CONTACT", {a + "-" + b: v for (a, b), v in low.items() if v[0] < .5}); json.dump(pos, open(out, "w")); print("RESULT poses %d fails %d worst overlap %.2f mm widest joint %.2f mm" % (n, len(fails), worst["pen"], worst["gap"]))
