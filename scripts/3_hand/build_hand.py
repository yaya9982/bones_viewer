"""Hand skeleton. Layout (joint positions, axes, carpal arrangement) measured from the CT-derived
BodyParts3D right-hand bones (refs/a1, CC BY-SA 2.1 JP), uniformly scaled so bone lengths match the
Navsa 2010 dry-bone male means; every bone's shape is built here with SDFs.
Frame after transform: fingers +Y, dorsal +Z, mm."""
import numpy as np, math, sys, importlib
sys.path.insert(0, r"C:/Users/USER/Desktop/coding/claude_code_project/blender/testing_25_11_2026_3_hand/scripts")
import sdf_lib as S, bones_lib as B
importlib.reload(S); importlib.reload(B)

# Navsa 2010 (VERIFIED by agent A): max length, male; widths = midshaft ML (male)
NAVSA = {"MC1": 46.2, "MC2": 68.6, "MC3": 65.9, "MC4": 59.1, "MC5": 54.4,
         "PP1": 31.2, "PP2": 41.0, "PP3": 45.6, "PP4": 42.6, "PP5": 33.5,
         "MP2": 24.6, "MP3": 29.4, "MP4": 28.2, "MP5": 20.2,
         "DP1": 23.4, "DP2": 18.3, "DP3": 19.3, "DP4": 19.3, "DP5": 17.7}
# midshaft ML/AP ratio, males, CT (Reddy 2024, PMC11436343, VERIFIED by hand agent B rerun)
MC_ML_AP = {"MC1": 1.23, "MC2": 0.94, "MC3": 0.85, "MC4": 0.88, "MC5": 1.17}
WIDTH = {"MC1": 13.1, "MC2": 9.5, "MC3": 9.4, "MC4": 7.9, "MC5": 8.6,
         "PP1": 10.2, "PP2": 10.7, "PP3": 11.0, "PP4": 10.3, "PP5": 8.9,
         "MP2": 8.6, "MP3": 9.2, "MP4": 8.8, "MP5": 7.6,
         "DP1": 8.8, "DP2": 5.6, "DP3": 5.9, "DP4": 5.8, "DP5": 4.4}


def islands(obj):
    import bmesh
    me = obj.data
    co = np.array([v.co[:] for v in me.vertices], np.float64)
    par = np.arange(len(co))
    def f(i):
        while par[i] != i:
            par[i] = par[par[i]]; i = par[i]
        return i
    for e in me.edges:
        a, b = f(e.vertices[0]), f(e.vertices[1])
        if a != b: par[a] = b
    roots = np.array([f(i) for i in range(len(co))])
    out = [co[roots == r] for r in np.unique(roots)]
    return [P for P in out if len(P) > 20]          # drop 3-vertex debris


def to_hand(P, origin):
    # BodyParts3D: +z proximal, +y DORSAL (fingers curl toward -y = palm), -x radial.
    # Proper rotation (keeps the right hand right): X = x, Y = -z (fingers +Y), Z = y (dorsal up)
    Q = P - origin
    return np.stack([Q[:, 0], -Q[:, 2], Q[:, 1]], 1)


def pca(P):
    c = P.mean(0); u, s, vt = np.linalg.svd(P - c, full_matrices=False)
    ext = [(P - c) @ vt[i] for i in range(3)]
    return c, vt, np.array([e.max() - e.min() for e in ext]), ext


# island centroids in the ORIGINAL BodyParts3D frame (mm), identified by hand from the PCA table
# (rows by proximal->distal z, rays by radial(-x)->ulnar; lengths cross-checked against Navsa 2010)
REF_CENTROIDS = {
    "Scaphoid": (-263.6, -118.9, 805.1), "Lunate": (-244.7, -117.9, 802.8), "Triquetrum": (-238.1, -121.4, 795.4),
    "Pisiform": (-236.4, -133.6, 794.4), "Trapezium": (-272.3, -128.3, 796.9), "Trapezoid": (-266.6, -120.6, 789.3),
    "Capitate": (-256.3, -119.8, 793.8), "Hamate": (-245.3, -121.8, 789.4),
    "MC1": (-293.8, -141.0, 775.3), "PP1": (-309.5, -154.3, 751.4), "DP1": (-316.2, -164.9, 733.2),
    "MC2": (-277.5, -131.2, 752.2), "MC3": (-261.6, -126.3, 756.6), "MC4": (-248.3, -127.3, 755.9), "MC5": (-235.6, -132.0, 758.4),
    "PP2": (-293.4, -146.2, 705.0), "PP3": (-269.9, -150.6, 703.8), "PP4": (-248.0, -149.8, 709.0), "PP5": (-227.6, -149.5, 719.7),
    "MP2": (-303.0, -163.6, 679.9), "MP3": (-273.4, -168.5, 677.5), "MP4": (-249.0, -171.4, 679.4), "MP5": (-224.0, -163.5, 697.7),
    "DP2": (-306.8, -177.6, 669.4), "DP3": (-276.5, -186.7, 660.2), "DP4": (-249.8, -186.6, 669.1), "DP5": (-222.8, -175.6, 682.9),
}


