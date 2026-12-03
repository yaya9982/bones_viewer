import bpy
print("COLLS",[(c.name,len(c.all_objects)) for c in bpy.data.collections if not c.name.startswith("Skull_") ])
print("SKULLCOLLS",[(c.name,sorted(o.name for o in c.objects)) for c in bpy.data.collections if c.name.startswith("Skull_")][:6])
print("RIGS",[(o.name,o.parent.name if o.parent else None,o.parent_bone,[b.name for b in o.data.bones if not b.name.endswith(".slide")]) for o in bpy.data.objects if o.type=="ARMATURE"])
for o in bpy.data.objects:
    if o.type=="ARMATURE":
        for pb in o.pose.bones:
            for c in pb.constraints:
                if c.type=="LIMIT_ROTATION" and not pb.name.endswith(".slide"):
                    import math; d=lambda v: round(math.degrees(v),1)
                    print("LIM",o.name,pb.name,"x",d(c.min_x),d(c.max_x),"y",d(c.min_y),d(c.max_y),"z",d(c.min_z),d(c.max_z))
print("MATS",[m.name for m in bpy.data.materials])
