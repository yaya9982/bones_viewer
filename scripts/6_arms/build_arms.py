"""Arms (humerus, radius, ulna; L+R) built with the torso pipeline, in the torso's frame, inside a file
that also holds the finished torso (so the humeral heads are fitted to the finished glenoids).
Pose (after fact-check round 1): right arm posed, left = its mirror. Humerus abduction kept (~8 deg:
vertical would leave the medial epicondyle ~13 mm from the ribs), its sagittal tilt removed; elbow fully
extended (landmark axes on area-uniform surface samples); carrying angle 11 deg, clinical definition
(arm axis vs forearm axis, Paraskevas 2004 men 10.97 +- 4.27).
Run in Blender after opening the combined file:  BA.run(log)"""
import bpy, sys, importlib, time
sys.path.insert(0, r"C:/Users/USER/Desktop/coding/claude_code_project/blender/testing_25_11_2026_5_torso/scripts")
sys.path.insert(0, r"C:/Users/USER/Desktop/coding/claude_code_project/blender/testing_25_11_2026_6_arms/scripts")
import build_torso as BT, arms_pose as AP
importlib.reload(AP)


def prepare():
    if "o" not in BT.ST: BT.prepare()
    parts = AP.load(BT.ST["o"], BT.ST["sc"])
    rep = AP.straighten_humerus(parts, "R")            # fact-check round 1: pose the right arm with
    parts, r = AP.pose(parts, "R"); rep.update(r)      # surface-sampled landmark axes, then mirror it
    AP.mirror_to_left(parts, m=-0.65)                  # torso pair mirror plane, build mm (fixes L/R mismatch)
    rep = {k: round(float(v), 2) for k, v in rep.items()}
    BT.ST["parts"].update(parts)
    for k in list(BT.ST["bvh"]):
        if k.split(":")[-1] in parts: BT.ST["bvh"].pop(k)
    return rep


def run(log):
    orig = BT.coll_for
    def coll_for(n):
        if not n.startswith(("Humerus", "Radius", "Ulna")): return orig(n)
        c = bpy.data.collections.get("Arms") or bpy.data.collections.new("Arms")
        if c.name not in bpy.context.scene.collection.children: bpy.context.scene.collection.children.link(c)
        return c
    BT.coll_for = coll_for
    rf = BT.res_for          # radius/ulna sources are ~400 vertices: blur harder to hide the facets
    BT.res_for = lambda n: (0.4, 0.9) if n.startswith(("Radius", "Ulna")) else rf(n)
    arms = ["Humerus_R", "Humerus_L", "Ulna_R", "Ulna_L", "Radius_R", "Radius_L"]
    torso = tuple(n for n in BT.ST["parts"] if n not in arms)
    open(log, "w").write("start %s\n" % time.ctime())
    for n in arms:                       # arm bones split mutually (sources), clear of the finished torso
        try: line = "\n".join(BT.build([n], built=torso))
        except Exception:
            import traceback; line = "ERROR " + traceback.format_exc()
        bpy.ops.wm.save_mainfile(); open(log, "a").write(line + "\nsaved %s\n" % time.ctime())
    BT.coll_for = orig; BT.res_for = rf
    open(log, "a").write("DONE\n")
