"""Lower-body source parts (BodyParts3D 4.0, refs/a3), repositioned in NATIVE mm. Decisions (research a1/a2/a3):
 - limbs and hips shifted x -0.65 (spine mirror plane); RIGHT hip bone and leg = mirror of the LEFT (the right hip
   bone cuts 1.5 mm into the sacrum); femoral head centred in its socket (L +4.4,-2.4,0)
 - everything below L3 lowered 3 mm along z (L3/4 disc 5 mm -> 8; male mean 9-10, donor was -2.1..-2.5 SD)
 - tibia/fibula/foot lowered another 1.5 mm (bones of the knee overlapped 0.8); patella +10 z, -3 y (Insall-Salvati .6 -> ~.85)
 - coarse limb meshes are PN-style subdivided twice (keeps vertices) so the 5-8 mm facets do not show"""
import numpy as np, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); REF = os.path.join(HERE, "..", "refs", "a3")
sys.path.insert(0, os.path.join(HERE, "..", "..", "testing_25_11_2026_5_torso", "scripts"))
import torso_load as TL
MX, DROP34, KNEE, HEAD = -0.65, 3.0, 1.5, np.array((4.4, -2.4, 0.0))
NAME = {"FJ3157": "L1", "FJ3159": "L2", "FJ3162": "L3", "FJ3165": "L4", "FJ3168": "L5", "FJ3211": "Disc_T12", "FJ3212": "Disc_L1",
        "FJ3214": "Disc_L2", "FJ3215": "Disc_L3", "FJ3216": "Disc_L4", "FJ3217": "Disc_L5", "FJ3393": "Sacrum", "FJ3288": "HipBone",
        "FJ3259": "Femur", "FJ3275": "Patella", "FJ3282": "Tibia", "FJ3260": "Fibula", "FJ3280": "Talus", "FJ3385": "Talus_R0"}
LEG = ("Femur", "Patella", "Tibia", "Fibula", "Talus")
COCCYX_Z = 815.0 - DROP34


def refine(V, F, n=2, alpha=0.75):
    """Phong-tessellated midpoint subdivision: old vertices stay, new ones bulge onto the vertex tangent planes."""
    F = np.array([[f[0], f[i], f[i + 1]] for f in F for i in range(1, len(f) - 1)])
    for _ in range(n):
        fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); N = np.zeros_like(V)
        for k in range(3): np.add.at(N, F[:, k], fn)
        N /= np.maximum(np.linalg.norm(N, axis=1), 1e-9)[:, None]
        E = np.sort(np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1); u, inv = np.unique(E, axis=0, return_inverse=True); inv = inv.ravel()
        a, b = u[:, 0], u[:, 1]; m = (V[a] + V[b]) / 2
        pa = m - ((m - V[a]) * N[a]).sum(1)[:, None] * N[a]; pb = m - ((m - V[b]) * N[b]).sum(1)[:, None] * N[b]
        mid = (1 - alpha) * m + alpha * (pa + pb) / 2; k = len(F); e = inv + len(V); ab, bc, ca = e[:k], e[k:2 * k], e[2 * k:]
        V = np.vstack([V, mid]); F = np.vstack([np.c_[F[:, 0], ab, ca], np.c_[F[:, 1], bc, ab], np.c_[F[:, 2], ca, bc], np.c_[ab, bc, ca]])
    return V, F.tolist()


def load_native():
    P = {}
    for ln in list(open(os.path.join(REF, "MANIFEST.tsv")))[1:]:
        long, fj, fn = ln.rstrip("\n").split("\t")[:3]
        if fj not in NAME: continue
        V, F = TL.read_obj(os.path.join(REF, fn)); u, inv = np.unique(V.round(3), axis=0, return_inverse=True); inv = inv.ravel()
        P[NAME[fj]] = TL.largest(u, [[int(inv[a]) for a in t] for t in F])
    return P


def load_all():
    P = load_native(); out = {}; P.pop("Talus_R0")
    for n, (V, F) in P.items():
        V = V.copy()
        if n in ("L4", "L5", "Disc_L4", "Disc_L5", "Sacrum", "HipBone") + LEG: V[:, 2] -= DROP34
        if n == "Disc_L3": V[:, 2] -= DROP34 / 2
        if n in ("HipBone",) + LEG: V[:, 0] += MX
        if n in LEG: V = V + HEAD
        if n in ("Tibia", "Fibula", "Talus"): V[:, 2] -= KNEE
        if n == "Patella": V = V + (0, -3.0, 10.0)
        if n in ("HipBone", "Femur", "Patella", "Tibia", "Fibula"): V, F = refine(V, F)
        if n in ("HipBone",) + LEG:
            out[n + "_L"] = (V, F); W = V.copy(); W[:, 0] = 2 * MX - W[:, 0]; out[n + "_R"] = (W, [list(f)[::-1] for f in F])
        else: out[n] = (V, F)
    return out


if __name__ == "__main__":
    P = load_all()
    for n, (V, F) in sorted(P.items()): print(n, len(V), len(F), V.min(0).round(0), V.max(0).round(0))
    assert len(P) == 24 and np.allclose(P["Femur_L"][0][:, 2], P["Femur_R"][0][:, 2])
    V, F = np.array([[0, 0, 0], [1, 0, 0], [0, 1, 0.0]]), [[0, 1, 2]]; assert len(refine(V, F)[1]) == 16
