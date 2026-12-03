"""arm sliders: the arm (shoulder first, then the elbow) gives way when the HAND would enter the body or the other hand."""
def patch(t):
    a='''def _hits(moving, fixed, reach=0.006):'''
    t=t.replace(a,'''def _box(n):
    from mathutils import Vector
    o=bpy.data.objects[n]; P=[o.matrix_world @ Vector(c) for c in o.bound_box]; return [min(p[i] for p in P) for i in range(3)],[max(p[i] for p in P) for i in range(3)]
def _near(a,b,r=0.006):
    (l1,h1),(l2,h2)=_box(a),_box(b); return all(l1[i]-r<h2[i] and l2[i]-r<h1[i] for i in range(3))
'''+a)
    t=t.replace("    for a in moving:\n        for b in fixed:\n","    for a in moving:\n        for b in fixed:\n            if not _near(a,b,reach): continue\n")
    old='''        for k in (1,.9,.8,.7,.6,.5,.4,.3,.2,.1,0):          # the arm gives way instead of entering the body
            P["Shoulder"].rotation_euler=(R(g("fwd")*k), R(g("twist")*k), R(-g("side")*k))
            P["Elbow"].rotation_euler=(R(g("elbow")),0,0); P["Forearm"].rotation_euler=(0,R(-g("palm")),0)
            if not _hits(["Humerus_"+side],["Scapula_"+side]+ribs) and not _hits(["Radius_"+side,"Ulna_"+side],ribs): break'''
    assert old in t
    new='''        o_="L" if side=="R" else "R"; O_=bpy.data.objects
        hand=[n for n in ("Hand_%s_"+side for _ in [0]) if False] or ["Hand_%s_%s"%(b,side) for b in ("MC1","PP1","DP1","MC2","PP2","DP2","DP3","DP4","MC5","PP5","DP5","Hamate","Pisiform","Trapezium")]
        hand=[n for n in O_.keys() if n.startswith("Hand_") and n.endswith("_"+side)]
        other=[n for n in O_.keys() if n.startswith("Hand_") and n.endswith("_"+o_)]+["Radius_"+o_,"Ulna_"+o_]
        body=ribs+[n for n in ("Manubrium","SternumBody","Xiphoid","C3","C4","C5","C6","C7","Mandible","Hyoid","HipBone_"+side,"Femur_"+side,"Maxilla_L","Maxilla_R","Clavicle_"+side) if n in O_]+[n for n in other if n in O_]
        steps=[(k,1) for k in (1,.9,.8,.7,.6,.5,.4,.3,.2,.1,0)]+[(0,e) for e in (.9,.8,.7,.6,.5,.4,.3,.2,.1,0)]
        for k,e in steps:          # the arm gives way (shoulder first, then the elbow) instead of entering the body
            P["Shoulder"].rotation_euler=(R(g("fwd")*k), R(g("twist")*k), R(-g("side")*k))
            P["Elbow"].rotation_euler=(R(g("elbow")*e),0,0); P["Forearm"].rotation_euler=(0,R(-g("palm")),0)
            if not _hits(["Humerus_"+side],["Scapula_"+side]+ribs) and not _hits(["Radius_"+side,"Ulna_"+side],ribs) and not _hits(hand,body): break'''
    return t.replace(old,new)
