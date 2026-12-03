import bpy,numpy as np,sys
for o in bpy.data.objects:
    if o.type=="MESH":
        V=np.array([o.matrix_world@v.co for v in o.data.vertices])
        if o.name in("Scaphoid","Lunate","Capitate","MC3","Radius_R","Ulna_R","Radius_L","Ulna_L","Floor","REF_BP3D","Triquetrum","Pisiform","Trapezium","DP3"): print("M",o.name,V.min(0).round(4),V.max(0).round(4),"parent",o.parent and o.parent.name,o.parent_bone,"scale",tuple(round(x,3) for x in o.scale))
    elif o.type=="ARMATURE":
        print("A",o.name,tuple(round(x,3) for x in o.scale),[ (b.name,b.parent and b.parent.name,tuple(round(x,4) for x in b.head_local)) for b in o.data.bones][:40])
print("TEXTS",[t.name for t in bpy.data.texts],"COLL",[c.name for c in bpy.data.collections])
