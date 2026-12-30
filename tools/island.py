"""Builds the rock. A signed distance field from the layout, split along fractures,
then pushed in and out by the measured relief of real cliffs (Poly Haven scans)."""
import sys, multiprocessing as mp, numpy as np, cv2
from scipy.interpolate import RBFInterpolator
from scipy.ndimage import map_coordinates
from scipy.spatial import cKDTree
from skimage.measure import marching_cubes
from layout import *

LO, HI = np.array([-37., -1.8, -90.]), np.array([42., 37., 23.])
rng = np.random.default_rng(1883)

# ---------- small tools ----------
def polygon(px, pz, poly):
    """signed distance to a polygon in plan, negative inside"""
    p = np.array(poly, np.float32); d = np.full(px.shape, 1e9, np.float32); inside = np.zeros(px.shape, bool)
    for i in range(len(p)):
        a, b = p[i], p[(i + 1) % len(p)]; e = b - a
        t = np.clip(((px - a[0]) * e[0] + (pz - a[1]) * e[1]) / (e @ e), 0, 1)
        d = np.minimum(d, np.hypot(px - a[0] - t * e[0], pz - a[1] - t * e[1]))
        c = (a[1] > pz) != (b[1] > pz)
        with np.errstate(divide='ignore', invalid='ignore'):
            inside ^= c & (px < (b[0] - a[0]) * (pz - a[1]) / (b[1] - a[1]) + a[0])
    return np.where(inside, -d, d)

LAT = rng.standard_normal((4, 48, 48, 48)).astype(np.float32)
def noise(p, scale, k=0):
    return map_coordinates(LAT[k], [(p[..., i] / scale + 17.3 * k + 5.1 * i) for i in range(3)], order=1, mode='grid-wrap')
def fbm(p, scale, octaves=3, k=0):
    return sum(noise(p, scale / 2 ** o, (k + o) % 4) * 0.5 ** o for o in range(octaves))
def smax(a, b, k): h = np.clip(0.5 - 0.5 * (b - a) / k, 0, 1); return b + (a - b) * h + k * h * (1 - h)
def smin(a, b, k): return -smax(-a, -b, k)
def box(p, c, half, r=0.0):
    q = np.abs(p - np.array(c, np.float32)) - (np.array(half, np.float32) - r)
    return np.linalg.norm(np.maximum(q, 0), axis=-1) + np.minimum(q.max(-1), 0) - r

# ---------- real relief: height maps of scanned cliffs, metres ----------
def relief(tex, name, metres, depth):
    d = cv2.imread(f'{tex}/{name}_disp.png', -1).astype(np.float32); d = d if d.ndim == 2 else d[..., 0]
    d = cv2.resize(d, (1024, 1024), interpolation=cv2.INTER_AREA); lo, hi = np.percentile(d, [2, 98])
    return ((d - np.median(d)) / (hi - lo) * depth).clip(-depth, depth), metres
def sample(scan, u, v):
    img, m = scan; n = img.shape[0]
    return map_coordinates(img, [(-v / m * n) % n, (u / m * n) % n], order=1, mode='grid-wrap')
def scanned(scan, p, w):
    return (w[:, 0] * sample(scan, p[:, 2], p[:, 1]) + w[:, 1] * sample(scan, p[:, 0], p[:, 2]) + w[:, 2] * sample(scan, p[:, 0], p[:, 1]))

def mix_of(p):
    """how much of each scan is used where. The browser uses the same numbers for colour"""
    a = fbm(p * np.array([1, .35, 1], np.float32), 13, 3, 1); b = fbm(p * np.array([1, .5, 1], np.float32), 9, 3, 2)
    w = np.stack([np.clip(0.75 + a * 1.3, 0, 1), np.clip(0.35 - a * 1.3, 0, 1), np.clip(b * 1.5 - .25, 0, 1)], -1)
    return w / w.sum(-1, keepdims=True).clip(1e-3)

# ---------- the masses ----------
tops = np.array(TOPS, np.float32); roof = RBFInterpolator(tops[:, :2], tops[:, 2], kernel='linear', smoothing=.2)
stair_y = lambda z: np.interp(z, [STAIR['z0'], STAIR['z1']], [STAIR['y0'], STAIR['y1']])

