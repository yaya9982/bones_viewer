"""Foot rig (2026-11-29): blender -b human_foot.blend --python rig_foot.py   -> stage1 with FootRig.
Talus = root. Subtalar axis 42 deg up / 23 deg medial (Isman & Inman; PMC6978465) through the talar head; MTP, PIP, DIP
hinges with searched pivots and gap-keeping slides. +X = dorsiflexion. Limits: research a1/a3 (hallux MTP 70/40, IP 60;
lesser MTP 40/40, PIP 35, DIP 60 - lesser toes UNVERIFIED textbook; subtalar inversion 10 / eversion 5: bone-level total 13.9+-3.5, PMC6978465)."""
import bpy, sys, math, numpy as np
B_ = r"C:/Users/USER/Desktop/coding/claude_code_project/blender/"
sys.path.insert(0, B_ + "testing_25_11_2026_7_lower/scripts"); import kin, kin2
objs = {o.name: o for o in bpy.data.collections["Foot"].all_objects if o.type == "MESH" and o.name not in kin.SKIP}
sc = kin.Scene(objs.values(), step=8); H = kin2.Hinges(sc); M0 = H.M0
W = {n: sc.world(n, M0) for n in objs}; up = np.array([0, 0, 1.0]); J = {}


def axis(n):
    P = W[n]; c = P.mean(0); a = np.linalg.svd(P - c, full_matrices=False)[2][0]; a = a if a[1] > 0 else -a
    t = (P - c) @ a; return c + a * t.min(), c + a * t.max(), a


for k in range(1, 6):
    ch = [n for n in ("MT%d" % k, "PP%d" % k, "MP%d" % k, "DP%d" % k) if n in objs]
    for par, cn in zip(ch, ch[1:]):
        pa, pb, pax = axis(par); ca, cb, cax = axis(cn); R0 = kin2.axes(cb - ca, up)
        rest = math.degrees(math.asin(np.clip(np.cross(pax, cax) @ R0[:, 0], -1, 1)))        # + = dorsiflexed vs parent
        if cn[:2] == "PP": lo, hi = (-40, 70) if k == 1 else (-40, 40)                         # zero = rest, sole flat
        elif cn == "DP1": lo, hi = -60 - rest, max(-rest, 0)
        elif cn[:2] == "MP": lo, hi = -35 - rest, max(-rest, 0)
        else: lo, hi = -60 - rest, max(-rest, 0)
        lo, hi = max(min(lo, 0), -60), min(hi, 70); r = {"PP1": 9, "DP1": 5}.get(cn, 5 if cn[:2] == "PP" else 3)
        ang = [a for a in (lo, lo / 2, hi / 2, hi) if abs(a) > 1]
        b = H.best_pivot([par], [cn], R0, pb - pax * r / 1000, ang, (-3, 0, 3) if r > 4 else (-1.5, 0, 1.5), (-2, 0, 2) if r > 4 else (-1, 0, 1))
        J[cn] = dict(par=par, R0=R0, piv=b[3], lo=lo, hi=hi, len=float(np.linalg.norm(cb - ca)))
        print("%-4s rest %.0f limits %.0f..%.0f pivot (%.1f,%.1f) max slide %.1f" % (cn, rest, lo, hi, b[1], b[2], b[0]), flush=True)
# subtalar: everything but the talus turns about the axis near the talar head centre
T = W["Talus"]; dn = np.linalg.norm(T - W["Navicular"].mean(0), axis=1); head = T[dn < np.percentile(dn, 12)].mean(0)
near = ["Calcaneus", "Navicular", "Cuboid"]; best = None          # axis searched inside Isman & Inman mean +- 1 SD (41+-9, 23+-11)
for inc in (34, 42, 50):
    for dev in (12, 23, 34):
        i_, d_ = math.radians(inc), math.radians(dev)
        ax = np.array([-math.sin(d_) * math.cos(i_), math.cos(d_) * math.cos(i_), math.sin(i_)]); R_ = kin2.axes(ax, up)
        for dx in (-6, -3, 0, 3, 6):
            for dz in (-6, -3, 0, 3, 6, 9):
                piv = head + R_ @ np.array([dx, 0, dz]) / 1000
                g = []
                for a in (10, -5, 5):
                    g.append(H.gap_at(["Talus"], near, R_, piv, (0, a, 0)))
                    if best and min(g) < best[0]: break
                if best is None or min(g) > best[0]: best = (min(g), dx, dz, piv, g, (inc, dev), R_)
