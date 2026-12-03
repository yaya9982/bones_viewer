"""Bone-building helpers on top of sdf_lib (mm units). Each bone gets its own small grid."""
import numpy as np, math, sys, importlib
sys.path.insert(0, __file__.rsplit("\\", 1)[0].rsplit("/", 1)[0])
import sdf_lib as S; importlib.reload(S)


def frame(axis, up_hint=(0, 0, 1)):
    a = np.array(axis, np.float64); a /= np.linalg.norm(a)
    u = np.array(up_hint, np.float64); u -= a * a.dot(u)
    if np.linalg.norm(u) < 1e-6:
        u = np.array((1, 0, 0), np.float64) - a * a[0]
    u /= np.linalg.norm(u)
    s = np.cross(a, u)
    return np.stack([s, u, a], axis=1).astype(np.float32)   # columns: side, up(dorsal), axis


class Local:
    pass


def to_local(g, c, R):
    px, py, pz = g.X - c[0], g.Y - c[1], g.Z - c[2]
    l = Local()
    l.X = R[0, 0]*px + R[1, 0]*py + R[2, 0]*pz
    l.Y = R[0, 1]*px + R[1, 1]*py + R[2, 1]*pz
    l.Z = R[0, 2]*px + R[1, 2]*py + R[2, 2]*pz
    return l


def ell(g, c, r, R=None):
    if R is None:
        return S.ellipsoid(g, c, r)
    return S.ellipsoid(to_local(g, c, R), (0, 0, 0), r)


def grid_for(points, pad, h):
    P = np.array(points, np.float64)
    return S.Grid(P.min(0) - pad, P.max(0) + pad, h)


