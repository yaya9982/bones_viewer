import bpy, numpy as np
ob = bpy.data.objects; sc = bpy.context.scene
for t in ("arm_controls_ui.py", "hand_controls_R.py", "hand_controls_L.py"): exec(bpy.data.texts[t].as_string(), {"__name__": "ui"})
def snap(): bpy.context.view_layer.update(); return {n: np.array(ob[n].matrix_world) for n in ("Scapula_R", "Clavicle_R", "Humerus_R")}
a = snap(); sc.arm_ctl.side_R = 100; sc.arm_ctl.fwd_R = 0; b = snap()
for n in a: print(n, "moved", round(float(np.abs(a[n] - b[n]).max()), 4), "constraints", [c.type for c in ob[n].constraints], "drivers", bool(ob[n].animation_data and ob[n].animation_data.drivers))
print("ArmRig_R bones", [b.name for b in ob["ArmRig_R"].data.bones])
