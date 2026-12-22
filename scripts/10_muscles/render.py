"""Workbench renders of the muscle layer. blender -b ../human_skeleton_muscles.blend --python render.py -- <tag> [pose]
pose: rest | flex (elbows 90, palm 70, fist, hip 60, knee 90). Writes ../renders/<tag>_<view>.png"""
import bpy, sys, os, math
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__)) + "/../renders/"; os.makedirs(HERE, exist_ok=True)
args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
TAG = args[0] if args else "r"; POSE = args[1] if len(args) > 1 else "rest"
sc = bpy.context.scene; ob = bpy.data.objects
if POSE == "flex":
    for t in ("arm_controls_ui.py", "hand_controls_R.py", "hand_controls_L.py", "leg_controls_ui.py"):
        if t in bpy.data.texts: exec(bpy.data.texts[t].as_string(), {"__name__": "ui"})
    C = sc.arm_ctl; C.elbow_R = 90; C.palm_R = 70; C.fwd_R = 30; C.side_L = 60
    sc.hand_ctl_r.curl_index = sc.hand_ctl_r.curl_middle = sc.hand_ctl_r.curl_ring = sc.hand_ctl_r.curl_little = 1
    if hasattr(sc, "leg_ctl"): sc.leg_ctl.hipf_R = 60; sc.leg_ctl.knee_R = 90
sc.render.engine = "BLENDER_WORKBENCH"; sc.display.shading.light = "STUDIO"; sc.display.shading.color_type = "MATERIAL"
sc.display.shading.show_cavity = True; sc.render.resolution_x, sc.render.resolution_y = 1100, 1600; sc.render.film_transparent = False
sc.world = sc.world or bpy.data.worlds.new("W"); sc.world.color = (1, 1, 1)
for o in ob:
    if o.name.startswith("Proxy_"): o.hide_render = True
m = bpy.data.materials.get("Muscle")
if m: m.diffuse_color = (0.62, 0.12, 0.1, 1)
for n in ("Bone", "Bone.001", "Bone.002", "Bone.003", "Cartilage", "Tooth"):
    if n in bpy.data.materials: bpy.data.materials[n].diffuse_color = (0.92, 0.88, 0.78, 1)
cam = bpy.data.objects.new("RCam", bpy.data.cameras.new("RCam")); sc.collection.objects.link(cam); sc.camera = cam
cam.data.type = "ORTHO"
VIEWS = {"front": ((0, -1, 0), 0.0), "back": ((0, 1, 0), 0.0), "right": ((-1, 0, 0), 0.0)}
REG = {"body": ((0, 0, -0.22), 1.85), "arm": ((-0.2, 0, 0.03), 0.75), "hand": ((-0.30, 0.02, -0.24), 0.2), "leg": ((-0.08, 0, -0.55), 1.1),
       "neck": ((0, 0, 0.45), 0.4)}
bpy.context.view_layer.update()
for rn, (c, size) in REG.items():
    for vn, (d, _) in VIEWS.items():
        if rn == "hand" and vn == "back": continue
        cam.data.ortho_scale = size; d = Vector(d); cam.location = Vector(c) + d * 3
        cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
        sc.render.filepath = HERE + "%s_%s_%s.png" % (TAG, rn, vn); bpy.ops.render.render(write_still=True)
print("RENDERED", TAG)