def identify_by_centroid(isl_orig, isl_hand):
    names = {}
    cents = np.array([P.mean(0) for P in isl_orig])
    for nm, c in REF_CENTROIDS.items():
        i = int(np.argmin(np.linalg.norm(cents - np.array(c), axis=1)))
        names[nm] = (pca(isl_hand[i]), isl_hand[i])
    return names


def identify(isl):
    """name the 27 islands by position (fingers +Y, thumb +X after transform)."""
    info = [(pca(P), P) for P in isl]
    carp = sorted(info, key=lambda t: t[0][0][1])[:8]               # most proximal 8 = carpals
    rest = [t for t in info if all(t is not c for c in carp)]
    rest.sort(key=lambda t: t[0][0][1])
    names = {}
    thumb = sorted(rest, key=lambda t: -t[0][0][0])[:3]              # far +X = thumb ray
    for nm, t in zip(("MC1", "PP1", "DP1"), sorted(thumb, key=lambda t: t[0][0][1])):
        names[nm] = t
    others = [t for t in rest if all(t is not c for c in thumb)]
    others.sort(key=lambda t: t[0][0][1])                            # proximal -> distal
    rows = [others[0:4], others[4:8], others[8:12], others[12:16]]   # MC, PP, MP, DP rows
    for prefix, row in zip(("MC", "PP", "MP", "DP"), rows):
        for k, t in enumerate(sorted(row, key=lambda t: -t[0][0][0])):   # index (radial) first
            names[f"{prefix}{k+2}"] = t
    # carpals: proximal row = 4 most proximal; within rows order radial(+X)->ulnar
    carp.sort(key=lambda t: t[0][0][1])
    prow = sorted(carp[:4], key=lambda t: -t[0][0][0]); drow = sorted(carp[4:], key=lambda t: -t[0][0][0])
    # pisiform = smallest of the proximal row (sits palmar on the triquetrum)
    pis = min(prow, key=lambda t: t[0][2].prod()); prow = [t for t in prow if t is not pis]
    for nm, t in zip(("Scaphoid", "Lunate", "Triquetrum"), prow): names[nm] = t
    names["Pisiform"] = pis
    for nm, t in zip(("Trapezium", "Trapezoid", "Capitate", "Hamate"), drow): names[nm] = t
    return names


def long_endpoints(stats):
    c, vt, ext, e = stats
    a = vt[0] if vt[0][1] > 0 else -vt[0]                            # point distally (+Y)
    lo, hi = (e[0].min(), e[0].max()) if vt[0][1] > 0 else (-e[0].max(), -e[0].min())
    return c + a*lo, c + a*hi, vt