def masses(p):
    x, y, z = p[..., 0], p[..., 1], p[..., 2]
    wob = p.copy(); wob[..., 1] *= .45
    wx, wz = x + 1.0 * fbm(wob, 9, 2, 0), z + 1.0 * fbm(wob, 9, 2, 1)
    batter = 1.3 * np.clip(1 - y / 26, 0, 1.1) - .5
    pl = np.stack([x.ravel(), z.ravel()], -1)
    q, inv = np.unique(np.round(pl * 2) / 2, axis=0, return_inverse=True)
    h = roof(q)[inv.ravel()].reshape(x.shape).astype(np.float32) + 1.1 * fbm(p * np.array([1, 0, 1], np.float32), 5, 3, 3)
    d = smax(polygon(wx, wz, CLIFF) - batter, (y - h) * .8, .8)
    d = smin(d, smax(polygon(wx, wz, LEFT_ROCK) - 1.6 * np.clip(1 - y / 7.5, 0, 1.2) + .9, y - 7.4 - .5 * (x + 12.5), 1.4), .3)
    d = smin(d, smax(polygon(wx, wz, SPIRE) - 3.6 * (1 - y / 21) + 2.4, y - 21 + 1.1 * np.abs(x - 30.5), 1.2), .3)
    d = smin(d, smax(polygon(wx, wz, TERRACE_ROCK) - 1.2 * np.clip(1 - y / 9, 0, 1.2), y - 8.75 - .25 * noise(p, 3, 2), .6), .5)
    court = np.maximum(y - COURT_Y, polygon(x, z, [(-20, WALL_Z - .3), (18, WALL_Z - .3), (18, -76), (-20, -76)]))
    d = np.minimum(d, court)
    ledge = np.maximum(np.maximum(np.abs(x + .5 * noise(p, 4, 1) * np.clip((15 - x), 0, 1) - 15.8) - 2.5 - .8 * np.clip(1 - y / 8, 0, 1), y - stair_y(z) + .1), np.maximum(z + 3, STAIR['z0'] - 1 - z))
    return np.minimum(d, ledge)

def fractures(p, d, side=1.):
    """split into upright slabs: every slab sits a little further in or out, with a crack between"""
    d0 = d; rng = np.random.default_rng(1884)                         # the same slabs for every batch of points
    for spacing, push, crack, k in ((8.5, .85, .22, 0), (3.1, .13, .09, 1)):
        g = np.stack(np.meshgrid(np.arange(-40, 46, spacing), np.arange(-6, 42, spacing * 5.0), np.arange(-94, 28, spacing), indexing='ij'), -1).reshape(-1, 3)
        g = g + rng.uniform(-.5, .5, g.shape) * np.array([spacing, spacing * 5.0, spacing]); s = np.array([1, 1 / 5.0, 1])
        warped = p + np.stack([noise(p, 3.5, k), noise(p, 6, k + 1), noise(p, 3.5, k + 2)], -1) * spacing * .09
        dist, i = cKDTree(g * s).query(warped * s, k=2)
        d = d + rng.uniform(-push, push, len(g)).astype(np.float32)[i[:, 0]] + crack * np.exp(-((dist[:, 1] - dist[:, 0]) / (.07 * spacing)) ** 2)
    return d0 + (d - d0) * side                               # the tops stay whole

def carve(p, d):
    """what people did to the rock: court, stair, terrace, and the tomb openings"""
    x, y, z = p.T
    floor = y - COURT_Y - .05 * noise(p, 1.5, 1)
    court = np.maximum(floor, polygon(x, z, [(-20, WALL_Z - .3), (18, WALL_Z - .3), (18, -76), (-20, -76)]))
    inside = np.maximum(polygon(x, z, [(-14.0, -34.2), (-13.2, -55), (-9.4, -65), (-3.4, -67.4), (1.4, -67.4), (9.4, -65), (12.9, -54), (13.3, -34.2)]), np.maximum(COURT_Y - y, y - 40))
    d = np.maximum(d, -inside); d = np.minimum(d, court)
    n = STAIR['steps']; run = (STAIR['z1'] - STAIR['z0']) / n
    k = np.clip(np.ceil((z - STAIR['z0']) / run), 0, n); step = STAIR['y0'] + (STAIR['y1'] - STAIR['y0']) * k / n
    over = np.maximum(np.maximum(np.abs(x - (STAIR['x0'] + STAIR['x1']) / 2) - (STAIR['x1'] - STAIR['x0']) / 2, step - .3 - y), np.maximum(np.maximum(z - STAIR['z1'] - .2, STAIR['z0'] - .3 - z), y - stair_y(z) - 5.2 - 1.8 * noise(p, 4, 0) - 3.0 * np.clip((x - 14.2) / 3, 0, 1)))
    d = np.maximum(d, -over)
    d = np.maximum(d, -np.maximum(polygon(x, z, TERRACE), np.maximum(TERRACE_Y - .12 - y, y - TERRACE_Y - 5.5)))
    d = np.maximum(d, -box(p, (-1.05, 2.0, -32.6), (4.6, 2.3, 1.75)))                              # keep the landing clear
    for c, h in OPENINGS: d = np.maximum(d, -box(p, c, h, .05))
    return d

