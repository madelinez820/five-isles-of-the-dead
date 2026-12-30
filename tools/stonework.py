"""What people built on the island: quay wall, gate, steps, tomb fronts, terrace, doors.
Each piece is its own fine distance field, so the edges come out worn instead of razor sharp."""
import sys, numpy as np, fast_simplification
from skimage.measure import marching_cubes
from layout import *
from island import box, polygon, noise, fbm, smin

PLASTER, STONE = 1.0, 0.0
pieces = []

def piece(lo, hi, sdf, mat, step=.055, wear=1.0, courses=None):
    lo, hi = np.array(lo, np.float32), np.array(hi, np.float32); n = np.ceil((hi - lo) / step).astype(int) + 1
    p = np.stack(np.meshgrid(*[lo[i] + step * np.arange(n[i]) for i in range(3)], indexing='ij'), -1).astype(np.float32)
    d = sdf(p).astype(np.float32)
    if courses:                                   # masonry: rows of blocks, each set a little differently
        ch, cl, axis = courses; row = np.floor(p[..., 1] / ch); u = p[..., axis] / cl + (row % 2) * .5 + .13 * np.sin(row * 7.7)
        col = np.floor(u); h = np.modf(np.abs(np.sin(row * 127.1 + col * 311.7) * 43758.5))[0]
        joint = np.minimum(np.abs((p[..., 1] / ch) % 1 - np.round((p[..., 1] / ch) % 1)) * ch, np.abs(u % 1 - np.round(u % 1)) * cl)
        d = d + .03 * (h - .5) + .035 * np.exp(-(joint / .035) ** 2)
    d = d + wear * (.022 * fbm(p, .9, 3, 1) + .05 * np.clip(noise(p, .55, 2) - .9, 0, 1))
    v, f, _, _ = marching_cubes(d, 0.0, spacing=(step,) * 3); v = (v + lo).astype(np.float32); f = f.astype(np.int32)
    v, f = fast_simplification.simplify(v, f, target_reduction=.86, agg=4)
    pieces.append((v, f, np.full(len(v), mat, np.float32)))

U = lambda *ds: np.minimum.reduce(ds)

def quay():
    z = WALL_Z
    for x0, x1 in ((-15.6, -5.9), (4.2, 13.6)):
        piece((x0 - .2, -.9, z - 1), (x1 + .2, 3.4, z + 1), lambda p: U(box(p, ((x0 + x1) / 2, 1, z), ((x1 - x0) / 2, 1.75, .36), .05), box(p, ((x0 + x1) / 2, 2.82, z), ((x1 - x0) / 2, .12, .46), .05)), STONE, courses=(.62, 1.5, 0))
    for x0, x1 in ((-6.4, GATE_X[0]), (GATE_X[1], 4.7)):
        c = (x0 + x1) / 2; h = (x1 - x0) / 2
        piece((x0 - .4, -.9, z - 1.4), (x1 + .4, 4.2, z + 1.4), lambda p: U(box(p, (c, 1.1, z), (h - .12, 2.2, .85), .06), box(p, (c, 3.45, z), (h + .06, .17, 1.03), .05), box(p, (c, .1, z), (h + .1, .5, 1.1), .08)), PLASTER)
    n = 8; g = GATE_STEPS
    def steps(p):
        d = np.full(p.shape[:-1], 9., np.float32)
        for i in range(n):
            top = -.12 + (COURT_Y + .12) * (i + 1) / n; z0 = g['z0'] + (g['z1'] - g['z0']) * i / n
            d = np.minimum(d, box(p, (sum(GATE_X) / 2, (top - 1.2) / 2, (z0 + g['z1'] - .8) / 2), ((GATE_X[1] - GATE_X[0]) / 2 + .3, (top + 1.2) / 2, abs(g['z1'] - .8 - z0) / 2), .035))
        return d
    piece((GATE_X[0] - .5, -1.3, g['z1'] - 1), (GATE_X[1] + .5, 1.8, g['z0'] + .3), steps, STONE)

def gallery(x, y0, y1, zs, half, deep=1.0):
    """a row of tomb openings under one long lintel"""
    lo, hi = min(zs) - half - .9, max(zs) + half + .9; mid = (lo + hi) / 2; L = (hi - lo) / 2; gaps = sorted(zs)
    def sdf(p):
        d = U(box(p, (x - .25, y1 + .34, mid), (deep, .36, L), .05), box(p, (x - .1, y1 + .82, mid), (deep + .12, .14, L + .15), .05), box(p, (x - .2, y0 - .16, mid), (deep + .1, .17, L), .05))
        edges = [lo + .35] + [(a + b) / 2 for a, b in zip(gaps[:-1], gaps[1:])] + [hi - .35]
        for e in edges: d = U(d, box(p, (x - .35, (y0 + y1) / 2, e), (deep - .25, (y1 - y0) / 2 + .1, .42), .05))
        return d
    piece((x - deep - .6, y0 - .7, lo - .4), (x + deep + .5, y1 + 1.3, hi + .4), sdf, STONE)

