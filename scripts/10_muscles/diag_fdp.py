import bpy, sys, os, numpy as np
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__))]
import mlib as L
ob = bpy.data.objects
for m in ("FlexorDigitorumProfundus", "FlexorDigitorumSuperficialis", "ExtensorPollicisLongus", "FlexorPollicisLongus", "AbductorPollicisBrevis"):
    o = ob["M_%s_R" % m]; V, F = L.mesh_world_mm(o)
    r = {}
    for b in ("Hand_DP3_R", "Hand_MP3_R", "Hand_PP3_R", "Hand_DP1_R", "Hand_PP1_R", "Hand_MC3_R"):
        d = L.Bone(ob[b]).query(V, 80.0)[0]; r[b[5:-2]] = round(float(np.nanmin(np.abs(d))), 1) if np.any(~np.isnan(d)) else None
    print(m, len(V), r, flush=True)
