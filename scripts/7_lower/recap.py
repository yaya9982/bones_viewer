"""re-cap the sacrum's cut with a clean fan (sliver triangles had wrong normals)."""
import bpy, bmesh
me = bpy.data.objects["Sacrum"].data; bm = bmesh.new(); bm.from_mesh(me); z = min(v.co.z for v in bm.verts) + 1.5e-4
r = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], dist=1e-6, plane_co=(0, 0, z), plane_no=(0, 0, -1), clear_outer=True)
bmesh.ops.remove_doubles(bm, verts=[v for v in bm.verts if abs(v.co.z - z) < 1e-6], dist=5e-5)
bd = [e for e in bm.edges if e.is_boundary]; f = bmesh.ops.holes_fill(bm, edges=bd, sides=0)["faces"]; print("CAP faces", len(f))
bmesh.ops.poke(bm, faces=f); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); print("CAP nonmanifold", sum(not e.is_manifold for e in bm.edges))
bm.to_mesh(me); me.update(); bpy.ops.wm.save_mainfile()
