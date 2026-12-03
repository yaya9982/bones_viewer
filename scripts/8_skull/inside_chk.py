import bpy,sys,numpy as np
from mathutils import Vector; from mathutils.bvhtree import BVHTree
def bvh(o):
    M=o.matrix_world; return BVHTree.FromPolygons([M@v.co for v in o.data.vertices],[tuple(p.vertices) for p in o.data.polygons])
for s in "LR":
    T=bvh(bpy.data.objects["Temporal_"+s])
    for n in("Malleus","Incus","Stapes"):
        o=bpy.data.objects[n+"_"+s]; P=[o.matrix_world@v.co for v in list(o.data.vertices)[::25]]; ins=0
        for p in P:
            k=0; q=p.copy(); d=Vector((0.3,0.5,0.81)).normalized()
            while True:
                r=T.ray_cast(q+d*1e-6,d)
                if r[0] is None: break
                k+=1; q=r[0]
            ins+=k%2
        print("INSIDE",n,s,ins,"of",len(P),"triangle overlap",len(T.overlap(bvh(o))))
