import sys, numpy as np
sys.argv=[0, sys.argv[1]]
import os; exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'measure_a2_base.py')).read().split("ids = {")[0])
def shaft(V):
    c,u=axis(V); t=(V-c)@u; lo,hi=t.min(),t.max(); m=(t>lo+.2*(hi-lo))&(t<hi-.2*(hi-lo)); return axis(V[m])[1]
def unit(v): return v/np.linalg.norm(v)
for side,(h,r,u,s) in {'R':(3368,3349,3391,3384),'L':(3262,3277,3286,3279)}.items():
    H,_=load(h); R,_=load(r); U,_=load(u); S,_=load(s)
    lat=np.array([-1. if side=='R' else 1.,0,0])
    uH=shaft(H); uU=shaft(U); uR=shaft(R)
    # epicondyles: extreme points of distal humerus along lateral dir
    low=H[H[:,2]<H[:,2].min()+60]
    me=low[np.argmin(low@lat)]; le=low[np.argmax(low@lat)]
    tea=unit(le-me)   # medial->lateral
    print(f"\n== {side}: epicondyles med {me.round(1)} lat {le.round(1)}, width {np.linalg.norm(le-me):.1f} mm; TEA vs global lateral {ang(tea,lat):.1f} deg; TEA anterior comp {-tea[1]:.2f}")
    # humeral frame: z=uH (proximal), x = TEA orthogonalised (lateral), y = z cross x
    z=uH; x=unit(tea-(tea@z)*z); y=np.cross(z,x)
    # carrying angle: project ulna & forearm axis into (x,z) plane of humeral frame
    for nm,a in (('ulna',uU),('radius',uR),('forearm mean',unit(uU+uR))):
        d=-a  # distal direction
        cx,cy,cz=d@x,d@y,d@z
        print(f"  {nm}: carrying (valgus+) in humeral coronal plane = {np.degrees(np.arctan2(cx,-cz)):.1f} deg; flexion in sagittal plane = {np.degrees(np.arctan2(abs(cy),-cz)):.1f} deg ({'anterior' if (y@np.array([0,-1,0])>0)==(cy>0) else 'posterior'})")
    # humeral head cap axis and angles
    c,uh=axis(H); t=(H-c)@uh; top=H[t>t.max()-.13*(t.max()-t.min())]
    rel=top-c; med=(rel@-lat)-(rel@uh)*(uh@-lat); cand=top[med>np.percentile(med,40)]
    hc,hr,_=fit_sphere(cand)
    near=H[np.abs(np.linalg.norm(H-hc,axis=1)-hr)<1.5]
    cap=unit(np.mean([unit(p-hc) for p in near],axis=0))
    print(f"  head r={hr:.1f}; cap axis {cap.round(2)}; neck-shaft angle = {180-ang(cap,uH)+0:.1f}? (angle cap vs proximal shaft {ang(cap,uH):.1f})")
    capp=cap-(cap@z)*z; medp=-x
    rv=np.degrees(np.arctan2(capp@y, capp@-x))  # + = cap points anterior? y = z x x
    print(f"  head version vs TEA (medial dir) in transverse plane = {rv:.1f} deg (y axis = {y.round(2)})")
    # glenoid: scapula pts within r+6 of head centre
    dS=np.linalg.norm(S-hc,axis=1); g=S[dS<hr+6]
    print(f"  glenoid-face pts {len(g)}; gap to head sphere: min {dS.min()-hr:.1f}, median {np.median(dS[dS<hr+6])-hr:.1f} mm")
    gc=g.mean(0); n=np.linalg.svd(g-gc)[2][2]; n=n if n@(hc-gc)>0 else -n
    off=hc-gc; inpl=off-(off@n)*n
    print(f"  glenoid pts extent Z {np.ptp(g[:,2]):.1f}, Y {np.ptp(g[:,1]):.1f}; head centre: {off@n:.1f} mm out along glenoid normal, in-plane offset {np.linalg.norm(inpl):.1f} mm (sup {inpl[2]:.1f}, ant {-inpl[1]:.1f}); normal {n.round(2)}")
    # ulnar variance proxy along forearm axis f (proximal)
    f=unit(uU+uR); tR=R@f; tU=U@f
    dR=R[tR<tR.min()+25]; dU=U[tU<tU.min()+25]
    # radius medial corner = radius distal pts closest to ulna
    dist=cKDTree(dU).query(dR)[0]; corner=dR[dist<np.percentile(dist,10)]
    dist2=cKDTree(dR).query(dU)[0]; head=dU[dist2<np.percentile(dist2,15)]
    print(f"  distal: radial styloid tip t={tR.min():.1f}, ulna lowest t={tU.min():.1f}; radius ulnar-corner lowest {(corner@f).min():.1f}, ulnar head (radial side) lowest {(head@f).min():.1f}; UV proxy = {(corner@f).min()-(head@f).min():+.1f} mm (+ = ulna longer)")
    # olecranon: ulna top above humerus? ulna proximal length beyond coronoid not measured
    print(f"  radius length/ulna length = {np.ptp(R@uR):.1f}/{np.ptp(U@uU):.1f}")