# tomb openings (centre, half size): galleries in the west face over the water, chambers round the court, one in the east face
OPENINGS = [((-15.4, 11.9, z), (3.4, 1.35, 1.75)) for z in (3.0, -3.2, -9.4, -15.6, -21.8)] + \
           [((-15.0, 7.2, z), (3.0, 1.35, 1.2)) for z in (-10.5, -17.5, -24.5)] + \
           [((-14.6, 3.0, z), (2.4, 1.5, .8)) for z in (-41.0, -51.5)] + [((14.2, 8.2, z), (2.4, 1.4, 1.0)) for z in (-43.0, -48.5)] + \
           [((d['x'] - np.sin(np.radians(d['face'])) * .9, d['y'] + d['h'] / 2, d['z'] - np.cos(np.radians(d['face'])) * .9),
             ((1.5 if d['face'] else d['w'] / 2 + .02), d['h'] / 2, (d['w'] / 2 + .02 if d['face'] else 1.5))) for d in DOORS[:2]] + \
           [((21.6, 9.6, 1.2), (1.6, 1.3, .8))]

def field(p):
    return masses(p)

if __name__ == '__main__':
    TEX, OUT, STEP = sys.argv[1], sys.argv[2], float(sys.argv[3])
    SCANS = [relief(TEX, 'marble_cliff_04', 15.06, .60), relief(TEX, 'marble_cliff_05', 20.0, .62), relief(TEX, 'marble_cliff_03', 5.75, 0.24)]
    import time; t0 = time.time()
    n = np.ceil((HI - LO) / STEP).astype(int); axes = [LO[i] + STEP * np.arange(n[i]) for i in range(3)]
    c = 4                                                    # coarse pass finds where the surface is
    ca = [a[::c] for a in axes]; P = np.stack(np.meshgrid(*ca, indexing='ij'), -1).astype(np.float32)
    coarse = field(P); print('coarse', coarse.shape, round(time.time() - t0, 1), flush=True)
    grid = [np.arange(n[i]) / c for i in range(3)]
    from scipy.ndimage import zoom
    fine = map_coordinates(coarse, np.meshgrid(*grid, indexing='ij'), order=1, mode='nearest').astype(np.float32)
    band = np.abs(fine) < 3.4
    idx = np.argwhere(band); p = (LO + idx * STEP).astype(np.float32); print('points', len(p), round(time.time() - t0, 1), flush=True)
    grads = np.gradient(coarse); at = (idx / c).astype(np.float32); cut = np.array_split(np.arange(len(p)), 48)
    global shape
    def shape(i):
        q = p[i]; w = np.abs(np.stack([map_coordinates(g, at[i].T, order=1, mode='nearest') for g in grads], -1)) ** 3; w /= w.sum(-1, keepdims=True).clip(1e-6)
        m = mix_of(q); push = sum(m[:, k] * scanned(SCANS[k], q, w) for k in range(3))
        return carve(q, fractures(q, field(q), 1 - .75 * w[:, 1]) - push * (1 - .5 * w[:, 1]) - .03 * fbm(q, 1.0, 2, 2)).astype(np.float32)
    with mp.get_context('fork').Pool(12) as pool: d = np.concatenate(pool.map(shape, cut, chunksize=1))
    q = np.argwhere(~band & (fine < 0)); pp = (LO + q * STEP).astype(np.float32)
    fine[tuple(q.T)] = carve(pp, fine[tuple(q.T)])             # chambers can cut deeper than the band
    fine[tuple(idx.T)] = d; print('field', round(time.time() - t0, 1), flush=True)
    v, f, nrm, _ = marching_cubes(fine, 0.0, spacing=(STEP,) * 3); v = v + LO
    v = v.astype(np.float32); f = f.copy()                       # skimage already winds them outwards for "negative is inside"
    # keep the pieces that matter, drop crumbs
    import trimesh
    lab = trimesh.graph.connected_component_labels(np.vstack([f[:, :2], f[:, 1:]]), node_count=len(v)); size = np.bincount(lab)
    keep = size[lab] > 800; f = f[keep[f].all(1)]; used, f2 = np.unique(f, return_inverse=True); v = v[used]; f = f2.reshape(-1, 3)
    gc = np.stack([map_coordinates(g, ((v - LO) / STEP / c).T, order=1, mode='nearest') for g in np.gradient(coarse)], -1)
    w = np.abs(gc) ** 3; w /= w.sum(-1, keepdims=True).clip(1e-6)
    np.savez(OUT, v=v, f=f.astype(np.int32), w=w.astype(np.float32), mix=mix_of(v).astype(np.float32))
    print('rock', len(v), 'points', len(f), 'triangles', round(time.time() - t0, 1), 's')
