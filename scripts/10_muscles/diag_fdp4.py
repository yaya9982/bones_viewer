import bpy, sys, os, numpy as np
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__))]
import mlib as L
ob = bpy.data.objects; dg = lambda: bpy.context.evaluated_depsgraph_get()
o = ob["M_FlexorDigitorumProfundus_R"]; DP3 = L.Bone(ob["Hand_DP3_R"])
def ev():
    e = o.evaluated_get(dg()); m = e.to_mesh(); V = np.array([v.co for v in m.vertices]) * 1000; e.to_mesh_clear(); return V
g = lambda V: round(float(np.nanmin(np.abs(DP3.query(V, 80)[0]))), 2)
print("saved pose: base", g(L.mesh_world_mm(o)[0]), "evaluated", g(ev()), flush=True)
h = bpy.context.scene
exec(bpy.data.texts["hand_controls_R.py"].as_string(), {"__name__": "ui"}); H = h.hand_ctl_r
print("saved hand ctl", {k: round(getattr(H, k), 2) for k in ("curl_index", "curl_middle", "curl_ring", "curl_little", "spread", "thumb_curl", "thumb_opposition")})
for k in ("curl_index", "curl_middle", "curl_ring", "curl_little", "spread", "thumb_curl", "thumb_opposition"): setattr(H, k, 0)
bpy.context.view_layer.update(); DP3.update(); print("zero pose evaluated", g(ev()), flush=True)
print("vertex groups", [vg.name for vg in o.vertex_groups], "mods", [m.name for m in o.modifiers])
