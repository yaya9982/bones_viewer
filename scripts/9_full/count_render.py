import bpy,sys
H=r"C:/Users/USER/Desktop/coding/claude_code_project/blender/testing_25_11_2026_8_skull/scripts"; sys.path.insert(0,H); import view
M=[o for o in bpy.data.objects if o.type=="MESH"]
ex=lambda n: n.startswith(("Disc_","CC","Tooth_","Sesamoid","PubicSymphysis","Hand_Sesamoid"))
B=[o.name for o in M if not ex(o.name)]; st=[n for n in B if n in("Manubrium","SternumBody","Xiphoid")]
print("COUNT bones",len(B)-len(st)+1,"| hand bones",len([n for n in B if n.startswith("Hand_")]),"| all meshes",len(M),"| teeth",len([o for o in M if o.name.startswith("Tooth")]),"| credits lines",len(bpy.data.texts["CREDITS"].lines),"| texts",[t.name for t in bpy.data.texts])
for i,o in enumerate(sorted(M,key=lambda o:o.name)): view.color(o,i); o.hide_render=False
import numpy as np
P=np.array([o.matrix_world@__import__("mathutils").Vector(c) for o in M for c in o.bound_box]); c=tuple((P.min(0)+P.max(0))/2); sz=float(np.ptp(P[:,2]))*1.05; print("BBOX",P.min(0).round(3),P.max(0).round(3))
view.shot(H+"/../../testing_25_11_2026_9_full/renders/full_front.png",c,(0,-1,0),(0,0,1),sz,1600)
view.shot(H+"/../../testing_25_11_2026_9_full/renders/full_q.png",c,(.6,-.8,.15),(0,0,1),sz,1600)
view.shot(H+"/../../testing_25_11_2026_9_full/renders/hand_wrist.png",(-.27,-.02,-.30),(-.3,-1,.1),(0,0,1),.3,1200)
