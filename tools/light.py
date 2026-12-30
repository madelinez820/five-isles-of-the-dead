"""How much of each part of the sky can every point of the island see?
Rays are fired from every vertex; the answer is stored as nine numbers (spherical harmonics).
In the browser, nine more numbers describe a sky, and multiplying the two lights the island.
One bake, five skies. (Precomputed radiance transfer, Sloan et al. 2002, plus one bounce.)"""
import sys, json, numpy as np, fast_simplification, trimesh, multiprocessing as mp
from embreex import rtcore_scene as rtcs
from embreex.mesh_construction import TriangleMesh
from scipy.spatial import cKDTree
from layout import *
from island import mix_of
from light_sh import sh
ASSETS, TMP, OUT = sys.argv[1:4]; RAYS = int(sys.argv[4]) if len(sys.argv) > 4 else 384
rng = np.random.default_rng(1886)

def normals(v, f):
    n = np.zeros_like(v); c = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    for i in range(3): np.add.at(n, f[:, i], c)
    return n / np.linalg.norm(n, axis=1, keepdims=True).clip(1e-9)

# ---------- gather the hard parts of the island ----------
r = np.load(f'{TMP}/rock.npz'); v, f = fast_simplification.simplify(r['v'], r['f'], target_reduction=.58, agg=3)
near = cKDTree(r['v']).query(v, workers=-1)[1]; W, M = r['w'][near], r['mix'][near]; f = f.astype(np.int32)
up = normals(v, f)[:, 1:2]; flat = np.clip((up - .72) * 6, 0, 1); W = W * (1 - flat) + np.array([0, 1, 0]) * flat     # floors and ledges use the top view
parts = [(v, f, W, M, np.zeros(len(v)))]
s = np.load(f'{TMP}/stone.npz'); n = np.abs(normals(s['v'], s['f'])) ** 4; parts.append((s['v'], s['f'], n / n.sum(1, keepdims=True).clip(1e-9), np.tile([0, 1, 0], (len(s['v']), 1)), 1 + s['mat']))

def scans():
    out = []
    for name, tris in (('boulder_01', 7000), ('namaqualand_boulder_02', 9000), ('rock_moss_set_01', 3000)):
        sc = trimesh.load(f'{ASSETS}/model/{name}/{name}.gltf')
        for g in sc.dump():
            g.merge_vertices(merge_tex=True, merge_norm=True); p = np.asarray(g.vertices, np.float32); q = np.asarray(g.faces, np.int32)
            p, q = fast_simplification.simplify(p, q, target_reduction=max(0, 1 - tris / len(q)), agg=3)
            p -= (p.max(0) + p.min(0)) / 2; out.append((p / np.ptp(p, 0).max(), q.astype(np.int32)))
    return out
SCAN = scans()
# boulders at the waterline: x, z, size
spots = [(-19.5, 13.5, 4.2), (-16.6, 18.2, 3.4), (-13.2, 20.6, 2.6), (-8.9, 18.6, 2.4), (-9.2, 14.2, 2.8), (-22.8, 10.4, 3.2), (-25.6, 4.0, 3.6), (-14.2, 6.6, 3.0), (-13.9, -1.5, 2.6), (-14.2, -20, 2.4), (-13.6, -31.8, 3.2), (-11.2, -32.6, 2.0),
         (8.4, 15.2, 2.8), (7.6, 9.5, 2.6), (11.6, 15.4, 3.2), (15.8, 13.6, 3.6), (19.4, 9.6, 3.0), (21.8, 4.0, 3.6), (9.4, 1.5, 2.2), (12.4, -8.0, 2.8), (12.2, -17, 3.0), (12.1, -26, 2.4), (11.0, -32.2, 2.6), (8.2, -32.9, 1.7), (25.8, -13, 4.2), (27.4, -16.6, 3.0), (37.0, -19, 3.4), (35.8, -14.8, 2.2),
         (-24.5, 17.5, 2.4), (-27.4, 14.2, 1.8), (-22.0, 21.0, 1.6), (-19.0, 22.4, 2.2), (-30, -14, 4), (-31.5, -30, 3.6), (30, -38, 4), (30, -52, 4)]
for i, (x, z, size) in enumerate(spots):
    p, q = SCAN[i % len(SCAN)]; a = rng.uniform(0, 6.28); t = rng.normal(0, .25, 2)
    R = trimesh.transformations.euler_matrix(t[0], a, t[1])[:3, :3]; k = size * np.array([1, rng.uniform(.75, 1.15), 1])
    p = ((p * k) @ R.T + [x, size * rng.uniform(-.06, .10), z]).astype(np.float32); n = np.abs(normals(p, q)) ** 4
    parts.append((p, q, n / n.sum(1, keepdims=True).clip(1e-9), mix_of(p), np.full(len(p), 0.)))
