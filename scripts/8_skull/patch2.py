import os
H = os.path.dirname(os.path.abspath(__file__)) + "/"


def sub(f, pairs):
    s = open(H + f).read()
    for a, b in pairs:
        assert s.count(a) == 1, (f, s.count(a), a[:70]); s = s.replace(a, b)
    open(H + f, "w").write(s)


sub("carve.py", [("- w_ * w_ * 1.5 / 4; n = ((c < 0)", "- w_ * w_ * 1.5 / 4\n                n = ((c < 0)")])
sub("skull_load.py", [
    ('''    V, F = P["Nasal_R"]; W = V.copy(); W[:, 0] = 2 * MX - W[:, 0]; P["Nasal_L"] = (W, [f[::-1] for f in F])          # so the nasal fits the mirrored maxilla (fc2)''',
     '''    V, F = P["Nasal_L"]; u = V[:, 0] - MX; V = V.copy(); V[:, 0] += .6 * step(u, 2, 6); P["Nasal_L"] = (V, F)          # reach the mirrored maxilla (fc2)'''),
    ('("Maxilla_L", 1.3, 7.), ("Maxilla_R", 1.3, 7.), ("Palatine_L", 1.2, 7.), ("Palatine_R", 1.2, 7.), ("Nasal_L", .35, 5.), ("Nasal_R", .35, 5.))', '("Maxilla_L", 2.2, 8.), ("Maxilla_R", 2.2, 8.), ("Palatine_L", 1.9, 8.), ("Palatine_R", 1.9, 8.))'),
])
sub("build_skull.py", [
    ("f_ = [Q[:, k] / H - lm[k] for k in range(3)]; i_ = [np.clip(np.round(v).astype(int), 0, dm_.shape[k] - 1) for k, v in enumerate(f_)]; m_ = np.minimum(m_, dm_[tuple(i_)])",
     "m_ = np.minimum(m_, BT.sample(type('g', (), dict(lo=lm * H, h=H)), dm_, Q[:, 0], Q[:, 1], Q[:, 2], outside=9.))"),
])
sub("rig_head.py", [
    ('hy = kin2.add_bone(eb, "HyoidBone", UPR, PA, .015, a)', 'hy = kin2.add_bone(eb, "HyoidBone", UPR, PA, .015, a); kin2.add_bone(eb, "HyoidNod", UPR, PA, .012, hy)'),
    ('for n in ("Atlas.slide", "Jaw.slide", "HyoidBone")', 'for n in ("Atlas.slide", "Jaw.slide", "HyoidBone", "HyoidNod")'),
    ('mp["Hyoid"] = "HyoidBone"', 'mp["Hyoid"] = "HyoidNod"'),
    ('''for n_ in ("Jaw.slide", "Atlas.slide", "HyoidBone",''', '''kin2.drive_curves(rig, "HyoidNod", "Head", "X", [(R(d_), (R(d_ * .8), 0, 0)) for d_ in (-5, 0, 10)], prop="rotation_euler", smooth=False)     # and 80 % of the nod
for n_ in ("Jaw.slide", "Atlas.slide", "HyoidNod", "HyoidBone",'''),
    ('n_.endswith((".slide", "Bone"))', 'n_.endswith((".slide", "Bone", "Nod"))'),
])
print("patched2")
