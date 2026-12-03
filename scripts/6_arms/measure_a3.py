"""Measure BP3D 4.0 arm OBJs in refs/a3: length, shells, watertight, pose, joint gaps.
usage: python -I measure_a3.py <refs/a3 dir>   (BP3D frame: mm, x = subject left +, y = anterior -, z = up)"""
import sys, os, glob, numpy as np, trimesh
from scipy.spatial import cKDTree
from scipy.spatial.distance import pdist, squareform

D = sys.argv[1]
M = {}
for f in sorted(glob.glob(os.path.join(D, '*.obj'))):
    name = os.path.basename(f).split('__')[0]
    M[name] = trimesh.load(f, force='mesh', process=True)  # process=True merges duplicate vertices

def main_shell(m):
    return max(m.split(only_watertight=False, repair=False), key=lambda s: len(s.faces))

rows = []
print('name\tverts\tfaces\tshells(faces>=20)\twatertight\twinding_ok\tvol_cm3\tmax_len_mm\tbbox_mm')
for n, m in M.items():
    parts = m.split(only_watertight=False, repair=False)
    v = m.vertices
    # max length = diameter of the vertex set (hull vertices only, cheap)
    h = m.convex_hull.vertices
    dm = squareform(pdist(h)); i, j = np.unravel_index(dm.argmax(), dm.shape)
    m.max_pts = (h[i], h[j])
    big = sum(len(p.faces) >= 20 for p in parts)
    print(f"{n}\t{len(v)}\t{len(m.faces)}\t{len(parts)} ({big})\t{m.is_watertight}\t{m.is_winding_consistent}\t"
          f"{abs(m.volume)/1000:.2f}\t{dm.max():.1f}\t{np.round(m.extents,1).tolist()}")

def axis(p):
    c = p.mean(0); w, V = np.linalg.eigh(np.cov((p - c).T)); a = V[:, -1]
    return c, a / np.linalg.norm(a)

def unit(x): return x / np.linalg.norm(x)
def ang(a, b): return np.degrees(np.arccos(np.clip(np.dot(unit(a), unit(b)), -1, 1)))