def long_bone(p0, p1, base, shaft, head, kind="phalanx", up=(0, 0, 1), h=0.3, extra=None,
              bow_deg=0.0, head_tilt_deg=0.0, twist_deg=0.0, ulnar=(1, 0, 0), styloid=False, foramen=None):
    """p0 = proximal joint centre, p1 = distal joint centre.
    base/head = (half side-width, half dorsal-palmar height); shaft = (side, dp) at midshaft.
    kind: 'metacarpal' (round head), 'phalanx' (bicondylar trochlea), 'distal' (tuft)."""
    p0 = np.array(p0, np.float32); p1 = np.array(p1, np.float32)
    L = float(np.linalg.norm(p1 - p0)); R = frame(p1 - p0, up)
    a, u, s = R[:, 2], R[:, 1], R[:, 0]
    g = grid_for([p0, p1], max(base + head) + 4, h)
    at = lambda t: p0 + (p1 - p0) * t
    # dorsal bow (apex mid-shaft): sagitta of two half-chords bent by bow_deg (Bhandari 2017 / Rivlin 2015)
    sag = (L / 2) * math.tan(math.radians(bow_deg) / 2)
    bow = lambda t: u * sag * math.sin(math.pi * float(t))
    # axial torsion (Drapeau 2015): + = palmar face of the head turns ulnar; pick the sign in this frame
    def rot_about_a(v, ang):
        return v*math.cos(ang) + np.cross(a, v)*math.sin(ang) + a*np.dot(a, v)*(1 - math.cos(ang))
    phi = math.radians(twist_deg)
    if phi and np.dot(rot_about_a(-u, phi), ulnar) < np.dot(-u, ulnar): phi = -phi
    uh = rot_about_a(u, phi).astype(np.float32); sh_ = np.cross(uh, a).astype(np.float32) * -1
    Rh = np.stack([np.cross(uh, a) * -1, uh, a], axis=1).astype(np.float32)
    tilt = math.radians(head_tilt_deg)
    # base: broad, slightly flared; shaft: palmar side flatter (shift ellipsoids dorsally a little)
    if kind == "metacarpal":   # broad, squared base with flat proximal facet (refs 01/02)
        d = S.rbox(to_local(g, at(0.07), R), (0, 0, 0), (base[0], base[1], L*0.08), min(base)*0.55)
    else:
        lb = L*0.2 if kind == "phalanx" and L > 35 else L*0.28    # short bones: longer, gentler flare (no collar)
        d = ell(g, at(0.11), (base[0]*0.95, base[1], lb), R)
    # continuous width profile: flares quadratically from the waist (t~0.55) to base and head
    def prof(t, i):
        t = np.asarray(t)
        lo = shaft[i] + (base[i] - shaft[i]) * (np.clip(0.55 - t, 0, None) / 0.55) ** 2.2
        hi = shaft[i] + (head[i]*0.85 - shaft[i]) * (np.clip(t - 0.55, 0, None) / 0.45) ** 2.2
        return np.where(t < 0.55, lo, hi)
    if kind == "phalanx":   # swept D-profile: flat palmar face (phalanges only; MC shafts are prismatic, Reddy 2024 CT)
        sh = profile_shaft(g, p0, R, L, lambda t: prof(t, 0), lambda t: prof(t, 1), t0=0.08, t1=0.92)
        d = S.smin(d, sh, 1.5)
    else:
        for t in np.linspace(0.12, 0.86, 16):        # distal phalanx: round section
            c = at(t) + u*prof(t, 1)*0.1 + bow(t)
            d = S.smin(d, ell(g, c, (prof(t, 0), prof(t, 1), L*0.09), R), min(L*0.05, 2.0))
    if kind == "metacarpal":
        # head: tilted palmar (capital-axis 12-14 deg), twisted (torsion), with two palmar condyles
        # (dorsal sagittal r 6.9 vs palmar 5.8 mm, transverse 7.3 mm: Dumont 2009)
        hc = at(0.93) - uh*head[1]*math.sin(tilt)
        hd = ell(g, hc, (head[0], head[1]*1.05, head[1]*1.02), Rh)
        for k in (-1, 1):
            cc = at(0.9) - uh*head[1]*(0.62 + math.sin(tilt)) + Rh[:, 0]*k*head[0]*0.5
            hd = S.smin(hd, ell(g, cc, (head[0]*0.42, head[1]*0.55, head[1]*0.6), Rh), 1.0)   # distinct palmar condyles
        d = S.smin(d, hd, 2.5)
    elif kind == "phalanx":
        for k in (-1, 1):   # two condyles with an intercondylar groove
            c = at(0.95) + s*k*head[0]*0.48 - u*head[1]*0.1
            d = S.smin(d, ell(g, c, (head[0]*0.58, head[1]*0.95, head[1]*0.9), R), 1.4)
    elif kind == "distal":
        # ungual tuberosity: flattened spade at the tip
        # tip narrower than the base (~0.75x, refs a2/02, Gray 219/220 per reviewers); horseshoe tuft
        tuft = ell(g, at(0.9) + u*head[1]*0.1, (base[0]*0.82, head[1]*0.62, L*0.13), R)   # spade: wide, thin
        d = S.smin(d, tuft, 1.6)
    # base joint surface: shallow cup (proximal concavity) except metacarpal bases (flat facets)
    if kind in ("phalanx", "distal"):
        # shallow base cup: sphere r ~10 mm (PP base sagittal 10.3 / transverse 8.9 mm, Dumont 2009), ~1 mm deep
        rc = 10.0; depth = 1.0
        cup = S.ellipsoid(to_local(g, p0 - a*(rc - depth - L*0.02), R), (0, 0, 0), (rc*0.87, rc, rc))
        d = S.smax(d, -cup, 0.8)
    if styloid:   # MC3 styloid: peg on the dorsoradial base pointing proximally (size: estimate, no data)
        rad = -np.asarray(ulnar, np.float32)
        sp0 = at(0.06) + u*base[1]*0.75 + rad*base[0]*0.55
        d = S.smin(d, S.capsule(g, sp0, sp0 - a*4.2 + u*0.4, (2.3, 1.2)), 1.2)
    if foramen is not None:   # nutrient foramen: small oblique canal at fraction 'pos' of length, on 'side'
        pos, side = foramen
        fc = at(pos) + bow(pos) + np.asarray(side, np.float32)*(prof(pos, 0)*0.95)
        sv = np.asarray(side, np.float32)
        d = S.smax(d, -S.capsule(g, fc + sv*0.6 + a*1.2, fc - sv*1.2 - a*1.2, 0.32), 0.2)   # slit, canal oblique
    # (palmar flattening removed: both ellipsoid and plane cutters left visible artefacts)
    if extra:
        d = extra(g, d, R, at)
    return g, d


