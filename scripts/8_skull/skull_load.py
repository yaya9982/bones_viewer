"""Skull source parts (BodyParts3D 4.0 part-of bones + is-a teeth, CC BY 4.0), repositioned in NATIVE mm.
Decisions (research a1/a2/a3, conflicts settled by scripts/meas.py + renders):
 - mirror plane x=-0.65 (a1, a2); LEFT maxilla = mirror of the RIGHT (left is 6.7 % too big, boxy artefact, eats the palatine)
 - zygomatic arches bowed +3 mm/side (ZYB 125.7 vs Japanese male 134.7+-4.3); infraorbital rim rebuilt in build_skull (eroded)
 - mandible rami + condyles moved out 4 mm/side (condyle x 36-53 in a fossa spanning 36-61), body and teeth untouched;
   then the jaw closed about the condyles until the molars nearly touch
 - roots shortened to textbook length (incisors 20-50 % long); crowns untouched; crowns end 2 mm before the squeeze starts
 - hyoid greater horns splayed 5 mm/side at the tip (donor -2.1..-2.4 SD); skull+jaw+teeth raised 1.0 (condyles entered the atlas)
 - 28 teeth: the donor has no third molars and no room for them"""
import numpy as np, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); REF = os.path.join(HERE, "..", "refs")
sys.path.insert(0, os.path.join(HERE, "..", "..", "testing_25_11_2026_5_torso", "scripts"))
import torso_load as TL
MX, RAISE, JAW_W, ARCH_W, HORN, K = -0.65, 1.0, 4.0, 3.0, 5.0, 0.97834
BONES = {"FJ3199": "Ethmoid", "FJ3200": "Frontal", "FJ2772": "Hyoid", "FJ3263": "InfConcha_L", "FJ3369": "InfConcha_R", "FJ3265": "Lacrimal_L",
         "FJ3371": "Lacrimal_R", "FJ3375": "Maxilla_R", "FJ3272": "Nasal_L", "FJ3378": "Nasal_R", "FJ3273": "Palatine_L", "FJ3379": "Palatine_R",
         "FJ3274": "Parietal_L", "FJ3380": "Parietal_R", "FJ3281": "Temporal_L", "FJ3386": "Temporal_R", "FJ3287": "Zygomatic_L", "FJ3392": "Zygomatic_R",
         "FJ3289": "Mandible", "FJ3309": "Occipital", "FJ3394": "Sphenoid", "FJ3395": "Vomer"}
FDI = {11: 1279, 12: 1280, 13: 1281, 14: 1277, 15: 1278, 16: 1276, 17: 1275, 21: 1265, 22: 1266, 23: 1267, 24: 1262, 25: 1264, 26: 1261, 27: 1263,
       31: 1258, 32: 1259, 33: 1260, 34: 1255, 35: 1257, 36: 1254, 37: 1256, 41: 1272, 42: 1273, 43: 1274, 44: 1269, 45: 1271, 46: 1268, 47: 1270}
# Wheeler totals / crown heights, true mm (textbook, tagged UNVERIFIED by a2; canines checked 26.75 / 25.46, PMC10964209)
LEN = {"U": (23.5, 22, 26.75, 22.5, 22.5, 20.5, 19), "L": (21.5, 23.5, 25.5, 22.5, 22.5, 21.5, 20)}
CROWN = {"U": (10.5, 9, 10, 8.5, 8.5, 7.5, 7), "L": (9, 9.5, 11, 8.5, 8, 7.5, 7)}


SF = os.path.join(HERE, "settle.json"); SETTLE = {int(k): v for k, v in __import__("json").load(open(SF)).items()} if os.path.exists(SF) else {}


def step(x, a, b): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def read(path):
    V, F = TL.read_obj(path); u, inv = np.unique(V.round(3), axis=0, return_inverse=True); inv = inv.ravel()
    F = [[int(inv[a]) for a in t] for t in F]; F = [f for f in F if len(set(f)) == len(f)]
    return TL.largest(u, F, .5)


