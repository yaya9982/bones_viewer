"""close-ups for review + canal through-check: blender -b human_skeleton_stage3.blend --python zoom.py"""
import bpy, sys, colorsys, numpy as np
H = r"C:/Users/USER/Desktop/coding/claude_code_project/blender/testing_25_11_2026_8_skull/scripts"; sys.path[:0] = [H, H + "/../../testing_25_11_2026_7_lower/scripts", H + "/../../testing_25_11_2026_5_torso/scripts"]
import view, kin, build_torso as BT, carve, skull_load as SL
from mathutils import Vector
from mathutils.bvhtree import BVHTree
OB = {o.name: o for c in bpy.data.collections["Skull"].children for o in c.objects if o.type == "MESH"}
for o in bpy.data.objects: o.hide_render = True
for i, n in enumerate(sorted(OB)): view.color(OB[n], i)
BT.prepare(); o_, sc = BT.ST["o"], BT.ST["sc"]; B = lambda v: (np.array(v, float) + (0, 0, SL.RAISE) - o_) * sc / 1000
show = lambda f: [setattr(o, "hide_render", not f(n)) for n, o in OB.items()]; D = H + "/../renders/z_"
nj = lambda n: n not in ("Mandible", "Hyoid") and not n.startswith(("Tooth_3", "Tooth_4"))
show(lambda n: True); view.shot(D + "1.png", B((20, -160, 1505)), (.15, -1, .1), (0, 0, 1), .075)                              # orbit
view.shot(D + "2.png", B((0, -175, 1485)), (0, -1, .0), (0, 0, 1), .075)                                                       # nose/teeth
show(lambda n: n == "Mandible"); view.shot(D + "3.png", B((0, -160, 1448)), (0, -.75, .65), (0, 0, 1), .06)                    # front sockets
show(lambda n: nj(n) and not n.startswith("Tooth")); view.shot(D + "4.png", B((0, -145, 1470)), (0, 0, -1), (0, -1, 0), .085)  # palate
show(nj); view.shot(D + "5.png", B((32, -85, 1490)), (.25, .15, -1), (0, -1, 0), .06)                                          # styloid/carotid base
show(lambda n: n == "Sphenoid"); view.shot(D + "6.png", B((0, -117, 1525)), (0, -1, .1), (0, 0, 1), .07)
show(lambda n: n in ("Temporal_L",)); view.shot(D + "7.png", B((45, -97, 1500)), (.3, -.3, -1), (0, -1, 0), .06)               # fossa
show(lambda n: n in ("Temporal_L", "Malleus_L", "Incus_L", "Stapes_L")); view.shot(D + "8.png", B((46, -83, 1505)), (1, -.1, 0), (0, 0, 1), .03)
show(lambda n: n.startswith("Tooth")); view.shot(D + "9.png", B((25, -150, 1458)), (1, -.35, 0), (0, 0, 1), .06)
# canal check: no bone within 60 % of the radius along each tube's axis
T = {n: BVHTree.FromPolygons([Vector(v) for v in kin.mesh_arrays(o)[0]], kin.mesh_arrays(o)[1]) for n, o in OB.items() if n.startswith(("Sphenoid", "Occipital", "Temporal", "Maxilla", "Frontal", "Ethmoid", "Vomer", "Palatine"))}
for nm, bones, path, r, *w in carve.TUBES:
    r = r if not isinstance(r, tuple) else min(r)
    for s in "LR":
        q = B(path)
        if s == "R": q[:, 0] = 2 * (SL.MX - o_[0]) * sc / 1000 - q[:, 0]
        bad = []
        for a, b in zip(q[:-1], q[1:]):
            for t in np.linspace(0, 1, 25):
                p = Vector(a + (b - a) * t)
                for n, bv in T.items():
                    c, nn, _, d = bv.find_nearest(p, .01)
                    if c is not None and ((p - c).dot(nn) < 0 or d * 1000 < r * .5): bad.append((n, round(float(t), 2)))
        print("CANAL", nm, s, "open along whole path" if not bad else "BLOCKED %s" % bad[:4])
