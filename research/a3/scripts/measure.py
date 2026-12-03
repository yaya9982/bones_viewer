# Headless: count tris/verts per object and per collection. Read-only (never saves).
import bpy, json, os
OUT = os.path.join(os.path.dirname(__file__), '..', 'measure.json')
rows = []
for o in bpy.data.objects:
    if o.type != 'MESH':
        continue
    m = o.data
    tris = sum(len(p.vertices) - 2 for p in m.polygons)
    rows.append(dict(name=o.name, mesh=m.name, users=m.users, tris=tris, verts=len(m.vertices),
                     colls=[c.name for c in o.users_collection], mods=[x.type for x in o.modifiers],
                     dims=[round(d * 1000, 1) for d in o.dimensions], hidden=o.hide_render))
def walk(c, depth=0, acc=None):
    out = []
    for ch in c.children:
        out.append((depth, ch.name))
        out += walk(ch, depth + 1)
    return out
tree = walk(bpy.context.scene.collection)
uniq = {}
for r in rows:
    uniq[r['mesh']] = r['tris']
json.dump(dict(objects=rows, tree=tree, total_obj_tris=sum(r['tris'] for r in rows),
               total_unique_mesh_tris=sum(uniq.values()), n_mesh_obj=len(rows), n_unique_mesh=len(uniq),
               armatures=[o.name for o in bpy.data.objects if o.type == 'ARMATURE']),
          open(OUT, 'w'), indent=1)
print('DONE', len(rows))
