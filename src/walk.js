// Where your feet may go: a 25 cm grid of floor heights, and a short path finder for clicks.
export async function loadWalk() {
  const base = import.meta.env.BASE_URL + 'isle/'; const m = await (await fetch(base + 'walk.json')).json(); const g = new Uint8Array(await (await fetch(base + 'walk.bin')).arrayBuffer());
  const cell = (x, z) => { const i = Math.floor((x - m.x0) / m.cell), j = Math.floor((z - m.z0) / m.cell); return i < 0 || j < 0 || i >= m.w || j >= m.h ? -1 : j * m.w + i; };
  const raw = (x, z) => { const c = cell(x, z); return c < 0 ? 0 : g[c]; };                 // beyond the map there is only water
  const free = (x, z) => raw(x, z) !== 255;
  const height = (x, z) => { let s = 0, w = 0; const fx = (x - m.x0) / m.cell - .5, fz = (z - m.z0) / m.cell - .5, i = Math.floor(fx), j = Math.floor(fz); for (let a = 0; a < 2; a++) for (let b = 0; b < 2; b++) { const v = g[(j + b) * m.w + i + a]; if (v === undefined || v === 255) continue; const k = (a ? fx - i : 1 - fx + i) * (b ? fz - j : 1 - fz + j); s += v / 20 * k; w += k; } return w > .01 ? s / w : 0; };
  function slide(x, z, dx, dz) { if (free(x + dx, z + dz)) return [x + dx, z + dz]; if (free(x + dx, z)) return [x + dx, z]; if (free(x, z + dz)) return [x, z + dz]; return [x, z]; }
  const clear = (ax, az, bx, bz) => { const d = Math.hypot(bx - ax, bz - az), n = Math.ceil(d / .12); for (let i = 1; i <= n; i++) if (!free(ax + (bx - ax) * i / n, az + (bz - az) * i / n)) return false; return true; };
  const S = 2, W = Math.floor(m.w / S), H = Math.floor(m.h / S);                               // search on half-metre squares
  const ok = (i, j) => i >= 0 && j >= 0 && i < W && j < H && g[(j * S + 1) * m.w + i * S + 1] !== 255 && g[j * S * m.w + i * S] !== 255;
  function path(ax, az, bx, bz) {
    if (clear(ax, az, bx, bz)) return [[bx, bz]]; const q = (x, z) => [Math.floor((x - m.x0) / m.cell / S), Math.floor((z - m.z0) / m.cell / S)]; let [si, sj] = q(ax, az), [ti, tj] = q(bx, bz);
    const snap = (i, j) => { for (let r = 0; r < 14; r++) for (let a = -r; a <= r; a++) for (let b = -r; b <= r; b++) if (Math.max(Math.abs(a), Math.abs(b)) === r && ok(i + a, j + b)) return [i + a, j + b]; return null; }; const s = snap(si, sj), t = snap(ti, tj); if (!s || !t) return null;
    const N = W * H, cost = new Float32Array(N).fill(1e9), from = new Int32Array(N).fill(-1), heap = []; const push = (f, n) => { heap.push([f, n]); let i = heap.length - 1; while (i) { const p = (i - 1) >> 1; if (heap[p][0] <= heap[i][0]) break; [heap[p], heap[i]] = [heap[i], heap[p]]; i = p; } }, pop = () => { const r = heap[0], l = heap.pop(); if (heap.length) { heap[0] = l; let i = 0; for (;;) { let c = 2 * i + 1; if (c >= heap.length) break; if (c + 1 < heap.length && heap[c + 1][0] < heap[c][0]) c++; if (heap[c][0] >= heap[i][0]) break; [heap[c], heap[i]] = [heap[i], heap[c]]; i = c; } } return r; };
    const id = (i, j) => j * W + i, end = id(...t); cost[id(...s)] = 0; push(0, id(...s)); let found = false;
    while (heap.length) { const [, n] = pop(); if (n === end) { found = true; break; } const i = n % W, j = (n - i) / W; for (let a = -1; a < 2; a++) for (let b = -1; b < 2; b++) { if (!a && !b || !ok(i + a, j + b) || !ok(i + a, j) || !ok(i, j + b)) continue; let tight = 0; for (const [c, d] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) if (!ok(i + a + c, j + b + d)) tight += .6; const e = id(i + a, j + b), c = cost[n] + Math.hypot(a, b) + tight; if (c < cost[e]) { cost[e] = c; from[e] = n; push(c + Math.hypot(i + a - t[0], j + b - t[1]), e); } } }
    if (!found) return null; const p = []; for (let n = end; n >= 0; n = from[n]) { const i = n % W, j = (n - i) / W; p.push([(i * S + 1) * m.cell + m.x0, (j * S + 1) * m.cell + m.z0]); } p.reverse(); p.push([bx, bz]); if (!free(bx, bz)) p.pop();
    const out = []; let i = 0, x = ax, z = az; while (i < p.length) { let k = p.length - 1; while (k > i && !clear(x, z, ...p[k])) k--; out.push(p[k]); [x, z] = p[k]; i = k + 1; } return out; }
  return { free, height, slide, path, meta: m };
}