def refine(V, F, n=2, alpha=.75, crease=50.0):
    """Phong-tessellated midpoint subdivision with CREASE-aware corner normals (sharp suture edges stay sharp)."""
    F = np.array([[f[0], f[i], f[i + 1]] for f in F for i in range(1, len(f) - 1)]); cc = np.cos(np.radians(crease))
    for _ in range(n):
        fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); un = fn / np.maximum(np.linalg.norm(fn, axis=1), 1e-12)[:, None]
        cv = F.ravel(); cf = np.repeat(np.arange(len(F)), 3); order = np.argsort(cv, kind="stable"); st = np.searchsorted(cv[order], np.arange(len(V) + 1)); N = np.zeros((len(cv), 3))
        for v in range(len(V)):
            c = order[st[v]:st[v + 1]]
            if len(c): f = cf[c]; N[c] = ((un[f] @ un[f].T) > cc).astype(float) @ fn[f]
        N /= np.maximum(np.linalg.norm(N, axis=1), 1e-12)[:, None]; N = N.reshape(-1, 3, 3)
        a, b = F, F[:, [1, 2, 0]]; m = (V[a] + V[b]) / 2; Na, Nb = N, N[:, [1, 2, 0]]
        pa = m - ((m - V[a]) * Na).sum(2)[..., None] * Na; pb = m - ((m - V[b]) * Nb).sum(2)[..., None] * Nb; mid = ((1 - alpha) * m + alpha * (pa + pb) / 2).reshape(-1, 3)
        E = np.sort(np.stack([a.ravel(), b.ravel()], 1), 1); u, inv = np.unique(E, axis=0, return_inverse=True); inv = inv.ravel(); cnt = np.bincount(inv)
        M = np.stack([np.bincount(inv, mid[:, k]) for k in range(3)], 1) / cnt[:, None]; e = inv.reshape(-1, 3) + len(V); ab, bc, ca = e.T
        V = np.vstack([V, M]); F = np.vstack([np.c_[F[:, 0], ab, ca], np.c_[F[:, 1], bc, ab], np.c_[F[:, 2], ca, bc], np.c_[ab, bc, ca]])
    return V, F.tolist()


def tooth_axis(fdi, V):
    """(tip, unit axis pointing to the apex, length)"""
    c = V.mean(0); a = np.linalg.svd(V - c, full_matrices=False)[2][0]; up = fdi // 10 in (1, 2); a = a if (a[2] > 0) == up else -a
    t = (V - c) @ a; return c + a * t.min(), a, np.ptp(t)


def shorten(fdi, V):
    k = "U" if fdi // 10 in (1, 2) else "L"; i = fdi % 10 - 1; p, a, L = tooth_axis(fdi, V); cr = CROWN[k][i] / K + 2.0; Lt = LEN[k][i] / K
    f = min(1.0, max(.45, (Lt - cr) / (L - cr))); t = (V - p) @ a; return V + np.outer(np.where(t > cr, (cr + (t - cr) * f) - t, 0), a), f, cr


def rot(V, deg, y0=-95.0, z0=1501.0):
    c, s = np.cos(np.radians(deg)), np.sin(np.radians(deg)); W = V.copy(); y, z = V[:, 1] - y0, V[:, 2] - z0; W[:, 1] = y0 + c * y + s * z; W[:, 2] = z0 - s * y + c * z
    return W                                                                             # + = jaw closes (front goes up)


