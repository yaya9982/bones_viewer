"""Arm rigs (2026-11-29): blender -b human_upper_body.blend --python rig_arms.py -> human_upper_body_rigged.blend
ArmRig_R / ArmRig_L: Shoulder (ball about the humeral head centre; glenohumeral only, the scapula stays put),
Elbow (hinge about the epicondylar axis, pivot searched, gap-keeping slide), Forearm (radius turns about the radial
head - ulnar head axis). Rest = anatomical (supinated). Shoulder local axes: X flex/extend, Y twist, Z abduct/adduct.
Limits: elbow 0-142, forearm 77 pron + 85 sup = about 150 from supinated (CDC men 20-44; Roaas & Andersson);
shoulder glenohumeral part about 2/3 of elevation (GH:ST 2.37, PMC2841046)."""
import bpy, sys, math, numpy as np
B_ = r"C:/Users/USER/Desktop/coding/claude_code_project/blender/"
sys.path[:0] = [B_ + "testing_25_11_2026_7_lower/scripts", B_ + "testing_25_11_2026_6_arms/scripts"]
import kin, kin2, arms_pose as AP
A = bpy.data.collections["Arms"]; R_ = math.radians


def rig_side(side):
    O = {n: bpy.data.objects[n + "_" + side] for n in ("Humerus", "Ulna", "Radius", "Scapula")}
    sc = kin.Scene(O.values(), step=6); H = kin2.Hinges(sc); M0 = H.M0
    key = lambda n: n + "_" + side
    W = {n: sc.world(key(n), M0) * 1000 for n in O}; S = {n: W[n] for n in ("Humerus", "Ulna", "Radius")}
    c_head, r = AP.head_centre(W["Humerus"]); fr = AP.Frame(S, side); sg = 1 if side == "R" else -1
    # ---- elbow ----
    f, wrist = fr.forearm(S); up = np.array([0, -1.0, 0])                  # bone z = anterior; +X rotation lifts y toward z
    x = fr.ax - f * (fr.ax @ f); x /= np.linalg.norm(x)
    if np.cross(x, f) @ up < 0: x = -x
    xe = fr.ax if fr.ax @ x > 0 else -fr.ax; z = np.cross(xe, f); z /= np.linalg.norm(z); y = np.cross(z, xe)
    Re = np.stack([xe, y, z], 1); angs = (35, 70, 105, 140)
    Mh = M0[key("Humerus")]; bh, bu = sc.B[key("Humerus")], sc.B[key("Ulna")]; E = fr.E / 1000
    iu = np.linalg.inv(M0[key("Ulna")]); ih = np.linalg.inv(Mh)          # BVHs are in mesh-local space
    def dh_(q): return kin.sd(bh, q @ ih[:3, :3].T + ih[:3, 3], .02) * 1000
    def du_(q): return kin.sd(bu, q @ iu[:3, :3].T + iu[:3, 3], .02) * 1000
    U_, Rd = W["Ulna"] / 1000, W["Radius"] / 1000; near = lambda q, r=.04: q[np.linalg.norm(q - E, axis=1) < r]
    Un, Rn = near(U_), near(Rd); C = Un[dh_(Un) < 3]; C = C[:: max(1, len(C) // 220)]; d0 = dh_(C); Zu = Un[::3]
    # 1) ulna: pure hinge (no slide), contact-keeping; pivot + axis tilt searched
    def ulna_cost(k):
        Rk = AP.rot(Re[:, 1], k[2]) @ AP.rot(Re[:, 2], k[3]) @ Re; piv = E + Re @ np.array([0, k[0], k[1]]) / 1000; c = 0
        for ang in (20, 45, 70, 95, 120, 140):
            T = H.rotated(Rk, piv, (ang, 0, 0))
            c += np.mean(np.minimum(np.abs(dh_(C @ T[:3, :3].T + T[:3, 3]) - d0), 6)) + 5 * max(0, .45 - dh_(Zu @ T[:3, :3].T + T[:3, 3]).min())
        return c
    best = None
    for seed in ((0, 0, 0, 0), (4, 4, 0, 0), (8, 8, 8, -8), (4, 4, 8, -6), (2, 6, -6, 6), (6, 2, -4, 4)):
        k, c = kin2.settle_n(ulna_cost, seed, (1, 1, 1.5, 1.5), (16, 16, 15, 15), steps=(2, 1, .5, .25))
        if best is None or c < best[1]: best = (k, c)
    k = best[0]; pe = E + Re @ np.array([0, k[0], k[1]]) / 1000; Re = AP.rot(Re[:, 1], k[2]) @ AP.rot(Re[:, 2], k[3]) @ Re
    print(side, "elbow hinge", k.round(2), "cost/angle %.2f" % (best[1] / 6), "axis", Re[:, 0].round(2), flush=True)
    ang_ = list(range(0, 151, 10))
    print(side, "ulna gaps", [round(float(H.gap_at([key("Humerus")], [key("Ulna")], Re, pe, (a, 0, 0))), 2) for a in ang_], flush=True)
    # ---- forearm axis: both radio-ulnar joints keep their space (closing AND opening penalised) ----
    Rb, U = W["Radius"], W["Ulna"]; y_ = (Rb - fr.E) @ f; rh = Rb[y_ < y_.min() + 8].mean(0); uz = (U - fr.E) @ f; uh = U[uz > uz.max() - 10].mean(0)
    dist_ = Rb[y_ > y_.max() - 30][::2] / 1000; prox = Rb[y_ < y_.min() + 22][::2] / 1000; shaft = Rb[(y_ >= y_.min() + 22) & (y_ <= y_.max() - 30)][::4] / 1000
    f1 = np.cross(f, up); f1 /= np.linalg.norm(f1); f2 = np.cross(f, f1)
    def parts(Rf, p0, a):
        T = H.rotated(Rf, p0 / 1000, (0, -a, 0)); q = lambda z: z @ T[:3, :3].T + T[:3, 3]
        return du_(q(dist_)).min(), du_(q(prox)).min(), du_(q(shaft)).min(), dh_(q(prox)).min()
    def fcost(k):
        p0 = rh + f1 * k[0] + f2 * k[1]; p1 = uh + f1 * k[2] + f2 * k[3]; Rf = kin2.axes(p1 - p0, up); c = 0
        for a in (30, 60, 90, 120, 150):
            dr, pr, sh, rhh = parts(Rf, p0, a)
            c += abs(dr - 1.7) + abs(pr - 1.7) + 4 * max(0, .6 - sh) + 5 * max(0, .5 - rhh) + .3 * max(0, rhh - 1.5) + sum(5 * max(0, .5 - z) for z in (dr, pr))
        return c
    best = None
    for seed in ((0, 0, 0, 0), (0, 0, 2, 2), (0, 0, -2, 2), (0, 0, -2, -2), (0, 0, 2, -2)):
        k, c = kin2.settle_n(fcost, seed, (1,) * 4, (4,) * 4)
        if best is None or c < best[1]: best = (k, c)
    k = best[0]; p0 = rh + f1 * k[0] + f2 * k[1]; p1 = uh + f1 * k[2] + f2 * k[3]; Rf = kin2.axes(p1 - p0, up); print(side, "forearm axis offsets", k)
    for a in (0, 30, 60, 90, 120, 150): print(side, "pronation", a, "DRUJ %.2f PRUJ %.2f shaft %.2f RH %.2f" % parts(Rf, p0, a), flush=True)
    # 2) radius: own driven shift as the elbow bends, kept on the capitulum and in the radial notch
    Cr = Rn[dh_(Rn) < 3]; Cr = Cr[:: max(1, len(Cr) // 150)]; c0 = dh_(Cr)
    Pr = Rn[du_(Rn) < 3.5]; Pr = Pr[:: max(1, len(Pr) // 150)]; p0_ = du_(Pr); Zr = Rn[::3]; Wr = np.vstack([dist_, prox[::2], shaft]); PR = [H.rotated(Rf, p0 / 1000, (0, -x, 0)) for x in (40, 80, 115, 140)]; tab = [(R_(-5), (0, 0, 0))]; v = np.zeros(3)
    for a in ang_:
        T = H.rotated(Re, pe, (a, 0, 0)); Ra = T[:3, :3] @ Re; mv = lambda q: q @ T[:3, :3].T + T[:3, 3]
        def cost(v):
            sh = Ra @ v / 1000; s0 = Re @ v / 1000                  # relative to the ulna the shift is seen in the rest frame
            return (np.mean(np.minimum(np.abs(dh_(mv(Cr) + sh) - c0), 5)) + np.mean(np.minimum(np.abs(du_(Pr + s0) - p0_), 5))
                    + 5 * max(0, .5 - dh_(mv(Zr) + sh).min()) + 5 * max(0, .6 - du_(Zr + s0).min()) + .03 * np.abs(v).sum()
                    + sum(5 * max(0, .35 - du_(Wr @ t[:3, :3].T + t[:3, 3] + s0).min()) + 5 * max(0, .35 - dh_(mv(prox[::2] @ t[:3, :3].T + t[:3, 3]) + sh).min()) for t in PR))
        v, kk = kin2.settle_n(cost, v, (1, 1, 1), (3, 3, 3)) if a else (np.zeros(3), 0); tab.append((R_(a), tuple(v / 1000)))
        M = dict(M0); Tv = T.copy(); Tv[:3, 3] += Ra @ v / 1000; M[key("Radius")] = Tv @ M0[key("Radius")]; M[key("Ulna")] = T @ M0[key("Ulna")]
        print(side, a, "radius shift", v.round(1), "RH %.2f RU %.2f" % tuple(sc.pair(key("Radius"), key(n), M, reach=10) for n in ("Humerus", "Ulna")), flush=True)
    return dict(O=O, c=c_head / 1000, h=fr.h, n=fr.n, ax=fr.ax, Re=Re, pe=pe, tab=tab, pf=p0 / 1000, Rf=Rf, wrist=wrist / 1000, E=fr.E / 1000)


def make(side, d):
    nm = "ArmRig_" + side; old = bpy.data.objects.get(nm)
    if old: bpy.data.objects.remove(old)
    arm = bpy.data.armatures.new(nm); rig = bpy.data.objects.new(nm, arm); A.objects.link(rig); rig.show_in_front = True; arm.display_type = "STICK"
    bpy.context.view_layer.objects.active = rig; bpy.ops.object.mode_set(mode="EDIT"); eb = arm.edit_bones
    Rs = kin2.axes(d["E"] - d["c"], (0, -1, 0))
    sh = kin2.add_bone(eb, "Shoulder", Rs, d["c"], float(np.linalg.norm(d["E"] - d["c"])))
    el = kin2.add_bone(eb, "Elbow", d["Re"], d["pe"], .2, sh); rs = kin2.add_bone(eb, "RadiusShift", d["Re"], d["pe"], .15, el); rs.hide_select = True; kin2.add_bone(eb, "Forearm", d["Rf"], d["pf"], .2, rs)
    bpy.ops.object.mode_set(mode="OBJECT"); bpy.context.view_layer.update()
    kin2.parent_meshes(rig, {"Humerus": "Shoulder", "Ulna": "Elbow", "Radius": "Forearm"}, d["O"])
    kin2.drive_curves(rig, "RadiusShift", "Elbow", "X", d["tab"])
    s = 1 if side == "R" else -1
    # local axes: +X raises the arm forward, -Z raises it sideways, Y twists it (same numbers on the mirrored left rig)
    kin2.limit(rig, "Elbow", x=(0, 142)); kin2.limit(rig, "Forearm", y=(-140, 0))
    kin2.limit(rig, "Shoulder", x=(-40, 110), y=(-60, 45), z=(-100, 8)); rig.pose.bones["Shoulder"].rotation_mode = "YZX"      # twist stays about the shaft at any elevation
    return rig


MX = -0.65e-3                                            # torso pair mirror plane (m)
for n in ("Humerus", "Ulna", "Radius"):                  # left = exact mirror of the right mesh (rebuilt grids differed ~0.1 mm)
    r, l = bpy.data.objects[n + "_R"], bpy.data.objects[n + "_L"]; V, F = kin.mesh_arrays(r); V = V.copy()
    old = kin.mesh_arrays(l)[0]; V[:, 0] = 2 * MX - V[:, 0]; print(n, "left centroid moved mm", np.abs(V.mean(0) - old.mean(0)).max() * 1000)
    me = bpy.data.meshes.new(n + "_L"); me.from_pydata(V.tolist(), [], [t[::-1] for t in F]); me.update()
    for m in l.data.materials: me.materials.append(m)
    for p in me.polygons: p.use_smooth = True
    l.data = me
d = rig_side("R"); make("R", d)
L = {n: bpy.data.objects[n + "_L"] for n in ("Humerus", "Ulna", "Radius", "Scapula")}
import copy
R = bpy.data.objects["ArmRig_R"]; lr = R.copy(); lr.data = R.data.copy(); lr.name = "ArmRig_L"; A.objects.link(lr)
if lr.animation_data:                                    # drivers of the copy must look at the copy
    for fc in lr.animation_data.drivers:
        for v in fc.driver.variables: v.targets[0].id = lr
lr.scale.x = -1; lr.location.x = 2 * MX; bpy.context.view_layer.update()
for n, b in (("Humerus", "Shoulder"), ("Ulna", "Elbow"), ("Radius", "Forearm")):
    r, l = bpy.data.objects[n + "_R"], L[n]                # same local data as the right bone, so the mirrored rig mirrors it
    l.data = r.data; l.parent = lr; l.parent_type = "BONE"; l.parent_bone = b
    l.matrix_parent_inverse = r.matrix_parent_inverse.copy(); l.matrix_basis = r.matrix_basis.copy()
bpy.context.view_layer.update()
UI = kin2.HITS + """import bpy, math
R=math.radians
def ap(side):
    def f(self, context):
        P=bpy.data.objects["ArmRig_"+side].pose.bones; s=self; g=lambda n: getattr(s,n+"_"+side)
        ribs=[o.name for o in bpy.data.objects if o.name.startswith(("Rib","CC")) and o.name.endswith("_"+side)]
        for k in (1,.9,.8,.7,.6,.5,.4,.3,.2,.1,0):          # the arm gives way instead of entering the body
            P["Shoulder"].rotation_euler=(R(g("fwd")*k), R(g("twist")*k), R(-g("side")*k))
            P["Elbow"].rotation_euler=(R(g("elbow")),0,0); P["Forearm"].rotation_euler=(0,R(-g("palm")),0)
            if not _hits(["Humerus_"+side],["Scapula_"+side]+ribs) and not _hits(["Radius_"+side,"Ulna_"+side],ribs): break
    return f
F=(("fwd","Raise forward",-40,110),("side","Raise sideways",-8,100),("twist","Twist upper arm",-60,45),("elbow","Bend elbow",0,142),("palm","Turn palm down",0,140))
class ArmCtl(bpy.types.PropertyGroup):
    __annotations__={n+"_"+s: bpy.props.FloatProperty(name=l, min=a, max=b, default=0, update=ap(s)) for s in "RL" for n,l,a,b in F}
class ARM_PT_panel(bpy.types.Panel):
    bl_label="Arm Controls"; bl_space_type="VIEW_3D"; bl_region_type="UI"; bl_category="Arms"
    def draw(self, context):
        for s,t in (("R","Right"),("L","Left")):
            b=self.layout.box(); b.label(text=t)
            for n,l,_,_ in F: b.prop(context.scene.arm_ctl, n+"_"+s, slider=True)
for c in (ArmCtl, ARM_PT_panel):
    try: bpy.utils.unregister_class(c)
    except Exception: pass
    bpy.utils.register_class(c)
bpy.types.Scene.arm_ctl=bpy.props.PointerProperty(type=ArmCtl)
"""
t = bpy.data.texts.get("arm_controls_ui.py") or bpy.data.texts.new("arm_controls_ui.py"); t.clear(); t.write(UI); t.use_module = True
exec(UI, {"__name__": "u"}); bpy.context.scene.arm_ctl.elbow_R = 90; assert abs(R.pose.bones["Elbow"].rotation_euler.x - 1.5708) < 1e-3; bpy.context.scene.arm_ctl.elbow_R = 0
bpy.ops.wm.save_as_mainfile(filepath=B_ + "testing_25_11_2026_6_arms/human_upper_body_rigged.blend"); print("DONE")