print('\n# pose')
for side, s in (('right', -1), ('left', +1)):
    H, R, U = M[f'{side}_humerus'], M[f'{side}_radius'], M[f'{side}_ulna']
    hv, rv, uv = H.vertices, R.vertices, U.vertices
    zH = hv[:, 2]; L = np.ptp(zH)
    # humeral shaft axis from the middle 60% (avoids head/condyle bias), pointing distal
    sh = hv[(zH > zH.min() + 0.2 * L) & (zH < zH.max() - 0.2 * L)]
    _, ha = axis(sh); ha = ha if ha[2] < 0 else -ha
    zU = uv[:, 2]; LU = np.ptp(zU)
    ush = uv[(zU > zU.min() + 0.2 * LU) & (zU < zU.max() - 0.2 * LU)]
    _, ua = axis(ush); ua = ua if ua[2] < 0 else -ua
    zR = rv[:, 2]; LR = np.ptp(zR)
    rsh = rv[(zR > zR.min() + 0.2 * LR) & (zR < zR.max() - 0.2 * LR)]
    _, ra = axis(rsh); ra = ra if ra[2] < 0 else -ra
    # epicondyles: extreme points along x in the distal 15% of the humerus
    dist = hv[zH < zH.min() + 0.15 * L]
    lat = dist[np.argmax(dist[:, 0] * s)]   # lateral = away from midline (right: -x)
    med = dist[np.argmin(dist[:, 0] * s)]
    ea = unit(lat - med)                     # medial -> lateral
    # elbow frame: x' = epicondylar axis orthogonalised to humeral axis, z' = -ha (proximal), y' = z' x x'
    zp = -ha; xp = unit(ea - np.dot(ea, zp) * zp); yp = np.cross(zp, xp)
    # for right side the frame is mirrored; flip so +y' is always anterior (-y world)
    if np.dot(yp, [0, -1, 0]) < 0: yp = -yp
    def in_frame(v): return np.array([np.dot(v, xp), np.dot(v, yp), np.dot(v, zp)])
    uf = in_frame(ua)
    flex = np.degrees(np.arctan2(uf[1], -uf[2]))        # sagittal: forearm swinging anterior = flexion
    valg = np.degrees(np.arctan2(uf[0], -uf[2]))        # coronal: forearm distal end lateral = valgus (carrying)
    print(f"{side}: humerus-ulna 3D angle {ang(ha, ua):.1f}, flexion {flex:.1f}, coronal (valgus +) {valg:.1f}, "
          f"humerus-radius 3D {ang(ha, ra):.1f}; humeral axis tilt from vertical {ang(ha,[0,0,-1]):.1f}, "
          f"axis {np.round(ha,3).tolist()}")
    # forearm rotation: distal ulna centre -> distal radius centre, projected perpendicular to ulna axis,
    # measured from the lateral epicondylar direction, positive toward anterior (= pronation)
    ud = uv[zU < zU.min() + 0.06 * LU].mean(0); rd = rv[zR < zR.min() + 0.06 * LR].mean(0)
    up = uv[zU > zU.max() - 0.10 * LU].mean(0); rp = rv[zR > zR.max() - 0.08 * LR].mean(0)
    def perp(v, a): return v - np.dot(v, a) * a
    d = perp(rd - ud, ua); ref = perp(xp, ua); ant = perp(yp, ua)
    rot = np.degrees(np.arctan2(np.dot(unit(d), unit(ant)), np.dot(unit(d), unit(ref))))
    pr = perp(rp - up, ua)
    rotp = np.degrees(np.arctan2(np.dot(unit(pr), unit(ant)), np.dot(unit(pr), unit(ref))))
    print(f"   distal U->R direction {rot:.1f} deg from lateral toward anterior (0 = supinated, +90 = neutral, "
          f"~+180 = pronated); proximal U->R {rotp:.1f}; twist distal-proximal {rot-rotp:.1f}; "
          f"distal U-R centre distance {np.linalg.norm(rd-ud):.1f} mm, proximal {np.linalg.norm(rp-up):.1f}")
    print(f"   epicondyles med {np.round(med,1).tolist()} lat {np.round(lat,1).tolist()} width {np.linalg.norm(lat-med):.1f};"
          f" epicondylar axis vs world x {ang(ea, [s,0,0]):.1f}")
    # palm direction proxy: anterior (volar) surface normal at the distal radius ~ the frame anterior rotated by rot

def samples(m, n=60000, seed=0):
    p, fi = trimesh.sample.sample_surface_even(m, n, seed=seed) if False else trimesh.sample.sample_surface(m, n, seed=seed)
    return np.vstack([p, m.vertices])

print('\n# gaps (min surface distance; negative = overlap depth estimate)')
pairs = [('humerus', 'scapula'), ('humerus', 'ulna'), ('humerus', 'radius'), ('radius', 'ulna'),
         ('radius', 'scaphoid'), ('radius', 'lunate'), ('ulna', 'lunate'), ('scaphoid', 'lunate')]
S = {n: samples(m) for n, m in M.items()}
for side in ('right', 'left'):
    for a, b in pairs:
        A, B = M[f'{side}_{a}'], M[f'{side}_{b}']
        pa, pb = S[f'{side}_{a}'], S[f'{side}_{b}']
        d, k = cKDTree(pb).query(pa)
        i = d.argmin()
        # overlap: points of A inside B (only meaningful when B is watertight)
        near = np.where(d < 3)[0][:3000]   # ponytail: cap ray tests, enough to detect overlap
        ins = B.contains(pa[near]) if B.is_watertight and len(near) else np.zeros(0, bool)
        n_in = int(ins.sum()) if B.is_watertight else -1
        depth = d[near][ins].max() if n_in > 0 else 0.0
        print(f"{side} {a}-{b}: min {d.min():.2f} mm at {np.round(pa[i],1).tolist()}; "
              f"pts<1mm {int((d<1).sum())}; A-pts inside B {n_in} (max depth ~{depth:.2f} mm)")
