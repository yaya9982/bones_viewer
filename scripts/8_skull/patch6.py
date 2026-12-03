"""round-2 fact-check refinements (r2_fc1-3)."""
import os
H = os.path.dirname(os.path.abspath(__file__)) + "/"


def sub(f, pairs):
    s = open(H + f).read()
    for a, b in pairs:
        assert s.count(a) == 1, (f, s.count(a), a[:70]); s = s.replace(a, b)
    open(H + f, "w").write(s)


sub("carve.py", [
    ("ROLL = 0.0", "ROLL = -14.0     # r2_fc1: drum 45 -> ~55-58 deg to the canal floor (Gray 909: 55 deg to the floor of the meatus)"),
    ('[(20, -78.5, 1491.5), (12.5, -67.5, 1492)], 1.9)', '[(20, -78.5, 1491.5), (12.5, -67.5, 1492)], 2.3)'),
    ('[(29.5, -88.5, 1494), (29.5, -88.5, 1500.5), (22, -89, 1502.5), (19, -90.5, 1503), (12, -95, 1504)], 2.3)', '[(29.5, -88.5, 1494), (29.5, -88.5, 1500.5), (22, -89, 1502.5), (19, -90.5, 1503), (12, -95, 1504)], (2.8, 2.1))'),
    ('[(25.5, -164, 1491), (25.2, -157, 1495), (24.5, -145, 1504.5)], (1.55, 1.1)),', '[(25.5, -164, 1491), (25.2, -157, 1495), (24.5, -145, 1504.5)], (1.6, 1.1)),\n         ("infraorbital groove", ["Maxilla_#"], [(25.2, -155, 1498), (24.5, -140, 1507)], 1.2),'),
    ('[(1.6, -166, 1468), (2.4, -163, 1484)], 1.4)]', '[(-.65, -166, 1468), (2.4, -163, 1484)], (2.2, 1.2))]'),
])
sub("build_skull.py", [
    ("(30, -160.9, 1499.8), (33.5, -159.4, 1498.4)]", "(30, -160.9, 1499.8), (34.5, -156, 1499), (38, -153, 1501.5), (41, -150, 1504)]"),
    ('for bn in ("Maxilla_",):', 'for bn in ("Maxilla_", "Zygomatic_"):'),
    ("(zip(R_[:4], R_[1:5]) if bn[0] == \"M\" else zip(R_[4:-1], R_[5:]))", "(zip(R_[:4], R_[1:5]) if bn[0] == \"M\" else zip(R_[4:-1], R_[5:]))"),
    ("(1.7 if a[1] < toB((0, -160.5, 0))[1] else 1.2))", "(1.7 if a[1] < toB((0, -160.5, 0))[1] else 1.2 if bn[0] == \"Z\" else 1.4))"),
    ('''D["InfConcha_R"] = (''', '''for nm_, pt_ in (("Frontal", (-.9, -95, 512.7)), ("Parietal_L", (-1.6, 71.3, 580.6)), ("Sphenoid", (-1, -47.5, 499))):     # r2_fc2 pinholes / slit: local closing
    l, d = D[nm_]; c_ = (np.array(pt_) / H).astype(int) - l; sl_ = tuple(slice(max(int(v) - 24, 0), int(v) + 24) for v in c_); d[sl_] = closed(d[sl_].copy(), .8)
D["InfConcha_R"] = ('''),
])
sub("skull_load.py", [
    ('''V, F = P["Nasal_L"]; u = V[:, 0] - MX; V = V.copy(); V[:, 0] += .6 * step(u, 2, 6);''', '''V, F = P["Nasal_L"]; u = V[:, 0] - MX; V = V.copy(); V[:, 0] += (.6 + .7 * step(V[:, 2], 1518, 1526)) * step(u, 2, 6);'''),
    ('''    for n in ROOT:                                                        # second molars''', '''    for q in (33, 43):                                                    # canine roots tipped 4 deg distally: they touched the lateral incisor roots (r2_fc1)
        n = "Tooth_%d" % q; V, F = P[n]; p, a, _ = tooth_axis(q, V); c = p + a * ROOT[n][2]; d = np.array((np.sign(V[:, 0].mean() - MX) * .8, .6, 0)); k = np.cross(a, d); k /= np.linalg.norm(k)
        th = np.radians(4); K_ = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]]); Rm = np.eye(3) + np.sin(th) * K_ + (1 - np.cos(th)) * K_ @ K_
        if ((V - c) @ Rm.T @ a - (V - c) @ a).mean() < 0 or (((V - c) @ Rm.T - (V - c)) @ d)[((V - c) @ a) > 5].mean() < 0: Rm = Rm.T
        P[n] = (c + (V - c) @ Rm.T, F); Vo, Fo, cr_, f_ = ROOT[n]; ROOT[n] = (c + (Vo - c) @ Rm.T, Fo, cr_, f_)
    for n in ROOT:                                                        # second molars'''),
])
sub("rig_head.py", [
    ('''UI = """import bpy, math''', '''for n_ in ("Jaw.slide", "Atlas.slide"):                                   # typed values cannot leave the solved path (r2_fc2)
    pb = rig.pose.bones[n_]; c_ = pb.constraints.new("LIMIT_LOCATION"); c_.owner_space = "LOCAL"; c_.use_transform_limit = True
    fc_ = {f.array_index: f for f in rig.animation_data.drivers if f.data_path == 'pose.bones["%s"].location' % n_}
    for i_, ax_ in enumerate("xyz"):
        ks = [k.co[1] for k in fc_[i_].keyframe_points] if i_ in fc_ else [0.0]; setattr(c_, "use_min_" + ax_, True); setattr(c_, "use_max_" + ax_, True); setattr(c_, "min_" + ax_, min(ks) - 1e-5); setattr(c_, "max_" + ax_, max(ks) + 1e-5)
for n_, yl in (("HyoidBone", 4.05), ("HyoidNod", 0.0)):
    pb = rig.pose.bones[n_]; c_ = pb.constraints.new("LIMIT_ROTATION"); c_.owner_space = "LOCAL"; c_.use_limit_x = c_.use_limit_y = c_.use_limit_z = True; c_.min_y, c_.max_y = -R(yl), R(yl)
    c_ = pb.constraints.new("LIMIT_LOCATION"); c_.owner_space = "LOCAL"
    for ax_ in "xyz": setattr(c_, "use_min_" + ax_, True); setattr(c_, "use_max_" + ax_, True)
UI = """import bpy, math'''),
])
open(H + "../CREDITS.txt", "w", encoding="utf8").write("""CREDITS AND LICENCES
Bones and teeth: BodyParts3D, © The Database Center for Life Science licensed under CC Attribution 4.0 International.
  https://dbarchive.biosciencedbc.jp/en/bodyparts3d/lic.html   licence: https://creativecommons.org/licenses/by/4.0/   (release 4.0, part-of and is-a sets)
Costal cartilages 8-10 and both hands: BodyParts3D surfaces from Wikimedia Commons, © The Database Center for Life Science,
  CC Attribution-ShareAlike 2.1 Japan: https://creativecommons.org/licenses/by-sa/2.1/jp/deed.en
  These meshes are ShareAlike: if you share this file or derivatives of those meshes, share them under CC BY-SA 2.1 JP (or compatible).
Ear ossicles: OpenEar Dataset (2018), ear EPSILON. Sieber D, Erfurt P, John S, Ribeiro dos Santos G, Schurzig D, Sørensen MS, Lenarz T.
  Zenodo, DOI 10.5281/zenodo.1473724 ; article: Scientific Data 6:180297 (2019), DOI 10.1038/sdata.2018.297 ; licence CC BY 4.0
CHANGES (all parts): resampled as signed-distance fields, split into separate closed bones with 0.2-1.5 mm joint gaps; uniform scale 0.97834
(ossicles true size; right ossicles mirrored from the left; left hand mirrored from the right). Skull: left maxilla mirrored from the right;
left nasal shifted; palate halves stretched to the midline and split on the midline plane; vomer and palatine processes trimmed;
cheek arches and jaw rami widened; hyoid horns splayed; tooth roots shortened, canine roots tipped, second molars shifted, lower cheek teeth
settled into contact; infraorbital rim, tooth sockets, 17 canals, the middle-ear cavity and the jaw-joint fossa (cut along the jaw's path) constructed.
""")
print("patched6")
