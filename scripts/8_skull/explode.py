"""counts the bones and renders an exploded skull (nothing saved)"""
import bpy,sys,re,numpy as np
H=r"C:/Users/USER/Desktop/coding/claude_code_project/blender/testing_25_11_2026_8_skull/scripts"; sys.path[:0]=[H,H+"/../../testing_25_11_2026_7_lower/scripts"]
import view
from mathutils import Vector
M=[o.name for o in bpy.data.objects if o.type=="MESH"]
ex=lambda n: n.startswith(("Disc_","CC","Tooth_","Sesamoid","PubicSymphysis"))
B=[n for n in M if not ex(n)]; st=[n for n in B if n in("Manubrium","SternumBody","Xiphoid")]
print("COUNT bones in file",len(B)-len(st)+1,"(sternum 3 pieces = 1)  + hands 54 =",len(B)-len(st)+1+54,"| shared meshes:",len(set(o.data.name for o in bpy.data.objects if o.type=="MESH")),"of",len(M),"| credits","CREDITS" in bpy.data.texts)
OB={o.name:o for c in bpy.data.collections["Skull"].children for o in c.objects if o.type=="MESH" and o.name!="Hyoid"}
for o in bpy.data.objects: o.hide_render=o.name not in OB
C=lambda o: sum((o.matrix_world@Vector(b) for b in o.bound_box),Vector())/8
mid=C(OB["Sphenoid"]); pos={n:C(o) for n,o in OB.items()}
for i,(n,o) in enumerate(sorted(OB.items())):
    view.color(o,i); k=.75 if not n.startswith(("Malleus","Incus","Stapes")) else 2.2; d=(pos[n]-mid)*k
    if n.startswith("Tooth"): d+=Vector((0,0,.012 if n[6] in "12" else -.012))
    if n=="Mandible" : d+=Vector((0,0,-.03))
    if n.startswith(("Tooth_3","Tooth_4")): d+=Vector((0,0,-.012))
    o.parent=None; mw=o.matrix_world.copy(); o.matrix_world=mw; o.location=o.location
    m=o.matrix_world.copy(); m.translation+=d; o.matrix_world=m
view.shot(H+"/../renders/exploded_q.png",mid,(.75,-.65,.12),(0,0,1),.40,1400); view.shot(H+"/../renders/exploded_front.png",mid,(0,-1,0),(0,0,1),.40,1400)
