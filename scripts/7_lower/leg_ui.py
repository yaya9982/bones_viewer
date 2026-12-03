import bpy
B_ = r"C:/Users/USER/Desktop/coding/claude_code_project/blender/"
for t in list(bpy.data.texts):
    if t.name.startswith("foot_controls"): bpy.data.texts.remove(t)
import sys; sys.path.insert(0, B_ + "testing_25_11_2026_7_lower/scripts"); import kin2
UI = kin2.HITS + """import bpy, math
R=math.radians
F=(("hipf","Hip: forward",-17,110),("hipa","Hip: sideways",-20,40),("hipt","Hip: twist",-33,33),("knee","Bend knee",0,135),("ank","Ankle: toes up",-40,15),("sub","Heel: evert",-10,5),("toe","Toes up",-40,40),("curl","Toe curl",0,1))
def ap(s_):
    def f(self, context):
        g=lambda n: getattr(self, n+"_"+s_); P=bpy.data.objects["LegRig_"+s_].pose.bones; Q=bpy.data.objects["FootRig_"+s_].pose.bones; o="L" if s_=="R" else "R"
        for k in (1,.9,.8,.7,.6,.5,.4,.3,.2,.1,0):          # the hip gives way instead of bones entering each other
            P["Hip"].rotation_euler=(R(g("hipf")*k),R(g("hipt")*k),R(-g("hipa")*k)); P["Knee"].rotation_euler=(R(-g("knee")),0,0); P["Ankle"].rotation_euler=(R(g("ank")),0,0)
            if not _hits(["Femur_"+s_],["HipBone_"+s_]) and not _hits(["Femur_"+s_,"Tibia_"+s_,"Talus_"+s_,"Calcaneus_"+s_,"MT1_"+s_],["Femur_"+o,"Tibia_"+o,"Talus_"+o,"Calcaneus_"+o,"MT1_"+o,"HipBone_"+o]): break
        Q["Subtalar"].rotation_euler=(0,R(-g("sub")),0)
        for k in range(1,6):
            Q["PP%d"%k].rotation_euler.x=R(g("toe"))
            for n in ("MP%d"%k,"DP%d"%k):
                if n in Q:
                    c=next(c for c in Q[n].constraints if c.type=="LIMIT_ROTATION"); Q[n].rotation_euler.x=c.min_x*g("curl")
    return f
class LegCtl(bpy.types.PropertyGroup):
    __annotations__={n+"_"+s: bpy.props.FloatProperty(name=l, min=a, max=b, default=0, update=ap(s)) for s in "RL" for n,l,a,b in F}
class LEG_PT_panel(bpy.types.Panel):
    bl_label="Leg Controls"; bl_space_type="VIEW_3D"; bl_region_type="UI"; bl_category="Legs"
    def draw(self, context):
        for s,t in (("R","Right"),("L","Left")):
            b=self.layout.box(); b.label(text=t)
            for n,*_ in F: b.prop(context.scene.leg_ctl, n+"_"+s, slider=True)
for c in (LegCtl, LEG_PT_panel):
    try: bpy.utils.unregister_class(c)
    except Exception: pass
    bpy.utils.register_class(c)
bpy.types.Scene.leg_ctl=bpy.props.PointerProperty(type=LegCtl)
"""
t = bpy.data.texts.get("leg_controls_ui.py") or bpy.data.texts.new("leg_controls_ui.py"); t.clear(); t.write(UI); t.use_module = True
exec(UI, {"__name__": "u"}); c = bpy.context.scene.leg_ctl
for k in list(type(c).__annotations__): setattr(c, k, 1); setattr(c, k, 0)
if "arm_controls_ui.py" not in bpy.data.texts:
    with bpy.data.libraries.load(B_ + "testing_25_11_2026_6_arms/human_upper_body_rigged.blend") as (src, dst): dst.texts = ["arm_controls_ui.py"]
for t in bpy.data.texts: t.use_fake_user = True; t.use_module = True
bpy.ops.wm.save_mainfile(); print("UI OK")
