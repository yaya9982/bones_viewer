import sys,numpy as np,bpy
sys.path.insert(0,r"C:/Users/USER/Desktop/coding/claude_code_project/blender/testing_25_11_2026_8_skull/scripts"); import skull_load as SL
from mathutils import Vector; from mathutils.bvhtree import BVHTree
P,_=SL.load_all(.5); P={n:(V-(0,0,1),F) for n,(V,F) in P.items()}   # native z without the raise
B={n:BVHTree.FromPolygons([Vector(v) for v in P[n][0]],P[n][1]) for n in("Sphenoid","Occipital","Temporal_L","Maxilla_L")}
def hits(n,o,d,L=80):
    o=Vector(o);d=Vector(d).normalized();out=[];t=0
    while t<L and len(out)<12:
        r=B[n].ray_cast(o+d*t,d)
        if r[0] is None: break
        t+=r[3]+1e-3; out.append(tuple(round(x,1) for x in r[0]))
    return out
print("sphenoid from above"); 
for x,y in((10.5,-114.7),(9,-114),(12,-115),(10,-118),(11,-122),(12,-126),(9,-110)): print(x,y,hits("Sphenoid",(x,y,1560),(0,0,-1))[:4])
print("sphenoid from front")
for x,z in((9,1526),(11,1526),(11,1528.5),(12,1530),(13,1528),(10,1530),(14,1526)): print(x,z,hits("Sphenoid",(x,-160,z),(0,1,0))[:4])
z=np.array((.75,-.45,-.45));z/=np.linalg.norm(z);x=np.cross((0,0,1),z);x/=np.linalg.norm(x);y=np.cross(z,x)
for px,py in((1375,1435),(1350,1420),(1650,1480)):
    c=np.array((30,-75,1485.))+x*(px-1449)*80/966+y*(1449-py)*80/966+z*60; print("occ pit",px,py,hits("Occipital",c,-z)[:3])
print("occ inner rim from midline");
for zz in(1486,1489,1492,1495): print(zz,[hits("Occipital",(-.6,yy,zz),(1,0,0))[:3] for yy in(-60,-66,-72)])
print("temporal/occ from below")
for a,b in((25,-76),(27,-76),(25,-73),(28,-79),(31,-86),(30,-90),(28,-88),(34,-86),(41,-84),(22,-96),(17,-101)): print(a,b,"T",hits("Temporal_L",(a,b,1460),(0,0,1))[:4],"O",hits("Occipital",(a,b,1460),(0,0,1))[:4])
print("spinosum")
for a,b in((30,-99),(31,-101),(29,-97)): print(a,b,"S",hits("Sphenoid",(a,b,1460),(0,0,1))[:4],"T",hits("Temporal_L",(a,b,1460),(0,0,1))[:2])
print("infraorb")
for a,b in((26,1491),(25,1490),(24,1492),(27,1489)): print(a,b,hits("Maxilla_L",(a,-200,b),(0,1,0))[:4])