def blob_bone(parts, cuts=(), h=0.3, pad=4):
    """irregular short bone (carpal/tarsal): union of rotated ellipsoids, minus facet cuts.
    parts: list of (centre, radii, R or None, k); cuts: list of (centre, radii, R or None, k)."""
    pts = [p[0] for p in parts]
    rmax = max(max(p[1]) for p in parts)
    g = grid_for(pts, rmax + pad, h)
    d = None
    for c, r, R, k in parts:
        e = ell(g, c, r, R)
        d = e if d is None else S.smin(d, e, k)
    for c, r, R, k in cuts:
        d = S.smax(d, -ell(g, c, r, R), k)
    return g, d


def rot(axis, deg):
    a = math.radians(deg); c, s = math.cos(a), math.sin(a)
    if axis == 'x': return np.array([[1, 0, 0], [0, c, -s], [0, s, c]], np.float32)
    if axis == 'y': return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]], np.float32)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]], np.float32)



def _smax(a, b, k):
    h = np.maximum(k - np.abs(a - b), 0) / k; return np.maximum(a, b) + h*h*k/4


def _smin(a, b, k):
    h = np.maximum(k - np.abs(a - b), 0) / k; return np.minimum(a, b) - h*h*k/4


def sd_ell2(u, v, a, b):
    """gradient-normalised 2D ellipse distance (near-Euclidean close to the surface)."""
    f = np.hypot(u/a, v/b); g = np.hypot(u/a**2, v/b**2) + 1e-9
    return f*(f - 1)/g


def profile_shaft(g, p0, R, L, rx_fn, ry_fn, t0=0.1, t1=0.9, depth=0.30, k=1.2, ridge=0.0, Rc=60.0):
    """Shaft swept from an exact-ish 2D section: ellipse (rx, ry) smooth-intersected with a large circle
    (slightly concave palmar face) + two low ridges at the face edges. The palmar face fades out toward
    the joint ends by MOVING the face outward (never by scaling distances). Local frame: X side,
    Y dorsal(+)/palmar(-), Z along the bone.  (technique: research agents A/B/C, iquilezles.org)"""
    lp = to_local(g, p0, R)
    z = lp.Z; t = np.clip(z / L, t0, t1)
    rx = rx_fn(t); ry = ry_fn(t)
    d = sd_ell2(lp.X, lp.Y, rx, ry)
    w = np.sin(np.pi * (t - t0) / (t1 - t0)) ** 2                     # 1 mid-shaft, 0 at the ends
    yp = -ry * (1 - depth * w) - (1 - w) * 2 * k                     # palmar face position (moves, not scales)
    d = _smax(d, Rc - np.hypot(lp.X, lp.Y - (yp - Rc)), k)
    ex = 0.92 * rx * np.sqrt(np.clip(1 - (yp / ry) ** 2, 0, 1))
    # ridges only where the face is fully formed; as w falls they are pushed OUT of range (not shrunk to a
    # zero-radius line, which left a sliver and joined into an oval ring)
    wr = np.clip((w - 0.35) / 0.4, 0, 1)
    ex = np.maximum(ex, 0.6 * rx)
    if ridge > 0:   # off by default: the valley between ridges rendered as dark slits
        d = _smin(d, np.hypot(np.abs(lp.X) - ex, lp.Y - yp) - ridge + (1 - wr) * 4.0, 1.2 * k)
    cap = np.abs(z - L*(t0 + t1)/2) - L*(t1 - t0)/2
    return np.maximum(d, cap)
