import bpy,sys,os
sys.argv=["x","--raw",r"C:/Users/USER/Desktop/coding/claude_code_project/blender/testing_25_11_2026_8_skull/renders/tmp_"]
p=r"C:/Users/USER/Desktop/coding/claude_code_project/blender/testing_25_11_2026_8_skull/scripts/view.py"
s=open(p).read().replace('__file__','p'); g={"p":p,"__name__":"__main__"}
exec(s.split("    for k, (d, up)")[0],g)
for k,d in(("o1",(.25,-1,.15)),("o2",(.6,-.8,.5)),("o3",(-.25,-1,.0))): g["shot"](sys.argv[-1]+k+".png",(.0 if k!="o3" else 0,-.16,1.505),d,(0,0,1),.11,900)