Rst = best[6]
print("subtalar axis (incl, dev)", best[5], "pivot", best[1:3], "gaps at 10,-5,5:", [round(float(x), 2) for x in best[4]], flush=True)
old = bpy.data.objects.get("FootRig")
if old: bpy.data.objects.remove(old)
arm = bpy.data.armatures.new("FootRig"); rig = bpy.data.objects.new("FootRig", arm); bpy.data.collections["Foot"].objects.link(rig)
arm.display_type = "STICK"; rig.show_in_front = True; bpy.context.view_layer.objects.active = rig
bpy.ops.object.mode_set(mode="EDIT"); eb = arm.edit_bones
root = kin2.add_bone(eb, "Talus_root", kin2.axes((0, 1, 0), up), T.mean(0), .03)
st = kin2.add_bone(eb, "Subtalar", Rst, best[3], .05, root)
for n, j in J.items(): kin2.add_bone(eb, n, j["R0"], j["piv"], j["len"], eb.get(j["par"]) or st)
bpy.ops.object.mode_set(mode="OBJECT"); bpy.context.view_layer.update()
kin2.parent_meshes(rig, {n: ("Talus_root" if n == "Talus" else n if n in J else "Subtalar") for n in objs}, objs)
kin2.limit(rig, "Talus_root"); kin2.limit(rig, "Subtalar", y=(-5, 10)); kin.add_slide_bones(rig, list(J))
for n, j in J.items():
    kin2.limit(rig, n, x=(j["lo"], j["hi"]), z=(-5, 5) if n[:2] == "PP" else (0, 0))
    tab = [(math.radians(a), 0.0 if a == 0 else H.slide([j["par"]], [n], j["R0"], j["piv"], (a, 0, 0), lo=-2, hi=2.5, it=10))
           for a in sorted(set(np.linspace(j["lo"], j["hi"], 7)) | {0.0})]
    kin.drive_slide(rig, n, tab); print(n, [(round(math.degrees(a)), round(s, 1)) for a, s in tab], flush=True)
kin2.add_follower(rig, "Sesamoids", "PP1", [objs["Sesamoid_med"], objs["Sesamoid_lat"]], 1.0)
# and they also ride out radially so they follow the MT1 head instead of entering it
pb, pp = rig.pose.bones["Sesamoids"], rig.pose.bones["PP1"]; K = []
for a in np.linspace(J["PP1"]["lo"], J["PP1"]["hi"], 9):
    pp.rotation_euler.x = math.radians(a); lo, hi = -3.0, 4.0
    d = np.array([0, math.sin(math.radians(a * 1.0)), -math.cos(math.radians(a * 1.0))])
    for _ in range(9):
        m = (lo + hi) / 2; pb.location = d * m / 1000; M = sc.mats()
        if min(sc.pair("MT1", n, M) for n in ("Sesamoid_med", "Sesamoid_lat")) < .7: lo = m
        else: hi = m
    K.append((math.radians(a), d * hi / 1000)); print("sesamoid", round(a), round(hi, 2))
pp.rotation_euler.x = 0; pb.location = (0, 0, 0)
for i in (1, 2):
    fc = pb.driver_add("location", i); dr = fc.driver; dr.type = "SUM"; v = dr.variables.new(); v.type = "TRANSFORMS"
    t = v.targets[0]; t.id = rig; t.bone_target = "PP1"; t.transform_type = "ROT_X"; t.transform_space = "LOCAL_SPACE"
    for m in list(fc.modifiers): fc.modifiers.remove(m)
    while len(fc.keyframe_points): fc.keyframe_points.remove(fc.keyframe_points[0])
    for a, d in K: fc.keyframe_points.insert(a, d[i]).interpolation = "LINEAR"
    fc.update()
UI = """import bpy, math
RIG="FootRig"; R=math.radians
def apply(self, context):
    P=bpy.data.objects[RIG].pose.bones; s=context.scene.foot_ctl
    def rng(n, t):
        c=next(c for c in P[n].constraints if c.type=="LIMIT_ROTATION"); return (c.max_x if t>0 else -c.min_x)*t
    P["Subtalar"].rotation_euler=(0, R(-5*s.evert) if s.evert>0 else R(-10*s.evert), 0)
    for k in range(1,6):
        v=s.big_toe if k==1 else s.toes; P["PP%d"%k].rotation_euler.x=rng("PP%d"%k, v)
        for n in ("MP%d"%k,"DP%d"%k):
            if n in P: P[n].rotation_euler.x=rng(n, -s.curl)
class FootCtl(bpy.types.PropertyGroup):
    big_toe: bpy.props.FloatProperty(name="Big toe (up +)", min=-1, max=1, default=0, update=apply)
    toes: bpy.props.FloatProperty(name="Toes (up +)", min=-1, max=1, default=0, update=apply)
    curl: bpy.props.FloatProperty(name="Toe curl", min=0, max=1, default=0, update=apply)
    evert: bpy.props.FloatProperty(name="Heel (evert + / invert -)", min=-1, max=1, default=0, update=apply)
class FOOT_PT_panel(bpy.types.Panel):
    bl_label="Foot Controls"; bl_space_type="VIEW_3D"; bl_region_type="UI"; bl_category="Foot"
    def draw(self, context):
        for n in ("big_toe","toes","curl","evert"): self.layout.prop(context.scene.foot_ctl, n, slider=True)
for c in (FootCtl, FOOT_PT_panel):
    try: bpy.utils.unregister_class(c)
    except Exception: pass
    bpy.utils.register_class(c)
bpy.types.Scene.foot_ctl=bpy.props.PointerProperty(type=FootCtl)
"""
t = bpy.data.texts.get("foot_controls_ui.py") or bpy.data.texts.new("foot_controls_ui.py"); t.clear(); t.write(UI); t.use_module = True
# +Y must invert: the medial border (MT1 base) rises, the lateral (MT5) does not
_T = H.rotated(Rst, best[3], (0, 10, 0)); dz = lambda n: (_T[:3, :3] @ W[n].mean(0) + _T[:3, 3] - W[n].mean(0))[2]
assert dz("MT1") > dz("MT5"), (dz("MT1"), dz("MT5"))
bpy.ops.wm.save_as_mainfile(filepath=B_ + "testing_25_11_2026_4_foot/human_foot_stage1.blend"); print("DONE")
