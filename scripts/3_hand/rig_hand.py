"""Rig the hand skeleton: armature with one bone per movable segment, joint pivots at the measured joint
centres, flexion about each bone's local X (toward the palm = negative X), Limit Rotation constraints from
standard clinical range-of-motion values (textbook/AAOS-style figures, not researched in-session).
Rest pose = the CT-derived relaxed pose, so limits are expressed relative to each joint's measured rest flexion."""
import bpy, math, numpy as np
from mathutils import Vector, Matrix

# range of motion from straight (degrees): flex = toward palm, ext = hyperextension, abd = side-to-side
ROM = {
    "MC": {"flex": 0, "ext": 0, "abd": 0},
    "MC4": {"flex": 10, "ext": 0, "abd": 0}, "MC5": {"flex": 20, "ext": 0, "abd": 5},
    "MC1": {"flex": 45, "ext": 30, "abd": 50},          # thumb CMC (saddle)
    "PP": {"flex": 90, "ext": 30, "abd": 20},           # MCP
    "PP1": {"flex": 60, "ext": 10, "abd": 10},          # thumb MCP
    "MP": {"flex": 110, "ext": 0, "abd": 0},            # PIP
    "DP": {"flex": 80, "ext": 10, "abd": 0},            # DIP
    "DP1": {"flex": 80, "ext": 20, "abd": 0},           # thumb IP
}
FIST = {"MC": 0, "PP": 85, "MP": 100, "DP": 65, "MC1": 20, "PP1": 45, "DP1": 60}


def rom(nm):
    return ROM.get(nm) or ROM[nm[:2]]


def pts(nm):
    return np.array([v.co[:] for v in bpy.data.objects[nm].data.vertices], np.float64)


def ends(nm, toward):
    """proximal & distal end points of a long bone (proximal = end nearer 'toward')."""
    P = pts(nm); c = P.mean(0)
    ax = np.linalg.svd(P - c, full_matrices=False)[2][0]
    t = (P - c) @ ax
    a, b = c + ax * t.min(), c + ax * t.max()
    return (a, b) if np.linalg.norm(a - toward) < np.linalg.norm(b - toward) else (b, a)


def thumb_up(ax):
    zp = np.array((0, 0, 1.0)) - ax * ax[2]; zp /= np.linalg.norm(zp)
    rp = np.array((-1.0, 0, 0)) - ax * (-ax[0]); rp /= np.linalg.norm(rp)
    u = math.cos(math.radians(80)) * zp + math.sin(math.radians(80)) * rp
    u -= ax * np.dot(u, ax); return u / np.linalg.norm(u)


