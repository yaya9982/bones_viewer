# Copied from research/a3/scripts/export_glb.py (the script that produced research/a3/poc/full.glb). Used by build_models.sh.
# Headless, read-only: decimate copies of meshes to a size-tiered triangle budget, export GLB. Never saves the .blend.
# usage: blender -b FILE --python export_glb.py -- OUT.glb [collection names... | ALL]
import bpy, sys, json, os

argv = sys.argv[sys.argv.index('--') + 1:]
out, want = argv[0], set(argv[1:])

def budget(o):
    d = max(o.dimensions) * 1000  # mm
    # ponytail: size tiers from decim_test (max dev ~0.1-0.3 mm at these counts); per-bone error search if a bone looks bad
    return 5000 if d >= 60 else 2500 if d >= 20 else 1000 if d >= 8 else 600

src = [o for o in bpy.data.objects if o.type == 'MESH' and
       ('ALL' in want or any(c.name in want for c in o.users_collection))]
dg = bpy.context.evaluated_depsgraph_get()
new_coll = bpy.data.collections.new('EXPORT'); bpy.context.scene.collection.children.link(new_coll)
dec_cache, report = {}, []
for o in src:
    key = o.data.name
    if key not in dec_cache:  # mirrored L/R objects share mesh data -> decimate once, glTF reuses the mesh
        full = sum(len(p.vertices) - 2 for p in o.data.polygons)
        tmp = bpy.data.objects.new('tmp', o.data); new_coll.objects.link(tmp)
        tgt = budget(o)
        if tgt < full:
            m = tmp.modifiers.new('d', 'DECIMATE'); m.ratio = tgt / full; m.use_collapse_triangulate = True
        dg.update()
        me = bpy.data.meshes.new_from_object(tmp.evaluated_get(dg)); me.name = key
        bpy.data.objects.remove(tmp)
        dec_cache[key] = me
    me = dec_cache[key]
    name = o.name; o.name = name + '__src'  # free the name so the copy is not called "Frontal.001"
    n = bpy.data.objects.new(name, me)  # unparented copy: world transform baked into node, no rig
    n.matrix_world = o.matrix_world.copy()
    n['region'] = o.users_collection[0].name
    new_coll.objects.link(n)
    report.append((name, len(me.polygons)))

for o in bpy.context.scene.objects:
    o.select_set(o.users_collection[0] == new_coll)
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', use_selection=True, export_extras=True,
                          export_apply=False, export_skins=False, export_animations=False, export_materials='NONE',
                          export_texcoords=False)
print('EXPORTED', out, len(report), 'objects', sum(t for _, t in report), 'tris')
json.dump(report, open(out + '.tris.json', 'w'))