def build_all(ref_obj, h=0.3):
    isl0 = islands(ref_obj)                      # raw STL units = mm (object scale ignored)
    allp = np.concatenate(isl0)
    origin = allp.mean(0)
    isl = [to_hand(P, origin) for P in isl0]
    names = identify_by_centroid(isl0, isl)
    # uniform scale so the 19 long bones match Navsa means (least squares on lengths)
    L_ref = np.array([names[k][0][2][0] for k in NAVSA]); L_nav = np.array(list(NAVSA.values()))
    sc = float((L_ref @ L_nav) / (L_ref @ L_ref))
    out = {}
    UPS = {}
    scaled = {nm: pca(P * sc) for nm, (stats, P) in names.items()}
    neigh = []                                     # (centre, radius) of every carpal + MC base
    for nm, st in scaled.items():
        if nm not in NAVSA:
            neigh.append((nm, st[0], float(np.mean(st[2]) / 2)))
        elif nm.startswith("MC"):
            p0, p1, vt = long_endpoints(st)
            neigh.append((nm, p0 + (p1 - p0) * 0.07, WIDTH[nm] * 0.85))
    for nm, (stats, P) in names.items():
        P = P * sc
        st = scaled[nm]
        if nm in NAVSA:
            p0, p1, vt = long_endpoints(st)
            L = np.linalg.norm(p1 - p0)
            w = WIDTH[nm] / 2
            # dorsal 'up' = smallest principal axis, signed toward +Z (thumb: toward +Z too)
            ax0 = vt[0] / np.linalg.norm(vt[0])
            up = np.array((0, 0, 1.0)) - ax0 * ax0[2]; up /= np.linalg.norm(up)   # dorsal, perpendicular to the bone
            if nm in ("MC1", "PP1", "DP1"):
                # thumb ray pronated ~80 deg vs MC3 (Cooney 1981, VERIFIED via abstract by hand agent C,
                # agreeing with agent B): dorsal face turns toward the radial side (-X for this right hand)
                ax = vt[0] / np.linalg.norm(vt[0])
                zp = np.array((0, 0, 1.0)) - ax * ax[2]; zp /= np.linalg.norm(zp)
                rp = np.array((-1.0, 0, 0)) - ax * (-ax[0]); rp /= np.linalg.norm(rp)
                up = math.cos(math.radians(80)) * zp + math.sin(math.radians(80)) * rp
            kind = "metacarpal" if nm.startswith("MC") else ("distal" if nm.startswith("DP") else "phalanx")
            if kind == "metacarpal":
                # midshaft width between Navsa dry bone (9.5 MC2) and Reddy CT (8.1 MC2) -> factor 0.8
                base = (w*1.5, w*1.2); shaft = (w*0.80, w*0.80/MC_ML_AP[nm]); head = (w*1.45, w*1.45)
            elif kind == "phalanx":
                base = (w*1.45, w*1.0); shaft = (w*0.82, w*0.62); head = (w*1.12, w*0.85)
            else:
                base = (w*1.6, w*1.05); shaft = (w*0.9, w*0.62); head = (w*1.1, w*0.6)   # gentle waist, tip < base
            if nm == "MC1":                     # head breadth 15.9 (Navsa); base 16.4 wide but not trumpet-flared
                head = (15.9/2, 15.9/2*0.85); base = (16.4/2, 16.4/2*0.75); shaft = (w*0.75, w*0.7)
            if kind == "distal" and L < NAVSA[nm]:   # free end: extend to the dry-bone mean (BP3D tips are short)
                p1 = p0 + (p1 - p0) * (NAVSA[nm] / L); L = NAVSA[nm]
            # verified detail values (detail-research agents A/B/C, 2026-11-26)
            BOW = {"MC2": 13, "MC3": 10, "MC4": 11, "MC5": 12}          # Bhandari 2017, apex dorsal mid-shaft
            TILT = {"MC2": 12, "MC3": 12, "MC4": 14, "MC5": 12}         # Rivlin 2015 (MC2/3 assumed 12)
            TWIST = {"MC1": 6.5, "MC2": -14.0, "MC3": -21.2, "MC4": 9.6, "MC5": 10.9}   # Drapeau 2015
            ulnar = np.array((1.0, 0, 0))                                 # right hand: thumb at -X
            # nutrient foramen: MC1-2 medial(ulnar) surface, MC3-5 lateral(radial); foraminal index ~0.45-0.6
            FOR = {"MC1": (0.60, ulnar), "MC2": (0.53, ulnar), "MC3": (0.43, -ulnar), "MC4": (0.44, -ulnar), "MC5": (0.46, -ulnar)}
            UPS[nm] = (np.asarray(up, np.float64), head)
            g, d = B.long_bone(p0 + (p1-p0)*0.02, p1 - (p1-p0)*0.02, base, shaft, head, kind, up=up, h=h,
                               bow_deg=BOW.get(nm, 0), head_tilt_deg=TILT.get(nm, 0), twist_deg=TWIST.get(nm, 0),
                               ulnar=ulnar, styloid=(nm == "MC3"), foramen=FOR.get(nm))
            out[nm] = (g, d, L, sc)
        else:
            out[nm] = carpal(nm, st, h, neigh) + (None, sc)
    # sesamoids (agents A/B/C): thumb MCP x2 (100%): ~4.9x4.0 and 5.2x3.7 mm, palmar to the MC1 head,
    # distal edge ~2 mm proximal to the joint line; MCP V (47-80%): ~3.8x3.3 mm on the ulnar side
    for host, specs in (("MC1", [(+1, (2.6, 2.0, 1.5)), (-1, (2.5, 2.1, 1.5))]), ("MC5", [(+1, (1.9, 1.65, 1.2))])):
        st = scaled[host]; p0, p1, vt = long_endpoints(st)
        ax = (p1 - p0) / np.linalg.norm(p1 - p0)
        upv, hd = UPS[host]                                   # the bone's real dorsal direction (thumb pronated)
        dors = upv - ax*np.dot(upv, ax); dors /= np.linalg.norm(dors)
        side = np.cross(ax, dors)
        for k, rad in specs:
            if host == "MC5" and np.dot(side*k, (1, 0, 0)) < 0: k = -k          # ulnar side for MC5
            # sit against the palmar condyles: one head half-depth palmar, plus most of the sesamoid's own radius
            cpos = p1 - ax*(0.2 + rad[0]*0.8) - dors*(hd[1]*0.9 + rad[2]*0.2) + side*k*hd[0]*0.4   # distal edge ~2 mm behind joint line (Xu 2024); ~40% embedded
            Rs = np.stack([side, dors, ax], 1).astype(np.float32)
            g, d = B.blob_bone([(cpos, (rad[1], rad[2], rad[0]), Rs, 1.0)], h=h, pad=2)
            out[f"Sesamoid_{host}_{'a' if k > 0 else 'b'}"] = (g, d, None, sc)
            continue
            g, d = B.blob_bone([(cpos, rad, None, 1.0)], h=h, pad=2)
            out[f"Sesamoid_{host}_{'a' if k > 0 else 'b'}"] = (g, d, None, sc)
    return out, sc


