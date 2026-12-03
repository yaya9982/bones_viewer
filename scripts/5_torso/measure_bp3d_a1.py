"""Measure BP3D Rib_cage / Cervical / Clavicle / Sternum STLs (mm, z up, -y anterior).
usage: python -I measure_bp3d_a1.py <stl_dir>"""
import sys, os, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from stl_shells_a1 import load, shells

def sample(tris, density=4.0, seed=0):
    """Area-weighted surface samples (~density pts/mm^2) plus the vertices."""
    a = 0.5 * np.linalg.norm(np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0]), axis=1)
    n = np.random.default_rng(seed).poisson(a * density)
    t = np.repeat(tris, n, axis=0); r = np.random.default_rng(seed + 1).random((len(t), 2))
    r[r.sum(1) > 1] = 1 - r[r.sum(1) > 1]
    p = t[:, 0] + r[:, :1] * (t[:, 1] - t[:, 0]) + r[:, 1:] * (t[:, 2] - t[:, 0])
    return np.vstack([p, tris.reshape(-1, 3)])

def split(path, min_tris=300):
    t = load(path); r = shells(t); out = []
    for k in np.unique(r):
        s = t[r == k]
        if len(s) >= min_tris: out.append(sample(s))
    return out

def _slab_body(p):
    sl = p[np.abs(p[:, 0] - np.median(p[:, 0])) < 2.5]
    ys = np.sort(sl[:, 1]); gaps = np.diff(ys)
    i = np.argmax(gaps > 3.0) if (gaps > 3.0).any() else len(ys) - 1
    return sl[sl[:, 1] <= ys[i]], ys[0], ys[i]

def rot_x(p, deg, c):
    a = np.radians(deg); R = np.array([[1, 0, 0], [0, np.cos(a), -np.sin(a)], [0, np.sin(a), np.cos(a)]])
    return (p - c) @ R.T

def body_metrics(p, tilt):
    """tilt = sagittal angle (deg) of local long axis from +z, positive = top leaning toward -y (anterior)."""
    b0, _, _ = _slab_body(p); c = b0.mean(0)
    q = rot_x(p, -tilt, c)  # rotate so local axis ~ +z
    body, y0, y1 = _slab_body(q)
    ant = body[body[:, 1] < y0 + 4]; post = body[body[:, 1] > y1 - 4]
    midb = body[(body[:, 1] > y0 + (y1 - y0) / 3) & (body[:, 1] < y1 - (y1 - y0) / 3)]
    zmid = (midb[:, 2].max() + midb[:, 2].min()) / 2
    band = q[(np.abs(q[:, 2] - zmid) < 2) & (q[:, 1] < y0 + 0.66 * (y1 - y0))]
    up = np.degrees(np.arctan2(post[:, 2].max() - ant[:, 2].max(), y1 - y0)) + tilt
    lo = np.degrees(np.arctan2(post[:, 2].min() - ant[:, 2].min(), y1 - y0)) + tilt
    return dict(depth=y1 - y0, width=np.ptp(band[:, 0]), VBHa=np.ptp(ant[:, 2]), VBHp=np.ptp(post[:, 2]),
                VBHm=np.ptp(midb[:, 2]), c=c, up=up, lo=lo, zmid=c[2])

def centroid(p):
    return _slab_body(p)[0].mean(0)

def disc_gap(pu, pl):
    """Mid-body gap between upper vertebra's inferior and lower's superior endplate, along local axis."""
    cu, cl = centroid(pu), centroid(pl); ax = (cu - cl) / np.linalg.norm(cu - cl)
    tilt = np.degrees(np.arctan2(-ax[1], ax[2]))
    U = rot_x(pu, -tilt, cl); L = rot_x(pl, -tilt, cl)
    bu, y0u, y1u = _slab_body(U); bl, y0l, y1l = _slab_body(L)
    lo_, hi_ = max(y0u, y0l), min(y1u, y1l); w = (hi_ - lo_) / 3
    mu = bu[(bu[:, 1] > lo_ + w) & (bu[:, 1] < hi_ - w)]; ml = bl[(bl[:, 1] > lo_ + w) & (bl[:, 1] < hi_ - w)]
    return mu[:, 2].min() - ml[:, 2].max()

