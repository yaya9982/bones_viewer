"""Osteometry of refs/a1 (BP3D 4.0). mm, x=left+, y=anterior-, z up. usage: python -I measure_a1.py <refs/a1>"""
import sys, os, numpy as np, trimesh
from scipy.spatial import ConvexHull, cKDTree
from scipy.spatial.distance import pdist
np.random.seed(0)
D = sys.argv[1]; M = {}; S = {}; NN = {}
for ln in list(open(os.path.join(D, "MANIFEST.tsv")))[1:]:
    n, fj, f = ln.rstrip("\n").split("\t")
    M[n] = trimesh.load(os.path.join(D, f), force="mesh")
    p, i = trimesh.sample.sample_surface(M[n], 40000, seed=1); S[n] = np.asarray(p); NN[n] = np.asarray(M[n].face_normals[i])
U = lambda v: np.asarray(v, float) / np.linalg.norm(v)
ang = lambda a, b: np.degrees(np.arccos(np.clip(U(a) @ U(b), -1, 1)))
z = np.array([0, 0, 1.])


def sph(P):
    A = np.c_[2 * P, np.ones(len(P))]; s = np.linalg.lstsq(A, (P ** 2).sum(1), rcond=None)[0]
    c = s[:3]; r = np.sqrt(s[3] + c @ c); e = np.linalg.norm(P - c, axis=1) - r
    return c, r, np.sqrt((e ** 2).mean())


def sphere_it(P, c, r, keep, n=25):
    for _ in range(n):
        d = np.linalg.norm(P - c, axis=1); c, r, e = sph(P[(abs(d - r) < 1.5) & keep(P - c, r)])
    return c, r, e


def plane(P):
    c = P.mean(0); return c, np.linalg.svd(P - c, full_matrices=False)[2][2]


def line(P):
    c = P.mean(0); return c, np.linalg.svd(P - c, full_matrices=False)[2][0]


def slabs(P, ax, o, lo, hi, n=15):
    """[(t, hull area, hull-area centroid)] of 3 mm slabs"""
    t = (P - o) @ ax; res = []; e1 = U(np.cross(ax, [.3, 1, .2])); e2 = np.cross(ax, e1)
    for k in np.linspace(lo, hi, n):
        Q = P[abs(t - k) < 1.5]; q = np.c_[Q @ e1, Q @ e2]; h = ConvexHull(q); v = q[h.vertices]
        x, y = v.T; x1, y1 = np.roll(x, -1), np.roll(y, -1); w = x * y1 - x1 * y; a = w.sum() / 2
        res.append((k, h.volume, e1 * ((x + x1) * w).sum() / (6 * a) + e2 * ((y + y1) * w).sum() / (6 * a) + ax * (k + o @ ax)))
    return res


def pene(b, A):
    """max depth of points A inside mesh b (nearest-sample normal sign; >10 mm ignored as wrong-sheet)"""
    d, i = cKDTree(S[b]).query(A); k = (((A - S[b][i]) * NN[b][i]).sum(1) < -.5 * d) & (d < 10)
    return d[k].max() if k.any() else 0.


def maxlen(V):
    return pdist(V[ConvexHull(V).vertices]).max()


def tangent(d, pts, mid, s, gap=5, it=20):
    """line touching both condyles on their extreme along d; returns lateral pt, medial pt"""
    a = pts[(pts[:, 0] - mid) * s > gap]; b = pts[(pts[:, 0] - mid) * s < -gap]
    for _ in range(it):
        pa, pb = a[(a @ d).argmax()], b[(b @ d).argmax()]; ml = U(pa - pb); d = U(d - (d @ ml) * ml)
    return pa, pb


