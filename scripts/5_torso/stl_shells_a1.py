"""Report triangles, bbox and connected shells for each STL in a folder.
usage: python -I stl_shells_a1.py <dir> [min_tris]"""
import sys, os, struct, numpy as np

def load(path):
    b = open(path, 'rb').read()
    if b[:5] == b'solid' and b'facet' in b[:400]:
        v = [list(map(float, l.split()[1:4])) for l in b.decode('ascii', 'ignore').splitlines() if l.strip().startswith('vertex')]
        return np.array(v, np.float64).reshape(-1, 3, 3)
    n = struct.unpack('<I', b[80:84])[0]
    a = np.frombuffer(b, dtype=np.dtype([('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')]), count=n, offset=84)
    return a['v'].astype(np.float64)

def shells(tris):
    pts = tris.reshape(-1, 3)
    _, idx = np.unique(np.round(pts, 4), axis=0, return_inverse=True)
    idx = idx.reshape(-1, 3)
    parent = np.arange(idx.max() + 1)
    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]; x = parent[x]
        return x
    for a, b, c in idx:
        ra, rb, rc = find(a), find(b), find(c)
        parent[rb] = ra; parent[find(rc)] = ra
    roots = np.array([find(i) for i in idx[:, 0]])
    return roots

def report(path, min_tris=50):
    t = load(path); lo, hi = t.reshape(-1, 3).min(0), t.reshape(-1, 3).max(0)
    r = shells(t); u, cnt = np.unique(r, return_counts=True)
    big = [(c, k) for k, c in zip(u, cnt) if c >= min_tris]
    print(f"{os.path.basename(path)}: {len(t)} tris, bbox {np.round(hi-lo,1)} mm, shells={len(u)} (>= {min_tris} tris: {len(big)})")
    for c, k in sorted(big, key=lambda x: -x[0])[:40]:
        s = t[r == k].reshape(-1, 3); a, b = s.min(0), s.max(0)
        print(f"   shell {c:6d} tris  centre {np.round((a+b)/2,1)}  size {np.round(b-a,1)}")

if __name__ == '__main__':
    d = sys.argv[1]; m = int(sys.argv[2]) if len(sys.argv) > 2 else 50
    for f in sorted(os.listdir(d)):
        if f.lower().endswith('.stl'): report(os.path.join(d, f), m)
