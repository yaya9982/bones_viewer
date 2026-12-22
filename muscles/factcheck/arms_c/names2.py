import collections
D="C:/Users/USER/Desktop/coding/claude_code_project/blender/testing_25_11_2026_8_skull/refs/a1/bp3d/"
rows=[l.rstrip("\n").split("\t") for l in open(D+"isa_element_parts.txt",encoding="utf-8")][1:]
by=collections.defaultdict(list); cnt=collections.Counter(r[0] for r in rows)
for c,n,f in rows: by[f].append((cnt[c],n,c))
for i in range(1440,1545):
    f="FJ%d"%i
    if f in by: print(f, "|", " / ".join(n for _,n,_ in sorted(by[f])[:2]))
for f in ["FJ1499","FJ1475","FJ1472","FJ1517","FJ1469","FJ1514"]:
    print(f, sorted(by[f])[:5])
import re
for k in by:
    if any(re.search("latissimus|trapezius|palmar aponeur|extensor retinac|bicipital aponeur",n) for _,n,_ in by[k]): print(k, sorted(by[k])[0][1])
