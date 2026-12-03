import bpy,sys,os,numpy as np
H=r"C:/Users/USER/Desktop/coding/claude_code_project/blender/testing_25_11_2026_8_skull/scripts"; sys.path.insert(0,H)
import skull_load as SL
sys.path.insert(0,H+"/../../testing_25_11_2026_7_lower/scripts"); import kin
from mathutils import Vector; from mathutils.bvhtree import BVHTree
def bv(V,F): return BVHTree.FromPolygons([Vector(v) for v in V],F)
def md(a,b):
    r=99
    for (V,F),(W,G) in((a,b),(b,a)):
        B=bv(W,G); lo,hi=W.min(0)-3,W.max(0)+3; X=V[((V>lo)&(V<hi)).all(1)]
        if len(X): r=min(r,kin.sd(B,X,4).min())
    return r
for c in(0,.3,.6,.8,1.0,1.2):
    P,_=SL.load_all(c); lo={}; 
    for u in P:
        if u.startswith(("Tooth_1","Tooth_2")):
            for l in P:
                if l.startswith(("Tooth_3","Tooth_4")):
                    d=md(P[u],P[l])
                    if d<2.5: lo[u[6:]+"-"+l[6:]]=round(float(d),2)
    print("close",c,"min",sorted(lo.items(),key=lambda x:x[1])[:6], "incisal edges z U/L",P["Tooth_11"][0][:,2].min().round(1),P["Tooth_31"][0][:,2].max().round(1))
for w in(0,3,4,5):
    SL.JAW_W=w; P,_=SL.load_all(0.6); print("widen",w,{s:round(float(md(P["Mandible"],P["Temporal_"+s])),2) for s in "LR"},"zyg",{s:round(float(md(P["Mandible"],P["Zygomatic_"+s])),2) for s in "LR"},"bicondylar x k",round(np.ptp(P["Mandible"][0][P["Mandible"][0][:,2]>1495][:,0])*SL.K,1), "sphen",round(float(md(P["Mandible"],P["Sphenoid"])),2))
P,_=SL.load_all(.6)
for a,b in(("Maxilla_L","Palatine_L"),("Maxilla_R","Palatine_R"),("Maxilla_L","Maxilla_R"),("Maxilla_L","Lacrimal_L"),("Maxilla_L","Zygomatic_L"),("Maxilla_L","InfConcha_L"),("Maxilla_L","Ethmoid"),("Maxilla_L","Sphenoid"),("Maxilla_L","Vomer"),("Maxilla_L","Nasal_L"),("Maxilla_L","Frontal"),("Maxilla_R","InfConcha_R")):
    V,F=P[a]; B=bv(*P[b]); d=kin.sd(B,V,6); print(a,b,"min %.2f  within1mm %d  inside>0.3 %d"%(d.min(),(abs(d)<1).sum(),(d<-.3).sum()))
# ossicles: tympanic membrane inclination in a3 placement
O=H+"/../refs/a3/openear/EPSILON/"
def ply(p):
    import openvdb
    bpy.ops.wm.ply_import(filepath=p); o=bpy.context.object; V=np.array([v.co for v in o.data.vertices]); F=[tuple(q.vertices) for q in o.data.polygons]; bpy.data.objects.remove(o); return V,F
R=np.array([[.2604,-.3777,-.8885],[.2929,.9078,-.3001],[.9200,-.1821,.3471]]); t=np.array([73.59,-94.171,1478.604])
tm=ply(O+"Tympanic_Membrane.ply")[0]@R.T+t; n=np.linalg.svd(tm-tm.mean(0),full_matrices=False)[2][2]; n=n if n[0]>0 else -n
print("TM centroid",tm.mean(0).round(1),"normal lateral",n.round(2),"angle to horizontal plane deg",np.degrees(np.arccos(abs(n[2]))).round(1),"anterior turn deg",np.degrees(np.arctan2(-n[1],n[0])).round(1), "size",np.ptp(tm,axis=0).round(1))
eac=ply(O+"External_Auditory_Canal.ply")[0]@R.T+t; print("EAC bbox",eac.min(0).round(1),eac.max(0).round(1))
for nm in("Malleus","Incus","Stapes"):
    V,F=ply(O+nm+".ply"); W=V@R.T+t; print(nm,len(V),"centroid",W.mean(0).round(1),"len",np.ptp((V-V.mean(0))@np.linalg.svd(V-V.mean(0),full_matrices=False)[2].T,axis=0).round(2))
