"""blender -b human_skeleton_stage3.blend --python rig_head.py -> human_skeleton.blend (this folder).
Rig: Atlas (turn) > Head (nod, small turn) > Jaw (opens, condyles slide forward and down the eminence).
Solved here, stored as native driver curves. TMJ kept >= 1.4 mm clear, C1-C2 >= its rest gap (max .3)."""
import bpy, sys, math, numpy as np
B_ = r"C:/Users/USER/Desktop/coding/claude_code_project/blender/"; D_ = B_ + "testing_25_11_2026_8_skull/"
sys.path[:0] = [B_ + "testing_25_11_2026_5_torso/scripts", B_ + "testing_25_11_2026_7_lower/scripts", D_ + "scripts"]
import build_torso as BT, skull_load as SL, kin, kin2
BT.prepare(); o, sc = BT.ST["o"], BT.ST["sc"]; toM = lambda v: (np.array(v, float) - o) * sc / 1000
OB = bpy.data.objects; R = math.radians
SK = [x for c in bpy.data.collections["Skull"].children for x in c.objects]; low = [x for x in SK if x.name == "Mandible" or x.name.startswith(("Tooth_3", "Tooth_4"))]
UPR = kin2.axes((0, 0, 1), (0, -1, 0)); FWD = kin2.axes((0, -1, 0), (0, 0, 1))
PJ = toM((SL.MX, -95, 1501 + SL.RAISE)); PH = toM((SL.MX, -70.2, 1491 + SL.RAISE))
c2 = kin.mesh_arrays(OB["C2"])[0]; den = c2[c2[:, 2] > c2[:, 2].max() - .008]; PA = np.array((den[:, 0].mean(), den[:, 1].mean(), c2[:, 2].max() - .004)); print("dens axis", (PA * 1000).round(1))
if "SkullRig" in OB: bpy.data.objects.remove(OB["SkullRig"])
arm = bpy.data.armatures.new("SkullRig"); rig = bpy.data.objects.new("SkullRig", arm); bpy.data.collections["Skull"].objects.link(rig); bpy.context.view_layer.objects.active = rig
bpy.ops.object.mode_set(mode="EDIT"); eb = arm.edit_bones
a = kin2.add_bone(eb, "Atlas", UPR, PA, .03); as_ = kin2.add_bone(eb, "Atlas.slide", UPR, PA, .02, a); h = kin2.add_bone(eb, "Head", UPR, PH, .06, as_)
j = kin2.add_bone(eb, "Jaw", FWD, PJ, .06, h); kin2.add_bone(eb, "Jaw.slide", FWD, PJ, .04, j)
hy = kin2.add_bone(eb, "HyoidBone", UPR, PA, .015, a); kin2.add_bone(eb, "HyoidNod", UPR, PA, .012, hy)                      # hangs from the skull base: follows head turns
for n in ("Atlas.slide", "Jaw.slide", "HyoidBone", "HyoidNod"): eb[n].hide_select = True
bpy.ops.object.mode_set(mode="OBJECT")
mp = {x.name: ("Jaw.slide" if x in low else "Head") for x in SK if x.name != "Hyoid" and x.type == "MESH"}; mp["C1"] = "Atlas.slide"; mp["Hyoid"] = "HyoidNod"; kin2.parent_meshes(rig, mp, OB)

# --- jaw: rotation + forward glide .38 mm/deg (13 mm at 34), height found so the condyles keep clear ---
FACE = ("Sphenoid", "Maxilla_L", "Maxilla_R", "Zygomatic_L", "Zygomatic_R"); TB = ("Temporal_L", "Temporal_R"); OPEN = 34
s = kin.Scene([OB[n] for n in ("Mandible",) + TB + FACE], step=12); H = kin2.Hinges(s)


def T(deg, f, dz):
    M = H.rotated(FWD, PJ, (-deg, 0, 0)); M[:3, 3] += np.array((0, -f, dz)) / 1000; return M


