# Run: D:/blender.exe -b human_skeleton_full.blend --python list_objects.py   (read-only, never saves)
import bpy, json
out = []
for o in bpy.data.objects:
    if o.type != 'MESH':
        continue
    out.append({"name": o.name, "collections": [c.name for c in o.users_collection],
                "tris": sum(len(p.vertices) - 2 for p in o.data.polygons),
                "mirror": o.matrix_world.determinant() < 0, "mesh": o.data.name})
json.dump(out, open(r"C:/Users/USER/Desktop/coding/claude_code_project/bones_viewer/research/a2/objects.json", "w"), indent=1)
print("MESH OBJECTS", len(out))
