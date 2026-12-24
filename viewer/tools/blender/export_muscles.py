# Muscle layer for the web viewer. Headless, read-only: never saves the .blend.
# Takes every mesh in the Muscles_* collections at the rig's rest pose with its modifiers applied (armature, shrinkwraps),
# decimates to a size-tiered triangle budget, and exports one unparented node per muscle (name = object name minus "M_").
# usage: blender -b human_skeleton_muscles.blend --python export_muscles.py -- OUT.glb
import bpy, sys, json

out = sys.argv[sys.argv.index('--') + 1:][0]

def budget(o):
    d = max(o.dimensions) * 1000  # mm
    # ponytail: size tiers like export_glb.py; per-muscle error search if a muscle looks bad
    return 6000 if d >= 200 else 4000 if d >= 100 else 2500 if d >= 40 else 1200 if d >= 15 else 600

for a in bpy.data.armatures: a.pose_position = 'REST'
src = [o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith('M_')
       and o.users_collection[0].name.startswith('Muscles_')]
dg = bpy.context.evaluated_depsgraph_get(); dg.update()
coll = bpy.data.collections.new('EXPORT'); bpy.context.scene.collection.children.link(coll)
evald = {o.name: (bpy.data.meshes.new_from_object(o.evaluated_get(dg)), o.matrix_world.copy(), budget(o)) for o in src}
report = []
for name, (me, mw, tgt) in evald.items():
    me.transform(mw)                                  # bake world transform; node keeps identity
    tmp = bpy.data.objects.new('tmp', me); coll.objects.link(tmp)
    full = sum(len(p.vertices) - 2 for p in me.polygons)
    if tgt < full:
        m = tmp.modifiers.new('d', 'DECIMATE'); m.ratio = tgt / full; m.use_collapse_triangulate = True
    dg.update()
    dec = bpy.data.meshes.new_from_object(tmp.evaluated_get(dg)); bpy.data.objects.remove(tmp)
    bpy.data.objects[name].name = name + '__src'
    n = bpy.data.objects.new(name[2:], dec); n['region'] = bpy.data.objects[name + '__src'].users_collection[0].name
    coll.objects.link(n); report.append((n.name, len(dec.polygons)))

for o in bpy.context.scene.objects: o.select_set(o.users_collection[0] == coll)
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', use_selection=True, export_extras=True,
                          export_apply=False, export_skins=False, export_animations=False, export_materials='NONE',
                          export_texcoords=False)
print('EXPORTED', out, len(report), 'objects', sum(t for _, t in report), 'tris')
json.dump(report, open(out + '.tris.json', 'w'))
