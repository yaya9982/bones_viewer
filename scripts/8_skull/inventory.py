"""Extract every skull / hyoid / tooth / laryngeal part of BodyParts3D 4.0 from the zip on disk and measure the mesh."""
import zipfile, os, re, sys, numpy as np
R=os.path.dirname(os.path.abspath(__file__))+"/../../testing_25_11_2026_7_lower/refs/a2/bp3d4/"; OUT=os.path.dirname(os.path.abspath(__file__))+"/../refs/bp3d4"
os.makedirs(OUT,exist_ok=True)
rows=[l.rstrip("\n").split("\t") for l in open(R+"partof_element_parts.txt")][1:]
pat=re.compile(r"^(vomer|frontal bone|occipital bone|sphenoid bone|(right|left) (temporal|parietal|zygomatic|lacrimal|nasal|palatine) bone|ethmoid|mandible|hyoid bone|(right|left) (maxilla|inferior nasal concha)|.*(tooth|incisor|canine|molar|premolar).*|.*(malleus|incus|stapes).*|.*(thyroid|cricoid|arytenoid) cartilage.*)$")
z=zipfile.ZipFile(R+"partof_BP3D_4.0_obj_99.zip"); names={os.path.basename(n):n for n in z.namelist()}
from collections import defaultdict
by=defaultdict(list)
for r in rows:
    if pat.match(r[1]): by[r[1]].append(r[2])
man=open(OUT+"/MANIFEST.tsv","w")
for n,fj in sorted(by.items()):
    for f in fj:
        if f+".obj" not in names: print("NOFILE",n,f); continue
        z2=z.read(names[f+".obj"]); open(OUT+"/"+f+".obj","wb").write(z2); man.write(n+"\t"+f+"\n")
        V,F=[],[]
        for l in z2.decode().splitlines():
            if l[:2]=="v ": V.append([float(x) for x in l.split()[1:4]])
            elif l[:2]=="f ": F.append([int(t.split("/")[0])-1 for t in l.split()[1:]])
        V=np.array(V); u,inv=np.unique(V.round(3),axis=0,return_inverse=True); inv=inv.ravel()
        T=np.array([[inv[g[0]],inv[g[i]],inv[g[i+1]]] for g in F for i in range(1,len(g)-1)]); T=T[(T[:,0]!=T[:,1])&(T[:,1]!=T[:,2])&(T[:,0]!=T[:,2])]
        e=np.sort(np.vstack([T[:,[0,1]],T[:,[1,2]],T[:,[2,0]]]),1); ue,c=np.unique(e,axis=0,return_counts=True)
        p=np.arange(len(u))
        def fd(x):
            while p[x]!=x: p[x]=p[p[x]]; x=p[x]
            return x
        for a,b in ue:
            a,b=fd(a),fd(b); p[a]=b
        r=np.array([fd(i) for i in range(len(u))]); _,cc=np.unique(r,return_counts=True); used=np.unique(T)
        x=u[T]; vol=np.einsum("ij,ij->i",x[:,0],np.cross(x[:,1],x[:,2])).sum()/6
        print("%-32s %s v%6d t%6d edge %.1f bad edges %d shells %s lo %s hi %s vol %.1f cm3"%(n,f,len(u),len(T),np.median(np.linalg.norm(u[ue[:,0]]-u[ue[:,1]],axis=1)),(c!=2).sum(),sorted(cc)[::-1][:6],u.min(0).round(0),u.max(0).round(0),vol/1000))