off = np.cumsum([0] + [len(p[0]) for p in parts[:-1]]); V = np.concatenate([p[0] for p in parts]).astype(np.float32); F = np.concatenate([p[1] + o for p, o in zip(parts, off)]).astype(np.int32)
W, M, MAT = [np.concatenate([np.asarray(p[i], np.float32) for p in parts]) for i in (2, 3, 4)]; NR = normals(V, F)
print('island', len(V), 'points', len(F), 'triangles', flush=True)

# ---------- scrub: scanned bushes and grass on the ledges and crests ----------
T = np.load(f'{TMP}/trees.npz'); c = V[F].mean(1); fn = normals(V, F)[F].mean(1); area = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1); rock = MAT[F].max(1) == 0
flatw = area * rock * np.clip((fn[:, 1] - .45) * 3, 0, 1); inwalk = (c[:, 2] < WALL_Z) & (c[:, 1] < 2.6); terr = (c[:, 1] > 8.2) & (c[:, 1] < 9.8) & (c[:, 0] > 9) & (c[:, 2] > -5); stairs = (c[:, 0] > 13) & (c[:, 0] < 17.6) & (c[:, 2] > -38) & (c[:, 2] < 0) & (c[:, 1] < 9.2)
def scatter(weight, n): i = rng.choice(len(F), n, p=weight / weight.sum()); return c[i], fn[i]
crest = flatw * (c[:, 1] > 6) * ~terr * ~stairs; rim = flatw * (c[:, 1] > 6.4) * (c[:, 1] < 9.8) * (c[:, 0] > 7) * (c[:, 0] < 20) * (c[:, 2] > -3) * ~((c[:, 0] > 11.4) & (c[:, 2] > -3) & (c[:, 2] < 10.4) & (c[:, 1] > 8.7))
edge = np.minimum.reduce([np.hypot(c[:, 0] - t[0], c[:, 2] - t[1]) for t in TREES]); path = np.abs(c[:, 0] + 1) < 2.2
court = flatw * inwalk * ~path * np.where(edge < 3.2, 1, .25)
SC = {}
for name, w, n, size in (('wild_rooibos_bush', crest, 300, (1.7, 3.4)), ('wild_rooibos_bush', rim, 26, (1.2, 2.2)), ('shrub_04', crest, 220, (3.0, 7)), ('periwinkle_plant', rim, 60, (2.0, 3.6)), ('periwinkle_plant', court, 60, (1.2, 2.4)), ('grass_medium_02', court, 420, (1.0, 2.2)), ('grass_medium_02', crest, 260, (1.4, 3)), ('fern_02', court, 110, (.8, 1.5)), ('shrub_04', court, 60, (2.0, 4.5))):
    p, nn = scatter(w, n); SC.setdefault(name, []).append(np.column_stack([p, rng.uniform(*size, n), rng.uniform(0, 6.283, n), rng.integers(0, 1000, n)]))
SC = {k: np.concatenate(q).astype(np.float32) for k, q in SC.items()}

# ---------- cypress crowns as simple solids, so they block the sky ----------
OV, OF, base = [], [], T['base']; o = 0
for (x, z, h, rad), b in zip(TREES, base):
    k, m = 12, 9; ts = np.linspace(0, 1, m); R = rad * .86 * np.clip(ts / .16, .25, 1) ** .55 * np.clip(1 - ts, .02, 1) ** .62 * 1.1; a = np.arange(k) / k * 2 * np.pi
    g = np.stack([np.stack([x + np.cos(a) * q, np.full(k, COURT_Y + b + t * (h - b)), z + np.sin(a) * q], -1) for q, t in zip(R, ts)]).reshape(-1, 3)
    i, j = np.meshgrid(np.arange(m - 1), np.arange(k), indexing='ij'); A = i * k + j; B = i * k + (j + 1) % k
    OV.append(g); OF.append(np.concatenate([np.stack([A, B, A + k], -1).reshape(-1, 3), np.stack([B, B + k, A + k], -1).reshape(-1, 3)]) + o); o += len(g)
SV = np.concatenate([V] + OV).astype(np.float32); SF = np.concatenate([F, np.concatenate(OF) + len(V)]).astype(np.int32); NISLE = len(F)

