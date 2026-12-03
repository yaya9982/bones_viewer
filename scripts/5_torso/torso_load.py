"""Load the BodyParts3D 4.0 per-part OBJs (DBCLS archive, CC BY 4.0; refs/stl/a3/dbcls_obj).
BP3D is built from a 2 mm MRI of one adult male (supine), hand-edited (PMC2686534).
Native frame (measured by agent a3): mm, +Z up, -Y anterior, -X = subject's right."""
import numpy as np, os, re, struct

ROOT = os.path.join(os.path.dirname(__file__), "..", "refs", "stl")
OBJ = os.path.join(ROOT, "a3", "dbcls_obj")
ORD = ["first", "second", "third", "fourth", "fifth", "sixth", "seventh", "eighth", "ninth", "tenth",
       "eleventh", "twelfth"]


def read_obj(path):
    V, F = [], []
    with open(path) as fh:
        for ln in fh:
            if ln.startswith("v "):
                V.append([float(x) for x in ln.split()[1:4]])
            elif ln.startswith("f "):
                F.append([int(t.split("/")[0]) - 1 for t in ln.split()[1:]])
    return np.array(V), F


def short_name(long):
    """'left third rib' -> 'Rib3_L', 'sixth thoracic vertebra' -> 'T6', disk of X -> 'Disc_X_below'."""
    s = long
    if s == "atlas": return "C1"
    if s == "axis": return "C2"
    if s == "manubrium": return "Manubrium"
    if s == "body of sternum": return "SternumBody"
    if s == "xiphoid process": return "Xiphoid"
    m = re.match(r"intervertebral disk of (axis|(\w+) (cervical|thoracic) vertebra)", s)
    if m:
        up = "C2" if m.group(1) == "axis" else short_name(m.group(1))
        return "Disc_" + up                       # disc BELOW that vertebra
    m = re.match(r"(\w+) (cervical|thoracic) vertebra", s)
    if m: return ("C" if m.group(2) == "cervical" else "T") + str(ORD.index(m.group(1)) + 1)
    m = re.match(r"(left|right) (\w+) (rib|costal cartilage)", s)
    if m:
        side = "L" if m.group(1) == "left" else "R"
        return ("Rib" if m.group(3) == "rib" else "CC") + str(ORD.index(m.group(2)) + 1) + "_" + side
    m = re.match(r"(left|right) (clavicle|scapula)", s)
    if m: return m.group(2).capitalize() + "_" + ("L" if m.group(1) == "left" else "R")
    raise ValueError(s)


def islands(V, F):
    par = np.arange(len(V))
    def f(i):
        while par[i] != i: par[i] = par[par[i]]; i = par[i]
        return i
    for t in F:
        for a, b in ((t[0], t[1]), (t[1], t[2])):
            ra, rb = f(a), f(b)
            if ra != rb: par[ra] = rb
    r = np.array([f(i) for i in range(len(V))])
    return r


def largest(V, F, frac=0.1):
    """drop debris shells (< frac of the main one; the archive parts carry 3-80 vertex specks).
    Discs and the sternal body are legitimately several big shells, so they survive."""
    r = islands(V, F); u, c = np.unique(r, return_counts=True); keep = np.isin(r, u[c >= frac * c.max()])
    remap = -np.ones(len(V), int); remap[keep] = np.arange(keep.sum())
    return V[keep], [[remap[a] for a in t] for t in F if keep[t[0]]]


def read_stl(path):
    with open(path, "rb") as fh:
        fh.read(80); n = struct.unpack("<I", fh.read(4))[0]
        a = np.frombuffer(fh.read(50 * n), dtype=np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]))
    u, inv = np.unique(a["v"].reshape(-1, 3).astype(np.float64).round(3), axis=0, return_inverse=True)
    return u, inv.reshape(-1, 3)


def costal_margins():
    """cartilages 8-10 (fused costal margin, one shell per side) exist only in the Commons
    Costal_cartilage.stl (CC BY-SA 2.1 JP): its two biggest islands, native z ~1013-1131."""
    V, F = read_stl(os.path.join(ROOT, "a1", "BodyParts3D_Costal_cartilage.stl"))
    r = islands(V, F); u, c = np.unique(r, return_counts=True); out = {}
    for k in u[np.argsort(c)[-2:]]:
        keep = r == k; remap = -np.ones(len(V), int); remap[keep] = np.arange(keep.sum())
        P = V[keep]; assert P[:, 2].max() < 1140, "not the costal margin"
        out["CC8_10_" + ("R" if P[:, 0].mean() < 0 else "L")] = (P, [[remap[a] for a in t] for t in F if keep[t[0]]])
    return out


def load_all():
    parts = {}
    for ln in open(os.path.join(OBJ, "MANIFEST.tsv")):
        long, fj, fn = ln.rstrip("\n").split("\t")
        nm = short_name(long)
        V, F = read_obj(os.path.join(OBJ, fn))
        u, inv = np.unique(V.round(3), axis=0, return_inverse=True); inv = inv.ravel()   # weld seam duplicates
        parts[nm] = largest(u, [[int(inv[a]) for a in t] for t in F])
    parts.update(costal_margins())
    return parts


if __name__ == "__main__":
    P = load_all()
    for n in sorted(P):
        V, F = P[n]; print(n, len(V), len(F), V.mean(0).round(1), np.ptp(V, 0).round(1))
    assert {"C1", "T12", "Rib12_L", "Scapula_R", "Xiphoid", "Disc_T11", "CC7_L", "CC8_10_R"} <= set(P)
