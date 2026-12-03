"""Foot layout from the CT-derived BodyParts3D foot bones (refs/stl, CC BY-SA 2.1 JP).
The STL holds both feet; the x<0 one is a clean RIGHT foot (28 islands, no duplicate shells).
Foot frame after transform: toes +Y, up +Z, medial -X (right foot), mm, ground at z=0."""
import numpy as np

# island centroids in the ORIGINAL BodyParts3D frame (mm), identified from the PCA table
# (tarsals by size/position, rays by medial(+x)->lateral, phalanges by following each ray distally)
REF_CENTROIDS = {
    "Calcaneus": (-74.7, -64.8, -38.6), "Talus": (-70.4, -78.7, -16.4), "Navicular": (-79.7, -107.8, -17.6),
    "Cuboid": (-99.0, -99.6, -38.0), "MedCuneiform": (-80.9, -127.6, -29.5),
    "IntCuneiform": (-90.9, -119.7, -22.9), "LatCuneiform": (-97.6, -112.9, -29.8),
    "MT1": (-90.1, -161.0, -46.2), "MT2": (-105.6, -151.2, -41.0), "MT3": (-116.2, -146.9, -45.7),
    "MT4": (-120.2, -133.8, -48.4), "MT5": (-128.5, -124.3, -56.1),
    "PP1": (-103.4, -202.9, -61.9), "DP1": (-114.7, -224.0, -65.9),
    "PP2": (-123.0, -198.9, -61.6), "MP2": (-133.5, -217.0, -64.8), "DP2": (-138.4, -226.9, -67.2),
    "PP3": (-135.7, -187.2, -63.2), "MP3": (-145.3, -206.9, -65.6), "DP3": (-150.9, -217.6, -67.4),
    "PP4": (-145.1, -175.6, -63.7), "MP4": (-155.1, -191.9, -66.3), "DP4": (-160.0, -200.6, -67.6),
    "PP5": (-154.5, -162.6, -66.4), "MP5": (-161.5, -174.3, -67.4), "DP5": (-165.6, -181.4, -67.8),
    "Sesamoid_med": (-90.7, -179.6, -65.2), "Sesamoid_lat": (-99.4, -176.5, -65.1),
}
RAYS = {1: ["MT1", "PP1", "DP1"]}
for _k in range(2, 6):
    RAYS[_k] = [f"MT{_k}", f"PP{_k}", f"MP{_k}", f"DP{_k}"]
TARSALS = ["Calcaneus", "Talus", "Navicular", "Cuboid", "MedCuneiform", "IntCuneiform", "LatCuneiform"]


def islands_from(co, edges):
    par = np.arange(len(co))
    def f(i):
        while par[i] != i:
            par[i] = par[par[i]]; i = par[i]
        return i
    for a, b in edges:
        ra, rb = f(a), f(b)
        if ra != rb: par[ra] = rb
    roots = np.array([f(i) for i in range(len(co))])
    return [np.nonzero(roots == r)[0] for r in np.unique(roots) if (roots == r).sum() > 20]   # vertex indices


def pca(P):
    c = P.mean(0); vt = np.linalg.svd(P - c, full_matrices=False)[2]
    ext = np.array([np.ptp((P - c) @ vt[i]) for i in range(3)])
    return c, vt, ext


def layout(co, edges):
    """-> (name -> points in the foot frame (mm), name -> vertex indices, transform fn)."""
    co = np.asarray(co, np.float64)
    idx = islands_from(co, edges); isl = [co[i] for i in idx]
    cents = np.array([P.mean(0) for P in isl])
    named = {}; vidx = {}
    for nm, c in REF_CENTROIDS.items():
        i = int(np.argmin(np.linalg.norm(cents - np.array(c), axis=1)))
        assert np.linalg.norm(cents[i] - c) < 1.0, (nm, cents[i])
        named[nm] = isl[i]; vidx[nm] = idx[i]
    # foot long axis in the ground plane: heel (calcaneus) -> 2nd toe tip
    heel = named["Calcaneus"].mean(0); tip = named["DP2"].mean(0)
    d = (tip - heel)[:2]; d /= np.linalg.norm(d)
    # rotation about z taking d -> +Y; medial (+x side of this foot) then lands on -X
    Rz = np.array([[d[1], -d[0], 0], [d[0], d[1], 0], [0, 0, 1.0]])
    allp = np.concatenate(list(named.values()))
    ground = allp[:, 2].min()
    o = np.array((heel[0], heel[1], ground))
    T = lambda P: (np.asarray(P, np.float64) - o) @ Rz.T
    out = {nm: T(P) for nm, P in named.items()}
    assert out["MT1"].mean(0)[0] < out["MT5"].mean(0)[0], "medial must be -X"
    return out, vidx, T


if __name__ == "__main__":   # self-check on the saved island cache
    import sys
    D = np.load(sys.argv[1]); co, ed = D["co"], D["edges"]
    L = layout(co, ed)[0]
    for nm, P in L.items():
        c, vt, ext = pca(P); print(nm, c.round(1), ext.round(1))
