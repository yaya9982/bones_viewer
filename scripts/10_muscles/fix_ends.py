"""one-off: stretch-end empties were linked into the muscle collections (tests read every object there); move them to MusRigEnds."""
import bpy
sc = bpy.context.scene; E = bpy.data.collections.get("MusRigEnds") or bpy.data.collections.new("MusRigEnds")
if E.name not in sc.collection.children: sc.collection.children.link(E)
n = 0
for o in [o for o in bpy.data.objects if o.name.startswith("MusEnd_")]:
    for c in list(o.users_collection):
        if c != E: c.objects.unlink(o)
    if E not in o.users_collection: E.objects.link(o)
    n += 1
print("FIXED", n); bpy.ops.wm.save_as_mainfile(filepath=bpy.data.filepath, compress=True)
