import os
H=os.path.dirname(os.path.abspath(__file__))+"/"; s=open(H+"build_skull.py").read()
a="        s = over(D[n], D[m])\n        if s is None: continue\n        A, Bm = d[s[0]]"
assert s.count(a)==1
s=s.replace(a,"        if n.startswith(('Maxilla', 'Palatine')) and m.startswith(('Maxilla', 'Palatine')) and n[-1] != m[-1]:      # palate halves meet on the midline plane\n            x_ = ((np.arange(d.shape[0]) + l[0]) * H - MX) * (1 if n[-1] == 'L' else -1); e = np.maximum(e, (.15 - x_)[:, None, None].astype(np.float32)); continue\n"+a)
open(H+"build_skull.py","w").write(s)
