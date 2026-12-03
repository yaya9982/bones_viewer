import bpy; print(bpy.data.texts["hand_controls_ui.py"].as_string()); r=bpy.data.objects["HandRig"]
print("WRISTLIM",[(c.type,[round(getattr(c,k),3) for k in("min_x","max_x","min_z","max_z")]) for c in r.pose.bones["Wrist"].constraints])
print("DRIVERS",len(r.animation_data.drivers) if r.animation_data else 0)