def arc_length(p, cy):
    ang = np.arctan2(p[:, 1] - cy, np.abs(p[:, 0]))
    bins = np.arange(ang.min(), ang.max() + 0.05, 0.05)
    c = [p[(ang >= a) & (ang < a + 0.05)].mean(0) for a in bins if ((ang >= a) & (ang < a + 0.05)).sum() > 5]
    c = np.array(c)
    c = np.vstack([c[:1], (c[:-2] + c[1:-1] + c[2:]) / 3, c[-1:]])  # light smoothing
    return np.linalg.norm(np.diff(c, axis=0), axis=1).sum(), c

def arc_plane(p):
    c = p.mean(0); u, sv, vt = np.linalg.svd(p - c, full_matrices=False)
    q = (p - c) @ vt[:2].T; ang = np.unwrap(np.arctan2(q[:, 1], q[:, 0]))
    # rotate so the gap of the C-shape sits at +-pi
    h = np.histogram(np.mod(ang, 2 * np.pi), 72, (0, 2 * np.pi))[0]; g = (np.argmin(h) + 0.5) * 2 * np.pi / 72
    ang = np.mod(ang - g, 2 * np.pi); bins = np.arange(0, 2 * np.pi, 0.05)
    cc = np.array([p[(ang >= a) & (ang < a + 0.05)].mean(0) for a in bins if ((ang >= a) & (ang < a + 0.05)).sum() > 5])
    cc = np.vstack([cc[:1], (cc[:-2] + cc[1:-1] + cc[2:]) / 3, cc[-1:]])
    return np.linalg.norm(np.diff(cc, axis=0), axis=1).sum()

