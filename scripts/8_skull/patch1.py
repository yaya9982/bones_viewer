"""fact-check corrections (fc1-fc3) applied to the build scripts, once."""
import os
H = os.path.dirname(os.path.abspath(__file__)) + "/"


def sub(f, pairs):
    s = open(H + f).read()
    for a, b in pairs:
        assert s.count(a) == 1, (f, s.count(a), a[:70]); s = s.replace(a, b)
    open(H + f, "w").write(s)


sub("carve.py", [
    ("R = np.array([[.2604, -.3777, -.8885], [.2929, .9078, -.3001], [.9200, -.1821, .3471]]); T = np.array([73.59, -94.171, 1478.604])",
     "R = np.array([[.2297, -.2358, -.9442], [-.3585, .8815, -.3074], [.9049, .4091, .1179]]); T = np.array([73.683, -80.704, 1476.689])     # fc1 refit (pitch); checked by oss_chk.py"),
    ("ROLL = 12.0      # deg about the AP axis: drum 70 -> ~62 deg to the horizontal (textbook ~55; a3's compromise roll)", "ROLL = 0.0"),
    ("cav = np.maximum(np.minimum(chain, ell), plane)", "w_ = np.maximum(1.0 - np.abs(chain - ell), 0); cav = np.maximum(np.minimum(chain, ell) - w_ * w_ / 4, plane)"),
    ("r = np.array((2.1, 5.2, 5.8))", "r = np.array((2.0, 4.8, 5.4))"),
    ('"""TUBES: (bone list, native path on the LEFT, radius); both sides. Filled in after looking at the first build."""',
     '"""TUBES: (bone list, native path on the LEFT, radius or (r0, r1)[, wall added first]); both sides."""'),
    ("for nm, bones, path, r in TUBES:", "for nm, bones, path, r, *wl in TUBES:\n        r0, r1 = r if isinstance(r, tuple) else (r, r); r = max(r0, r1)"),
    ("sl = box(l, d.shape, H, q.min(0) - r - 1, q.max(0) + r + 1)", "sl = box(l, d.shape, H, q.min(0) - r - 3, q.max(0) + r + 3)"),
    ("c = np.minimum.reduce([caps(X, a, e, r) for a, e in zip(q[:-1], q[1:])]).astype(np.float32)",
     "k_ = len(q) - 1; rr = [r0 + (r1 - r0) * i / k_ for i in range(k_ + 1)]; c = np.minimum.reduce([caps(X, a, e, rr[i], rr[i + 1]) for i, (a, e) in enumerate(zip(q[:-1], q[1:]))]).astype(np.float32)\n                if wl: w_ = np.maximum(1.5 - np.abs(d[sl] - (c - wl[0])), 0) / 1.5; d[sl] = np.minimum(d[sl], c - wl[0]) - w_ * w_ * 1.5 / 4"),
    ('[(8.8, -110.5, 1529), (10.8, -131, 1529)], 2.2)', '[(7.6, -111.5, 1529), (8.8, -113, 1529), (15, -122, 1529), (16.5, -124.2, 1529)], 2.1, 1.5)'),
    ('[(30, -88, 1494), (29.5, -88.5, 1504), (23, -93.5, 1506), (16, -101, 1506)], 2.7)', '[(29.5, -88.5, 1494), (29.5, -88.5, 1500.5), (22, -89, 1502.5), (19, -90.5, 1503), (12, -95, 1504)], 2.3)'),
    ('("carotid canal", ["Temporal_#"]', '("carotid canal", ["Temporal_#", "Sphenoid", "Occipital"]'),
    ('[(41.5, -83, 1482), (41.2, -82.3, 1496), (43, -79.5, 1502)], .9)', '[(41.5, -79, 1490), (41.5, -79.5, 1498), (43, -79.5, 1502)], .9)'),
    ('[(25.5, -164, 1491), (25.2, -157, 1495), (24.5, -145, 1504.5)], 1.1)]', '[(25.5, -164, 1491), (25.2, -157, 1495), (24.5, -145, 1504.5)], (1.55, 1.1)),\n         ("incisive canal", ["Maxilla_#"], [(1.2, -166, 1468), (1.2, -163, 1484)], 1.5)]'),
])
sub("skull_load.py", [
    ('''    for n in ("Temporal", "Zygomatic"):''',
     '''    V, F = P["Nasal_R"]; W = V.copy(); W[:, 0] = 2 * MX - W[:, 0]; P["Nasal_L"] = (W, [f[::-1] for f in F])          # so the nasal fits the mirrored maxilla (fc2)
    for n, s_, r_ in (("Maxilla_L", 1.3, 7.), ("Maxilla_R", 1.3, 7.), ("Palatine_L", 1.2, 7.), ("Palatine_R", 1.2, 7.), ("Nasal_L", .35, 5.), ("Nasal_R", .35, 5.)):   # close the midline slit by a smooth stretch
        V, F = P[n]; sg = 1 if n.endswith("L") else -1; u = (V[:, 0] - MX) * sg; V = V.copy(); V[:, 0] -= sg * s_ * (1 - step(u, 0, r_)) * step(-V[:, 2], -1502 if n[0] != "N" else -9e3, -1494 if n[0] != "N" else -8e3); P[n] = (V, F)
    for n in ("Temporal", "Zygomatic"):'''),
    ('''    up = np.array((0, 0, RAISE))''',
     '''    for n in ROOT:                                                        # second molars out of crossbite, lower cheek teeth settled into contact (scripts/settle.py)
        q = int(n[6:]); sg = 1 if q // 10 in (2, 3) else -1; mv = np.array((sg * {17: 1.4, 27: 1.4, 37: -.6, 47: -.6}.get(q, 0), 0, SETTLE.get(q, 0.)))
        P[n] = (P[n][0] + mv, P[n][1]); V, F, cr, fac = ROOT[n]; ROOT[n] = (V + mv, F, cr, fac)
    up = np.array((0, 0, RAISE))'''),
    ('''def step(x, a, b)''', '''SF = os.path.join(HERE, "settle.json"); SETTLE = {int(k): v for k, v in __import__("json").load(open(SF)).items()} if os.path.exists(SF) else {}


def step(x, a, b)'''),
])
sub("build_skull.py", [
    (".2), .35, .6), (D[n], WALL, .6)", ".2), .35, -.2), (D[n], WALL, -.2)"),
    ("cr + start - t), 1.2)", "cr + start - t), 2.0)"),
    ('''RIM = (0, 1.4, -.9) + np.array([(15.5, -167, 1503), (20, -164.5, 1502), (25, -163, 1501.2), (30, -161.5, 1500.4), (33.5, -160.5, 1499.6)]) + (0, 0, SL.RAISE)''',
     '''for n in [x for x in D if isT(x)]:                                       # alveolar crest capped 1.8 mm past each CEJ (bevelled over 3 mm)
    q = int(n[6:]); jaw = "Mandible" if q > 30 else ("Maxilla_R" if q < 20 else "Maxilla_L"); p, a, _ = SL.tooth_axis(q, R0[n][0]); p, cr = toB(p), R0[n][2] * sc; s = over(D[jaw], D[n])
    if s is None: continue
    t = (pts(D[n][0], D[n][1].shape)[s[1]] - p) @ a; dt = D[n][1][s[1]]; D[jaw][1][s[0]] = np.maximum(D[jaw][1][s[0]], np.where(dt < 2.1, cr - .2 - t - np.maximum(dt - 1.2, 0) * 1.5, -9))
D["InfConcha_R"] = (D["InfConcha_R"][0], closed(D["InfConcha_R"][1], .8)); l, d = D["Frontal"]; X = (np.array((-.9, -95, 512.7)) / H).astype(int) - l
for s in "LR":
    l, d = D["Palatine_" + s]; y = ((np.arange(d.shape[1]) + l[1]) * H)[None, :, None]; z = ((np.arange(d.shape[2]) + l[2]) * H)[None, None, :]
    d[:] = np.maximum(d, np.minimum(y - (-114 - o[1]) * sc, z - (1496 - o[2]) * sc))     # oversized sphenoidal process clipped (fc3)
RIM = (0, 1.2, -.3) + np.array([(15.5, -167, 1503), (20, -164.3, 1502), (26, -162.3, 1501.4), (31, -160, 1501.4), (36.2, -156.7, 1501.8), (39.2, -152.6, 1503.8), (42.3, -149.5, 1506.9)]) + (0, 0, SL.RAISE)'''),
    ('''    l, d = D["Maxilla_" + s]; R_ = RIM.copy()''', '''  for bn in ("Maxilla_", "Zygomatic_"):
    l, d = D[bn + s]; R_ = RIM.copy()'''),
    ('''np.linalg.norm(X - a - t[..., None] * ab, axis=-1) - 1.8)''', '''np.linalg.norm(X - a - t[..., None] * ab, axis=-1) - (1.7 if a[1] < toB((0, -160.5, 0))[1] else 1.2))'''),
    ('''    d[sl] = smin(d[sl], c, 5.0)''', '''    d[sl] = smin(d[sl], c, 5.0) if bn[0] == "M" else smin(d[sl], c, 3.0)'''),
    ('''for a, b in zip(R_[:-1], R_[1:]):''', '''for a, b in (zip(R_[:4], R_[1:5]) if bn[0] == "M" else zip(R_[4:-1], R_[5:])):'''),
    ('''bone, _ = BT.materials()''', '''cr_ = bpy.data.texts.get("CREDITS") or bpy.data.texts.new("CREDITS"); cr_.clear(); cr_.write(open(D_ + "CREDITS.txt", encoding="utf8").read()); cr_.use_fake_user = True
bone, _ = BT.materials()'''),
    ('''    g2 = vdb.FloatGrid(float(e.max())); g2.copyFromArray(e, ijk=(0, 0, 0)); p, tr, qd''',
     '''    if n.startswith("Temporal"):                                           # deeper fossa roof (superior space 2.5 mm) + medial wall cleared along the jaw's path (sweep.json from rig_head.py)
        lm, dm_ = D["Mandible"]; s = over(D[n], (lm + (0, 0, 3), dm_)); e[s[0]] = np.maximum(e[s[0]], 1.5 - dm_[s[1]])
        if os.path.exists(D_ + "scripts/sweep.json"):
            S_ = json.load(open(D_ + "scripts/sweep.json")); ix = np.argwhere(e < .6); W = (ix + l) * H; c_ = (np.array(S_["cond"]) - (0, 0, 0)); sgx = 1 if n.endswith("L") else -1
            ok = (np.abs((W[:, 0] - MX) * sgx - S_["xmid"]) < 14) & (np.abs(W[:, 1] - c_[1]) < 24) & (np.abs(W[:, 2] - c_[2]) < 18); ix, W = ix[ok], W[ok]; med = np.clip((S_["xmed"] - (W[:, 0] - MX) * sgx) / 1.5 + 1, 0, 1); m_ = np.full(len(W), 9.)
            for M_ in S_["mats"]:
                Mi = np.linalg.inv(np.array(M_)); Q = (W / 1000 @ Mi[:3, :3].T + Mi[:3, 3]) * 1000; f_ = [Q[:, k] / H - lm[k] for k in range(3)]; i_ = [np.clip(np.round(v).astype(int), 0, dm_.shape[k] - 1) for k, v in enumerate(f_)]; m_ = np.minimum(m_, dm_[tuple(i_)])
            add = 1.5 - m_; cutv = (add > 0) & (med > 0); v_ = e[tuple(ix.T)]; e[tuple(ix.T)] = np.where(cutv, np.maximum(v_, add - 3 * (1 - med)), v_)
    if n in ("Mandible", "Maxilla_L", "Maxilla_R"):                            # thin blades left between sockets are blurred away, sockets re-cut
        T_ = [x for x in D if isT(x) and ((x[6] in "34") if n == "Mandible" else (x[6] == ("2" if n.endswith("L") else "1")))]; b_ = BT.blur(e, .35 / H).astype(np.float32)
        for x in T_:
            s = over(D[n], D[x])
            if s: e[s[0]] = np.where(D[x][1][s[1]] < 2.1, np.maximum(b_[s[0]], e[s[0]] * 0 + .2 - D[x][1][s[1]]), e[s[0]])
        for x in T_:
            s = over(D[n], D[x])
            if s: e[s[0]] = np.maximum(e[s[0]], .2 - D[x][1][s[1]])
    g2 = vdb.FloatGrid(float(e.max())); g2.copyFromArray(e, ijk=(0, 0, 0)); p, tr, qd'''),
    ('''def smin(a, b, k)''', '''def closed(d, r):
    """morphological closing (pinholes narrower than 2r)"""
    g = vdb.FloatGrid(float(d.max())); g.copyFromArray(d - r, ijk=(0, 0, 0)); p, t, q = g.convertToPolygons(isovalue=0.); q = np.asarray(q); T_ = np.vstack([np.asarray(t).reshape(-1, 3), q[:, [0, 1, 2]], q[:, [0, 2, 3]]])
    x = np.asarray(p)[T_]
    if np.einsum("ij,ij->i", x[:, 0], np.cross(x[:, 1], x[:, 2])).sum() < 0: T_ = T_[:, ::-1]
    G = vdb.FloatGrid.createLevelSetFromPolygons(np.asarray(p, np.float64) * H, triangles=T_.astype(np.uint32), transform=vdb.createLinearTransform(H), halfWidth=9.0); a = np.empty(d.shape, np.float32); G.copyToArray(a, ijk=(0, 0, 0)); return np.minimum(d, a + r)


def smin(a, b, k)'''),
])
s = open(H + "build_skull.py").read(); i = s.index('for s_ in "LR":   '); j = s.index('log("jaws + rim + palate done")'); s = s[:i] + s[j:]; s = s.replace(" l, d = D[\"Frontal\"]; X = (np.array((-.9, -95, 512.7)) / H).astype(int) - l", ""); open(H + "build_skull.py", "w").write(s)
sub("rig_head.py", [
    ("z = dz + .8", "z = dz + .4"),
    ("while gapJ(T(deg, f, z), TB) < 1.4 and z > -14: z -= .2", "while gapC(T(deg, f, z)) < 1.45 and z > -14: z -= .1"),
    ('''tab = [(0.0, (0, 0, 0))]; dz = 0.0;''', '''V_ = s.V["Mandible"]; mx = SL.MX * sc / 1000; u_ = np.abs(V_[:, 0] - (SL.MX - o[0]) * sc / 1000); top = V_[:, 2] > V_[:, 2].max() - .022; cond = top & (V_[:, 1] > PJ[1] - .010); lo_, hi_ = u_[cond].min(), u_[cond].max(); keep = cond & (u_ > lo_ + .36 * (hi_ - lo_))
print("condyle |x| %.1f..%.1f" % (lo_ * 1000, hi_ * 1000))


def gapC(M):
    """centre + lateral condyle only: the medial wall is cut to the path in build_skull (fc2)"""
    W = V_[keep] @ M[:3, :3].T + M[:3, 3]; return float(min(kin.sd(s.B[x], W, .012).min() for x in TB) * 1000)


mats_ = []
tab = [(0.0, (0, 0, 0))]; dz = 0.0;'''),
    ("dz = z; M = T(deg, f, z);", "dz = z; M = T(deg, f, z); mats_.append(M.tolist());"),
    ("gapJ(M, TB), gapJ(M, FACE)), flush=True)", "gapJ(M, TB), gapJ(M, FACE)), 'centre+lat %.2f' % gapC(M), flush=True)"),
    ('kin2.limit(rig, "Jaw", x=(-OPEN, 0))', '''import json; json.dump(dict(mats=mats_, cond=[0, float(V_[cond][:, 1].mean() * 1000), float(V_[cond][:, 2].max() * 1000)], xmid=float((lo_ + hi_) * 500), xmed=float((lo_ + .40 * (hi_ - lo_)) * 1000)), open(D_ + "scripts/sweep.json", "w"))
kin2.limit(rig, "Jaw", x=(-OPEN, 0))'''),
    ("z = up - .6", "z = up - .2"),
    ('kin2.limit(rig, "Head", x=(-5, 10), y=(-4, 4))', '''kin2.limit(rig, "Head", x=(-4.5, 9), y=(-2, 2))
kin2.drive_curves(rig, "HyoidBone", "Head", "Y", [(-R(4), (0, -R(4), 0)), (0., (0, 0, 0)), (R(4), (0, R(4), 0))], prop="rotation_euler", smooth=False)     # follows all of the head turn
kin2.drive_curves(rig, "HyoidBone", "Jaw", "X", [(-R(34), (0, -.006, 0)), (-R(14), (0, -.001, 0)), (0., (0, 0, 0))])                                     # drops 6 mm as the mouth opens
for n_ in ("Jaw.slide", "Atlas.slide", "HyoidBone", "Jaw", "Head", "Atlas"):
    pb = rig.pose.bones[n_]; pb.lock_location = (True,) * 3; pb.lock_scale = (True,) * 3
    if n_.endswith((".slide", "Bone")): pb.lock_rotation = (True,) * 3
    if n_ in ("Jaw", "Head", "Atlas"):
        c_ = pb.constraints.new("LIMIT_LOCATION"); c_.owner_space = "LOCAL"; c_.use_transform_limit = True
        for ax_ in "xyz":
            setattr(c_, "use_min_" + ax_, True); setattr(c_, "use_max_" + ax_, True)
    if n_.endswith(".slide"):
        c_ = pb.constraints.new("LIMIT_ROTATION"); c_.owner_space = "LOCAL"; c_.use_limit_x = c_.use_limit_y = c_.use_limit_z = True'''),
    ('("nod","Nod (forward +)",-5,10),("turn","Turn head",-40,40))', '("nod","Nod (forward +)",-4.5,9),("turn","Turn head",-38,38))'),
    ('''n=self.nod*(1-.35*max(self.nod,0)/10*self.jaw/34*abs(self.turn)/40)''', '''n=self.nod*(1-.35*max(self.nod,0)/9*self.jaw/34*abs(self.turn)/38)'''),
    ('R(self.turn*.1*(1-max(n,0)/10))', 'R(self.turn*2/38)'), ('R(self.turn*.9)', 'R(self.turn*36/38)'),
])
open(H + "../CREDITS.txt", "w", encoding="utf8").write("""Bones and teeth: BodyParts3D, (c) The Database Center for Life Science licensed under CC Attribution 4.0 International.
  https://dbarchive.biosciencedbc.jp/en/bodyparts3d/lic.html  (release 4.0; costal margins 8-10: BodyParts3D via Wikimedia Commons, CC BY-SA 2.1 JP)
Ear ossicles: OpenEar, ear EPSILON. Sieber D, Erfurt P, John S, Ribeiro dos Santos G, Schurzig D, Sorensen MS, Lenarz T. CC BY 4.0.
  DOI 10.5281/zenodo.1473724 ; article DOI 10.1038/sdata.2018.297
Changes: resampled and split into separate bones; scaled 0.97834 (ossicles true size, mirrored for the right); left maxilla and nasal mirrored from the right;
cheek arches and jaw rami widened; hyoid horns splayed; tooth roots shortened, second molars shifted, lower cheek teeth settled; orbit rim, sockets, canals and middle-ear cavity constructed.
Hand layout: BodyParts3D (CC BY-SA 2.1 JP, Wikimedia Commons).
""")
print("patched")
