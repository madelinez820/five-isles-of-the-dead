"""Where can you stand? A 25 cm grid of floor heights, 255 = rock in the way."""
import sys, json, numpy as np
from embreex import rtcore_scene as rtcs
from embreex.mesh_construction import TriangleMesh
from layout import *
from island import polygon
from scipy.ndimage import binary_dilation, label
d = np.load(sys.argv[1]); cell = .25; x0, z0, x1, z1 = -70, -120, 80, 110
X, Z = np.meshgrid(np.arange(x0, x1, cell) + cell / 2, np.arange(z0, z1, cell) + cell / 2); sh = X.shape
floor = np.zeros(sh)
gate = (X > GATE_X[0]) & (X < GATE_X[1]); g = GATE_STEPS; floor = np.where(gate & (Z < g['z0']) & (Z > WALL_Z - 3), np.interp(-Z, [-g['z0'], -g['z1']], [0, COURT_Y]), floor)
court = (polygon(X, Z, [(-14.2, WALL_Z - .4), (13.4, WALL_Z - .4), (13, -54), (9.4, -65), (1.4, -69.5), (-3.4, -69.5), (-9.4, -65), (-15.5, -55)]) < 0) & ~(gate & (Z > g['z1'])); floor = np.where(court, COURT_Y, floor)
st = (X > STAIR['x0'] - .3) & (X < STAIR['x1'] + .3) & (Z > STAIR['z0'] - .4) & (Z < STAIR['z1'] + .3); floor = np.where(st, np.interp(Z, [STAIR['z0'], STAIR['z1']], [STAIR['y0'], STAIR['y1']]), floor)
ter = polygon(X, Z, TERRACE) < .1; floor = np.where(ter & ~(st & (Z < -3.4)), TERRACE_Y, floor)
scene = rtcs.EmbreeScene(); TriangleMesh(scene, d['v'][d['f']].astype(np.float32)); solid = np.zeros(sh, bool)
F = floor.ravel(); base = np.stack([X.ravel(), F, Z.ravel()], -1)
for h in (.55, 1.1, 1.6):                                  # sideways feelers at knee, hip and head height
    for a in np.arange(8) * np.pi / 4:
        o = (base + [0, h, 0]).astype(np.float32); r = scene.run(o, np.tile(np.array([np.cos(a), 0, np.sin(a)], np.float32), (len(o), 1)), query='DISTANCE'); solid |= (r < .30).reshape(sh)
o = (base + [0, 1.0, 0]).astype(np.float32); hits = np.zeros(len(o), int); alive = np.ones(len(o), bool)
n = np.cross(d['v'][d['f'][:, 1]] - d['v'][d['f'][:, 0]], d['v'][d['f'][:, 2]] - d['v'][d['f'][:, 0]])
r = scene.run(o, np.tile(np.array([0, 1, 0], np.float32), (len(o), 1))); inside = np.zeros(len(o), bool); ok = r >= 0; inside[ok] = n[r[ok], 1] > 0; solid |= inside.reshape(sh)
for x, z, h, rr in TREES: solid |= np.hypot(X - x, Z - z) < .3 + .36 * rr
step = np.zeros(sh, bool)
for ax in (0, 1):
    e = np.abs(np.diff(floor, axis=ax)) > .45; step |= np.pad(e, [(0, 1) if i == ax else (0, 0) for i in (0, 1)]) | np.pad(e, [(1, 0) if i == ax else (0, 0) for i in (0, 1)])
solid |= step
for q in DOORS:                                            # doorways stay open
    a = np.radians(q['face']); t = (X - q['x']) * np.cos(a) - (Z - q['z']) * np.sin(a); m = (X - q['x']) * np.sin(a) + (Z - q['z']) * np.cos(a); solid &= ~((np.abs(t) < q['w'] / 2 - .2) & (np.abs(m) < 1.6) & (np.abs(floor - q['y']) < .3))
lab, k = label(~solid); start = lab[int((60 - z0) / cell), int((0 - x0) / cell)]; free = lab == start
for name, x, z in (('court', -1, -45), ('stair', 15.3, -20), ('terrace', 15.5, 7), *[('door ' + q['name'], q['x'], q['z']) for q in DOORS]): print(name, 'reachable' if free[int((z - z0) / cell), int((x - x0) / cell)] else 'BLOCKED')
out = np.where(free, np.round(floor * 20), 255).astype(np.uint8); out.tofile(sys.argv[2] + '/walk.bin'); json.dump(dict(x0=x0, z0=z0, cell=cell, w=sh[1], h=sh[0]), open(sys.argv[2] + '/walk.json', 'w'))
import cv2
o = np.stack([X.ravel(), np.full(X.size, .05), Z.ravel()], -1).astype(np.float32); wet = ~(free & (floor < .02)); near = np.stack([scene.run(o, np.tile(np.array([np.cos(a), 0, np.sin(a)], np.float32), (len(o), 1)), query='DISTANCE') for a in np.arange(12) * np.pi / 6]).min(0).reshape(sh); near[solid & (floor < .02)] = np.minimum(near, .1)[solid & (floor < .02)]
cv2.imwrite(sys.argv[2] + '/shore.png', cv2.GaussianBlur(np.clip(near / 6 * 255, 0, 255).astype(np.uint8), (0, 0), .8))        # distance to the nearest rock, for the edge of the water
cv2.imwrite(sys.argv[3], cv2.resize(cv2.applyColorMap((out[200:560] if False else out), cv2.COLORMAP_VIRIDIS), None, fx=1.4, fy=1.4, interpolation=0))