out = print; G = {}
for side, s in (("right", -1), ("left", 1)):
    lat = np.array([s, 0., 0.]); out("\n##", side)
    P, N, V = S[side + " femur"], NN[side + " femur"], M[side + " femur"].vertices
    zt, zb = V[:, 2].max(), V[:, 2].min(); L = zt - zb
    c0, r0, _ = sph(P[P[:, 2] > zt - 22])
    hc, hr, he = sphere_it(P, c0, r0, lambda q, r: (q @ U([-s, -.1, .6])) > -.3 * r)
    sc, sax = line(np.array([q[2] for q in slabs(P, z, np.array([0, 0, zb]), .3 * L, .7 * L)])); sax = sax * np.sign(sax[2])
    sc, sax = line(np.array([q[2] for q in slabs(P, sax, V[V[:, 2].argmin()], .3 * L, .7 * L)])); sax = sax * np.sign(sax[2])
    dist = P[P[:, 2] < zb + 60]; mid = (dist[:, 0].max() + dist[:, 0].min()) / 2
    pl, pm = tangent(np.array([0, 1., 0]), dist, mid, s); pcl = U(pl - pm)
    il, im = tangent(np.array([0, 0, -1.]), dist, mid, s); dcl = U(il - im)
    ap = U(np.cross(sax, dcl)); up = U(np.cross(dcl, ap)); up = up * np.sign(up[2])
    proj = sax - (sax @ ap) * ap
    out("femur max length %.1f  bicondylar %.1f  valgus (shaft vs distal condylar normal) %.1f" % (maxlen(V), np.ptp(V @ up), ang(proj, up)))
    tro = sc + sax * ((hc - sc) @ sax); nax = U(hc - (tro - sax * 22))
    for _ in range(8):
        near = P[np.linalg.norm(np.cross(P - hc, nax), axis=1) < 1.15 * hr]
        m = min(slabs(near, -nax, hc, .9 * hr, 1.9 * hr, 12), key=lambda q: q[1]); nax = U(hc - m[2])
    ax2 = lambda v: U(v - (v @ sax) * sax)
    pn, pc = ax2(nax), ax2(-pcl); av = ang(pn, pc) * np.sign(-(pn - pc)[1])
    out("head diam %.1f rms %.2f centre %s NSA %.1f (neck section at %.1f mm) femoral offset %.1f anteversion %.1f" % (2 * hr, he, hc.round(1), 180 - ang(nax, sax), m[0], np.linalg.norm(np.cross(hc - sc, sax)), av))
    e = dist[dist[:, 2] > zb + 12]; el, em = e[((e - hc) @ lat).argmax()], e[((e - hc) @ lat).argmin()]; tea = U(el - em)
    out("epicondylar width %.1f TEA lat %s med %s TEA-PCL axial %.1f TEA frontal tilt %.1f (lat up +)" % (np.linalg.norm(el - em), el.round(1), em.round(1), ang(ax2(tea), ax2(pcl)), np.degrees(np.arctan2(tea[2], tea @ lat))))
    cc = []
    for sg, p0 in ((1, pl), (-1, pm)):
        C = dist[((dist[:, 0] - mid) * s * sg > 6)]; c, r = p0 - np.array([0, 21, 0.]), 21.
        for _ in range(30):
            rel = C - c; d = np.linalg.norm(rel, axis=1)
            Q = C[(abs(d - r) < 2) & (rel[:, 1] > -.2 * r) & (rel[:, 2] < .7 * r) & (abs(rel[:, 0]) < .55 * r)]; c, r, er = sph(Q)
        cc.append((c, r, er)); out("  post condyle sphere %s c %s r %.1f rms %.2f" % ("lat" if sg > 0 else "med", c.round(1), r, er))
    fa = cc[0][0] - cc[1][0]; out("  condyle axis: frontal tilt %.1f, axial vs PCL %.1f" % (np.degrees(np.arctan2(fa[2], fa @ lat)), ang(ax2(fa), ax2(pcl))))
    kc = (el + em) / 2
    T, TN, TV = S[side + " tibia"], NN[side + " tibia"], M[side + " tibia"].vertices
    t1, t0 = TV[:, 2].max(), TV[:, 2].min(); Lt = t1 - t0
    tc, tax = line(np.array([q[2] for q in slabs(T, z, np.array([0, 0, t0]), .25 * Lt, .75 * Lt)])); tax = tax * np.sign(tax[2])
    pr = T[T[:, 2] > t1 - 35]; mx = (pr[:, 0].max() + pr[:, 0].min()) / 2; W = np.ptp(pr[:, 0]); fit = {}
    upk = (TN[:, 2] > .75) & (T[:, 2] > t1 - 25)
    for nm, sg in (("lateral", 1), ("medial", -1)):
        rel = (T[:, 0] - mx) * s * sg; Q = T[upk & (rel > .18 * W) & (rel < .40 * W)]; Q = Q[abs(Q[:, 1] - Q[:, 1].mean()) < 15]
        c, q = plane(Q); fit[nm] = (c, q * np.sign(q[2]))
    psl = {k: np.degrees(np.arctan2(q[1], q[2]) - np.arctan2(tax[1], tax[2])) for k, (c, q) in fit.items()}
    top_c = (fit["lateral"][0] + fit["medial"][0]) / 2
    F, FV = S[side + " fibula"], M[side + " fibula"].vertices
    plaf = T[(TN[:, 2] < -.8) & (T[:, 2] < t0 + 22)]; ac = plaf[plaf[:, 2] > np.percentile(plaf[:, 2], 25)].mean(0)
    mm, lm = T[T[:, 2] < t0 + 3].mean(0), F[F[:, 2] < F[:, 2].min() + 3].mean(0)
    mma = T[(abs(T[:, 2] - (t0 + 6)) < 2) & ((T[:, 0] - ac[0]) * s < -5)].mean(0); lma = F[abs(F[:, 2] - (t0 + 6)) < 2].mean(0)
    po = pr[(pr[:, 2] < t1 - 8)]; a_, b_ = tangent(np.array([0, 1., 0]), po, mx, s, 6); hz = lambda v: np.degrees(np.arctan2(v[1], v[0] * s))
    nosp = TV[(abs(TV[:, 0] - mx) > .17 * W) | (TV[:, 2] < t1 - 60)]
    out("tibia max incl spines %.1f, condylo-malleolar excl spines %.1f; plateau-plafond mid %.1f; plateau ML %.1f AP %.1f; slope lat %.1f med %.1f" % (maxlen(TV), maxlen(nosp), np.linalg.norm(top_c - ac), W, np.ptp(pr[:, 1]), psl["lateral"], psl["medial"]))
    out("tibial torsion (malleolar centres 6 mm above med tip vs post condylar) %.1f" % (hz(lma - mma) - hz(a_ - b_)))
    out("fibula max %.1f; lat malleolus tip below medial %.1f" % (maxlen(FV), mm[2] - lm[2]))
    out("malleolar tips med %s lat %s frontal tilt (lat down +) %.1f axial (lat posterior +) %.1f ; angle to tibial shaft %.1f" % (mm.round(1), lm.round(1), np.degrees(np.arctan2(mm[2] - lm[2], (lm - mm) @ lat)), hz(lm - mm), 180-ang(lm - mm, tax)))
    an = lambda v: np.degrees(np.arctan2(v[0] * s, v[2]))            # + = leans laterally going up
    fm, tm = hc - kc, top_c - ac; pc_ = fit["lateral"][0] - fit["medial"][0]
    th = np.degrees(np.arctan2(dcl[2], dcl @ lat)); tp = np.degrees(np.arctan2(pc_[2], pc_ @ lat))
    out("hip c %s knee c %s plateau c %s ankle c %s; HKA dev (varus +) %.1f; mLDFA %.1f MPTA %.1f; mech-vs-anat femoral %.1f; knee flexion (sagittal mech) %.1f" % (hc.round(1), kc.round(1), top_c.round(1), ac.round(1), an(tm) - an(fm),
        90 - th - an(fm), 90 - tp - an(tm), an(sax) - an(fm), np.degrees(np.arctan2(fm[1], fm[2]) - np.arctan2(tm[1], tm[2]))))
    PV = M[side + " patella"].vertices; vt = np.linalg.svd(PV - PV.mean(0), full_matrices=False)[2]; h = U(np.cross(vt[2], [1., 0, 0])); w = U(np.cross(vt[2], h))
    out("patella height %.1f width %.1f thickness %.1f" % (np.ptp(PV @ h), np.ptp(PV @ w), np.ptp(PV @ vt[2])))
    H, HN = S[side + " hip bone"], NN[side + " hip bone"]
    acs, acr = hc, hr + 3
    for _ in range(12):
        d = np.linalg.norm(H - acs, axis=1); inw = ((acs - H) * HN).sum(1) / d > .6; acs, acr, ace = sph(H[(abs(d - acr) < 2.5) & inw])
    ax = U([s, -.4, -.8])
    for _ in range(15):
        e1 = U(np.cross(ax, z)); e2 = np.cross(ax, e1); rel = H - acs; d = np.linalg.norm(rel, axis=1)
        R_ = rel[(d < acr + 6) & (d > acr - 2) & (rel @ ax < .5 * acr) & (rel @ ax > -.9 * acr)]; th_ = np.arctan2(R_ @ e2, R_ @ e1); rim = []
        for b in np.linspace(-np.pi, np.pi, 72, endpoint=False):
            j = (th_ >= b) & (th_ < b + 2 * np.pi / 72)
            if j.any():
                q = R_[j][(R_[j] @ ax).argmax()]
                if q @ ax > -.45 * acr: rim.append(q)
        rim = np.array(rim); c_, q_ = plane(rim); q_ = q_ * np.sign(q_[0] * s); ax = U(ax + q_)
    out("  acetab centre - head centre", (acs - hc).round(1), "tibial sagittal lean: shaft %.1f mech %.1f" % (np.degrees(np.arctan2(tax[1], tax[2])), np.degrees(np.arctan2(tm[1], tm[2])))); G[side] = dict(hc=hc, acs=acs, ax=ax)
    out("acetabulum sphere diam %.1f rms %.2f, centre to head centre %.1f; rim pts %d/72 rim diam %.1f axis %s" % (2 * acr, ace, np.linalg.norm(acs - hc), len(rim), 2 * np.linalg.norm(rim - c_, axis=1).mean(), ax.round(3)))

