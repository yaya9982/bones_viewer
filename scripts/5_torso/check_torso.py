"""Verification: loose parts, non-manifold edges, volume vs source, pairwise overlaps, joint gaps."""
import bpy, bmesh, numpy as np
from mathutils.bvhtree import BVHTree


def run(colls=("Torso",)):
    objs = [o for c in colls for o in bpy.data.collections[c].all_objects]; T = {}; rows = []
    for o in objs:
        bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world)
        nm = sum(1 for e in bm.edges if not e.is_manifold)
        seen = set(); parts = 0
        for v in bm.verts:
            if v in seen: continue
            parts += 1; st = [v]; seen.add(v)
            while st:
                x = st.pop()
                for e in x.link_edges:
                    w = e.other_vert(x)
                    if w not in seen: seen.add(w); st.append(w)
        T[o.name] = (BVHTree.FromBMesh(bm), [v.co.copy() for v in bm.verts])
        rows.append((o.name, parts, nm, bm.calc_volume() * 1e9)); bm.free()
    over = []; gaps = []
    names = sorted(T)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            if T[a][0].overlap(T[b][0]): over.append((a, b)); continue
            # closest approach (mm) from a's vertices to b
            f = T[b][0].find_nearest
            dmin = min((f(v, 0.005) or (None,) * 4)[3] or 9 for v in T[a][1][::3])
            if dmin < 0.005: gaps.append((a, b, round(dmin * 1000, 2)))
    return rows, over, gaps
