import bpy,sys,numpy as np
H=r"C:/Users/USER/Desktop/coding/claude_code_project/blender/testing_25_11_2026_8_skull/scripts"; sys.path[:0]=[H,H+"/../../testing_25_11_2026_7_lower/scripts"]
import kin; from mathutils import Vector; from mathutils.bvhtree import BVHTree
for s,sg in(("L",1),("R",-1)):
    V,F=kin.mesh_arrays(bpy.data.objects["Temporal_"+s]); B=BVHTree.FromPolygons([Vector(v) for v in V],F); mx=-.65*.97834/1000
    for dy in(-2,0,2):
        for dz in(-2,0,2):
            x0=mx+sg*.075; r=B.ray_cast(Vector((x0,-.0103+dy/1000,.4869+dz/1000)),Vector((-sg,0,0))); print(s,dy,dz,"first bone hit |x|",None if r[0] is None else round(abs(r[0].x-mx)*1000,1),end="; ")
    print()
    for n in("Malleus","Incus","Stapes"):
        W,_=kin.mesh_arrays(bpy.data.objects[n+"_"+s]); d=kin.sd(B,W,.01)*1000; print(n,s,"sd to temporal min %.2f max %.2f"%(d.min(),d.max()), np.ptp(W*1000,axis=0).round(2))
