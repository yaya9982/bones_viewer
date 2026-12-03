# Export experiment: Skull_* collections and Hand_R to GLB at several decimation ratios, with/without Draco and meshopt.
# Read-only on the .blend (never saves). Run:
#   D:/blender.exe -b <blend> --python export_exp.py
import bpy, os, time, json, random
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'out'); os.makedirs(OUT, exist_ok=True)
GROUPS = {
    'skull': ['Skull_Cranium', 'Skull_Face', 'Skull_Jaw', 'Skull_Teeth', 'Skull_Ossicles', 'Skull_HyoidBone'],
    'hand_r': ['Hand_R'],
}
# ratio, floor: per-bone ratio = max(ratio, floor/tris) so tiny bones (ossicles, sesamoids) keep a minimum
RATIOS = [(1.0, 0), (0.1, 0), (0.03, 0), (0.03, 2000)]
PROBE = ['Frontal', 'Mandible', 'Stapes_R', 'Tooth_11', 'Hand_DP5_R', 'Hand_Lunate_R']

def tris_of(o):
    dg = bpy.context.evaluated_depsgraph_get()
    m = o.evaluated_get(dg).to_mesh(); m.calc_loop_triangles(); n = len(m.loop_triangles)
    o.evaluated_get(dg).to_mesh_clear(); return n

def bvh_world(o, evaluated):
    dg = bpy.context.evaluated_depsgraph_get()
    src = o.evaluated_get(dg) if evaluated else o
    m = src.to_mesh(); mw = o.matrix_world
    verts = [mw @ v.co for v in m.vertices]; polys = [tuple(p.vertices) for p in m.polygons]
    src.to_mesh_clear(); return verts, polys

results = []
for gname, cols in GROUPS.items():
    objs = sorted({o for c in cols for o in bpy.data.collections[c].objects if o.type == 'MESH'}, key=lambda o: o.name)
    base = {o.name: tris_of(o) for o in objs}
    # bone id as custom property -> glTF node extras
    for i, o in enumerate(objs):
        o['bone_id'] = o.name; o['region'] = o.users_collection[0].name
    ref = {}
    for o in objs:
        if o.name in PROBE:
            v, p = bvh_world(o, False); ref[o.name] = v
    for ratio, floor in RATIOS:
        for o in objs:
            for m in [m for m in o.modifiers if m.name == 'WEBDEC']: o.modifiers.remove(m)
            if ratio < 1.0:
                md = o.modifiers.new('WEBDEC', 'DECIMATE'); md.decimate_type = 'COLLAPSE'
                md.ratio = min(1.0, max(ratio, floor / max(base[o.name], 1))); md.use_collapse_triangulate = True
        t0 = time.time(); tris = {o.name: tris_of(o) for o in objs}; tdec = time.time() - t0
        # geometric error of decimated probes: distance from original vertices to decimated surface (mm)
        err = {}
        for o in objs:
            if o.name in ref and ratio < 1.0:
                v, p = bvh_world(o, True); bvh = BVHTree.FromPolygons(v, p)
                pts = ref[o.name]; random.seed(0); pts = random.sample(pts, min(20000, len(pts)))
                d = sorted((bvh.find_nearest(q)[3] or 0) * 1000 for q in pts)
                err[o.name] = dict(mean=round(sum(d) / len(d), 3), p99=round(d[int(.99 * len(d))], 3), max=round(d[-1], 3),
                                   tris=tris[o.name], orig=base[o.name])
        bpy.ops.object.select_all(action='DESELECT')
        for o in objs: o.select_set(True)
        tag = f"{gname}_r{ratio}" + (f"_f{floor}" if floor else '')
        for comp in ['none', 'draco', 'meshopt']:
            fp = os.path.join(OUT, f"{tag}_{comp}.glb")
            kw = dict(filepath=fp, export_format='GLB', use_selection=True, export_apply=True, export_extras=True,
                      export_animations=False, export_skins=False, export_texcoords=False, export_materials='EXPORT',
                      export_hierarchy_full_collections=False, export_yup=True)
            # ponytail: full_collections=True duplicated every bone-parented mesh (measured, see out_fullcoll_bug/);
            # region goes into extras instead.
            if comp == 'draco': kw.update(export_draco_mesh_compression_enable=True, export_draco_mesh_compression_level=6)
            if comp == 'meshopt': kw.update(export_meshopt_compression_enable=True)
            t0 = time.time()
            try:
                bpy.ops.export_scene.gltf(**kw); ok = 'ok'
            except Exception as e:
                ok = 'ERR ' + str(e)[:200]
            dt = time.time() - t0
            size = os.path.getsize(fp) if os.path.exists(fp) and ok == 'ok' else None
            r = dict(file=os.path.basename(fp), group=gname, ratio=ratio, floor=floor, comp=comp, status=ok,
                     objects=len(objs), tris_orig=sum(base.values()), tris=sum(tris.values()),
                     min_bone_tris=min(tris.values()), mb=round(size / 1e6, 2) if size else None,
                     export_s=round(dt, 1), decimate_eval_s=round(tdec, 1), probe_err_mm=err)
            print('RESULT', json.dumps(r)); results.append(r)
            json.dump(results, open(os.path.join(HERE, 'results.json'), 'w'), indent=1)
# Variant: hand with its armature selected too -> bone nodes become pivots in the glTF hierarchy (for JS joint motion).
# Modifiers from the last loop (0.03 + floor) are still on the hand objects.
bpy.ops.object.select_all(action='DESELECT')
for o in bpy.data.collections['Hand_R'].objects: o.select_set(True)
bpy.data.objects['HandRig_R'].select_set(True)
fp = os.path.join(OUT, 'hand_r_withrig_r0.03_f2000_meshopt.glb')
bpy.ops.export_scene.gltf(filepath=fp, export_format='GLB', use_selection=True, export_apply=True, export_extras=True,
                          export_animations=False, export_skins=True, export_texcoords=False,
                          export_meshopt_compression_enable=True, export_yup=True)
print('RIGFILE', os.path.getsize(fp))
print('ALLDONE')
