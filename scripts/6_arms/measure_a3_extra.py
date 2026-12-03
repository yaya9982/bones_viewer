"""Extra checks on refs/a3: open edges, L/R mirror test, signed joint gaps over the facing patch, forearm-axis angles.
usage: python -I measure_a3_extra.py <refs/a3 dir>"""
import sys, os, glob, numpy as np, trimesh
from scipy.spatial import cKDTree

D = sys.argv[1]
M = {os.path.basename(f).split('__')[0]: trimesh.load(f, force='mesh', process=True)
     for f in sorted(glob.glob(os.path.join(D, '*.obj')))}

print('# open edges (edges used by 1 face) / non-manifold (>2 faces), whole mesh and largest shell')
for n, m in M.items():
    e = np.sort(m.edges, axis=1); _, c = np.unique(e, axis=0, return_counts=True)
    big = max(m.split(only_watertight=False, repair=False), key=lambda s: len(s.faces))
    eb = np.sort(big.edges, axis=1); _, cb = np.unique(eb, axis=0, return_counts=True)
    print(f"{n}: open {int((c==1).sum())}, nonmanifold {int((c>2).sum())}; largest shell {len(big.faces)}/{len(m.faces)} faces, "
          f"open {int((cb==1).sum())}, watertight {big.is_watertight}, vol {big.volume/1000:.2f} cm3")

print('\n# is left an exact mirror of right? (left verts vs right verts with x -> -x)')
for b in ('humerus', 'radius', 'ulna', 'scapula', 'scaphoid', 'lunate'):
    L, R = M[f'left_{b}'].vertices, M[f'right_{b}'].vertices * [-1, 1, 1]
    d, _ = cKDTree(R).query(L)
    print(f"{b}: nverts L {len(L)} R {len(R)}; L->mirrored R distance median {np.median(d):.2f} max {d.max():.2f} mm")

def samp(m, n=80000):
    p, fi = trimesh.sample.sample_surface(m, n, seed=1)
    return p

print('\n# joint gaps over the facing patch (A samples within 6 mm of B); signed by B face normal (neg = inside B)')
pairs = [('humerus', 'scapula'), ('humerus', 'ulna'), ('humerus', 'radius'), ('radius', 'ulna'),
         ('radius', 'scaphoid'), ('radius', 'lunate')]
for side in ('right', 'left'):
    for a, b in pairs:
        A, B = M[f'{side}_{a}'], M[f'{side}_{b}']
        pa = samp(A)
        pb, fb = trimesh.sample.sample_surface(B, 300000, seed=2)   # ponytail: nearest dense sample ~ closest point (no rtree)
        d, k = cKDTree(pb).query(pa)
        near, dist, k = pa[d < 6], d[d < 6], k[d < 6]
        if len(near) == 0: print(f"{side} {a}-{b}: nothing within 6 mm"); continue
        sgn = np.sign(np.einsum('ij,ij->i', near - pb[k], B.face_normals[fb[k]]))
        s = dist * sgn
        print(f"{side} {a}-{b}: n={len(near)} signed min {s.min():.2f} p5 {np.percentile(s,5):.2f} median {np.median(s):.2f} mm; "
              f"inside-B pts {int((s<0).sum())}; patch centre {np.round(near.mean(0),1).tolist()}")

print('\n# forearm axis (elbow centre -> wrist centre) in the humeral frame')
def unit(x): return x / np.linalg.norm(x)
for side, s in (('right', -1), ('left', 1)):
    hv, rv, uv = (M[f'{side}_{k}'].vertices for k in ('humerus', 'radius', 'ulna'))
    z = hv[:, 2]; L = np.ptp(z)
    sh = hv[(z > z.min() + .2 * L) & (z < z.max() - .2 * L)]
    w, V = np.linalg.eigh(np.cov((sh - sh.mean(0)).T)); ha = V[:, -1] * (-1 if V[2, -1] > 0 else 1)
    dist = hv[z < z.min() + .15 * L]
    lat, med = dist[np.argmax(dist[:, 0] * s)], dist[np.argmin(dist[:, 0] * s)]
    zp = -ha; xp = unit((lat - med) - np.dot(lat - med, zp) * zp); yp = np.cross(zp, xp)
    if yp[1] > 0: yp = -yp                      # +y' = anterior (world -y)
    elbow = dist[(dist[:, 2] < z.min() + 25)].mean(0)   # condylar block centroid ~ elbow centre
    wrist = (rv[rv[:, 2] < rv[:, 2].min() + 12].mean(0) + uv[uv[:, 2] < uv[:, 2].min() + 12].mean(0)) / 2
    f = unit(wrist - elbow); fl = [np.dot(f, xp), np.dot(f, yp), np.dot(f, zp)]
    print(f"{side}: flexion {np.degrees(np.arctan2(fl[1], -fl[2])):.1f}, coronal valgus+ {np.degrees(np.arctan2(fl[0], -fl[2])):.1f}; "
          f"humerus abduction (distal lateral) {np.degrees(np.arctan2(ha[0]*s, -ha[2])):.1f}, "
          f"sagittal (distal posterior = extension) {np.degrees(np.arctan2(ha[1], -ha[2])):.1f}; "
          f"epicondyle axis rotation about z (lat posterior +) {np.degrees(np.arctan2((lat-med)[1], abs((lat-med)[0]))):.1f}")
    # radial head height vs ulna and radial length along forearm axis
    r_top, u_top = rv[:, 2].max(), uv[:, 2].max()
    pu, pr = uv @ f, rv @ f
    ud = uv[pu > pu.max() - 15]                                  # distal ulna (head)
    dn, _ = cKDTree(ud).query(rv); corner = rv[(dn < 10) & (pr > pr.max() - 15)]
    print(f"   radial styloid beyond ulnar head {pr.max() - pu.max():.1f} mm; ulnar variance proxy (ulnar head - radial ulnar corner) "
          f"{pu.max() - (corner @ f).max():.1f} mm (+ = ulna-positive); n corner pts {len(corner)}")
