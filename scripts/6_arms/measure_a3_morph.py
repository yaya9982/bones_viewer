"""Donor morphology from refs/a3: humeral head sphere, retroversion, radial bow, brachial index.
usage: python -I measure_a3_morph.py <refs/a3 dir>"""
import sys, os, glob, numpy as np, trimesh
from scipy.spatial import cKDTree

D = sys.argv[1]
M = {os.path.basename(f).split('__')[0]: trimesh.load(f, force='mesh', process=True)
     for f in sorted(glob.glob(os.path.join(D, '*.obj')))}
def unit(x): return x / np.linalg.norm(x)

def fit_sphere(p):
    A = np.c_[2 * p, np.ones(len(p))]; b = (p ** 2).sum(1)
    x = np.linalg.lstsq(A, b, rcond=None)[0]; c = x[:3]
    return c, np.sqrt(x[3] + c @ c)

def shaft_axis(v, lo=.2, hi=.8):
    z = v[:, 2]; L = np.ptp(z); s = v[(z > z.min() + lo * L) & (z < z.min() + hi * L)]
    w, V = np.linalg.eigh(np.cov((s - s.mean(0)).T)); a = V[:, -1]
    return unit(a if a[2] > 0 else -a)          # pointing proximal

for side, s in (('right', -1), ('left', 1)):
    H, S = M[f'{side}_humerus'], M[f'{side}_scapula']
    hv = H.vertices; za = shaft_axis(hv)
    # articular head = humerus surface within 8 mm of the scapula plus its neighbourhood, then iterate a sphere fit
    hp, _ = trimesh.sample.sample_surface(H, 60000, seed=3)
    d, _ = cKDTree(S.vertices).query(hp)
    seed_pts = hp[d < 8]
    c, r = fit_sphere(seed_pts)
    for _ in range(10):  # grow to all head points lying on the sphere and on the glenoid-facing side
        # all near-sphere points in the proximal humerus (articular cap); tuberosities sit off the sphere
        sel = hp[(np.abs(np.linalg.norm(hp - c, axis=1) - r) < 1.0) & (((hp - c) @ za) > -0.5 * r)]
        g = unit(sel.mean(0) - c)
        sel = sel[((sel - c) @ g) > 0]
        c, r = fit_sphere(sel)
    res = np.abs(np.linalg.norm(sel - c, axis=1) - r)
    head_axis = unit(sel.mean(0) - c)                # centre -> articular surface centroid
    dist = hv[hv[:, 2] < hv[:, 2].min() + .15 * np.ptp(hv[:, 2])]
    lat, med = dist[np.argmax(dist[:, 0] * s)], dist[np.argmin(dist[:, 0] * s)]
    def proj(v): return unit(v - (v @ za) * za)
    ha_p, em_p = proj(head_axis), proj(med - lat)    # both pointing medial
    ret = np.degrees(np.arccos(np.clip(ha_p @ em_p, -1, 1)))
    post = np.sign((np.cross(em_p, ha_p) @ za) * s * -1)   # sign check below via world y
    post = 1 if ha_p[1] > em_p[1] else -1             # head axis more posterior (+y world) than epicondylar = retroversion
    incl = 180 - np.degrees(np.arccos(np.clip(head_axis @ -za, -1, 1)))  # neck-shaft angle
    print(f"   head axis vs proximal shaft axis {np.degrees(np.arccos(head_axis @ za)):.1f}; cap centroid {np.round(sel.mean(0),1).tolist()}")
    print(f"{side} humeral head: sphere radius {r:.1f} mm (diam {2*r:.1f}), n={len(sel)}, rms residual {np.sqrt((res**2).mean()):.2f} mm; "
          f"retroversion vs transepicondylar {post*ret:.1f} deg (+ = retro); neck-shaft angle {180-incl:.1f} deg; "
          f"humeral max length {np.ptp(hv @ za):.1f} along shaft axis")

    # radial bow in the coronal plane of the forearm (donor is ~supinated, so coronal ~ plane of radius & ulna)
    R, U = M[f'{side}_radius'].vertices, M[f'{side}_ulna'].vertices
    L_len = np.ptp(R @ shaft_axis(R, .05, .95))
    R = trimesh.sample.sample_surface_even(M[f'{side}_radius'], 40000, seed=4)[0]  # even samples: vertex density is uneven
    ra = shaft_axis(R, .05, .95); t = R @ ra; L = np.ptp(t)
    uc = U.mean(0); lat_dir = unit((R.mean(0) - uc) - ((R.mean(0) - uc) @ ra) * ra)   # radial (lateral) direction
    # centreline by slicing
    ks = np.linspace(t.min() + .15 * L, t.max() - .12 * L, 60)  ; cl = []  # shaft only: skip head/neck and distal flare
    for k in ks:
        sl = R[np.abs(t - k) < L / 60]
        if len(sl) >= 3: cl.append((k, sl.mean(0)))
    k, P = np.array([a for a, _ in cl]), np.array([b for _, b in cl])
    a0, a1 = P[0], P[-1]; ch = unit(a1 - a0)
    off = (P - a0) - np.outer((P - a0) @ ch, ch); bow = off @ lat_dir
    mag = np.linalg.norm(off, axis=1); i = np.argmax(mag); frac = (t.max() - k[i]) / L      # from proximal
    print(f"   radius 3D centreline bow {mag[i]:.1f} mm at {100*frac:.0f}%; bow direction vs radial(lateral) dir {np.degrees(np.arccos(np.clip(unit(off[i]) @ lat_dir,-1,1))):.0f} deg")
    print(f"   radius: length {L_len:.1f} mm along axis; centreline bow {bow[i]:.1f} mm (lateral +) at {100*frac:.0f}% from proximal (chord 12-85% of length)")
    print(f"   brachial index (max length radius / humerus) {100*L_len/np.ptp(hv @ za):.1f}")
