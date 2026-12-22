import bpy
ob=bpy.data.objects
for t in ("arm_controls_ui.py","hand_controls_R.py","hand_controls_L.py"): exec(bpy.data.texts[t].as_string(),{"__name__":"ui"})
sc=bpy.context.scene
for pn in ("arm_ctl","hand_ctl_r"):
    pg=getattr(sc,pn)
    for k,p in pg.bl_rna.properties.items():
        if k!="rna_type": print(pn,k,getattr(p,"hard_min",None),getattr(p,"hard_max",None),getattr(p,"soft_min",None),getattr(p,"soft_max",None), getattr(pg,k))
for s in "R":
    ms=bpy.data.collections["Muscles_Arm_"+s].objects
    print(len(ms), sum(len(o.data.vertices) for o in ms))
    o=ob["M_Biceps"+"LongHead_R"]; print([ (m.type,m.name, getattr(m,'object',None) and m.object.name) for m in o.modifiers]); print(o.parent, [g.name for g in o.vertex_groups])
for n in ("Humerus_R","Ulna_R","Radius_R","Hand_PP2_R","Scapula_R","Clavicle_R","Humerus_L"):
    if n in ob: o=ob[n]; print(n,o.parent and o.parent.name,o.parent_type,o.parent_bone,[m.type for m in o.modifiers],len(o.data.vertices), o.matrix_world.determinant())
print(sorted(o.name for o in ob if o.type=="MESH" and o.name.endswith("_R") and not o.name.startswith(("M_","Proxy_")))[:200])
print([o.name for o in ob if o.type=="MESH" and o.name[:1] in "CT" and o.name[1:].isdigit()])
