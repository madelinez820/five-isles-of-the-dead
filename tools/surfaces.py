"""Shrinks the scanned textures and plants to what the browser needs."""
import sys, json, glob, numpy as np, cv2, trimesh
A, OUT = sys.argv[1:3]
def tex(name, out, size):
    d = cv2.resize(cv2.imread(f'{A}/tex/{name}_diff.jpg'), (size, size), interpolation=cv2.INTER_AREA); n = cv2.resize(cv2.imread(f'{A}/tex/{name}_nor_gl.jpg'), (size, size), interpolation=cv2.INTER_AREA); a = cv2.resize(cv2.imread(f'{A}/tex/{name}_arm.jpg'), (size, size), interpolation=cv2.INTER_AREA)
    cv2.imwrite(f'{OUT}/{out}_c.webp', d, [cv2.IMWRITE_WEBP_QUALITY, 88]); cv2.imwrite(f'{OUT}/{out}_n.webp', np.dstack([a[..., 2], n[..., 1], n[..., 2]]), [cv2.IMWRITE_WEBP_QUALITY, 92])     # normal x, y + occlusion
for n, o in (('marble_cliff_04', 'rock0'), ('marble_cliff_05', 'rock1'), ('marble_cliff_03', 'rock2'), ('worn_rock_natural_01', 'stone'), ('plastered_stone_wall', 'plaster'), ('forest_ground_04', 'ground'), ('monastery_stone_floor', 'path')): tex(n, o, 2048)
plants = {}
for name in ('wild_rooibos_bush', 'shrub_04', 'periwinkle_plant', 'grass_medium_02', 'fern_02'):
    g = json.load(open(f'{A}/model/{name}/{name}.gltf')); img = [i['uri'] for i in g['images']]; print(name, img, [m.get('name') for m in g['materials']])
    s = trimesh.load(f'{A}/model/{name}/{name}.gltf', process=False); kinds = {}
    for node in s.graph.nodes_geometry:
        T, geo = s.graph[node]; m = s.geometry[geo].copy(); m.apply_transform(T); key = node.rsplit('_LOD0', 1)[0] if '_LOD' in node else node.rsplit('_', 1)[0] if name == 'wild_rooibos_bush' else node; kinds.setdefault(key, []).append(m)
    vs = []
    for k, (key, ms) in enumerate(sorted(kinds.items())):
        v = np.concatenate([m.vertices for m in ms]); f = np.concatenate([m.faces + o for m, o in zip(ms, np.cumsum([0] + [len(m.vertices) for m in ms[:-1]]))]); n = np.concatenate([m.vertex_normals for m in ms]); uv = np.concatenate([m.visual.uv for m in ms])
        v = v - [(v[:, 0].min() + v[:, 0].max()) / 2, v[:, 1].min(), (v[:, 2].min() + v[:, 2].max()) / 2]
        np.column_stack([v, n, uv[:, 0], 1 - uv[:, 1]]).astype(np.float32).tofile(f'{OUT}/{name}_{k}.v.bin'); f.astype(np.uint32).tofile(f'{OUT}/{name}_{k}.f.bin'); vs.append([len(v), len(f)])
    c = [i for i in img if 'diff' in i][0]; col = cv2.imread(f'{A}/model/{name}/{c}').astype(np.float32); al = cv2.imread(glob.glob(f'{A}/model/{name}/textures/{name}_alpha.*')[0], 0); al = cv2.resize(al, col.shape[1::-1]); plants[name] = dict(kinds=vs)
    on = (al > 200).astype(np.float32); k = cv2.GaussianBlur(on, (0, 0), 9); fill = cv2.GaussianBlur(col * on[..., None], (0, 0), 9) / np.maximum(k, .003)[..., None]; col = np.dstack([np.where(on[..., None] > 0, col, fill), al]).clip(0, 255).astype(np.uint8)    # leaf colour runs on past the edge
    cv2.imwrite(f'{OUT}/{name}.webp', cv2.resize(col, (1024, 1024), interpolation=cv2.INTER_AREA), [cv2.IMWRITE_WEBP_QUALITY, 90])
json.dump(plants, open(f'{OUT}/plants.json', 'w'))
