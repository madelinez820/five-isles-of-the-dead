"""Lighter copies of the plants for when they are far away: python tools/lod.py public/isle"""
import sys, glob, os, numpy as np, fast_simplification
from scipy.spatial import cKDTree
for f in sorted(glob.glob(sys.argv[1] + '/*.v.bin')):
    if f.endswith('_far.v.bin'): continue
    V = np.fromfile(f, '<f4').reshape(-1, 8); F = np.fromfile(f[:-5] + 'f.bin', '<u4').reshape(-1, 3); want = max(150, min(1400, len(F) // 6))
    if want >= len(F) * .7: P, G = V[:, :3], F
    else:
        # weld by place and picture position, so seams in the leaf picture survive
        P, G = fast_simplification.simplify(V[:, :3].astype(np.float32), F.astype(np.int32), target_reduction=1 - want / len(F), agg=6)
    # each new corner takes its picture position and normal from the nearest old one, one leaf side at a time
    tree = cKDTree(V[:, :3]); _, near = tree.query(P); O = V[near].copy(); O[:, :3] = P
    O.astype('<f4').tofile(f[:-6] + '_far.v.bin'); G.astype('<u4').tofile(f[:-6] + '_far.f.bin'); print(os.path.basename(f), len(F), '->', len(G))
