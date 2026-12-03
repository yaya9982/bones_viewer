import numpy as np,sys,os
H=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,H+"/../../testing_25_11_2026_5_torso/scripts"); sys.path.insert(0,H+"/../refs")
def rd(p):
    V=[]
    for l in open(p):
        if l[:2]=="v ":V.append([float(x) for x in l.split()[1:4]])
    return np.array(V)
B=H+"/../refs/bp3d4/"
T=rd(B+"FJ3281.obj"); Z=rd(B+"FJ3287.obj"); m=-.65
print("arch: temporal by y (zygomatic proc)")
for y in range(-134,-84,4):
    s=T[(abs(T[:,1]-y)<2)&(T[:,2]<1518)&(T[:,2]>1500)]; z=Z[abs(Z[:,1]-y)<2]
    print(y, "T", s[:,0].max().round(1) if len(s) else None, (s[s[:,0].argmax()].round(0) if len(s) else None), "Z", z[:,0].max().round(1) if len(z) else None)
M=rd(B+"FJ3269.obj"); MR=rd(B+"FJ3375.obj"); MR[:,0]=-1.3-MR[:,0]
for nm,X in(("maxL",M),("maxR mir",MR),("zyg",Z)):
    print(nm,"orbital-rim column: front-most z profile")
    for x in range(14,50,3):
        s=X[(abs(X[:,0]-x)<1.5)]; s=s[(s[:,1]<-140)]
        if len(s):
            t=s[s[:,2].argmax()]; f=s[(s[:,2]>1488)]; f=f[f[:,1].argmin()] if len(f) else None
            print(" x",x,"top",t.round(1),"front>1488",None if f is None else f.round(1))
