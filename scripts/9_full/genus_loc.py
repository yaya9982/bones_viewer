"""where are the handles of a bone: genus of the mesh clipped to boxes (Euler of closed pieces is unreliable), so instead: count holes = genus via voxel tunnels around each canal path"""
import bpy, sys, numpy as np, bmesh
o=bpy.data.objects[sys.argv[-1]]; bm=bmesh.new(); bm.from_mesh(o.data)
print("genus",(2-(len(bm.verts)-len(bm.edges)+len(bm.faces)))/2)
