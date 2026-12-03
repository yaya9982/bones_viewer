# Import a GLB into an empty scene and render workbench views (whole + zoom on one object).
# Run: D:/blender.exe -b --factory-startup --python render_glb.py -- in.glb out_prefix ZoomObjectName
import bpy, sys, os
from mathutils import Vector

glb, prefix, zoom = sys.argv[sys.argv.index('--') + 1:][:3]
prefix = os.path.abspath(prefix)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
sc = bpy.context.scene
sc.render.engine = 'BLENDER_WORKBENCH'
sc.display.shading.light = 'STUDIO'; sc.display.shading.show_cavity = True
sc.display.shading.color_type = 'SINGLE'; sc.display.shading.single_color = (0.9, 0.85, 0.75)
sc.render.resolution_x = sc.render.resolution_y = 900
sc.world = bpy.data.worlds.new('w'); sc.world.color = (1, 1, 1)
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.type = 'ORTHO'

def shoot(objs, name, view):
    pts = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
    lo = Vector([min(p[i] for p in pts) for i in range(3)]); hi = Vector([max(p[i] for p in pts) for i in range(3)])
    ctr = (lo + hi) / 2; ext = hi - lo
    if view == 'front':   # Blender -Y = anterior: camera in front looks +Y
        cam.rotation_euler = (1.5708, 0, 0); cam.location = ctr + Vector((0, -2, 0)); cam.data.ortho_scale = max(ext.x, ext.z) * 1.15
    else:                 # right lateral view
        cam.rotation_euler = (1.5708, 0, 1.5708); cam.location = ctr + Vector((2, 0, 0)); cam.data.ortho_scale = max(ext.y, ext.z) * 1.15
    cam.data.clip_end = 10
    sc.render.filepath = f"{prefix}_{name}.png"; bpy.ops.render.render(write_still=True)

meshes = [o for o in sc.objects if o.type == 'MESH']
print('IMPORTED meshes', len(meshes), 'tris', sum(len(o.data.polygons) for o in meshes))
shoot(meshes, 'whole', 'front')
z = [o for o in meshes if o.name.startswith(zoom)]
for o in meshes: o.hide_render = o not in z   # isolate the small bone so neighbours don't occlude it
print('ZOOM', [o.name for o in z])
if z: shoot(z, 'zoom', 'side')
print('RENDERDONE')
