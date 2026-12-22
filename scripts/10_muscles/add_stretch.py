"""Stretch bones for muscles that cross a joint (post-process on a built file).
  D:/blender.exe -b --factory-startup ../human_skeleton_muscles.blend --python add_stretch.py -- legs|arms
Skinning to the bones alone collapsed two-joint muscles (hamstrings 0.03 of rest volume in a squat, gastrocnemius 0.03 at
hip 110 / knee 135; diag_legs*.py: no weight variant fixed it). Standard rigging answer: one bone per muscle from origin to
insertion, Stretch To with volume preservation (cross-section ~ 1/sqrt(stretch)), the muscle middle follows it, the ends and
bone-contact areas keep the bone weights. The two results are mixed by an Armature modifier in multi-modifier mode
(vertex group MusBlend = mix factor). Kept per muscle only if it lowers the worst |log volume ratio| over the region's poses
without adding more than 10 vertices (per muscle) inside bone; decided per L/R pair. The 9 scoring poses overlap the test
poses, so their volume gains are in-sample (test_*.py random poses are the held-out check). After the pass the left side
takes the mirrored right weights again (mlib.sync_lr), so both sides stretch alike."""
import bpy, sys, os, json, time, numpy as np
from mathutils import Matrix
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__))]
import mlib as L
REGION = sys.argv[-1]; T0 = time.time()
L.LOGF = open(L.HERE + "logs/add_stretch_%s.txt" % REGION, "w"); ob = bpy.data.objects; sc = bpy.context.scene
dg = lambda: bpy.context.evaluated_depsgraph_get()
L.rest_all()
if REGION == "legs":
    COLS = ("Muscles_Leg_R", "Muscles_Leg_L"); PANEL = "leg_ctl"
    POSES = [dict(knee=90), dict(hipf=110, knee=135), dict(hipf=90), dict(hipf=100, knee=130, ank=15), dict(hipa=40), dict(hipt=33, hipf=60),
             dict(ank=-40), dict(hipf=-17), dict(knee=135), dict(toe=40), dict(toe=-40, curl=1), dict(sub=-10)]
else:
    COLS = ("Muscles_Arm_R", "Muscles_Arm_L"); PANEL = "arm_ctl"
    POSES = [dict(elbow=142), dict(fwd=110, elbow=142), dict(side=100, elbow=90), dict(elbow=90, palm=140), dict(fwd=170), dict(side=170),
             dict(twist=60, elbow=90), dict(fwd=-40), dict(fwd=90)]
C = getattr(sc, PANEL)
def setp(p):
    for k in C.bl_rna.properties.keys():
        if k != "rna_type" and isinstance(getattr(C, k), float): setattr(C, k, float(p.get(k[:-2], 0)) if k.endswith(("_R", "_L")) else 0.0)
    bpy.context.view_layer.update()
def ev(o):
    e = o.evaluated_get(dg()); m = e.to_mesh(); V = np.empty(len(m.vertices) * 3); m.vertices.foreach_get("co", V)
    F = np.array([tuple(p.vertices) for p in m.polygons]); e.to_mesh_clear(); M = np.array(o.matrix_world)
    return (V.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]) * 1000, F
def ss(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)

MUS = [o for c in COLS for o in bpy.data.collections[c].objects if any(m.type == "ARMATURE" for m in o.modifiers)]
BON = [x for x in ob if x.type == "MESH" and not x.name.startswith(("M_", "Proxy_", "Tooth_")) and x.visible_get()]
BSET = {x.name: L.Bone(x) for x in BON}
for o in MUS:                                                     # rerun-safe: clear this region's earlier pass only
    for md in [m for m in o.modifiers if m.name.startswith("MusRig")]: o.modifiers.remove(md)
    for g in [g for g in o.vertex_groups if g.name == "MusBlend" or g.name.startswith("Mus_")]: o.vertex_groups.remove(g)
    for k in (0, 1):
        if "MusEnd_%s_%d" % (o.name[2:], k) in ob: bpy.data.objects.remove(ob["MusEnd_%s_%d" % (o.name[2:], k)])