def door(d, plinth=True):
    """a tomb door: leaning jambs, a heavy lintel with ears, a cornice"""
    a = np.radians(d['face']); n = np.array([np.sin(a), np.cos(a)]); t = np.array([n[1], -n[0]]); w, h = d['w'] / 2, d['h']; free = not plinth
    def sdf(p):
        x, z = p[..., 0] - d['x'], p[..., 2] - d['z']; q = np.stack([x * t[0] + z * t[1], p[..., 1] - d['y'], x * n[0] + z * n[1]], -1)
        jw = .34 if free else .55; lean = .05 * q[..., 1]; depth = .34 if free else .62
        s = q.copy(); s[..., 0] = np.abs(q[..., 0]) + lean * .0
        r = U(box(s, (w + jw, h / 2, 0), (jw, h / 2 + .05, depth), .05), box(s, (0, h + .36, 0), (w + 2 * jw + .22, .38, depth + .06), .05), box(s, (0, h + .84, .03), (w + 2 * jw + .42, .13, depth + .22), .05))
        r = np.maximum(r, -box(s, (w + jw + .02, h / 2 - .1, depth), (jw - .17, h / 2 - .3, .07), .02))
        return U(r, box(s, (0, -.17, .35 if plinth else 0), (w + 2 * jw + .35, .17, depth + (.75 if plinth else .2)), .04))
    R = w + 2.2; c = (d['x'], d['z'])
    piece((c[0] - R, d['y'] - .4, c[1] - R), (c[0] + R, d['y'] + h + 1.3, c[1] + R), sdf, PLASTER if free else STONE)

def terrace():
    pts = [(10.9, 6.2)] + TERRACE[:4]
    def sdf(p):
        d = np.full(p.shape[:-1], 9., np.float32)
        for a, b in zip(pts[:-1], pts[1:]):
            a, b = np.array(a), np.array(b); e = b - a; t = np.clip(((p[..., 0] - a[0]) * e[0] + (p[..., 2] - a[1]) * e[1]) / (e @ e), 0, 1)
            r = np.hypot(p[..., 0] - a[0] - t * e[0], p[..., 2] - a[1] - t * e[1])
            d = U(d, np.maximum(r - .24, np.abs(p[..., 1] - 8.55) - 1.25), np.maximum(r - .34, np.abs(p[..., 1] - 9.86) - .09))
        return d
    piece((10.2, 7.1, 4), (19.2, 10.3, 12), sdf, PLASTER)

def stair():
    """up the side of the cliff to the terrace"""
    n = STAIR['steps']; run = (STAIR['z1'] - STAIR['z0']) / n; rise = (STAIR['y1'] - STAIR['y0']) / n; c, h = (STAIR['x0'] + STAIR['x1']) / 2, (STAIR['x1'] - STAIR['x0']) / 2 + .15
    def sdf(p):
        k = np.floor((p[..., 2] - STAIR['z0']) / run); d = np.full(p.shape[:-1], 9., np.float32)
        for o in (-1, 0, 1):
            i = np.clip(k + o, 0, n - 1); top = STAIR['y0'] + rise * (i + 1); a = STAIR['z0'] + run * i; q = np.stack([np.abs(p[..., 0] - c) - h, p[..., 1] - top, a - p[..., 2]], -1) + .03
            d = np.minimum(d, np.linalg.norm(np.maximum(q, 0), axis=-1) + np.minimum(q.max(-1), 0) - .03)
        return np.maximum(d, np.maximum(STAIR['y0'] + rise * k - 1.0 - p[..., 1], p[..., 2] - STAIR['z1'] - .9))
    for a in range(3):
        z0 = STAIR['z0'] - .4 + a * 11.8; piece((c - h - .3, STAIR['y0'] + max(0, (z0 - STAIR['z0'])) / run * rise - 1.3, z0), (c + h + .3, STAIR['y0'] + (z0 + 12 - STAIR['z0']) / run * rise + .4, z0 + 11.8 + .06), sdf, STONE, step=.06)

def loose():
    # the white block under the west gallery, the pale stele behind the wall, two slabs in the grove
    piece((-17.8, 7.9, 3.8), (-13.9, 11.1, 9.4), lambda p: np.maximum(U(box(p, (-15.7, 9.4, 6.6), (1.4, 1.2, 2.2), .05), box(p, (-15.7, 10.68, 6.6), (1.52, .1, 2.32), .04)), -box(p, (-14.2, 8.4, 5.6), (.8, .7, .6), .3)), PLASTER)
    piece((7.6, 1.2, -39.2), (10.8, 6.0, -36.4), lambda p: U(box(p, (9.2, 3.3, -37.8), (.95, 2.0, .7), .05), box(p, (9.2, 5.4, -37.8), (1.08, .16, .83), .05), box(p, (9.2, 1.6, -37.8), (1.2, .3, .95), .05)), PLASTER)
    for x, z, r in ((-7.6, -51, .1), (6.6, -52.6, -.14)):
        c, s = np.cos(r), np.sin(r)
        def slab(p):
            q = p.copy(); q[..., 0] = (p[..., 0] - x) * c - (p[..., 2] - z) * s; q[..., 2] = (p[..., 0] - x) * s + (p[..., 2] - z) * c
            return U(box(q, (0, 1.8, 0), (.55, .32, 1.15), .04), box(q, (0, 2.2, 0), (.68, .11, 1.3), .04))
        piece((x - 1.2, 1.3, z - 1.7), (x + 1.2, 2.5, z + 1.7), slab, STONE)

if __name__ == '__main__':
    quay(); stair(); terrace(); loose()
    gallery(-15.0, 10.55, 13.2, (3.0, -3.2, -9.4, -15.6, -21.8), 1.75); gallery(-14.7, 5.85, 8.5, (-10.5, -17.5, -24.5), 1.2)
    gallery(-14.0, 1.6, 4.45, (-41.0,), .8, .8); gallery(-13.7, 1.6, 4.45, (-51.5,), .8, .8)
    door(DOORS[0]); door(DOORS[1]); door(DOORS[2], plinth=False)
    v = np.concatenate([p[0] for p in pieces]); off = np.cumsum([0] + [len(p[0]) for p in pieces[:-1]])
    f = np.concatenate([p[1] + o for p, o in zip(pieces, off)]); m = np.concatenate([p[2] for p in pieces])
    np.savez(sys.argv[2], v=v, f=f, mat=m); print('stonework', len(v), 'points', len(f), 'triangles in', len(pieces), 'pieces')
