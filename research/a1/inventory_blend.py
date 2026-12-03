# Read-only inventory of the skeleton .blend: per-collection object/triangle counts, parents, modifiers.
# Run: D:/blender.exe -b <blend> --python inspect.py   (never saves)
import bpy, json, sys, os

out = {}
for col in bpy.data.collections:
    objs = [o for o in col.objects if o.type == 'MESH']
    tris = 0
    for o in objs:
        me = o.data
        me.calc_loop_triangles()
        tris += len(me.loop_triangles)
    out[col.name] = dict(
        meshes=len(objs),
        tris=tris,
        children=[c.name for c in col.children],
        sample=[(o.name, o.parent.name if o.parent else None, o.parent_type,
                 [m.type for m in o.modifiers], list(o.scale)) for o in objs[:3]],
    )
tot = sum(len(o.data.polygons) for o in bpy.data.objects if o.type == 'MESH')
out['_total_mesh_objects'] = sum(1 for o in bpy.data.objects if o.type == 'MESH')
out['_armatures'] = [o.name for o in bpy.data.objects if o.type == 'ARMATURE']
out['_unique_meshdata'] = len(bpy.data.meshes)
import addon_utils
out['_gltf_props'] = sorted(bpy.ops.export_scene.gltf.get_rna_type().properties.keys())
json.dump(out, open(os.path.join(os.path.dirname(__file__), 'inventory.json'), 'w'), indent=1)
print('DONE')
