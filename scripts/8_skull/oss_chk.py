import bpy,sys,numpy as np
H=r"C:/Users/USER/Desktop/coding/claude_code_project/blender/testing_25_11_2026_8_skull/scripts"; sys.path[:0]=[H,H+"/../../testing_25_11_2026_7_lower/scripts",H+"/../../testing_25_11_2026_5_torso/scripts"]
import carve
P={n:carve.ply(n)[0] for n in("Malleus","Incus","Stapes","Tympanic_Membrane")}
def rep(lab,R,T,roll):
    a=np.radians(roll); ry=np.array([[np.cos(a),0,np.sin(a)],[0,1,0],[-np.sin(a),0,np.cos(a)]]); S={n:(V@R.T+T)@ry.T for n,V in P.items()}
    m=S["Malleus"]; ax=np.linalg.svd(m-m.mean(0),full_matrices=False)[2][0]; t=(m-m.mean(0))@ax; w=[np.linalg.norm((m-m.mean(0)-np.outer(t,ax))[q],axis=1).mean() for q in(t<np.percentile(t,15),t>np.percentile(t,85))]
    ax=ax if w[0]>w[1] else -ax    # head (fat) -> tip (thin)
    i=S["Incus"]; s=S["Stapes"]; d=np.linalg.norm(i-s.mean(0),axis=1); lp=i[d.argsort()[:30]].mean(0); c=i.mean(0); far=i[np.argsort(-np.linalg.norm(i-lp,axis=1))[:30]].mean(0)
    tm=S["Tympanic_Membrane"]; n=np.linalg.svd(tm-tm.mean(0),full_matrices=False)[2][2]; n=n if n[0]>0 else -n
    f=lambda v:"lat %.2f post %.2f up %.2f"%tuple(v/np.linalg.norm(v)); st=np.linalg.svd(s-s.mean(0),full_matrices=False)[2][0]; st=st if st@(s.mean(0)-lp)>0 else -st
    print(lab,"| manubrium",f(ax),"| incus long process from body",f(lp-c),"| incus farthest-from-lenticular",f(far-c),"| stapes axis",f(st),"| malleus vs incus",f(m.mean(0)-c),"| drum normal",f(n),"| drum-horizontal deg %.0f"%np.degrees(np.arccos(abs(n[2]))))
rep("now",carve.R,carve.T,carve.ROLL); rep("fc1",np.array([[.2297,-.2358,-.9442],[-.3585,.8815,-.3074],[.9049,.4091,.1179]]),0,0)