def gapJ(M, others):
    Mm = dict(H.M0); Mm["Mandible"] = M @ H.M0["Mandible"]; return float(min(s.pair(x, "Mandible", Mm, reach=6) for x in others))


V_ = s.V["Mandible"]; mx = SL.MX * sc / 1000; u_ = np.abs(V_[:, 0] - (SL.MX - o[0]) * sc / 1000); top = V_[:, 2] > V_[:, 2].max() - .022; cond = top & (V_[:, 1] > PJ[1] - .010); lo_, hi_ = u_[cond].min(), u_[cond].max(); keep = cond & (u_ > lo_ + .36 * (hi_ - lo_))
print("condyle |x| %.1f..%.1f" % (lo_ * 1000, hi_ * 1000))


def gapC(M):
    """centre + lateral condyle only: the medial wall is cut to the path in build_skull (fc2)"""
    W = V_[keep] @ M[:3, :3].T + M[:3, 3]; return float(min(kin.sd(s.B[x], W, .012).min() for x in TB) * 1000)


mats_ = []
tab = [(0.0, (0, 0, 0))]; dz = 0.0; print("rest TMJ %.2f" % gapJ(np.eye(4), TB))
for deg in range(2, OPEN + 1, 2):
    f = .38 * deg; z = dz + .4
    while gapC(T(deg, f, z)) < 1.45 and z > -14: z -= .1
    dz = z; M = T(deg, f, z); mats_.append(M.tolist()); tab.append((-R(deg), tuple((M[:3, :3] @ FWD).T @ (np.array((0, -f, z)) / 1000))))
    if deg % 6 == 0 or deg == OPEN: print("open", deg, "fwd %.1f dz %.1f TMJ %.2f face %.2f" % (f, z, gapJ(M, TB), gapJ(M, FACE)), 'centre+lat %.2f' % gapC(M), flush=True)
import json; json.dump(dict(mats=mats_, cond=[0, float(V_[cond][:, 1].mean() * 1000), float(V_[cond][:, 2].max() * 1000)], xmid=float((lo_ + hi_) * 500), xmed=float((lo_ + .40 * (hi_ - lo_)) * 1000)), open(D_ + "scripts/sweep.json", "w"))
kin2.limit(rig, "Jaw", x=(-OPEN, 0)); kin2.drive_curves(rig, "Jaw.slide", "Jaw", "X", sorted(tab))

# --- atlas turn about the dens; height follows the facets ---
s2 = kin.Scene([OB[n] for n in ("C1", "C2")], step=3); H2 = kin2.Hinges(s2); g0 = float(s2.pair("C1", "C2", H2.M0, reach=6)); tgt = min(g0, .3); print("C1-C2 rest gap %.2f" % g0); t2 = [(0.0, (0, 0, 0))]
for sg in (1, -1):
    up = 0.0
    for deg in range(4, 37, 4):
        z = up - .2
        while True:
            M = H2.rotated(UPR, PA, (0, sg * deg, 0)); M[2, 3] += z / 1000; Mm = dict(H2.M0); Mm["C1"] = M @ H2.M0["C1"]; g = float(s2.pair("C1", "C2", Mm, reach=6))
            if g >= tgt - .02 or z > 6: break
            z += .1
        up = max(z, -1.0); t2.append((R(sg * deg), (0, up / 1000, 0))); print("turn", sg * deg, "lift %.1f gap %.2f" % (up, g), flush=True)
