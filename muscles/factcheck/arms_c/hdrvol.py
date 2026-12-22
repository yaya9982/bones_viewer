import zipfile,re,json
z=zipfile.ZipFile('C:/Users/USER/Desktop/coding/claude_code_project/blender/testing_25_11_2026_8_skull/refs/a1/bp3d/isa_BP3D_4.0_obj_99.zip')
src=open("C:/Users/USER/Desktop/coding/claude_code_project/blender/testing_25_11_2026_10_muscles/scripts/build_arms.py").read()
MUS=eval(re.search(r"MUS = (\{.*?\})\n", src, re.S).group(1))
J=json.load(open("C:/Users/USER/Desktop/coding/claude_code_project/blender/testing_25_11_2026_10_muscles/logs/build_arms.json"))["muscles"]
out={}
for m,fs in MUS.items():
    v=0; nm=[]
    for f in fs:
        h=z.read('isa_BP3D_4.0_obj_99/%s.obj'%f).decode(errors='replace')[:2000]
        v+=float(re.search(r"Volume\(cm3\): ([\d.]+)",h).group(1)); nm.append(re.search(r"English name : (.*)",h).group(1).strip())
        b=re.search(r"Bounds\(mm\): \(([-\d.]+)",h).group(1)
    j=J.get("M_%s_R"%m,{}); out[m]=dict(hdr=v,vol_src=j.get("vol_src"),vol_sdf=j.get("vol_sdf"))
    print(f"{m:38s} hdr {v:8.2f} src {j.get('vol_src')!s:8} sdf {j.get('vol_sdf')!s:8} ratio_src/hdr {j.get('vol_src',0)/v:5.2f}  {nm}")
json.dump(out,open("hdr_vol.json","w"),indent=1)
