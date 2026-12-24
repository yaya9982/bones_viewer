"""Per vessel: closed or not, area, volume, tube radius r = 2V/A (cylinder), length A/(2 pi r). Read-only.
  D:/blender.exe -b --factory-startup ../human_skeleton_vessels.blend --python measure_radius.py"""
import bpy, bmesh, json, math
OUT = "C:/Users/USER/Desktop/coding/claude_code_project/blender/testing_25_11_2026_11_vessels/logs/radius.json"
res = []
for c in ("Arteries", "Veins"):
    for o in bpy.data.collections[c].objects:
        bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world)
        open_e = sum(1 for e in bm.edges if len(e.link_faces) != 2)
        A = sum(f.calc_area() for f in bm.faces) * 1e6; V = abs(bm.calc_volume(signed=True)) * 1e9
        shells = len(set()) ; bm.free()
        import numpy as np
        rts = np.roots([2 * math.pi, 0, -A, 2 * V]); rts = rts[(abs(rts.imag) < 1e-9) & (rts.real > 0)].real
        r = float(rts.min()) if len(rts) else 3 * V / A
        res.append({"fj": o["fj"], "label": o["label"], "kind": o["kind"], "open_edges": open_e, "A": round(A, 1), "V": round(V, 1),
                    "r": round(r, 3), "L": round(A / (2 * math.pi * r), 1) if r else 0})
json.dump(res, open(OUT, "w"), indent=0); print("DONE", len(res))
