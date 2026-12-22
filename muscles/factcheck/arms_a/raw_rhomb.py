"""Read-only: are the rhomboids one level cranial already in raw BodyParts3D? (raw muscle vs raw vertebra vertices). Never saves."""
import bpy, sys, os, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); S = os.path.join(HERE, "..", "..", "scripts"); sys.path[:0] = [S]
import mlib as L
sys.path[:0] = [L.B_ + "testing_25_11_2026_5_torso/scripts"]
import build_torso as BT
BT.prepare(); o, sc = BT.ST["o"], BT.ST["sc"]; P = BT.ST["parts"]
print("parts", sorted(k for k in P if k[:1] in "CT" and k[1:].isdigit()))
for m, fj in (("RhomboidMajor", "FJ1536"), ("RhomboidMinor", "FJ1537"), ("LevatorScapulae", "FJ1532"), ("SerratusAnterior", "FJ1459")):
    V = (L.read_fj(fj)[0] - o) * sc; V = L.sub(V, 4000)
    row = []
    for n in ["C1", "C2", "C3", "C4", "C5", "C6", "C7", "T1", "T2", "T3", "T4", "T5", "T6", "Rib1_R", "Rib9_R", "Rib10_R"]:
        if n not in P: continue
        A = L.sub(P[n][0], 6000); d = min(np.sqrt(((V[i:i + 500, None, :] - A[None]) ** 2).sum(-1)).min() for i in range(0, len(V), 500))
        row.append("%s %.1f" % (n, d))
    print("RAW", m, " | ".join(row), flush=True)
print("DONE")