if "MusRig_" + REGION in ob: bpy.data.objects.remove(ob["MusRig_" + REGION])
arm = bpy.data.armatures.new("MusRig_" + REGION); rig = ob.new("MusRig_" + REGION, arm); sc.collection.objects.link(rig)
rig.show_in_front = False; rig.hide_render = True
bpy.context.view_layer.objects.active = rig; bpy.ops.object.mode_set(mode="EDIT")
PLAN, NEAR = {}, {}
ENDS = bpy.data.collections.get("MusRigEnds") or bpy.data.collections.new("MusRigEnds")
if ENDS.name not in sc.collection.children: sc.collection.children.link(ENDS)
for o in MUS:
    P, F = L.mesh_world_mm(o); c = P - P.mean(0); ax = np.linalg.svd(c, full_matrices=False)[2][0]; t = c @ ax; t = (t - t.min()) / (t.max() - t.min())
    ends = [P[t < 0.05].mean(0), P[t > 0.95].mean(0)]; length = float(np.linalg.norm(ends[1] - ends[0]))
    near = [b for b in BSET.values() if np.all(b.lo - 30 < P.max(0)) and np.all(P.min(0) < b.hi + 30)]
    sd, arg, _, _ = L.sd_all(np.array(ends), near, 60.0)
    par = []
    for a in arg:
        bo = ob[a] if a in ob else None
        par.append((bo.parent, bo.parent_bone) if bo is not None and bo.parent is not None and bo.parent.type == "ARMATURE" else (None, ""))
    found = [a_ in ob for a_ in arg]                 # static bones (hip, sacrum, scapula, clavicle) have no rig parent by design: a fixed end is right
    if length < 60 or par[0] == par[1] or not all(found): continue   # no bone within 60 mm: the end would be pinned in space (fact-check C)
    dmin = L.sd_all(P, near, 20.0)[0]
    pin0 = dmin < 1.5; pin1 = (np.abs(t - 0.5) < 0.2) & (dmin > 5.0)
    if not pin1.any(): continue
    s = np.where(pin1, 1.0, 0.0)[None]; s = L.diffuse(np.vstack([s, 1 - s]), F, pin0 | pin1)[0]
    s *= ss(t / 0.12) * ss((1 - t) / 0.12)
    eb = arm.edit_bones.new("Mus_" + o.name[2:]); eb.head = ends[0] / 1000; eb.tail = ends[1] / 1000; eb.use_deform = True
    PLAN[o.name] = dict(ends=ends, par=par, s=s, length=length); NEAR[o.name] = near
bpy.ops.object.mode_set(mode="OBJECT")
L.log("candidates", len(PLAN), "of", len(MUS), "%.0fs" % (time.time() - T0))
ADDED = {}
for on, pl in PLAN.items():
    o = ob[on]; bn = "Mus_" + on[2:]; emp = []
    for k, (pt, (pr, pb)) in enumerate(zip(pl["ends"], pl["par"])):
        e = ob.new("MusEnd_%s_%d" % (on[2:], k), None); e.empty_display_size = 0.005; e.hide_viewport = e.hide_render = True
        ENDS.objects.link(e)
        if pr is not None: e.parent = pr; e.parent_type = "BONE"; e.parent_bone = pb
        bpy.context.view_layer.update(); e.matrix_world = Matrix.Translation(pt / 1000); emp.append(e)
    pbn = rig.pose.bones[bn]
    c1 = pbn.constraints.new("COPY_LOCATION"); c1.target = emp[0]
    c2 = pbn.constraints.new("STRETCH_TO"); c2.target = emp[1]; c2.volume = "VOLUME_XZX"; c2.bulge = 1.0; c2.rest_length = pl["length"] / 1000
    for g in ("MusBlend", bn):
        if g in o.vertex_groups: o.vertex_groups.remove(o.vertex_groups[g])
    gb = o.vertex_groups.new(name="MusBlend"); gm = o.vertex_groups.new(name=bn); n = len(o.data.vertices)
    gm.add(list(range(n)), 1.0, "REPLACE")
    for i in np.nonzero(pl["s"] > 1e-3)[0]: gb.add([int(i)], float(pl["s"][i]), "REPLACE")
    md = o.modifiers.new("MusRig", "ARMATURE"); md.object = rig; md.use_multi_modifier = True; md.vertex_group = "MusBlend"
    o.modifiers.move(len(o.modifiers) - 1, 1)
    mv = [int(i) for i in np.nonzero(pl["s"] > 1e-3)[0]]; ADDED[on] = {}   # stretched vertices can be carried into a bone > 60 mm away at rest
    for g in o.vertex_groups:                                                # (deltoid into the humeral head at fwd90, 14.9 mm): let every collider see them
        if g.name.startswith("SWv_"):
            have = {v.index for v in o.data.vertices if any(x.group == g.index for x in v.groups)}
            ADDED[on][g.name] = [i for i in mv if i not in have]; g.add(ADDED[on][g.name], 1.0, "REPLACE")
