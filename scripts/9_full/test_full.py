"""blender -b human_skeleton_full.blend --python test_full.py -- out.json
1) the hand test (testing_25_11_2026_3_hand/scripts/test_hand.py) on each attached hand, unchanged rules;
2) arms with hands (the triquetrum rides the radius around the ulnar head: 1.5-9.5 mm allowed, the TFCC fills it): arm-slider corners + 60 random arm+hand poses: exact triangle overlap of any hand bone with any
   other bone in the body (incl. the other hand), and the wrist (scaphoid/lunate-radius, triquetrum-ulna) staying 0.5-3.5 mm / 1.5-5 mm."""
import bpy, sys, math, json, random, itertools, numpy as np
B_ = r"C:/Users/USER/Desktop/coding/claude_code_project/blender/"; sys.path.insert(0, B_ + "testing_25_11_2026_7_lower/scripts"); import kin
from mathutils.bvhtree import BVHTree
out = sys.argv[-1]; SRC = open(B_ + "testing_25_11_2026_3_hand/scripts/test_hand.py").read(); tot = 0; res = {}
for s in "RL":
    t = SRC.replace('bpy.data.collections["Hand"]', 'bpy.data.collections["Hand_%s"]' % s).replace('bpy.data.objects["HandRig"]', 'bpy.data.objects["HandRig_%s"]' % s)
    t = t.replace('bpy.data.texts["hand_controls_ui.py"]', 'bpy.data.texts["hand_controls_%s.py"]' % s).replace("bpy.context.scene.hand_ctl", "bpy.context.scene.hand_ctl_%s" % s.lower()).replace("bpy.ops.hand.pose(", "bpy.ops.hand.pose_%s(" % s.lower())
    t = t.replace("rig = bpy.data", "rig = bpy.data", 1).replace("sc = kin.Scene(objs, step=4)", "sc = kin.Scene(objs, step=4)\nfor d_ in (sc.o, sc.V, sc.B):\n    for k_ in list(d_): d_[k_[5:-2]] = d_.pop(k_)")
    t = t.replace('print("RESULT poses', 'RES["%s"] = (n, len(fails)); print("RESULT %s hand poses' % (s, s)).replace("json.dump(pos, open(out, \"w\"));", "")
    g = {"__name__": "t", "RES": res}; exec(t, g)
    for p in bpy.data.objects["HandRig_" + s].pose.bones: p.rotation_euler = (0, 0, 0)
exec(bpy.data.texts["arm_controls_ui.py"].as_string(), {"__name__": "ui"}); C = bpy.context.scene.arm_ctl
HS = {s: [o for o in bpy.data.collections["Hand_" + s].objects if o.type == "MESH"] for s in "RL"}
ALL = [o for o in bpy.data.objects if o.type == "MESH" and o.visible_get()]
dg = lambda: bpy.context.evaluated_depsgraph_get()
cache = {o.name: kin.mesh_arrays(o) for o in ALL}


def world(o):
    M = np.array(o.evaluated_get(dg()).matrix_world); V, F = cache[o.name]; return V @ M[:3, :3].T + M[:3, 3], F


fails = 0; n = 0; wr = {}
sc = {s: kin.Scene([bpy.data.objects[x] for x in ("Radius_" + s, "Ulna_" + s, "Hand_Scaphoid_" + s, "Hand_Lunate_" + s, "Hand_Triquetrum_" + s)], step=3) for s in "RL"}


def rec(lab, arm, hand):
    global fails, n
    n += 1
    for s in "RL":
        h = getattr(bpy.context.scene, "hand_ctl_" + s.lower())
        for k, v in hand.items(): setattr(h, k, v)
    for s in "RL":
        for k, v in arm.items(): setattr(C, k + "_" + s, v)
    bpy.context.view_layer.update(); W = {o.name: world(o) for o in ALL}; lo = {k: v[0].min(0) for k, v in W.items()}; hi = {k: v[0].max(0) for k, v in W.items()}; T = {}; bad = []
    hand = {o.name for s in "RL" for o in HS[s]}
    for a in sorted(hand):
        for b in W:
            if b == a or (b in hand and b < a) or (b in hand and a[-1] == b[-1]) or (lo[a] > hi[b]).any() or (lo[b] > hi[a]).any(): continue
            for x in (a, b):
                if x not in T: T[x] = BVHTree.FromPolygons(W[x][0].tolist(), W[x][1])
            if T[a].overlap(T[b]): bad.append((a, b))
    for s in "RL":
        M = sc[s].mats(); g = {"sca": sc[s].pair("Hand_Scaphoid_" + s, "Radius_" + s, M, reach=8), "lun": sc[s].pair("Hand_Lunate_" + s, "Radius_" + s, M, reach=8), "tri": sc[s].pair("Hand_Triquetrum_" + s, "Ulna_" + s, M, reach=8)}
        for k, v in g.items(): wr[k] = (min(wr.get(k, (9, 0))[0], round(v, 2)), max(wr.get(k, (9, 0))[1], round(v, 2)))
        if not (.5 <= g["sca"] <= 3.5 and .5 <= g["lun"] <= 3.5 and 1.5 <= g["tri"] <= 9.5): bad.append(("wrist " + s, {k: round(v, 2) for k, v in g.items()}))
    if bad: fails += 1; print("FAIL", lab, bad[:5], flush=True)


Z = dict(fwd=0, side=0, twist=0, elbow=0, palm=0); hz = dict(curl_index=.2, curl_middle=.2, curl_ring=.2, curl_little=.2, spread=0, thumb_curl=.2, thumb_opposition=0)
rec("rest", Z, hz)
for p in range(0, 141, 20): rec("palm%d" % p, {**Z, "palm": p}, hz)
for f, sd, tw, el in itertools.product((-40, 0, 60, 110), (-8, 50, 100), (-60, 45), (0, 142)): rec("c%d_%d_%d_%d" % (f, sd, tw, el), dict(fwd=f, side=sd, twist=tw, elbow=el, palm=70), dict(hz, curl_index=1, curl_middle=1, curl_ring=1, curl_little=1, thumb_curl=.3, thumb_opposition=.2))
random.seed(5); u = random.uniform
for i in range(60):
    rec("rand%d" % i, dict(fwd=u(-40, 110), side=u(-8, 100), twist=u(-60, 45), elbow=u(0, 142), palm=u(0, 140)), dict(curl_index=random.random(), curl_middle=random.random(), curl_ring=random.random(), curl_little=random.random(), spread=u(-.3, 1), thumb_curl=random.random(), thumb_opposition=u(-1, 1)))
rec("rest2", Z, hz)
print("RESULT hands", res, "| arm+hand poses", n, "fails", fails, "wrist range mm", wr)