kin2.limit(rig, "Atlas", y=(-36, 36)); kin2.limit(rig, "Head", x=(-4.5, 9), y=(-2, 2))
kin2.drive_curves(rig, "HyoidBone", "Head", "Y", [(-R(4), (0, -R(4), 0)), (0., (0, 0, 0)), (R(4), (0, R(4), 0))], prop="rotation_euler", smooth=False)     # follows all of the head turn
for n_ in ("Jaw.slide", "Atlas.slide", "HyoidNod", "HyoidBone", "Jaw", "Head", "Atlas"):
    pb = rig.pose.bones[n_]; pb.lock_location = (True,) * 3; pb.lock_scale = (True,) * 3
    if n_.endswith((".slide", "Bone", "Nod")): pb.lock_rotation = (True,) * 3
    if n_ in ("Jaw", "Head", "Atlas"):
        c_ = pb.constraints.new("LIMIT_LOCATION"); c_.owner_space = "LOCAL"; c_.use_transform_limit = True
        for ax_ in "xyz":
            setattr(c_, "use_min_" + ax_, True); setattr(c_, "use_max_" + ax_, True)
    if n_.endswith(".slide"):
        c_ = pb.constraints.new("LIMIT_ROTATION"); c_.owner_space = "LOCAL"; c_.use_limit_x = c_.use_limit_y = c_.use_limit_z = True; kin2.drive_curves(rig, "Atlas.slide", "Atlas", "Y", sorted(t2))

for n_ in ("Jaw.slide", "Atlas.slide"):                                   # typed values cannot leave the solved path (r2_fc2)
    pb = rig.pose.bones[n_]; c_ = pb.constraints.new("LIMIT_LOCATION"); c_.owner_space = "LOCAL"; c_.use_transform_limit = True
    fc_ = {f.array_index: f for f in rig.animation_data.drivers if f.data_path == 'pose.bones["%s"].location' % n_}
    for i_, ax_ in enumerate("xyz"):
        ks = [k.co[1] for k in fc_[i_].keyframe_points] if i_ in fc_ else [0.0]; setattr(c_, "use_min_" + ax_, True); setattr(c_, "use_max_" + ax_, True); setattr(c_, "min_" + ax_, min(ks) - 1e-5); setattr(c_, "max_" + ax_, max(ks) + 1e-5)
for n_, yl in (("HyoidBone", 4.05), ("HyoidNod", 0.0)):
    pb = rig.pose.bones[n_]; c_ = pb.constraints.new("LIMIT_ROTATION"); c_.owner_space = "LOCAL"; c_.use_limit_x = c_.use_limit_y = c_.use_limit_z = True; c_.min_y, c_.max_y = -R(yl), R(yl)
    c_ = pb.constraints.new("LIMIT_LOCATION"); c_.owner_space = "LOCAL"
    for ax_ in "xyz": setattr(c_, "use_min_" + ax_, True); setattr(c_, "use_max_" + ax_, True)
UI = """import bpy, math
R=math.radians
F=(("jaw","Open jaw",0,34),("nod","Nod (forward +)",-4.5,9),("turn","Turn head",-38,38))
def ap(self, context):
    P=bpy.data.objects["SkullRig"].pose.bones
    n=min(self.nod, 9 if self.jaw<24 else max(0,9-(self.jaw-24)))               # a wide-open mouth cannot also be nodded onto the neck          # combined limits give way
    P["Jaw"].rotation_euler=(R(-self.jaw),0,0); P["Head"].rotation_euler=(R(n),R(self.turn*2/38),0); P["Atlas"].rotation_euler=(0,R(self.turn*36/38),0)
class HeadCtl(bpy.types.PropertyGroup):
    __annotations__={n: bpy.props.FloatProperty(name=l,min=a,max=b,default=0,update=ap) for n,l,a,b in F}
class HEAD_PT_panel(bpy.types.Panel):
    bl_label="Head Controls"; bl_space_type="VIEW_3D"; bl_region_type="UI"; bl_category="Head"
    def draw(self, context):
        for n,*_ in F: self.layout.prop(context.scene.head_ctl,n,slider=True)
for c in (HeadCtl, HEAD_PT_panel):
    try: bpy.utils.unregister_class(c)
    except Exception: pass
    bpy.utils.register_class(c)
bpy.types.Scene.head_ctl=bpy.props.PointerProperty(type=HeadCtl)
"""
t = bpy.data.texts.get("head_controls_ui.py") or bpy.data.texts.new("head_controls_ui.py"); t.clear(); t.write(UI); t.use_module = True; t.use_fake_user = True
bpy.ops.wm.save_as_mainfile(filepath=D_ + "human_skeleton.blend", compress=True); print("SAVED")
