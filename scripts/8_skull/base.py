import bpy,sys,os
sys.argv=["x","--raw",r"C:/Users/USER/Desktop/coding/claude_code_project/blender/testing_25_11_2026_8_skull/renders/tmp_"]
p=r"C:/Users/USER/Desktop/coding/claude_code_project/blender/testing_25_11_2026_8_skull/scripts/view.py"
s=open(p).read().replace('__file__','p'); g={"p":p,"__name__":"__main__"}
exec(s.split("    for k, (d, up)")[0],g)

O=bpy.data.objects; D0=sys.argv[-1]
hide=lambda f: [setattr(o,"hide_render",f(o.name)) for o in O if o.type=="MESH"]
sh=g["shot"]
# each view: 10 mm = known scale; ortho so pixel->mm is linear
hide(lambda n: n.startswith(("frontal","left par","right par")) or "tooth" in n or n=="mandible" or n.startswith("hyoid"))
sh(D0+"b1.png",(0,-.085,1.6),(0,0,1),(0,-1,0),.13,1000)
hide(lambda n: "tooth" in n or n=="mandible" or n.startswith("hyoid"))
sh(D0+"b2.png",(0,-.085,1.45),(0,0,-1),(0,-1,0),.13,1000)
hide(lambda n: n!="sphenoid bone")
sh(D0+"b3.png",(0,-.117,1.515),(0,-1,0),(0,0,1),.11,1000)
hide(lambda n: n!="occipital bone")
sh(D0+"b4.png",(0.03,-.075,1.485),(.75,-.45,-.45),(0,0,1),.08,1000)
