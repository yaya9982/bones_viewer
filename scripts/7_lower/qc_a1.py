"""Mesh QC of refs/a1. usage: python -I qc_a1.py <refs/a1>"""
import sys, os, numpy as np, trimesh
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
D = sys.argv[1]; M = {}
print("name\tFJ\tverts\tfaces\tshells\tmain_faces\topen_edges\tboundary_loops\tnonmanifold_edges\twatertight_main\tcentroid")
for ln in list(open(os.path.join(D, "MANIFEST.tsv")))[1:]:
    n, fj, f = ln.rstrip("\n").split("\t")
    m = trimesh.load(os.path.join(D, f), force="mesh", process=True); m.merge_vertices()
    p = sorted(m.split(only_watertight=False, repair=False), key=lambda q: -len(q.faces))
    e = np.sort(p[0].edges, axis=1); u, c = np.unique(e, axis=0, return_counts=True)
    b = u[c == 1]; loops = 0
    if len(b):
        i, j = np.unique(b, return_inverse=True); j = j.reshape(-1, 2)
        loops = connected_components(coo_matrix((np.ones(len(j)), (j[:, 0], j[:, 1])), shape=(len(i),) * 2))[0]
    ea, ca = np.unique(np.sort(m.edges, axis=1), axis=0, return_counts=True)
    M[n] = p[0]
    print(n, fj, len(m.vertices), len(m.faces), len(p), len(p[0].faces), int((ca == 1).sum()), loops, int((ca > 2).sum()), p[0].is_watertight,
          m.vertices.mean(0).round(0).tolist(), [len(q.faces) for q in p[1:6]], sep="\t")
for n in M:
    if n.startswith("right"):
        a, b = M[n], M["left" + n[5:]]; v = a.vertices * [-1, 1, 1]
        d = cKDTree(b.sample(50000)).query(v)[0]; print("L/R mirror", n[6:], "median %.2f max %.2f" % (np.median(d), d.max()))
print("SIDE CHECK right x<0:", all(M[n].centroid[0] < 0 for n in M if n.startswith("right")))