bpy.context.view_layer.update()
def score(on_flag):
    for on in PLAN: ob[on].modifiers["MusRig"].show_viewport = on_flag
    setp({}); base = {on: L.vox_vol(*ev(ob[on])) for on in PLAN}; worst = {on: 0.0 for on in PLAN}; ins = {on: 0 for on in PLAN}; vr = {on: [] for on in PLAN}
    for p in POSES:
        setp(p)
        for b in BSET.values(): b.update()
        for on in PLAN:
            V, F = ev(ob[on]); r = L.vox_vol(V, F) / base[on]; vr[on].append(round(r, 2)); worst[on] = max(worst[on], abs(np.log(max(r, 1e-3))))
            sd, arg, _, _ = L.sd_all(V, NEAR[on], 5.0); c = np.nonzero(sd < -0.3)[0]      # sign alone is wrong at thin edges: confirm by parity
            for bn in set(arg[c]): ins[on] += int(BSET[bn].parity_inside(V[c[arg[c] == bn]]).sum())
    setp({})
    for b in BSET.values(): b.update()
    return worst, ins, vr
w0, i0, v0 = score(False); w1, i1, v1 = score(True); KEEP = {}
json.dump(dict(off=[w0, i0, v0], on=[w1, i1, v1]), open(L.HERE + "logs/add_stretch_%s_scores.json" % REGION, "w"))
def pair(on): return [x for x in (on, on[:-2] + ("_L" if on.endswith("_R") else "_R")) if x in PLAN]
for on in PLAN:                                                   # decide per L/R pair so both sides behave the same
    pp = pair(on); keep = sum(w1[x] for x in pp) < sum(w0[x] for x in pp) - 0.1 * len(pp) and sum(i1[x] for x in pp) <= sum(i0[x] for x in pp) + 10 * len(pp)
    keep = keep and len(pp) == 2
    KEEP[on] = dict(keep=bool(keep), off=(round(w0[on], 2), i0[on], v0[on]), on=(round(w1[on], 2), i1[on], v1[on]))
    L.log(on, "KEEP" if keep else "drop", "off |logV| %.2f in %d %s | on %.2f in %d %s" % (w0[on], i0[on], v0[on], w1[on], i1[on], v1[on]))
    if not keep:
        o = ob[on]; o.modifiers.remove(o.modifiers["MusRig"])
        for g in ("MusBlend", "Mus_" + on[2:]): o.vertex_groups.remove(o.vertex_groups[g])
        for g, idx in ADDED[on].items(): o.vertex_groups[g].remove(idx)
        for k in (0, 1): bpy.data.objects.remove(ob["MusEnd_%s_%d" % (on[2:], k)])
        pbn = rig.pose.bones["Mus_" + on[2:]]
        for c_ in list(pbn.constraints): pbn.constraints.remove(c_)
bpy.context.view_layer.objects.active = rig; bpy.ops.object.mode_set(mode="EDIT")
for on, k in KEEP.items():
    if not k["keep"]: arm.edit_bones.remove(arm.edit_bones["Mus_" + on[2:]])
bpy.ops.object.mode_set(mode="OBJECT")
L.log("kept %d of %d" % (sum(k["keep"] for k in KEEP.values()), len(KEEP)))
json.dump(KEEP, open(L.HERE + "logs/add_stretch_%s.json" % REGION, "w"), indent=1)
RIGS = ("LegRig_R", "LegRig_L") if REGION == "legs" else ("ArmRig_R", "ArmRig_L")
L.sync_lr(bpy.data.collections[COLS[0]], bpy.data.collections[COLS[1]], L.rig_mirror(*RIGS))
bpy.ops.wm.save_as_mainfile(filepath=L.HERE + "human_skeleton_muscles.blend", compress=True); L.log("saved DONE %.0fs" % (time.time() - T0))
