"""Workbench renders of bones + vessels (muscles hidden). Read-only: does not save.
  D:/blender.exe -b --factory-startup ../human_skeleton_vessels.blend --python render_check.py"""
import bpy, mathutils
OUT = "C:/Users/USER/Desktop/coding/claude_code_project/blender/testing_25_11_2026_11_vessels/renders/"
sc = bpy.context.scene; ob = bpy.data.objects
for c in bpy.data.collections:
    if c.name.startswith(("Muscles", "MuscleProxies")):
        for o in c.all_objects:
            if o: o.hide_render = True
sc.render.engine = "BLENDER_WORKBENCH"; sc.display.shading.light = "STUDIO"; sc.display.shading.color_type = "MATERIAL"
sc.render.resolution_x, sc.render.resolution_y = 1000, 1400; sc.render.film_transparent = False
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam
cam.data.type = "ORTHO"
def shot(name, names, front=True):
    pts = [o.matrix_world @ mathutils.Vector(c) for n in names for o in [ob[n]] for c in o.bound_box]
    lo = mathutils.Vector([min(p[i] for p in pts) for i in range(3)]); hi = mathutils.Vector([max(p[i] for p in pts) for i in range(3)])
    c = (lo + hi) / 2; cam.data.ortho_scale = max(hi.x - lo.x, hi.z - lo.z) * 1.1
    cam.location = c + mathutils.Vector((0, -3, 0)); cam.rotation_euler = (1.5708, 0, 0)
    sc.render.filepath = OUT + name + ".png"; bpy.ops.render.render(write_still=True)
shot("front_all", [o.name for o in bpy.data.collections["Arteries"].objects])
shot("hand_R", [n for n in ob.keys() if n.startswith("Hand_") and n.endswith("_R")])
shot("hand_L", [n for n in ob.keys() if n.startswith("Hand_") and n.endswith("_L")])
shot("knee_foot_R", ["Tibia_R", "Calcaneus_R", "MT1_R"])