def build():
    carp = [n for n in ("Scaphoid", "Lunate", "Triquetrum", "Pisiform", "Trapezium", "Trapezoid", "Capitate", "Hamate")]
    cc = np.mean([pts(n).mean(0) for n in carp], axis=0)
    rays = {1: ["MC1", "PP1", "DP1"]}
    for k in range(2, 6): rays[k] = [f"MC{k}", f"PP{k}", f"MP{k}", f"DP{k}"]
    # joint centres along each ray
    joints = {}
    for k, chain in rays.items():
        prev_ref = cc; E = []
        for nm in chain:
            p, d = ends(nm, prev_ref); E.append((p, d)); prev_ref = d
        J = [E[0][0]]
        for i in range(len(E) - 1): J.append((E[i][1] + E[i + 1][0]) / 2)
        J.append(E[-1][1])
        # rotation centres sit inside the proximal bone's head (centre of curvature), not at the joint gap:
        # MC head r 5.8-6.9 mm (Dumont 2009), PP condyle r ~4.0 mm (Cavadas 2010), DIP ~3 mm (estimate).
        # Thumb CMC saddle centre ~5 mm into the trapezium (estimate).
        R = ([5.0, 7.0 if k == 3 else 6.0, 4.0, 3.0] if len(chain) == 4 else [5.0, 6.0, 4.0])   # MC3 head largest (~6.8 mm)
        for i in range(len(J) - 1):
            if i == 0:
                d0 = (E[0][1] - E[0][0]); d0 /= np.linalg.norm(d0); J[0] = J[0] - d0 * R[0] / 1000
            else:
                dp = (E[i - 1][1] - E[i - 1][0]); dp /= np.linalg.norm(dp); J[i] = J[i] - dp * R[i] / 1000
        joints[k] = J
    # armature
    old = bpy.data.objects.get("HandRig")
    if old:   # detach meshes first, keeping their world placement, then delete the old rig
        for o in list(old.children):
            mw = o.matrix_world.copy(); o.parent = None; o.matrix_world = mw
        bpy.data.objects.remove(old, do_unlink=True)
    arm = bpy.data.armatures.new("HandRig"); rig = bpy.data.objects.new("HandRig", arm)
    bpy.data.collections["Hand"].objects.link(rig)
    arm.display_type = 'STICK'; rig.show_in_front = True
    bpy.context.view_layer.objects.active = rig
    for o in bpy.context.selected_objects: o.select_set(False)
    rig.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    eb = arm.edit_bones
    w = eb.new("Wrist"); w.head = Vector(cc - np.array((0, 0.018, 0))); w.tail = Vector(cc)   # mesh coords are metres
    w.align_roll(Vector((0, 0, 1)))
    rest_info = {}
    for k, chain in rays.items():
        J = joints[k]; parent = w; prev_axis = None; prev_up = None
        for i, nm in enumerate(chain):
            b = eb.new(nm); b.head = Vector(J[i]); b.tail = Vector(J[i + 1])
            ax = (J[i + 1] - J[i]); ax /= np.linalg.norm(ax)
            up = thumb_up(ax) if k == 1 else (np.array((0, 0, 1.0)) - ax * ax[2])
            up /= np.linalg.norm(up)
            b.align_roll(Vector(up)); b.parent = parent; b.use_connect = (i > 0)
            # rest flexion relative to the parent segment (positive = already flexed toward the palm)
            if prev_axis is not None:
                rest = math.degrees(math.atan2(-np.dot(ax, prev_up), np.dot(ax, prev_axis)))
            else:
                rest = 0.0
            rest_info[nm] = rest
            parent = b; prev_axis = ax; prev_up = up
    bpy.ops.object.mode_set(mode='POSE')
    for nm, rest in rest_info.items():
        pb = rig.pose.bones[nm]; pb.rotation_mode = 'XYZ'
        r = rom(nm); pb["rest_flex"] = rest
        c = pb.constraints.new('LIMIT_ROTATION'); c.owner_space = 'LOCAL'; c.use_transform_limit = True
        c.use_limit_x = c.use_limit_y = c.use_limit_z = True
        # flexion = negative X. allowed X range relative to rest: [-(flex-rest), ext+rest]
        c.min_x = -math.radians(max(r["flex"] - rest, 0)); c.max_x = math.radians(r["ext"] + rest)
        c.min_y = c.max_y = 0.0                                         # no axial spin
        c.min_z = -math.radians(r["abd"]); c.max_z = math.radians(r["abd"])
        pb.lock_location = (True, True, True)
    rig.pose.bones["Wrist"].lock_location = (True, True, True)
    bpy.ops.object.mode_set(mode='OBJECT')
    # parent the bone meshes (keep world transform)
    def parent_to(obj_name, bone_name):
        o = bpy.data.objects[obj_name]; mw = o.matrix_world.copy()
        o.parent = rig; o.parent_type = 'BONE'; o.parent_bone = bone_name
        bpy.context.view_layer.update(); o.matrix_world = mw
    for k, chain in rays.items():
        for nm in chain: parent_to(nm, nm)
    for n in carp: parent_to(n, "Wrist")
    for n, host in (("Sesamoid_MC1_a", "PP1"), ("Sesamoid_MC1_b", "PP1"), ("Sesamoid_MC5_a", "PP5")):
        if n in bpy.data.objects: parent_to(n, host)          # sesamoids ride with the volar plate / phalanx
    return rig, rest_info
