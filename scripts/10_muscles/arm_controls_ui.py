
import bpy
_cache={}
def _tree(n):
    from mathutils.bvhtree import BVHTree
    me=bpy.data.objects[n].data
    if n not in _cache or _cache[n][0]!=me.as_pointer():
        V=[v.co.copy() for v in me.vertices]
        _cache[n]=(me.as_pointer(), V[::max(1,len(V)//700)], BVHTree.FromPolygons(V,[tuple(p.vertices) for p in me.polygons]))
    return _cache[n]
def _box(n):
    from mathutils import Vector
    o=bpy.data.objects[n]; P=[o.matrix_world @ Vector(c) for c in o.bound_box]; return [min(p[i] for p in P) for i in range(3)],[max(p[i] for p in P) for i in range(3)]
def _near(a,b,r=0.006):
    (l1,h1),(l2,h2)=_box(a),_box(b); return all(l1[i]-r<h2[i] and l2[i]-r<h1[i] for i in range(3))
def _hits(moving, fixed, reach=0.006, gap=0.0):
    # gap > 0: also a hit when a moving bone comes within gap (m) of a fixed one -- room for the muscles between them
    # True if any sampled surface point of a moving bone is inside a fixed bone (or the other way round)
    bpy.context.view_layer.update(); O=bpy.data.objects
    for a in moving:
        for b in fixed:
            if not _near(a,b,reach+gap): continue
            for p,q in ((a,b),(b,a)):
                m=O[q].matrix_world.inverted() @ O[p].matrix_world; V,t=_tree(p)[1],_tree(q)[2]
                for v in V:
                    w=m @ v; c,n,_,d=t.find_nearest(w,reach+gap)
                    if c is not None and (w-c).dot(n)<gap: return True
    return False
import bpy, math
R=math.radians
GAP=0.025   # forearm/hand vs chest bone clearance: forearm flexors + pectoralis (test more1: tw-60 el142 p140 put the hand 7 mm into pec)
def ap(side):
    def f(self, context):
        P=bpy.data.objects["ArmRig_"+side].pose.bones; s=self; g=lambda n: getattr(s,n+"_"+side)
        ribs=[o.name for o in bpy.data.objects if o.name.startswith(("Rib","CC")) and o.name.endswith("_"+side)]
        o_="L" if side=="R" else "R"; O_=bpy.data.objects
        hand=[n for n in ("Hand_%s_"+side for _ in [0]) if False] or ["Hand_%s_%s"%(b,side) for b in ("MC1","PP1","DP1","MC2","PP2","DP2","DP3","DP4","MC5","PP5","DP5","Hamate","Pisiform","Trapezium")]
        hand=[n for n in O_.keys() if n.startswith("Hand_") and n.endswith("_"+side)]
        other=[n for n in O_.keys() if n.startswith("Hand_") and n.endswith("_"+o_)]+["Radius_"+o_,"Ulna_"+o_]
        body=ribs+[n for n in ("Manubrium","SternumBody","Xiphoid","C3","C4","C5","C6","C7","Mandible","Hyoid","HipBone_"+side,"Femur_"+side,"Maxilla_L","Maxilla_R","Clavicle_"+side) if n in O_]+[n for n in other if n in O_]
        chest=ribs+[n for n in ("Manubrium","SternumBody","Xiphoid") if n in O_]
        steps=[(k,1) for k in (1,.9,.8,.7,.6,.5,.4,.3,.2,.1,0)]+[(0,e) for e in (.9,.8,.7,.6,.5,.4,.3,.2,.1,0)]
        for k,e in steps:          # the arm gives way (shoulder first, then the elbow) instead of entering the body
            P["Shoulder"].rotation_euler=(R(g("fwd")*k), R(g("twist")*k), R(-g("side")*k))
            P["Elbow"].rotation_euler=(R(g("elbow")*e),0,0); P["Forearm"].rotation_euler=(0,R(-g("palm")),0)
            if not _hits(["Humerus_"+side],["Scapula_"+side]+ribs) and not _hits(["Radius_"+side,"Ulna_"+side],ribs,gap=GAP) and not _hits(hand,body) and not _hits(hand,chest,gap=GAP): break
    return f
F=(("fwd","Raise forward",-40,110),("side","Raise sideways",-8,100),("twist","Twist upper arm",-60,45),("elbow","Bend elbow",0,142),("palm","Turn palm down",0,140))
class ArmCtl(bpy.types.PropertyGroup):
    __annotations__={n+"_"+s: bpy.props.FloatProperty(name=l, min=a, max=b, default=0, update=ap(s)) for s in "RL" for n,l,a,b in F}
class ARM_PT_panel(bpy.types.Panel):
    bl_label="Arm Controls"; bl_space_type="VIEW_3D"; bl_region_type="UI"; bl_category="Arms"
    def draw(self, context):
        for s,t in (("R","Right"),("L","Left")):
            b=self.layout.box(); b.label(text=t)
            for n,l,_,_ in F: b.prop(context.scene.arm_ctl, n+"_"+s, slider=True)
for c in (ArmCtl, ARM_PT_panel):
    try: bpy.utils.unregister_class(c)
    except Exception: pass
    bpy.utils.register_class(c)
bpy.types.Scene.arm_ctl=bpy.props.PointerProperty(type=ArmCtl)
