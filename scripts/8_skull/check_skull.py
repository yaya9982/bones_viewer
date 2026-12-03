"""blender -b FILE --python check_skull.py [-- render]: exact triangle overlaps between every pair of skull/hyoid/C1 parts, closest gap, floating parts."""
import bpy,sys,os,numpy as np
H=r"C:/Users/USER/Desktop/coding/claude_code_project/blender/testing_25_11_2026_8_skull/scripts"; sys.path[:0]=[H,H+"/../../testing_25_11_2026_7_lower/scripts"]
import kin,view
from mathutils import Vector; from mathutils.bvhtree import BVHTree
OB={o.name:o for c in bpy.data.collections["Skull"].children for o in c.objects}
for n in("C1","C2","C3","C4","C5"): OB[n]=bpy.data.objects[n]
G={}; dg=bpy.context.evaluated_depsgraph_get()
for n,o in OB.items():
    V,F=kin.mesh_arrays(o); M=np.array(o.evaluated_get(dg).matrix_world); V=V@M[:3,:3].T+M[:3,3]; G[n]=(V,BVHTree.FromPolygons([Vector(v) for v in V],F),V.min(0),V.max(0))
N=sorted(G); D={}; ov=[]; R=.003
for i,a in enumerate(N):
    for b in N[i+1:]:
        if (G[a][2]-R>G[b][3]).any() or (G[b][2]-R>G[a][3]).any(): continue
        k=len(G[a][1].overlap(G[b][1])) if not((G[a][2]>G[b][3]).any() or (G[b][2]>G[a][3]).any()) else 0
        if k: ov.append((a,b,k))
        m=9.
        for p,q in((a,b),(b,a)):
            W=G[p][0]; W=W[((W>G[q][2]-R)&(W<G[q][3]+R)).all(1)]
            if len(W)>3000: W=W[::len(W)//3000]
            f=G[q][1].find_nearest
            for w in W:
                r=f(Vector(w),R)
                if r[0] is not None: m=min(m,r[3]*1000)
        if m<3: D[a,b]=round(m,2)
print("PARTS",len(OB)-5,"pairs close",len(D),"TRIANGLE OVERLAPS",ov)
print("smallest gaps",sorted(D.items(),key=lambda x:x[1])[:12])
print("not touching (>1 mm from everything):",[c for c in kin.floating(D,N,1.0)],"; >2:",[c for c in kin.floating(D,N,2.0)])
print("AO",D.get(("C1","Occipital")),"TMJ",D.get(("Mandible","Temporal_L")),D.get(("Mandible","Temporal_R")))
for n in OB:
    if n.startswith("Tooth"):
        j="Mandible" if int(n[6:])>30 else "Maxilla_"+("R" if int(n[6:])<20 else "L")
        if D.get(tuple(sorted((n,j))),9)>.3: print("tooth loose",n,D.get(tuple(sorted((n,j)))))
if "render" in sys.argv:
    import colorsys; D0=H+"/../renders/"+sys.argv[-1]
    for i,n in enumerate(sorted(OB)): view.color(OB[n],i)
    for o in bpy.data.objects:
        if o.type=="MESH": o.hide_render=o.name not in OB
    c=(G["Sphenoid"][2]+G["Sphenoid"][3])/2
    for k,(d,up) in view.VIEWS.items(): view.shot(D0+k+".png",(0,c[1]+.02,c[2]+.0),d,up,.24)
    from mathutils import Vector as Vc
    hide=lambda f:[setattr(o,"hide_render",not f(n)) for n,o in OB.items()]
    hide(lambda n:n not in("Frontal","Parietal_L","Parietal_R")); view.shot(D0+"inside.png",(0,c[1]+.02,c[2]),(0,0,1),(0,-1,0),.15)
    hide(lambda n:n.startswith("Tooth")); view.shot(D0+"teeth.png",(0,c[1]-.035,c[2]-.055),(.7,-.7,.1),(0,0,1),.08)
    hide(lambda n:n in("Mandible",)); view.shot(D0+"mand.png",(0,c[1]-.015,c[2]-.05),(.3,-.6,.8),(0,0,1),.14)
    hide(lambda n:n in("Maxilla_L","Maxilla_R")); view.shot(D0+"max.png",(0,c[1]-.04,c[2]-.02),(.1,-.2,-1),(0,-1,0),.1)
    hide(lambda n:n.startswith(("Malleus_L","Incus_L","Stapes_L"))); m=(G["Incus_L"][2]+G["Incus_L"][3])/2; view.shot(D0+"oss.png",m,(.3,-.9,.2),(0,0,1),.016)
    hide(lambda n:n=="Temporal_L" ); view.shot(D0+"ear.png",m,(1,-.15,.0),(0,0,1),.07)