def carpal(nm, st, h, neigh, gap=0.6):
    c, vt, ext, e = st
    R = np.stack([vt[0], vt[1], vt[2]], 1).astype(np.float32)        # local axes = principal axes
    r = ext / 2 * 1.08                                               # oversize, facets trim it back
    palm = np.array((0, 0, -1.0)); dist = np.array((0, 1.0, 0))
    parts = [(c, tuple(r), R, 2.0)]
    cuts = []
    if nm == "Scaphoid":   # Gurusamy-type wet-bone means (agent A, V-ft): L 27.6, prox 12.9, waist 9.1, distal 10.3
        ax = vt[0] if vt[0][1] > 0 else -vt[0]                     # points distally
        Ls, rp, rw, rd = 27.6, 12.9/2, 9.1/2, 10.3/2
        parts = [(c - ax*(Ls/2 - rp), (rp, rp*0.95, rp*0.9), None, 3.0),
                 (c, (rw*1.1, rw, rw), None, 3.0),
                 (c + ax*(Ls/2 - rd), (rd, rd*0.95, rd*0.9), None, 3.0),
                 (c + ax*(Ls/2 - rd*0.6) + palm*rd*0.8, (3.2, 3.0, 3.0), None, 2.0)]   # palmar tubercle
    elif nm == "Lunate":                     # crescent: distal concavity for the capitate head
        cuts = [(c + dist*r.max()*1.0, (r.max()*0.62,)*3, None, 1.5)]
    g, d = B.blob_bone(parts, cuts, h=h, pad=6)
    box = S.rbox(B.to_local(g, c, R), (0, 0, 0), tuple(r*1.02), min(r)*0.45)
    d = S.smax(d, box, 1.0)
    # facets: power-diagram planes against each touching neighbour (carpals + MC bases)
    rc = float(np.mean(ext) / 2)
    for nm2, c2, r2 in neigh:
        if nm2 == nm: continue
        v = np.asarray(c2) - c; D = float(np.linalg.norm(v))
        if D > (rc + r2) * 1.25 or D < 1e-3: continue
        n = v / D
        m = c + v * (rc / (rc + r2)) - n * gap / 2
        d = S.smax(d, S.halfspace(g, m, n), 0.9)
    # landmarks added after faceting so they are not trimmed
    if nm == "Hamate":   # hook: 9.8 mm tall (Huang 2019 n=2000; Kumar 2011 9.5-10.1), base ~8 -> tip ~3.9 mm wide,
        # curved ~122 deg with the tip leaning radially (Kumar 2011, Alp 2020)
        radial = np.array((-1.0, 0, 0))
        hb = c + palm*(r[2]*0.75) + dist*3.0
        hm = hb + palm*5.0 + radial*0.8
        ht = hm + palm*4.8 + radial*2.6
        for t in np.linspace(0, 1, 7):                           # plate: thin medio-laterally, long proximo-distally
            pc = hb*(1-t)**2 + hm*2*t*(1-t) + ht*t*t
            d = S.smin(d, B.ell(g, pc, (4.0 - 2.0*t, 4.6 - 0.8*t, 1.8)), 1.4)
    elif nm == "Trapezium":                  # palmar ridge/tubercle
        d = S.smin(d, B.ell(g, c + palm*(r[2]*0.85 + 2.0), (3.0, 5.5, 3.0)), 2.0)
    elif nm == "Capitate":                   # rounded proximal head sitting in the scaphoid-lunate cup
        d = S.smin(d, B.ell(g, c - dist*r.max()*0.5, (r.min()*1.05,)*3), 3.0)
    elif nm == "Pisiform":                   # pea on the palmar face of the triquetrum
        g, d = B.blob_bone([(c - palm*1.8, (5.0, 4.2, 3.4), None, 1.0)], h=h)   # oval pea ~10x8 mm (estimate); -1.8 = measured snug onto triquetrum (was floating 3.6 mm)
    return (g, d)