out("\n## pelvis / spine")
R, Lh = S["right hip bone"], S["left hip bone"]; asis, tub = {}, {}
for nm, Pp, s in (("R", R, -1), ("L", Lh, 1)):
    q = Pp[(Pp[:, 2] > 870) & (Pp[:, 2] < 920)]; asis[nm] = q[(-q[:, 1] + .3 * q[:, 0] * s).argmax()]
    q = Pp[(Pp[:, 2] < 830) & (abs(Pp[:, 0]) < 45)]; tub[nm] = q[(-q[:, 1] + .3 * q[:, 2]).argmax()]
out("bi-iliac breadth %.1f; ASIS %s %s dist %.1f; tubercles %s %s" % (Lh[:, 0].max() - R[:, 0].min(), asis["R"].round(1), asis["L"].round(1), np.linalg.norm(asis["L"] - asis["R"]), tub["R"].round(1), tub["L"].round(1)))
d = cKDTree(Lh).query(R)[0]; out("interpubic min gap %.2f at %s" % (d.min(), R[d.argmin()].round(1)))
for y0 in range(-138, -100, 4):
    a = R[(abs(R[:, 1] - y0) < 2) & (R[:, 2] < 815)]; b = Lh[(abs(Lh[:, 1] - y0) < 2) & (Lh[:, 2] < 815)]
    a, b = a[abs(a[:, 0]) < 40], b[abs(b[:, 0]) < 40]
    if len(a) and len(b): out("   y %d gap %.1f at z %.0f" % (y0, b[:, 0].min() - a[:, 0].max(), a[a[:, 0].argmax(), 2]))
