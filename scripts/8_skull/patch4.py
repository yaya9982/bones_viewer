import os
H=os.path.dirname(os.path.abspath(__file__))+"/"
def sub(f,pairs):
    s=open(H+f).read()
    for a,b in pairs:
        assert s.count(a)==1,(f,s.count(a),a[:60]); s=s.replace(a,b)
    open(H+f,"w").write(s)
sub("build_skull.py",[("near_ = (np.abs(add) < 1.2) & (med > 0);","near_ = (np.abs(add) < 1.2) & (med > 0) & (W[:, 1] < c_[1] - 2);"),("WALL = .7","WALL = 1.0"),
 ('    if n.startswith(("Vomer", "InfConcha"))','    if n.startswith("Vomer") and m.startswith(("Maxilla", "Palatine")): return False\n    if m.startswith("Vomer") and n.startswith(("Maxilla", "Palatine")): return True      # the vomer stands on the palate, it does not cut it\n    if n.startswith(("Vomer", "InfConcha"))')])
sub("rig_head.py",[("(R(d_ * .15), 0, 0)","(0, 0, 0)"),("(0, -.009, 0)), (-R(14), (0, -.002, 0))","(0, 0, 0)), (-R(14), (0, 0, 0))"),("9 if self.jaw<20 else 9-8.5*(self.jaw-20)/14)","9 if self.jaw<24 else max(0,9-(self.jaw-24)))")])
