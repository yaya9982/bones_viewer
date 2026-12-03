# Headless, read-only: decimate copies of hard-case bones to absolute triangle targets, measure
# two-sided vertex-sampled Hausdorff (mm) and Euler characteristic change, render before/after. Never saves.
import bpy, bmesh, json, os, math
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(__file__)
OUT = os.path.join(HERE, '..', 'decim.json')
RDIR = os.path.join(HERE, '..', 'renders')
os.makedirs(RDIR, exist_ok=True)
CASES = ['Sphenoid', 'Temporal_R', 'Parietal_R', 'Scapula_R', 'Femur_R', 'C5', 'Hand_PP2_R', 'Hand_DP5_R',
         'Malleus_R', 'Stapes_R', 'Tooth_36']
TARGETS = [100000, 40000, 20000, 10000, 5000, 2500, 1200, 600, 300]
RENDER_AT = {'Sphenoid': [20000, 5000], 'Temporal_R': [20000, 5000], 'C5': [5000, 1200], 'Hand_PP2_R': [2500, 600],
             'Malleus_R': [2500, 600], 'Tooth_36': [2500, 600], 'Scapula_R': [10000, 2500]}

def world_bm(me, mw):
    bm = bmesh.new(); bm.from_mesh(me); bm.transform(mw)
    bmesh.ops.scale(bm, vec=Vector((1000, 1000, 1000)), verts=bm.verts)  # mm
    return bm

def euler(bm):
    return len(bm.verts) - len(bm.edges) + len(bm.faces)

def dev(bm_from, bvh_to):
    d = sorted((bvh_to.find_nearest(v.co)[3] or 0.0) for v in bm_from.verts)
    return d[-1], d[int(0.99 * (len(d) - 1))], sum(d) / len(d)

scene = bpy.context.scene
for o in scene.objects:
    o.hide_render = True
scene.render.engine = 'BLENDER_WORKBENCH'
sh = scene.display.shading
sh.light = 'STUDIO'; sh.color_type = 'SINGLE'; sh.single_color = (0.9, 0.86, 0.78)
sh.show_cavity = True; sh.cavity_type = 'BOTH'
scene.render.resolution_x = scene.render.resolution_y = 600
scene.render.film_transparent = False
cam_data = bpy.data.cameras.new('tcam'); cam_data.type = 'ORTHO'
cam = bpy.data.objects.new('tcam', cam_data); scene.collection.objects.link(cam); scene.camera = cam

res = {}
dg = bpy.context.evaluated_depsgraph_get()
for name in CASES:
    src = bpy.data.objects[name]
    full = world_bm(src.data, src.matrix_world)
    full_tris = sum(len(f.verts) - 2 for f in full.faces)
    bvh_full = BVHTree.FromBMesh(full)
    chi0 = euler(full)
    rows = []
    for t in [x for x in TARGETS if x < full_tris]:
        tmp = bpy.data.objects.new('tmp', src.data); tmp.matrix_world = src.matrix_world
        scene.collection.objects.link(tmp)
        m = tmp.modifiers.new('d', 'DECIMATE'); m.ratio = t / full_tris; m.use_collapse_triangulate = True
        dg.update()
        me = bpy.data.meshes.new_from_object(tmp.evaluated_get(dg))
        dec = world_bm(me, tmp.matrix_world)
        bvh_dec = BVHTree.FromBMesh(dec)
        a = dev(full, bvh_dec); b = dev(dec, bvh_full)
        rows.append(dict(target=t, tris=len(dec.faces), haus_max=round(max(a[0], b[0]), 3),
                         p99=round(max(a[1], b[1]), 3), mean=round(a[2], 4), d_euler=euler(dec) - chi0))
        print(name, rows[-1], flush=True)
        if t in RENDER_AT.get(name, []):
            tmp.modifiers.clear(); tmp.data = me; tmp.hide_render = False
            res.setdefault('_render', []).append((name, t, tmp.name))
            tmp.name = f'R_{name}_{t}'
        else:
            bpy.data.objects.remove(tmp); bpy.data.meshes.remove(me)
        dec.free()
    res[name] = dict(full_tris=full_tris, euler=chi0, dims_mm=[round(d * 1000, 1) for d in src.dimensions], rows=rows)
    full.free()
    json.dump(res, open(OUT, 'w'), indent=1)

def render(obj, path):
    for o in scene.objects:
        o.hide_render = True
    obj.hide_render = False
    bb = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
    ctr = sum(bb, Vector()) / 8
    size = max((max(p[i] for p in bb) - min(p[i] for p in bb)) for i in range(3))
    cam.location = ctr + Vector((0.3, -1.0, 0.25)).normalized() * size * 4
    cam.rotation_euler = (ctr - cam.location).to_track_quat('-Z', 'Y').to_euler()
    cam_data.ortho_scale = size * 1.15; cam_data.clip_end = size * 10; cam_data.clip_start = size * 0.01
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)

for name in RENDER_AT:
    render(bpy.data.objects[name], os.path.join(RDIR, f'{name}_full.png'))
for name, t, _ in res.get('_render', []):
    render(bpy.data.objects[f'R_{name}_{t}'], os.path.join(RDIR, f'{name}_{t}.png'))
print('DONE')