sy = R[R[:, 0] > -8]; out("symphyseal face R z %.0f..%.0f (%.1f) y %.0f..%.0f" % (sy[:, 2].min(), sy[:, 2].max(), np.ptp(sy[:, 2]), sy[:, 1].min(), sy[:, 1].max()))
out("hip bone max length %.1f" % maxlen(M["right hip bone"].vertices))
bi = [q[(q[:, 2] < 790) & (q[:, 1] > -70)] for q in (R, Lh)]
ma, mt = (asis["R"] + asis["L"]) / 2, (tub["R"] + tub["L"]) / 2; up = ma - mt; up[0] = 0; up = U(up); ant = np.cross(up, [1, 0, 0.]); ant = ant * np.sign(-ant[1])
out("APP tilt from vertical (ASIS anterior +) %.1f" % np.degrees(np.arctan2(-(ma - mt)[1], (ma - mt)[2])))
for side, s in (("right", -1), ("left", 1)):
    for fr, u_, a_ in (("scan", z, np.array([0, -1., 0])), ("APP", up, ant)):
        x = G[side]["ax"]; l, a, u = x[0] * s, x @ a_, -(x @ u_)
        out("%s acetabulum %s: radiographic incl %.1f antev %.1f | anatomic incl %.1f antev %.1f" % (side, fr, np.degrees(np.arctan2(l, u)), np.degrees(np.arcsin(a)), np.degrees(np.arccos(u)), np.degrees(np.arctan2(a, l))))
out("inter-hip-centre %.1f" % np.linalg.norm(G["left"]["hc"] - G["right"]["hc"]))
lv = [x + " lumbar vertebra" for x in ("first", "second", "third", "fourth", "fifth")]
dk = ["intervertebral disk"] + ["intervertebral disk of " + v for v in lv]; V_ = ["twelfth thoracic vertebra"] + lv + ["sacrum"]; ends = {}


def endplate(v, dz, sign):
    dd = cKDTree(S[dz]).query(S[v])[0]; c0, q0 = plane(S[dz]); q0 = q0 * np.sign(q0[2])
    Q = S[v][(dd < 6) & ((NN[v] @ q0) * sign > .7)]
    for _ in range(3):
        c, q = plane(Q); e = (Q - c) @ q; Q = Q[abs(e) < 2.5 * e.std()]
    return Q, c, q * np.sign(q[2])


