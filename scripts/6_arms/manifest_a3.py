"""Write refs/a3/MANIFEST.tsv. usage: python -I manifest_a3.py <refs/a3 dir>"""
import sys, os, glob, re, numpy as np, trimesh
from scipy.spatial.distance import pdist
D = sys.argv[1]; rows = []
for f in sorted(glob.glob(os.path.join(D, '*.obj'))):
    head = open(f).read(1500)
    g = lambda k: re.search(k + r'\s*:\s*(.+)', head).group(1).strip()
    m = trimesh.load(f, force='mesh', process=True)
    parts = m.split(only_watertight=False, repair=False); big = max(parts, key=lambda p: len(p.faces))
    e = np.sort(m.edges, axis=1); _, c = np.unique(e, axis=0, return_counts=True)
    L = pdist(m.convex_hull.vertices).max()
    rows.append([os.path.basename(f), g('English name'), g('Concept ID'), g('File ID'), len(m.vertices), len(m.faces), len(parts),
                 len(big.faces), int((c == 1).sum()), m.is_watertight, f"{L:.1f}", g(r'Volume\(cm3\)'), g(r'Bounds\(mm\)')])
hdr = ['file', 'name', 'FMA', 'FJ', 'verts', 'faces', 'shells', 'largest_shell_faces', 'open_edges', 'watertight', 'max_length_mm',
       'header_volume_cm3', 'bounds_mm']
src = '# source: https://dbarchive.biosciencedbc.jp/data/bodyparts3d/LATEST/partof_BP3D_4.0_obj_99.zip (CC BY 4.0, DBCLS). units mm; x = subject left +, y = anterior -, z = up. max_length = largest vertex-to-vertex distance.\n'
open(os.path.join(D, 'MANIFEST.tsv'), 'w').write(src + '\t'.join(hdr) + '\n' + '\n'.join('\t'.join(map(str, r)) for r in rows) + '\n')
