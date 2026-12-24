# Vessel layer for the web viewer. Headless, read-only: never saves the .blend.
# Takes every mesh in the Vessels collections, decimates big ones, exports one node per vessel named by its BodyParts3D file id
# (FJxxxx), and writes OUT.meta.json: [fj, label, kind, nearest bone, tris] per node (the bone drives the viewer region).
# usage: blender -b human_skeleton_vessels.blend --python export_vessels.py -- OUT.glb
import bpy, sys, json, collections
from mathutils.bvhtree import BVHTree

out = sys.argv[sys.argv.index('--') + 1:][0]
ves = [o for c in bpy.data.collections if c.name in ('Arteries', 'Veins') for o in c.objects]
bones = [o for o in bpy.data.objects if o.type == 'MESH' and o not in ves and not o.name.startswith(('M_', 'Proxy_'))
         and not any(c.name.startswith(('Muscles', 'Vessels', 'Arteries', 'Veins')) for c in o.users_collection)]
dg = bpy.context.evaluated_depsgraph_get()
trees = {b.name: BVHTree.FromObject(b, dg) for b in bones}
mw = {b.name: b.matrix_world.inverted() for b in bones}

def nearest_bone(o):
    vs = o.data.vertices; step = max(1, len(vs) // 15); votes = collections.Counter()
    for i in range(0, len(vs), step):
        p = o.matrix_world @ vs[i].co
        best = min(((trees[n].find_nearest(mw[n] @ p)[3] or 9e9) * abs(mw[n].inverted().median_scale), n) for n in trees)
        votes[best[1]] += 1
    return votes.most_common(1)[0][0]

coll = bpy.data.collections.new('EXPORT'); bpy.context.scene.collection.children.link(coll)
meta = []
for o in ves:
    me = o.data.copy(); me.transform(o.matrix_world)
    me.shade_smooth()                                 # flat faces split every vertex (3x size, no simplification)
    tmp = bpy.data.objects.new('tmp', me); coll.objects.link(tmp)
    full = len(me.polygons)
    if full > 1200:                                   # ponytail: one ratio for big meshes; thin tubes below 1200 tris stay whole
        m = tmp.modifiers.new('d', 'DECIMATE'); m.ratio = max(1200 / full, 0.55)
    dg.update(); dec = bpy.data.meshes.new_from_object(tmp.evaluated_get(dg)); bpy.data.objects.remove(tmp)
    meta.append([o['fj'], o['label'], o['kind'], nearest_bone(o), len(dec.polygons)])
    o.name = o['fj'] + '__src'; n = bpy.data.objects.new(o['fj'], dec); coll.objects.link(n)

for o in bpy.context.scene.objects: o.select_set(o.users_collection[0] == coll)
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', use_selection=True, export_apply=False, export_skins=False,
                          export_animations=False, export_materials='NONE', export_texcoords=False, export_normals=True)
json.dump(meta, open(out + '.meta.json', 'w'))
print('EXPORTED', out, len(meta), 'vessels', sum(m[4] for m in meta), 'tris')
