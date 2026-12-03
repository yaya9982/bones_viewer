import os
H = os.path.dirname(os.path.abspath(__file__)) + "/"


def sub(f, pairs):
    s = open(H + f).read()
    for a, b in pairs:
        assert s.count(a) == 1, (f, s.count(a), a[:70]); s = s.replace(a, b)
    open(H + f, "w").write(s)


sub("carve.py", [
    ("if wl: w_ = np.maximum(1.5 - np.abs(d[sl] - (c - wl[0])), 0) / 1.5; d[sl] = np.minimum(d[sl], c - wl[0]) - w_ * w_ * 1.5 / 4",
     "if wl:\n                    g_ = toB(np.array(wl[0]) + (0, 0, RAISE))\n                    if s == 'R': g_[:, 0] = 2 * MX - g_[:, 0]\n                    cw = caps(X, g_[0], g_[1], wl[1]).astype(np.float32); w_ = np.maximum(1.5 - np.abs(d[sl] - cw), 0) / 1.5; d[sl] = np.minimum(d[sl], cw) - w_ * w_ * 1.5 / 4"),
    ("[(7.6, -111.5, 1529), (8.8, -113, 1529), (15, -122, 1529), (16.5, -124.2, 1529)], 2.1, 1.5)", "[(6.8, -110.1, 1529), (16.6, -124.2, 1529)], 2.1, [(10.4, -115.3, 1529), (12.8, -118.7, 1529)], 3.4)"),
    ('[(1.2, -166, 1468), (1.2, -163, 1484)], 1.5)]', '[(1.6, -166, 1468), (2.4, -163, 1484)], 1.4)]'),
])
sub("build_skull.py", [
    ("cr + start - t), 2.0)", "cr + start - t), 1.2)"),
    ("[(15.5, -167, 1503), (20, -164.3, 1502), (26, -162.3, 1501.4), (31, -160, 1501.4), (36.2, -156.7, 1501.8), (39.2, -152.6, 1503.8), (42.3, -149.5, 1506.9)]", "[(15.5, -167, 1503), (20, -164.3, 1501.9), (26, -162.3, 1500.8), (30, -160.9, 1499.8), (33.5, -159.4, 1498.4)]"),
    ('for bn in ("Maxilla_", "Zygomatic_"):', 'for bn in ("Maxilla_",):'),
    ('''D["InfConcha_R"] = (''', '''l, d = D["Vomer"]; z = (np.arange(d.shape[2]) + l[2]) * H; d[:] = np.maximum(d, (1479.6 + SL.RAISE - o[2]) * sc - z[None, None, :])     # it hung through the palate
D["InfConcha_R"] = ('''),
    ('''e[tuple(ix.T)] = np.where(cutv, np.maximum(v_, add - 3 * (1 - med)), v_)''', '''e[tuple(ix.T)] = np.where(cutv, np.maximum(v_, add - 3 * (1 - med)), v_); near_ = (np.abs(add) < 1.2) & (med > 0); b_ = BT.blur(e, .5 / H); t_ = tuple(ix[near_].T); e[t_] = b_[t_]'''),
])
sub("rig_head.py", [
    ("[(R(d_), (R(d_ * .8), 0, 0)) for d_ in (-5, 0, 10)]", "[(R(d_), (R(d_ * .15), 0, 0)) for d_ in (-5, 0, 10)]"), ("# and 80 % of the nod", "# a little of the nod"),
    ("(0, -.007, 0)), (-R(14), (0, -.0015, 0))", "(0, -.009, 0)), (-R(14), (0, -.002, 0))"),
    ("n=self.nod*(1-.35*max(self.nod,0)/9*self.jaw/34*abs(self.turn)/38)", "n=min(self.nod, 9 if self.jaw<20 else 9-8.5*(self.jaw-20)/14)               # a wide-open mouth cannot also be nodded onto the neck"),
])
print("patched3")