for i, dz in enumerate(dk):
    ends[V_[i], "inf"] = endplate(V_[i], dz, -1); ends[V_[i + 1], "sup"] = endplate(V_[i + 1], dz, 1)


def tilt(q):
    return np.degrees(np.arctan2(-q[1], q[2]))          # + = slopes down anteriorly


def dims(Q, c, q):
    ap = U(np.cross([1., 0, 0], q)); ap = ap * np.sign(-ap[1]); t = (Q - c) @ ap; tm = t[abs(Q[:, 0] - Q[:, 0].mean()) < 4]
    return np.ptp(tm), np.ptp(Q[:, 0]), c + ap * tm.max(), c + ap * tm.min()


for v in lv:
    A, B = ends[v, "sup"], ends[v, "inf"]; a, b = dims(*A), dims(*B)
    out("%s: sup EP depth %.1f width %.1f | inf depth %.1f width %.1f | ant h %.1f post h %.1f | tilt sup %.1f inf %.1f | TP width %.1f" % (v[:6], a[0], a[1], b[0], b[1], np.linalg.norm(a[2] - b[2]), np.linalg.norm(a[3] - b[3]), tilt(A[2]), tilt(B[2]), np.ptp(S[v][:, 0])))
for i, dz in enumerate(dk):
    A, B = ends[V_[i], "inf"], ends[V_[i + 1], "sup"]; a, b = dims(*A), dims(*B)
    pen = [pene(q, S[dz]) for q in (V_[i], V_[i + 1])]
    q = U(A[2] + B[2])
    out("disc %s/%s: gap ant %.1f mid %.1f post %.1f angle %.1f | disc mesh thickness along axis %.1f AP %.1f ML %.1f centroid %s | disc penetration upper %.1f lower %.1f" % (V_[i][:7], V_[i + 1][:7], (a[2] - b[2]) @ q, (A[1] - B[1]) @ q, (a[3] - b[3]) @ q, tilt(B[2]) - tilt(A[2]), np.ptp(S[dz] @ q), np.ptp(S[dz][:, 1]), np.ptp(S[dz][:, 0]), S[dz].mean(0).round(1), *pen))
_, c1, s1 = ends["sacrum", "sup"]; a = dims(*ends["sacrum", "sup"]); out("S1 plate depth %.1f width %.1f centre %s" % (a[0], a[1], c1.round(1)))
hm = (G["left"]["hc"] + G["right"]["hc"]) / 2; SS = tilt(s1); PT = np.degrees(np.arctan2(c1[1] - hm[1], c1[2] - hm[2]))
out("SS %.1f PT %.1f PI %.1f (direct %.1f)" % (SS, PT, SS + PT, ang(-np.array([0, s1[1], s1[2]]), hm * [0, 1, 1] - c1 * [0, 1, 1])))
out("lordosis L1sup-S1 %.1f; L1sup-L5inf %.1f; T12inf tilt %.1f" % (SS - tilt(ends[lv[0], "sup"][2]), tilt(ends[lv[4], "inf"][2]) - tilt(ends[lv[0], "sup"][2]), tilt(ends[V_[0], "inf"][2])))
sa = S["sacrum"]; out("sacrum+coccyx z %.1f..%.1f max width %.1f promontory %s" % (sa[:, 2].min(), sa[:, 2].max(), np.ptp(sa[:, 0]), a[2].round(1)))
for z0 in range(785, 925, 4):
    q = sa[abs(sa[:, 2] - z0) < 1.5]; md = q[abs(q[:, 0]) < 4]
    out("   z %d width %.1f midline y %s" % (z0, np.ptp(q[:, 0]), (md[:, 1].min().round(1), md[:, 1].max().round(1)) if len(md) else None))
out("SI gap min R %.2f" % cKDTree(sa).query(R)[0].min())
for a, b in (("femur", "hip bone"), ("femur", "tibia"), ("femur", "patella"), ("tibia", "fibula"), ("tibia", "talus"), ("fibula", "talus"), ("talus", "calcaneus")):
    for side in ("right", "left"):
        A = S[side + " " + a]; dd = cKDTree(S[side + " " + b]).query(A)[0]; near = A[dd < 12]
        out("gap %s %s-%s: min %.2f 5pct(<8mm) %.2f penetration %.2f" % (side, a, b, dd.min(), np.percentile(dd[dd < 8], 5), pene(side + " " + b, near)))