def main(d):
    rc = split(os.path.join(d, 'BodyParts3D_Rib_cage.stl'))
    cart_c = [s.mean(0) for s in split(os.path.join(d, 'BodyParts3D_Costal_cartilage.stl'))]
    mid = [s for s in rc if abs(s[:, 0].mean()) < 5]
    verts = sorted([s for s in mid if s[:, 1].mean() > -80], key=lambda s: -s[:, 2].mean())
    stern = sorted([s for s in mid if s[:, 1].mean() < -120], key=lambda s: -s[:, 2].mean())
    lat = [s for s in rc if abs(s[:, 0].mean()) >= 5]
    is_cart = lambda s: min(np.linalg.norm(s.mean(0) - c) for c in cart_c) < 2.0
    ribs = [s for s in lat if not is_cart(s)]
    print(f"shells>=300 tris: total {len(rc)}, vertebrae {len(verts)}, sternum parts {len(stern)}, ribs {len(ribs)}, cartilages {len(lat)-len(ribs)}")
    cv = sorted(split(os.path.join(d, 'BodyParts3D_Cervical_vertebrae.stl')), key=lambda s: -s[:, 2].mean())
    print("\n# Vertebral bodies (BP3D, single male, mm)\nlevel depth width VBHa VBHp  disc_below(mid)  sup_endplate_deg")
    allv = [('C%d' % (i + 1), s) for i, s in enumerate(cv)] + [('T%d' % (i + 1), s) for i, s in enumerate(verts)]
    allv = [(n, s) for n, s in allv if n != 'C1']; names = [n for n, _ in allv]; P = dict(allv)
    cen = [centroid(s) for _, s in allv]; m = {}
    for i, n in enumerate(names):
        a, b = cen[max(i - 1, 0)], cen[min(i + 1, len(cen) - 1)]; ax = a - b
        m[n] = body_metrics(P[n], np.degrees(np.arctan2(-ax[1], ax[2])))
    print("level depth width VBHa VBHm VBHp  disc_below(mid)  sup_ep_deg inf_ep_deg")
    for a, b in zip(names, names[1:] + [None]):
        r = m[a]; disc = disc_gap(P[a], P[b]) if b else np.nan
        print(f"{a:4s} {r['depth']:5.1f} {r['width']:5.1f} {r['VBHa']:5.1f} {r['VBHm']:5.1f} {r['VBHp']:5.1f}   {disc:5.1f}   {r['up']:6.1f} {r['lo']:6.1f}")
    print(f"\nKyphosis T1 sup - T12 inf endplate: {m['T1']['up'] - m['T12']['lo']:.1f} deg;  T4 sup - T12 inf: {m['T4']['up'] - m['T12']['lo']:.1f}")
    print(f"Lordosis C2 inf - C7 inf endplate: {m['C2']['lo'] - m['C7']['lo']:.1f} deg;  C3 sup - C7 inf: {m['C3']['up'] - m['C7']['lo']:.1f}  (sign: + = kyphotic in this convention, - = lordotic)")
    # ribs per side
    print("\n# Ribs (BP3D): side, level, arc length (centroid path), head->anterior-end angle below transverse plane")
    cy = np.mean([s[:, 1].mean() for s in ribs])
    for side in (1, -1):
        rs = sorted([s for s in ribs if np.sign(s[:, 0].mean()) == side], key=lambda s: -s[:, 2].max())
        for i, s in enumerate(rs):
            L, c = arc_length(s, cy); end, head = c[0], c[-1]  # c[0] = anterior end
            hz = np.hypot(*(end[:2] - head[:2])); ang = np.degrees(np.arctan2(head[2] - end[2], hz))  # + = anterior end lower
            print(f"  {'+x' if side > 0 else '-x'} rib{i+1:2d}  arc {L:6.1f} (own-plane {arc_plane(s):6.1f})  chord {np.linalg.norm(end-head):6.1f}  angle {ang:5.1f}  head z {head[2]:.0f} end z {end[2]:.0f}")
    # cage width/depth at vertebral mid-body levels
    print("\n# Cage at T-level mid-body z (+-3 mm): ext width (ribs+cart), AP from vertebral body anterior to most anterior bone/cartilage, full AP")
    cage = np.vstack(lat + stern); allp = np.vstack(rc)
    for n in ['T1', 'T2', 'T4', 'T6', 'T8', 'T10', 'T12']:
        z = m[n]['zmid']; s = cage[np.abs(cage[:, 2] - z) < 3]; a = allp[np.abs(allp[:, 2] - z) < 3]
        vb = verts[int(n[1:]) - 1]; vy0 = vb[:, 1].min()
        print(f"  {n:4s} z={z:7.1f} width {np.ptp(s[:,0], ) if len(s) else np.nan:6.1f}  AP(VBant->front) {vy0 - s[:,1].min():6.1f}  AP(total) {np.ptp(a[:,1], ):6.1f}")
    # sternum
    print("\n# Sternum parts (top->bottom): length along principal axis, width, thickness")
    axes = []
    for s in stern:
        c = s - s.mean(0); u, sv, vt = np.linalg.svd(c, full_matrices=False); pr = c @ vt.T
        axes.append(vt[0] * np.sign(vt[0][2]))
        print(f"  len {np.ptp(pr[:,0], ):6.1f}  w {np.ptp(pr[:,1], ):5.1f}  t {np.ptp(pr[:,2], ):5.1f}  z {s[:,2].mean():.0f}  axis {np.round(vt[0],3)}")
    if len(axes) >= 2:
        print(f"  manubrium-body axis angle: {np.degrees(np.arccos(abs(axes[0] @ axes[1]))):.1f} deg -> sternal angle ~ {180-np.degrees(np.arccos(abs(axes[0] @ axes[1]))):.1f}")
        print(f"  body axis tilt from vertical: {np.degrees(np.arccos(abs(axes[1][2]))):.1f} deg")
    cl = split(os.path.join(d, 'BodyParts3D_Clavicle.stl'))
    for s in cl:
        q = s[::15]; D = np.linalg.norm(q[:, None, :] - q[None, :, :], axis=2); i, j = np.unravel_index(D.argmax(), D.shape)
        print(f"# Clavicle x={s[:,0].mean():.0f}: max length {D.max():.1f} mm")
    sc = os.path.join(d, 'BodyParts3D_Scapula.stl')
    if os.path.exists(sc):
        for s in split(sc):
            zt, zb = s[:, 2].max(), s[:, 2].min()
            print(f"# Scapula x={s[:,0].mean():.0f}: z top {zt:.0f} bottom {zb:.0f} (height z-extent {zt-zb:.1f}); bbox {np.round(np.ptp(s, 0),1)}")
            lv = lambda z: min(m.items(), key=lambda kv: abs(kv[1]['zmid'] - z))[0]
            print(f"   superior angle ~ level {lv(zt)}, inferior angle ~ level {lv(zb)}")

if __name__ == '__main__':
    main(sys.argv[1])