# ---------- bake ----------
i = np.arange(RAYS) + .5; phi = np.pi * (1 + 5 ** .5) * i; cy = 1 - 2 * i / RAYS; DIR = np.stack([np.cos(phi) * np.sqrt(1 - cy ** 2), cy, np.sin(phi) * np.sqrt(1 - cy ** 2)], -1).astype(np.float32); Y = sh(DIR)
lift = np.concatenate([V + NR * .05, T['p'] + T['n'] * .5] + [q[:, :3] + [0, .35, 0] for q in SC.values()]).astype(np.float32)
NN = np.concatenate([NR, T['n']] + [np.tile([0, 1, 0], (len(q), 1)) for q in SC.values()]).astype(np.float32); SOFT = np.arange(len(NN)) >= len(V)

def work(ix):
    scene = rtcs.EmbreeScene(); TriangleMesh(scene, SV[SF]); t = np.zeros((len(NN), 9), np.float32); hits = []
    for j in ix:
        d = DIR[j]; cos = NN @ d; cos = np.where(SOFT, cos * .5 + .5, cos); a = np.flatnonzero(cos > .01)     # leaves let light through: wrap
        h = scene.run(lift[a], np.tile(d, (len(a), 1))); wgt = cos[a] * 4 / RAYS; free = h < 0
        t[a[free]] += wgt[free, None] * Y[j]; hits.append((a[~free].astype(np.int32), h[~free].astype(np.int32), wgt[~free].astype(np.float32)))
    return t, hits
if __name__ == '__main__':
    import time; t0 = time.time(); P = 12
    with mp.get_context('fork').Pool(P) as pool: res = pool.map(work, [np.arange(k, RAYS, P) for k in range(P)])
    direct = sum(q[0] for q in res); tri = np.zeros((len(SF), 9), np.float32); tri[:NISLE] = direct[F].mean(1) * .42
    bounce = np.zeros_like(direct)
    for _, hs in res:
        for a, h, w in hs: np.add.at(bounce, a, tri[h] * w[:, None]) if False else None; 
        for a, h, w in hs: bounce[a] += tri[h] * w[:, None]
    total = direct + bounce; print('light', total.shape, 'range', total.min(), total.max(), round(time.time() - t0, 1), 's', flush=True)
    q8 = lambda x, s: np.clip(np.round(x / s * 127), -127, 127).astype(np.int8); u8 = lambda x: np.clip(np.round(x * 255), 0, 255).astype(np.uint8); SC_ = .8
    nv = len(V); lo, hi = V.min(0), V.max(0); L = total[:nv]; files = {}
    def save(name, arr): files[name] = [str(arr.dtype), list(arr.shape)]; arr.tofile(f'{OUT}/{name}.bin')
    # order the triangles so the graphics card can reuse points
    key = np.floor((V[F].mean(1) - lo) / 13) @ np.array([10000, 1, 100]); F2 = F[np.argsort(key, kind='stable')]; first = np.full(nv, -1); flat_ = F2.ravel(); u, idx = np.unique(flat_, return_index=True); order = u[np.argsort(idx)]; new = np.zeros(nv, np.int32); new[order] = np.arange(len(order)); F2 = new[F2]; o = order
    save('pos', np.column_stack([np.round((V[o] - lo) / (hi - lo) * 65535), np.zeros(len(o))]).astype(np.uint16)); save('nor', np.column_stack([q8(NR[o], 1), np.zeros(len(o), np.int8)]))
    save('way', np.column_stack([u8(W[o]), (MAT[o] * 100).astype(np.uint8)])); save('mix', np.column_stack([u8(M[o]), np.zeros(len(o), np.uint8)]))
    Lq = q8(L[o], SC_); save('la', Lq[:, 0:4]); save('lb', Lq[:, 4:8]); save('lc', np.column_stack([Lq[:, 8], np.zeros((len(o), 3), np.int8)])); save('tri', F2.astype(np.uint32))
    a = nv; b = a + len(T['p']); save('leaf', np.column_stack([T['p'], T['s'], T['n'], T['k']]).astype(np.float32)); Lq = q8(total[a:b], SC_); save('leaf_light', np.column_stack([Lq, np.zeros((b - a, 3), np.int8)]).astype(np.int8)); save('leaf_tree', T['tree'].astype(np.uint8))
    scr = {}
    for k_, q in SC.items(): a, b = b, b + len(q); save('scrub_' + k_, q); save('scrub_' + k_ + '_light', np.column_stack([q8(total[a:b], SC_), np.zeros((b - a, 3), np.int8)]).astype(np.int8))
    json.dump(dict(lo=lo.tolist(), hi=hi.tolist(), lightScale=SC_, files=files, trees=[list(map(float, t)) + [float(b_)] for t, b_ in zip(TREES, base)], doors=DOORS, eye=EYE, focal=FOCAL, horizon=HORIZON, scrub=list(SC)), open(f'{OUT}/isle.json', 'w'))
    np.savez(f'{TMP}/isle.npz', v=V, f=F); print('packed', round(time.time() - t0, 1), 's')
