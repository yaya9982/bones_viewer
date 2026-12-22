"""Close-up Workbench renders of the flexed right arm (read-only, no save). Writes flex_<view>.png here."""
import bpy, os, numpy as np
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__)) + "/"
sc = bpy.context.scene; ob = bpy.data.objects
for t in ("arm_controls_ui.py", "hand_controls_R.py", "hand_controls_L.py"): exec(bpy.data.texts[t].as_string(), {"__name__": "ui"})
C = sc.arm_ctl; C.elbow_R = 120; C.palm_R = 70; C.fwd_R = 20
h = sc.hand_ctl_r; h.curl_index = h.curl_middle = h.curl_ring = h.curl_little = 1; h.thumb_curl = 1
bpy.context.view_layer.update()
sc.render.engine = "BLENDER_WORKBENCH"; sc.display.shading.light = "STUDIO"; sc.display.shading.color_type = "MATERIAL"
sc.display.shading.show_cavity = True; sc.render.resolution_x = sc.render.resolution_y = 1200
sc.world = sc.world or bpy.data.worlds.new("W"); sc.world.color = (1, 1, 1)
for o in ob:
    if o.name.startswith("Proxy_"): o.hide_render = True
m = bpy.data.materials.get("Muscle"); m and setattr(m, "diffuse_color", (0.62, 0.12, 0.1, 1))
for n in ("Bone", "Bone.001", "Bone.002", "Bone.003", "Cartilage", "Tooth"):
    if n in bpy.data.materials: bpy.data.materials[n].diffuse_color = (0.92, 0.88, 0.78, 1)
# frame: posed right humerus + ulna + radius + hand bones
pts = []
for o in ob:
    if o.type == "MESH" and o.name.endswith("_R") and o.name.startswith(("Humerus", "Ulna", "Radius", "Hand_MC")):
        pts += [o.matrix_world @ Vector(c) for c in o.bound_box]
P = np.array(pts); c = Vector(P.mean(0)); size = float((P.max(0) - P.min(0)).max()) * 1.15
cam = bpy.data.objects.new("RCam", bpy.data.cameras.new("RCam")); sc.collection.objects.link(cam); sc.camera = cam
cam.data.type = "ORTHO"; cam.data.ortho_scale = size; cam.data.clip_end = 20
for vn, d in {"front": (0, -1, 0), "lateral": (-1, 0, 0), "medial_back": (0.6, 0.8, 0)}.items():
    d = Vector(d).normalized(); cam.location = c + d * 3; cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = HERE + "flex_%s.png" % vn; bpy.ops.render.render(write_still=True)
# muscles only, x-ray-free: hide bones to see muscle shape gaps
print("RENDERED")