def load_all(close=0.0):
    P = {n: read(os.path.join(REF, "bp3d4", f + ".obj")) for f, n in BONES.items()}
    P = {n: (V, F) if n in ("Ethmoid", "Vomer") else refine(V, F) for n, (V, F) in P.items()}
    V, F = P["Maxilla_R"]; W = V.copy(); W[:, 0] = 2 * MX - W[:, 0]; P["Maxilla_L"] = (W, [f[::-1] for f in F])
    V, F = P["Nasal_L"]; u = V[:, 0] - MX; V = V.copy(); V[:, 0] += (.6 + .7 * step(V[:, 2], 1518, 1526)) * step(u, 2, 6); P["Nasal_L"] = (V, F)          # reach the mirrored maxilla (fc2)
    for n, s_, r_ in (("Maxilla_L", 2.2, 8.), ("Maxilla_R", 2.2, 8.), ("Palatine_L", 1.9, 8.), ("Palatine_R", 1.9, 8.)):   # close the midline slit by a smooth stretch
        V, F = P[n]; sg = 1 if n.endswith("L") else -1; u = (V[:, 0] - MX) * sg; V = V.copy(); V[:, 0] -= sg * s_ * (1 - step(u, 0, r_)) * step(-V[:, 2], -1502 if n[0] != "N" else -9e3, -1494 if n[0] != "N" else -8e3); P[n] = (V, F)
    for n in ("Temporal", "Zygomatic"):
        for s in "LR":
            V, F = P[n + "_" + s]; sg = 1 if s == "L" else -1; u = (V[:, 0] - MX) * sg
            w = step(u, 44, 60) * step(-V[:, 2], -1524, -1512) * step(V[:, 1], -152, -138) * step(-V[:, 1], 98, 108); V = V.copy(); V[:, 0] += sg * ARCH_W * w; P[n + "_" + s] = (V, F)
    V, F = P["Mandible"]; V = V.copy(); V[:, 0] += np.sign(V[:, 0] - MX) * JAW_W * step(V[:, 1], -128, -106); P["Mandible"] = (V, F)
    V, F = P["Hyoid"]; V = V.copy(); V[:, 0] += np.sign(V[:, 0] - MX) * HORN * step(V[:, 1], -122, -94) * (np.abs(V[:, 0] - MX) > 4); P["Hyoid"] = (V, F)
    ROOT = {}
    for q, f in FDI.items():
        V, F = read(os.path.join(REF, "a3", "teeth", "FJ%d.obj" % f)); V, F = refine(V, F, 1); W, fac, cr = shorten(q, V); n = "Tooth_%d" % q; P[n] = (W, F); ROOT[n] = (V, F, cr, fac)
    low = ["Mandible"] + [n for n in P if n.startswith(("Tooth_3", "Tooth_4"))]
    for n in low: P[n] = (rot(P[n][0], close), P[n][1])
    for n in ROOT:
        V, F, cr, fac = ROOT[n]; ROOT[n] = (rot(V, close) if n in low else V, F, cr, fac)
    for q in (33, 43):                                                    # canine roots tipped 4 deg distally: they touched the lateral incisor roots (r2_fc1)
        n = "Tooth_%d" % q; V, F = P[n]; p, a, _ = tooth_axis(q, V); c = p + a * ROOT[n][2]; d = np.array((np.sign(V[:, 0].mean() - MX) * .8, .6, 0)); k = np.cross(a, d); k /= np.linalg.norm(k)
        th = np.radians(4); K_ = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]]); Rm = np.eye(3) + np.sin(th) * K_ + (1 - np.cos(th)) * K_ @ K_
        if ((V - c) @ Rm.T @ a - (V - c) @ a).mean() < 0 or (((V - c) @ Rm.T - (V - c)) @ d)[((V - c) @ a) > 5].mean() < 0: Rm = Rm.T
        P[n] = (c + (V - c) @ Rm.T, F); Vo, Fo, cr_, f_ = ROOT[n]; ROOT[n] = (c + (Vo - c) @ Rm.T, Fo, cr_, f_)
    for n in ROOT:                                                        # second molars out of crossbite, lower cheek teeth settled into contact (scripts/settle.py)
        q = int(n[6:]); sg = 1 if q // 10 in (2, 3) else -1; mv = np.array((sg * {17: 1.4, 27: 1.4, 37: -.6, 47: -.6}.get(q, 0), 0, SETTLE.get(q, 0.)))
        P[n] = (P[n][0] + mv, P[n][1]); V, F, cr, fac = ROOT[n]; ROOT[n] = (V + mv, F, cr, fac)
    up = np.array((0, 0, RAISE))
    for n in P:
        if n != "Hyoid": P[n] = (P[n][0] + up, P[n][1])
    ROOT = {n: (v[0] + up, *v[1:]) for n, v in ROOT.items()}
    return P, ROOT


if __name__ == "__main__":
    T_ = refine(np.array([[0, 0, 0], [1, 0, 0], [0, 1, 0], [0, 0, 1.]]), [[0, 2, 1], [0, 1, 3], [1, 2, 3], [0, 3, 2]], 1, crease=10)[0]; assert np.allclose(T_[4:].max(), .5)   # sharp tetra stays flat
    P, R = load_all(); assert len(P) == 51, len(P)
    for n, v in R.items(): print(n, "length %.1f -> %.1f mm true, root factor %.2f" % (tooth_axis(int(n[6:]), v[0])[2] * K, tooth_axis(int(n[6:]), P[n][0])[2] * K, v[3]))
    for n, (V, F) in P.items():
        if n[:5] != "Tooth": print(n, V.min(0).round(0), V.max(0).round(0))
