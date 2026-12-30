"""Five skies. Each is a real photographed sky (Poly Haven) whose colours are moved, height by height,
to the colours of the sky in one of the paintings. Also writes the nine lighting numbers per sky."""
import sys, json, numpy as np, cv2
from light_sh import sh
A, P, OUT = sys.argv[1:4]
# file, turn (deg), light (exposure of the whole world), sun from (x,y,z), sun colour, sun strength
WORLDS = [
    dict(year='1883', scan='berlin1883', hdri='evening_road_01_puresky', turn=0, horizon=600/799, cloud=15.0, blue=.6, sun=(-.38, .44, .82), suncol=(1, .91, .80), sunk=1.55),
    dict(year='1884', scan='lost1884', hdri='kloofendal_overcast_puresky', turn=30, horizon=487/622, cloud=11., rock=[[(120, 600), (140, 260), (225, 165), (395, 45), (470, 70), (560, 190), (560, 600)], [(925, 600), (925, 210), (1050, 100), (1165, 72), (1215, 85), (1235, 250), (1240, 600)]], sun=(-.52, .46, .72), suncol=(1, 1, 1), sunk=1.7),
    dict(year='1886', scan='leipzig1886', hdri='scythian_tombs_puresky', turn=0, horizon=632/800, cloud=11.0, sun=(-.52, .46, .72), suncol=(1, .88, .68), sunk=2.0),
    dict(year='1880', scan='basel1880', hdri='kloppenheim_07_puresky', turn=60, horizon=812/1070, cloud=5.0, edge=16, sun=(-.50, .40, .78), suncol=(1, .74, .42), sunk=1.35),
    dict(year='1880b', scan='met1880', hdri='kloppenheim_03_puresky', turn=0, horizon=745/921, cloud=2.6, edge=27, rock=[[(500, 600), (512, 175), (560, 150), (600, 105), (680, 55), (830, 30), (905, 45), (955, 130), (975, 600)]], sun=(-.45, .36, .82), suncol=(1, .55, .28), sunk=1.0),
]
W, H = 6144, 1536
def painted_sky(w):
    """the sky he painted, cut out around the island; what the island hides is filled in smoothly.
    Returns Lab for every direction of the dome, and how much of it is really his."""
    im = cv2.imread(f"{P}/{w['scan']}.jpg"); im = cv2.resize(im, (1500, int(im.shape[0] * 1500 / im.shape[1])), interpolation=cv2.INTER_AREA); hz = int(w['horizon'] * im.shape[0])
    k = np.full(im.shape[:2], cv2.GC_PR_BGD, np.uint8); k[int(hz * .3):hz - 4, 200:1300] = cv2.GC_PR_FGD; k[hz - 4:] = cv2.GC_FGD; k[:hz - 4, :120] = k[:hz - 4, 1420:] = k[:int(.035 * im.shape[0])] = cv2.GC_BGD; k[int(hz * .55):hz - 4, 450:1050] = cv2.GC_FGD
    for poly in w.get('rock', []): cv2.fillPoly(k, [np.array(poly)], cv2.GC_FGD)
    cv2.setRNGSeed(1); cv2.grabCut(cv2.cvtColor(cv2.GaussianBlur(im, (0, 0), 2), cv2.COLOR_BGR2LAB), k, None, np.zeros((1, 65)), np.zeros((1, 65)), 6, cv2.GC_INIT_WITH_MASK)
    fg = ((k == 1) | (k == 3)).astype(np.uint8); _, lab, st, _ = cv2.connectedComponentsWithStats(fg); fg = cv2.dilate((lab == 1 + st[1:, 4].argmax()).astype(np.uint8), np.ones((17, 17), np.uint8))
    m = w.get('edge', 6); mine = 1 - fg.astype(np.float32); mine[:m] = mine[:, :m] = mine[:, -m:] = 0; mine[hz - 6:] = 0
    im = im[m:hz - 6, m:-m]; mine = mine[m:hz - 6, m:-m]; L = cv2.cvtColor(im.astype(np.float32) / 255, cv2.COLOR_BGR2LAB)
    # where each direction of the dome falls on his canvas
    F, C, hy = 1608., 750. - m, im.shape[0] + 6.
    el = np.radians(90 - (np.arange(H) + .5) / H * 90)[:, None]; az = ((np.arange(W) + .5) / W * 2 * np.pi - np.pi)[None]; front = np.abs(az) < .5
    X = np.where(front, np.tan(np.where(front, az, 0)) * F + C, -99) * np.ones_like(el); Y = np.where(el < .6, hy - np.tan(np.minimum(el, .6)) * F / np.cos(np.where(front, az, 0)), -99); X, Y = X.astype(np.float32), Y.astype(np.float32)
    edge = np.minimum.outer(np.arange(im.shape[0]) / 170., np.minimum(np.arange(im.shape[1]), np.arange(im.shape[1])[::-1]) / 200.).clip(0, 1)
    own = cv2.remap((cv2.GaussianBlur(cv2.erode(mine, np.ones((9, 9))), (0, 0), 6) * edge).astype(np.float32), X, Y, cv2.INTER_LINEAR, borderValue=0)[..., None]; own = own * own * (3 - 2 * own)
    # everywhere else: the smoothest colours that join what he painted, like a soap film between wires
    h, w2 = 192, 768; cv = cv2.GaussianBlur(np.dstack([L, np.ones_like(mine)]) * mine[..., None], (0, 0), 14); k = cv2.erode(mine, np.ones((15, 15))); s = lambda q: cv2.remap(q.astype(np.float32), cv2.resize(X, (w2, h), interpolation=cv2.INTER_NEAREST), cv2.resize(Y, (w2, h), interpolation=cv2.INTER_NEAREST), cv2.INTER_NEAREST, borderValue=0)
    known = s(k) > .5; val = s(cv[..., :3] / np.maximum(cv[..., 3:], 1e-3))
    side = np.stack([np.median(L[int(y0):int(y0) + 60][:, np.r_[4:90, -90:-4]].reshape(-1, 3), 0) for y0 in np.linspace(0, im.shape[0] - 61, 12)]); top = L[4:70].reshape(-1, 3).mean(0); top = top + (side[7] - top) * w.get('blue', 0); e = 90 - (np.arange(h) + .5) / h * 90
    behind = np.stack([np.interp(e, np.linspace(45, 0, 12), side[:, c]) for c in range(3)], -1); behind = behind + (top - behind) * np.clip((e - 40) / 40, 0, 1)[:, None]
    back = np.abs(np.arange(w2) - w2 / 2) > w2 * .36; known[:, back] = True; val[:, back] = behind[:, None]; known[0] = True; val[0] = top
    from scipy.sparse import coo_matrix, identity; from scipy.sparse.linalg import spsolve
    n = h * w2; ids = np.arange(n).reshape(h, w2)
    J = [np.roll(ids, 1, 1), np.roll(ids, -1, 1), np.vstack([ids[:1], ids[:-1]]), np.vstack([ids[1:], ids[-1:]])]; f = ~known.ravel()
    A = coo_matrix((np.tile(f * .25, 4), (np.tile(ids.ravel(), 4), np.concatenate([j.ravel() for j in J]))), (n, n)).tocsr(); base = spsolve((identity(n) - A).tocsc(), np.where(known[..., None], val, 0).reshape(n, 3)); base = np.asarray(base).reshape(h, w2, 3).astype(np.float32)
    base = np.stack([cv2.GaussianBlur(np.hstack([base, base, base])[..., c], (0, 0), 7)[:, w2:2 * w2] for c in range(3)], -1); base = cv2.resize(base, (W, H), interpolation=cv2.INTER_CUBIC)
    # his strokes carry on a little way behind the island before the smooth colours take over
    half = cv2.resize(cv2.cvtColor(L, cv2.COLOR_LAB2BGR), None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA); hole = (cv2.resize(cv2.erode(mine, np.ones((5, 5))), half.shape[1::-1]) < .99).astype(np.uint8); hole[:3] = hole[:, :3] = hole[:, -3:] = 0
    on = cv2.inpaint((half * 255).clip(0, 255).astype(np.uint8), hole, 9, cv2.INPAINT_TELEA); on = cv2.cvtColor(cv2.resize(on, L.shape[1::-1], interpolation=cv2.INTER_CUBIC).astype(np.float32) / 255, cv2.COLOR_BGR2LAB)
    t = cv2.GaussianBlur(cv2.erode(mine, np.ones((5, 5))), (0, 0), 2)[..., None]; L = L * t + on * (1 - t); reach = np.clip(1 - cv2.distanceTransform((mine < .5).astype(np.uint8), cv2.DIST_L2, 5) / 110, 0, 1); reach = reach * reach * (3 - 2 * reach) * edge
    own = cv2.remap(reach.astype(np.float32), X, Y, cv2.INTER_LINEAR, borderValue=0)[..., None]; still = cv2.GaussianBlur(own[..., 0], (0, 0), 90)[..., None]
    pic = cv2.remap(cv2.GaussianBlur(L, (0, 0), .7), X, Y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    return base, pic, own, still
def tone(x): return (x / (1 + x)) ** (1 / 2.2)
def untone(s): s = np.clip(s, 0, .985) ** 2.2; return s / (1 - s)
info = []
for w in WORLDS:
    h = cv2.imread(f"{A}/{w['hdri']}.hdr", -1).astype(np.float32); h = np.roll(h, int(w['turn'] / 360 * h.shape[1]), 1); h = cv2.resize(h, (W, W // 2), interpolation=cv2.INTER_AREA)[:H]
    h /= np.median(h.mean(-1)); s = tone(np.clip(h, 0, 40)).astype(np.float32); lab = cv2.cvtColor(s, cv2.COLOR_BGR2LAB)
    el = (np.arange(H) + .5) / H * 90; el = 90 - el                                   # degrees above the horizon, row by row
    from scipy.ndimage import gaussian_filter1d as g1
    base, pic, own, still = painted_sky(w)
    m = g1(lab.mean(1), 40, axis=0); v = np.sqrt(g1(((lab - m[:, None]) ** 2).mean(1), 60, axis=0)); cloud = (lab - m[:, None]) / np.maximum(v, 1e-3)[:, None]
    # photographed clouds only where he painted none; they lean warm where they are light, as his do
    amp = w['cloud'] * (1 - .8 * np.clip(still * 1.6, 0, 1)); new = base + cloud * amp * np.array([1, .16, .22]); new = new + (cloud[..., :1] * np.array([0, .05, .34 * (w["year"] != "1884")]) * amp); new = (new * (1 - own) + pic * own).astype(np.float32); new[..., 0] = np.clip(new[..., 0], 1.5, 97)
    out = np.clip(cv2.cvtColor(new, cv2.COLOR_LAB2BGR), 0, 1)
    if w['year'] == '1884': out[...] = out.mean(-1, keepdims=True)
    lin = np.where(out <= .04045, out / 12.92, ((out + .055) / 1.055) ** 2.4)           # display colours -> light
    rng = np.random.default_rng(1); enc = np.sqrt(np.clip(lin, 0, 1)); cv2.imwrite(f"{OUT}/sky_{w['year']}.webp", np.clip(enc * 255 + rng.uniform(-.5, .5, enc.shape), 0, 255).round().astype(np.uint8), [cv2.IMWRITE_WEBP_QUALITY, 93])
    # nine numbers per colour: the sky above, and the same sky dimmed by the water below
    small = cv2.resize(lin, (256, 64), interpolation=cv2.INTER_AREA)[..., ::-1]; y, x = np.mgrid[0:64, 0:256]; e = np.radians(90 - (y + .5) / 64 * 90); a = (x + .5) / 256 * 2 * np.pi - np.pi
    d = np.stack([np.sin(a) * np.cos(e), np.sin(e), -np.cos(a) * np.cos(e)], -1).reshape(-1, 3); dw = (np.pi / 2 / 64) * (2 * np.pi / 256) * np.cos(e).ravel(); c = small.reshape(-1, 3)
    co = (sh(d) * dw[:, None]).T @ c + .22 * (sh(d * [1, -1, 1]) * dw[:, None]).T @ c
    sun = np.array(w['sun']) / np.linalg.norm(w['sun']); info.append(dict(year=w['year'], sh=co.round(5).tolist(), sun=sun.round(4).tolist(), sunCol=w['suncol'], sunK=w['sunk'], mean=c.mean(0).round(4).tolist(), low=small[-6:].reshape(-1, 3).mean(0).round(4).tolist()))
    cv2.imwrite(f"{OUT}/../../../tmp/sky_{w['year']}.jpg", cv2.resize((out * 255).astype(np.uint8), (1500, 375)))
json.dump(info, open(f'{OUT}/skies.json', 'w'), indent=1)
