"""Measure BP3D 4.0 arm OBJs: frame, lengths, elbow/forearm posture, humeral head-glenoid gap."""
import sys, numpy as np
from scipy.spatial import cKDTree
from scipy.optimize import least_squares
D = sys.argv[1]

def load(fid):
    V, F = [], []
    for l in open(f"{D}/FJ{fid}.obj"):
        if l.startswith('v '): V.append([float(x) for x in l.split()[1:4]])
        elif l.startswith('f '): F.append([int(x.split('/')[0]) - 1 for x in l.split()[1:4]])
    return np.array(V), np.array(F)

def mesh_stats(V, F):
    a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
    vol = np.einsum('ij,ij->i', a, np.cross(b, c)).sum() / 6
    e = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), axis=1)
    _, cnt = np.unique(e, axis=0, return_counts=True)
    return vol / 1000, int((cnt != 2).sum())

def axis(V):
    c = V.mean(0); u = np.linalg.svd(V - c)[2][0]
    return c, u if u[2] > 0 else -u   # point proximal (+Z)

def fit_sphere(P):
    r = least_squares(lambda p: np.linalg.norm(P - p[:3], axis=1) - p[3],
                      np.r_[P.mean(0), 20]).x
    return r[:3], r[3], np.std(np.linalg.norm(P - r[:3], axis=1) - r[3])

def ang(a, b): return np.degrees(np.arccos(np.clip(np.dot(a, b) / np.linalg.norm(a) / np.linalg.norm(b), -1, 1)))

ids = {'R': dict(hum=3368, rad=3349, uln=3391, scap=3384), 'L': dict(hum=3262, rad=3277, uln=3286, scap=3279)}
for side, d in ids.items():
    M = {k: load(v) for k, v in d.items()}
    print(f"\n===== {side} =====")
    for k, (V, F) in M.items():
        vol, bad = mesh_stats(V, F)
        print(f"{k}: nv={len(V)} bbox={V.min(0).round(1)}..{V.max(0).round(1)} vol={vol:.1f}cm3 nonmanifold_edges={bad}")
    H, R, U, S = (M[k][0] for k in ('hum', 'rad', 'uln', 'scap'))
    lat = np.array([-1 if side == 'R' else 1, 0, 0])   # lateral direction
    # lengths along own long axis (max extent)
    for k, V in (('hum', H), ('rad', R), ('uln', U)):
        c, u = axis(V); t = (V - c) @ u
        print(f"{k}: max length along PCA axis = {t.max() - t.min():.1f} mm; axis={u.round(3)}; tilt from Z={ang(u, [0, 0, 1]):.1f}")
    # humeral head sphere: top 12% of humerus, points on medial-superior side
    ch, uh = axis(H); t = (H - ch) @ uh
    top = H[t > t.max() - 0.13 * (t.max() - t.min())]
    # head = points facing medially relative to shaft axis (exclude greater tubercle)
    rel = top - ch; med = (rel @ -lat) - (rel @ uh) * (uh @ -lat)
    cand = top[med > np.percentile(med, 40)]
    hc, hr, hres = fit_sphere(cand)
    print(f"humeral head sphere: centre={hc.round(1)} r={hr:.1f} mm (rms {hres:.2f}) from {len(cand)} pts")
    # distance humerus <-> scapula
    dd, ii = cKDTree(S).query(H); j = dd.argmin()
    print(f"min humerus-scapula vertex distance = {dd.min():.1f} mm (hum pt {H[j].round(1)}, scap pt {S[ii[j]].round(1)})")
    # glenoid: scapula vertices within 15 mm of head sphere surface, facing head
    ds = np.linalg.norm(S - hc, axis=1) - hr
    g = S[ds < 12]
    print(f"scapula pts within 12mm of head sphere: {len(g)}; min surface gap head-sphere->scapula = {ds.min():.1f} mm")
    if len(g) > 10:
        gc = g.mean(0); gn = np.linalg.svd(g - gc)[2][2]
        if gn @ (hc - gc) < 0: gn = -gn
        off = hc - gc
        print(f"glenoid patch centre={gc.round(1)} normal={gn.round(2)}; head centre offset from glenoid centre: {np.linalg.norm(off):.1f} mm,"
              f" along normal {off @ gn:.1f}, sup(+Z) {off[2]:.1f}, ant(-Y) {-off[1]:.1f}")
    # elbow: shaft axes (middle 60%) for flexion/carrying angle
    def shaft(V):
        c, u = axis(V); t = (V - c) @ u; lo, hi = t.min(), t.max()
        m = (t > lo + .2 * (hi - lo)) & (t < hi - .2 * (hi - lo)); return axis(V[m])[1]
    uH, uU, uR = shaft(H), shaft(U), shaft(R)
    print(f"humerus-ulna angle (3D) = {ang(uH, uU):.1f} deg (0 = straight)")
    # carrying angle: project on coronal (XZ) plane; lateral deviation of forearm
    pH, pU = uH * [1, 0, 1], uU * [1, 0, 1]
    ca = ang(pH, pU); sgn = np.sign((pH - pU) @ lat)  # forearm (pointing down = -uU) going lateral?
    fore_down = -uU; s = np.sign(fore_down @ lat - (-uH) @ lat)
    print(f"coronal-plane angle humerus vs ulna = {ca:.1f} deg, forearm deviates {'laterally (valgus)' if s > 0 else 'medially (varus)'}")
    print(f"sagittal-plane angle (flexion) = {ang(uH * [0, 1, 1], uU * [0, 1, 1]):.1f} deg; forearm distal end goes {'anterior' if fore_down[1] < (-uH)[1] else 'posterior'}")
    # forearm rotation: radius vs ulna at proximal and distal 10%
    def ends(V, u):
        t = V @ u; lo, hi = t.min(), t.max()
        return V[t > hi - .1 * (hi - lo)].mean(0), V[t < lo + .1 * (hi - lo)].mean(0)
    Rp, Rd = ends(R, uU); Up, Ud = ends(U, uU)
    vp, vd = Rp - Up, Rd - Ud
    vp -= (vp @ uU) * uU; vd -= (vd @ uU) * uU
    print(f"ulna->radius vector proximal={vp.round(1)} distal={vd.round(1)}; twist between = {ang(vp, vd):.1f} deg")
    print(f"distal radius is {'LATERAL' if (Rd - Ud) @ lat > 0 else 'MEDIAL'} to distal ulna ({(Rd - Ud) @ lat:.1f} mm lateral, {-(Rd - Ud)[1]:.1f} mm anterior)")
    # radial styloid vs ulnar head z (ulnar variance proxy): lowest Z of each
    print(f"distal tip Z: radius {R[:, 2].min():.1f}, ulna {U[:, 2].min():.1f}; proximal top Z: radius {R[:, 2].max():.1f}, ulna {U[:, 2].max():.1f}, humerus low {H[:, 2].min():.1f}")
    # radius-ulna and humerus-forearm gaps
    for a, b, n in ((R, U, 'radius-ulna'), (H, U, 'humerus-ulna'), (H, R, 'humerus-radius')):
        print(f"min vertex gap {n} = {cKDTree(b).query(a)[0].min():.1f} mm")
    # distal humerus articular (epicondylar) width along X
    low = H[H[:, 2] < H[:, 2].min() + 40]
    print(f"distal humerus width (X extent, lowest 40mm) = {np.ptp(low[:, 0]):.1f} mm")
