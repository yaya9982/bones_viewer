import re,collections,sys,zipfile
D="C:/Users/USER/Desktop/coding/claude_code_project/blender/testing_25_11_2026_8_skull/refs/a1/bp3d/"
src=open("C:/Users/USER/Desktop/coding/claude_code_project/blender/testing_25_11_2026_10_muscles/scripts/build_arms.py").read()
MUS=eval(re.search(r"MUS = (\{.*?\})\n", src, re.S).group(1))
rows=[l.rstrip("\n").split("\t") for l in open(D+"isa_element_parts.txt",encoding="utf-8")][1:]
by=collections.defaultdict(list); cnt=collections.Counter(r[0] for r in rows)
for c,n,f in rows: by[f].append((cnt[c],n,c))
def name(f): return sorted(by[f])[0][1] if f in by else "??"
for m,fs in MUS.items():
    for f in fs: print(f"{m:40s} {f:8s} {name(f)}")
print("\n--- muscle/tendon/retinaculum/aponeurosis files near FJ14xx-15xx not used:")
used={f for fs in MUS.values() for f in fs}
z=zipfile.ZipFile(D+"isa_BP3D_4.0_obj_99.zip"); files={n.split("/")[-1][:-4] for n in z.namelist() if n.endswith(".obj")}
for f in sorted(files):
    if f.endswith("M") or f in used: continue
    nm=name(f)
    if re.search(r"(muscle|tendon|retinac|aponeuro|interosse|lumbrical|palmar|flexor|extensor|bicipital|sheath|fascia)",nm,re.I) and re.search(r"(arm|hand|wrist|digit|finger|pollic|thumb|carp|palm|brach|ulna|radi|humer|forearm|elbow|biceps|triceps|delto|pector|scap|serrat|rhomb|trapez|levator scap|subclav|teres|spinatus|anconeus|supinator|pronator|lumbrical|interosse|lat|retinac|aponeuro)",nm,re.I):
        print(f, nm)
