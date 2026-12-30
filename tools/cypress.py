"""Italian cypresses, grown rather than drawn: each tree is a bundle of upright flames of foliage,
and every flame is covered in small sprays. The sprays themselves are drawn twig by twig."""
import sys, numpy as np, cv2
from layout import *
rng = np.random.default_rng(1880)

def spray_sheet(path, cell=1024, cols=4):
    """four sprays: colour + alpha, and a normal map with twig thickness in blue's place"""
    ss = 2; C = cell * ss; col = np.zeros((C, C * cols, 4), np.float32); nor = np.zeros((C, C * cols, 3), np.float32); nor[...] = (.5, .5, 1)
    for s in range(cols):
        segs = []
        def grow(x, y, a, length, width, level, depth):
            n = max(4, int(length / (9 * ss))); step = length / n
            for i in range(n):
                t = i / n; a += rng.normal(0, .045) + (np.pi / 2 - a) * .035          # everything bends back towards the light
                x2, y2 = x + np.cos(a) * step, y - np.sin(a) * step
                segs.append((depth + rng.normal(0, .12), x, y, x2, y2, width * (1 - .55 * t), level, t, a)); x, y = x2, y2
                if level < 3 and t > (.04 if level else .02) and rng.random() < (.50, .36, .27)[level]:
                    side = 1 if (i % 2) else -1
                    grow(x, y, a + side * rng.uniform(.30, .62), length * rng.uniform(.26, .44) * (1 - .55 * t), width * .74, level + 1, depth + rng.uniform(-.5, .5))
        for k in range(5): grow(C * (.5 + rng.normal(0, .05)), C * .985, np.pi / 2 + rng.normal(0, .20), C * rng.uniform(.5, .88), 6.5 * ss, 0, rng.uniform(-1.6, 1.6))
        segs.sort(key=lambda q: q[0]); lo, hi = segs[0][0], segs[-1][0]
        A = np.zeros((C, C, 4), np.float32); N = np.zeros((C, C, 3), np.float32); N[...] = (1, .5, .5)
        for d, x, y, x2, y2, w, lv, t, a in segs:
            sh = .10 + 1.05 * ((d - lo) / (hi - lo)) ** 1.5; young = (lv / 3) * t
            g = np.array([.085 + .05 * young, .20 + .20 * young, .125 + .20 * young]) * sh * rng.uniform(.6, 1.4)     # B, G, R
            if lv == 0: g = np.array([.09, .13, .17]) * sh
            p, q = (int(x), int(y)), (int(x2), int(y2)); W = max(2, int(w * 1.25))
            cv2.line(A, p, q, (*(g * .62), 1), W + 2 * ss, cv2.LINE_8); cv2.line(A, p, q, (*g, 1), W, cv2.LINE_8)
            off = (int(-np.sin(a) * w * .3), int(-np.cos(a) * w * .3)); cv2.line(A, (p[0] - off[0], p[1] + off[1]), (q[0] - off[0], q[1] + off[1]), (*(g * 1.35), 1), max(1, W // 3), cv2.LINE_8)
            tilt = rng.normal(0, .28); cv2.line(N, p, q, (.9, .5 + .3 * np.sin(a) * .4 + tilt * .3, .5 + np.cos(a) * .35 + tilt), W + 2 * ss, cv2.LINE_8)
        col[:, s * C:(s + 1) * C] = A; nor[:, s * C:(s + 1) * C] = N
    a = cv2.GaussianBlur(col[..., 3], (0, 0), 6 * ss); fill = cv2.GaussianBlur(col[..., :3], (0, 0), 6 * ss) / np.maximum(a, .02)[..., None]
    rgb = np.where(col[..., 3:] > .5, col[..., :3], fill)
    out = cv2.resize(np.dstack([rgb, col[..., 3]]), (cell * cols, cell), interpolation=cv2.INTER_AREA)
    cv2.imwrite(path + '/spray.png', (np.dstack([out[..., :3].clip(0, 1) ** (1 / 2.2), out[..., 3]]) * 255).astype(np.uint8))
    cv2.imwrite(path + '/spray_nor.png', (cv2.resize(nor, (cell * cols, cell), interpolation=cv2.INTER_AREA).clip(0, 1) * 255).astype(np.uint8))

def crown(t):
    """how wide a flame is at height t (0..1): a plume, nearly as wide at two thirds as at the foot, closing softly"""
    return np.clip(t / .10 + .25, 0, 1) ** .5 * np.clip(1 - t ** 3.6, 0, 1) ** .9 * (.93 + .16 * np.sin(np.pi * t))

def tree(x, z, h, r):
    base = .7 + rng.uniform(0, .9); H = h - base; P, N, S, K = [], [], [], []; flames = [(0., 0., 0., 1.0, .66)]
    for k in range(rng.integers(6, 9)):
        a = rng.uniform(0, 2 * np.pi); rr = rng.uniform(.34, .60) * r; flames.append((np.cos(a) * rr, np.sin(a) * rr, rng.uniform(0, .14), rng.uniform(.66, .99), rng.uniform(.38, .55)))
    lean = rng.normal(0, .012, 2); phase = rng.uniform(0, 9)
    for fx, fz, lo, top, fr in flames:
        fh = H * top - H * lo; R = r * fr; n = int(2 * np.pi * R * fh * .62 * 11.5)
        t = rng.random(n) ** 1.05; a = rng.uniform(0, 2 * np.pi, n); lump = 1 + .20 * np.sin(a * 3 + t * fh * 1.1 + phase) * np.sin(t * fh * .9 + a * 2 + fx) + .10 * np.sin(t * fh * 2.7 + a * 5)
        depth = np.sqrt(rng.uniform(.38, 1.0, n)); rad = R * crown(t) * lump * depth
        y = base + H * lo + t * fh; shrink = 1 - .22 * np.clip((y - base) / H, 0, 1) ** 1.6           # side flames lean in as they climb
        p = np.stack([x + fx * shrink + np.cos(a) * rad + lean[0] * y, y + COURT_Y, z + fz * shrink + np.sin(a) * rad + lean[1] * y], -1)
        nn = np.stack([np.cos(a) + fx / r * .7, np.full(n, .28) + .9 * t ** 6, np.sin(a) + fz / r * .7], -1)
        P.append(p); N.append(nn / np.linalg.norm(nn, axis=1, keepdims=True)); S.append(rng.uniform(.55, 1.12, n) * np.clip(.55 + .6 * (1 - t), .5, 1.1)); K.append(np.clip((depth - .6) / .4, 0, 1))
    return [np.concatenate(q) for q in (P, N, S, K)] + [base]

if __name__ == '__main__':
    out, npz = sys.argv[1:3]; spray_sheet(out); parts = [tree(*t) for t in TREES]
    p, n, s, k = [np.concatenate([q[i] for q in parts]) for i in range(4)]; which = np.concatenate([np.full(len(q[0]), i) for i, q in enumerate(parts)])
    o = rng.permutation(len(p))                                # any first part of the list is a thinner version of every tree
    np.savez(npz, p=p[o], n=n[o], s=s[o], k=k[o], tree=which[o], base=np.array([q[4] for q in parts])); print('sprays', len(p))
