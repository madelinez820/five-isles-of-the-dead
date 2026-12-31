import * as THREE from 'three';
import { loadIsle, texture } from './worlds.js';
import { loadWalk } from './walk.js';
import { sound } from './sound.js';
import { loadFigures } from './figures.js';
import { waterVert, waterFrag, rippleFrag, doorVert, doorFrag, quadVert, bloomFrag, eyeFrag, finalFrag } from './shaders.js';

const $ = id => document.getElementById(id), canvas = $('c');
const renderer = new THREE.WebGLRenderer({ canvas, antialias: false, powerPreference: 'high-performance' }); renderer.autoClear = false; renderer.setClearColor(0, 1); renderer.info.autoReset = false;
const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
const HF = THREE.HalfFloatType, target = (w, h, o = {}) => new THREE.WebGLRenderTarget(w, h, { type: HF, samples: 4, ...o });
const full = new THREE.BufferGeometry(); full.setAttribute('position', new THREE.BufferAttribute(new Float32Array([-1, -1, 0, 3, -1, 0, -1, 3, 0]), 3));
const flatCam = new THREE.Camera(); const pass = (f, u) => { const m = new THREE.Mesh(full, new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, vertexShader: quadVert, fragmentShader: f, uniforms: u, depthTest: false, depthWrite: false })); m.frustumCulled = false; const s = new THREE.Scene(); s.add(m); return { s, u, to(t) { renderer.setRenderTarget(t); renderer.render(s, flatCam); } }; };

// ---------- lens. The page opens with the painting's own: 1608 px focal length, horizon three quarters down ----------
const F = 1608, PW = 1500, PH = 799, HZ = 600;
const lens = { x: 1, y: 1, sx: 0, sy: 0 };
function paintingLens(a) { const W = PW / F, H = PH / F; let y = 2 / H * 1.02; if (y / a < 2 / W * 1.02) y = 2 / W * 1.02 * a; const cx = a < 1 ? -.043 : 0, cy = (HZ - PH / 2) / F; const x = y / a; return { x, y, sx: -x * cx, sy: -y * cy }; }
function walkingLens(a) { const v = a < 1 ? 68 : 54, y = 1 / Math.tan(v * Math.PI / 360); return { x: y / a, y, sx: 0, sy: 0 }; }
const cam = new THREE.PerspectiveCamera(60, 1, .04, 1400), eye = new THREE.PerspectiveCamera(60, 1, .04, 1400), mirrorCam = new THREE.PerspectiveCamera(60, 1, .04, 1400);
function applyLens(c, s = 1) { c.projectionMatrix.makePerspective(-1, 1, 1, -1, 1, 10); const e = c.projectionMatrix.elements, n = .04, f = 1400; e[0] = lens.x; e[5] = lens.y; e[8] = -lens.sx * s; e[9] = -lens.sy * s; e[10] = -(f + n) / (f - n); e[14] = -2 * f * n / (f - n); e[11] = -1; e[15] = 0; c.projectionMatrixInverse.copy(c.projectionMatrix).invert(); }

let W = 1, H = 1, scale = 1, lite = false, main, mirror, views, blA, blB, tmp;
function resize() { const d = Math.min(devicePixelRatio, 2) * scale; renderer.setPixelRatio(1); W = Math.max(2, Math.round(innerWidth * d)); H = Math.max(2, Math.round(innerHeight * d)); renderer.setSize(W, H, false); [main, mirror, blA, blB, ...(views || [])].forEach(t => t?.dispose());
  const samples = lite ? 2 : 4, m = lite ? .45 : .7, far = lite ? .6 : 1; main = target(W, H, { samples }); mirror = target(Math.round(W * m), Math.round(H * m), { samples, wrapS: THREE.MirroredRepeatWrapping, wrapT: THREE.MirroredRepeatWrapping }); views = [0, 1].map(() => target(Math.round(W * far), Math.round(H * far), { samples })); blA = target(W >> 3, H >> 3, { samples: 0, depthBuffer: false }); blB = blA.clone(); }
addEventListener('resize', resize); resize();

// ---------- the picture first ----------
const paint = await texture('painting1883.webp', {});
const down = pass(`precision highp float; uniform sampler2D uT; in vec2 vUv; out vec4 o; void main(){ o = texture(uT, vUv); }`, { uT: { value: null } }), blur = pass(bloomFrag, { uT: { value: null }, uStep: { value: new THREE.Vector2() } });
let lidA = target(1, 1, { samples: 0, depthBuffer: false }), lidB = lidA.clone(); const lid = pass(eyeFrag, { uT: { value: null }, uWas: { value: null }, uK: { value: 1 } });
const last = pass(finalFrag, { uEye: { value: null }, uOpen: { value: 0 }, uT: { value: null }, uB: { value: null }, uPaint: { value: paint }, uTime: { value: 0 }, uGrain: { value: .035 }, uPaintMix: { value: 1 }, uFade: { value: 1 }, uDip: { value: 0 }, uRes: { value: new THREE.Vector2() }, uLens: { value: new THREE.Vector4() }, uPaintLens: { value: new THREE.Vector4(F / PW, 1 - HZ / PH, .5, PW / PH) } });
last.u.uFade.value = 0; const caption = (t, l, ms) => { $('title').textContent = t; $('line').textContent = l; $('caption').classList.add('on'); clearTimeout(caption.t); if (ms) caption.t = setTimeout(() => $('caption').classList.remove('on'), ms); };
// all five paintings in a row, the one you are in lit up, the ones you have been in half lit
const five = (nth, ms) => { [...$('five').children].forEach((li, i) => { if (li.classList.contains('here')) li.classList.add('seen'); li.classList.toggle('here', i + 1 === nth); if (i + 1 === nth) li.setAttribute('aria-current', 'true'); else li.removeAttribute('aria-current'); }); $('five').classList.add('on'); clearTimeout(five.t); if (ms) five.t = setTimeout(() => $('five').classList.remove('on'), ms); };
const hint = (t, ms = 7000) => { $('hint').textContent = t; $('hint').classList.toggle('on', !!t); clearTimeout(hint.t); if (t) hint.t = setTimeout(() => $('hint').classList.remove('on'), ms); };
caption('Isle of the Dead', 'Arnold Böcklin painted this island five times.\nEach door leads into another one.'); five(3);
let state = 'painting', t0 = 0;
const present = () => { Object.assign(lens, paintingLens(W / H)); last.u.uLens.value.set(lens.x, lens.y, lens.sx, lens.sy); last.u.uRes.value.set(W, H); last.u.uFade.value = Math.min(1, last.u.uFade.value + .02); last.u.uT.value = last.u.uB.value = null; last.to(null); };
renderer.setAnimationLoop(present);

const [I, walk] = await Promise.all([loadIsle(renderer, p => { $('enterText').textContent = p < 1 ? `Loading ${Math.round(p * 100)}` : 'Walk in'; }), loadWalk()]);
const { scene, U, isle, worlds } = I;

// ---------- water ----------
const ripA = target(512, 512, { samples: 0, depthBuffer: false }), ripB = ripA.clone(); let rip = [ripA, ripB]; const SPAN = 44, ripAt = new THREE.Vector2(0, 0), drops = [];
const ripple = pass(rippleFrag, { uPrev: { value: null }, uMove: { value: new THREE.Vector2() }, uDrop: { value: Array.from({ length: 6 }, () => new THREE.Vector4(0, 0, 1, 0)) }, uN: { value: 0 } });
const shore = await texture('shore.png', { flip: false, mips: false }), m = walk.meta;
const wu = { uMirror: { value: null }, uRipple: { value: null }, uShore: { value: shore }, uMirrorM: { value: new THREE.Matrix4() }, uRippleAt: { value: new THREE.Vector4(0, 0, SPAN, 0) }, uShoreAt: { value: new THREE.Vector4(m.x0, m.z0, m.w * m.cell, m.h * m.cell) }, uHasMirror: { value: 1 }, uCalm: { value: 1 }, uMirrorGrey: { value: 0 } };
const waterG = new THREE.PlaneGeometry(3000, 3000).rotateX(-Math.PI / 2), water = new THREE.Mesh(waterG, I.mat(waterVert, waterFrag, wu)); water.userData.noShadow = true; water.frustumCulled = false; water.renderOrder = 5; scene.add(water);

// ---------- doors ----------
const R180 = new THREE.Matrix4().makeRotationY(Math.PI), doors = isle.doors.map((d, k) => {
  const g = new THREE.PlaneGeometry(d.w + .5, d.h + .3), u = { uView: { value: null }, uFlat: { value: new THREE.Vector3() }, uLive: { value: 0 } }; const q = new THREE.Mesh(g, new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, vertexShader: doorVert, fragmentShader: doorFrag, uniforms: u, side: THREE.DoubleSide })); q.userData.noShadow = true;
  const M = new THREE.Matrix4().makeRotationY(d.face * Math.PI / 180).setPosition(d.x, d.y, d.z), inv = M.clone().invert(); scene.add(q); return { ...d, k, q, u, M, inv, T: M.clone().multiply(R180).multiply(inv), n: new THREE.Vector3(Math.sin(d.face * Math.PI / 180), 0, Math.cos(d.face * Math.PI / 180)), side: 1 }; });

// ---------- you ----------
const me = { x: 0, z: 70, y: 0, yaw: 0, pitch: 0, vx: 0, vz: 0, h: 2.9, step: 0, path: null, through: null }; let world = worlds[0], keys = {}, dragging = false, moved = 0, lx = 0, ly = 0, yawV = 0, pitchV = 0;
const selfFigure = { obj: null }; let boat = null; const props = []; const listeners = { world: [], step: [], enter: [] };
function place(c) { c.position.set(me.x, me.y + me.h + Math.sin(me.step * Math.PI) * .022, me.z); c.rotation.set(me.pitch, me.yaw, 0, 'YXZ'); c.updateMatrixWorld(true); }
function toLocal(d, x, z) { const v = new THREE.Vector3(x, 0, z).applyMatrix4(d.inv); return v; }

canvas.addEventListener('pointerdown', e => { dragging = true; moved = 0; lx = e.clientX; ly = e.clientY; canvas.setPointerCapture(e.pointerId); canvas.classList.add('drag'); canvas.focus(); });
canvas.addEventListener('pointermove', e => { if (!dragging) return; const dx = e.clientX - lx, dy = e.clientY - ly; lx = e.clientX; ly = e.clientY; moved += Math.abs(dx) + Math.abs(dy); if (state !== 'walk' || moved < 5) return; const k = 2 / (innerHeight * lens.y); yawV = dx * k; pitchV = dy * k; me.yaw += yawV; me.pitch = Math.max(-1.35, Math.min(1.25, me.pitch + pitchV)); me.turn = null; });
let idle; addEventListener('pointermove', () => { canvas.classList.remove('idle'); clearTimeout(idle); idle = setTimeout(() => { if (!dragging) canvas.classList.add('idle'); }, 1800); });  // the hand is not part of the picture
canvas.addEventListener('pointerup', e => { dragging = false; canvas.classList.remove('drag'); if (state === 'painting' && moved < 6 && !$('enter').disabled) $('enter').click(); if (state === 'walk' && moved < 6) go(e.clientX, e.clientY); });
addEventListener('keydown', e => { if (e.target.tagName === 'BUTTON' && (e.key === ' ' || e.key === 'Enter')) return; keys[e.key.toLowerCase()] = true; if (e.key.startsWith('Arrow') || 'wasd'.includes(e.key.toLowerCase())) me.path = me.through = null; });
addEventListener('keyup', e => { delete keys[e.key.toLowerCase()]; }); addEventListener('blur', () => { keys = {}; dragging = false; });

function go(px, py) { // click a place to walk there, click a door to go through it
  const nx = (px / innerWidth * 2 - 1 - lens.sx) / lens.x, ny = (1 - py / innerHeight * 2 - lens.sy) / lens.y, d = new THREE.Vector3(nx, ny, -1).normalize().applyQuaternion(cam.quaternion), o = cam.position;
  let limit = 150; for (let t = .5; t < 150; t += .15) { const x = o.x + d.x * t, y = o.y + d.y * t, z = o.z + d.z * t; const f = walk.free(x, z); if (y < (f ? walk.height(x, z) : -1)) { limit = t; break; } }
  let hit = null; for (const q of doors) { const a = o.clone().applyMatrix4(q.inv), b = d.clone().transformDirection(q.inv); const t = -a.z / b.z; if (t > 0 && t < limit + .5) { const x = a.x + b.x * t, y = a.y + b.y * t; if (Math.abs(x) < q.w / 2 + .15 && y > -.1 && y < q.h + .1 && (!hit || t < hit.t)) hit = { q, t }; } }
  if (hit) { const q = hit.q, s = Math.sign(toLocal(q, me.x, me.z).z) || 1, a = new THREE.Vector3(0, 0, 1.3 * s).applyMatrix4(q.M), p = walk.path(me.x, me.z, a.x, a.z); if (p) { me.path = p; me.through = { q, s }; } return; }
  if (limit >= 150) { const k = 30 / Math.hypot(d.x, d.z); limit = -1; const x = o.x + d.x * k, z = o.z + d.z * k; const p = walk.path(me.x, me.z, x, z); if (p) { me.path = p; me.through = null; } return; }
  let far = limit * Math.hypot(d.x, d.z), h = Math.hypot(d.x, d.z) || 1; if (me.y < .1 && far < 16 && far > 1.5) { let g = far; while (g < 16 && walk.free(o.x + d.x / h * (g + .5), o.z + d.z / h * (g + .5)) && walk.height(o.x + d.x / h * (g + .5), o.z + d.z / h * (g + .5)) < .1) g += .5; far = g; }  // on open water every step is a long one
  const p = walk.path(me.x, me.z, o.x + d.x / h * far, o.z + d.z / h * far); if (p) { me.path = p; me.through = null; }
}
function enter(w, how) { world = w; I.shade(w); boat?.reset(); hint(''); caption(w.year, w.line, 7000); five(w.nth, 7000); told = 0; listeners.world.forEach(f => f(w, how)); }

function move(dt) {
  let fx = 0, fz = 0, want = 0; const s = Math.sin(me.yaw), c = Math.cos(me.yaw), f = (keys.w || keys.arrowup ? 1 : 0) - (keys.s || keys.arrowdown ? 1 : 0), r = (keys.d ? 1 : 0) - (keys.a ? 1 : 0), tr = (keys.arrowleft ? 1 : 0) - (keys.arrowright ? 1 : 0); me.yaw += tr * dt * 1.4;
  const onWater = me.y < .1;
  if (f || r) { fx = -s * f + c * r; fz = -c * f - s * r; const l = Math.hypot(fx, fz); fx /= l; fz /= l; want = (onWater ? 4.2 : 3.0) * (keys.shift ? 2 : 1); }
  else if (me.path) { const p = me.path[0], dx = p[0] - me.x, dz = p[1] - me.z, d = Math.hypot(dx, dz); let left = d; for (let i = 1; i < me.path.length; i++) left += Math.hypot(me.path[i][0] - me.path[i - 1][0], me.path[i][1] - me.path[i - 1][1]);
    if (d < (me.path.length > 1 ? .45 : .12)) { me.path.shift(); if (!me.path.length) { me.path = null; if (me.through) { const { q, s } = me.through; const a = new THREE.Vector3(0, 0, -.6 * s).applyMatrix4(q.M); me.path = [[a.x, a.z]]; me.through = null; me.pass = 1; } } }
    else { fx = dx / d; fz = dz / d; want = Math.min(onWater ? 6.5 : 3.6, .9 + left * .9); if (me.pass) want = 2.2;
      if (!dragging && (me.through || me.pass || left > 5)) { let a = Math.atan2(-fx, -fz) - me.yaw; a = Math.atan2(Math.sin(a), Math.cos(a)); me.yaw += a * Math.min(1, dt * 1.5); me.pitch += (0.02 - me.pitch) * Math.min(1, dt * .9); } } }
  const k = 1 - Math.exp(-dt * (want ? 4 : 6)); me.vx += (fx * want - me.vx) * k; me.vz += (fz * want - me.vz) * k; const sp = Math.hypot(me.vx, me.vz); if (sp < .01) return;
  const ox = me.x, oz = me.z; let [x, z] = walk.slide(me.x, me.z, me.vx * dt, me.vz * dt); if (!walk.free(me.x, me.z)) { x = me.x + me.vx * dt; z = me.z + me.vz * dt; }
  if (me.path && Math.hypot(x - ox, z - oz) < sp * dt * .2) { me.stuck = (me.stuck || 0) + dt; if (me.stuck > .5) { me.path = me.through = me.pass = null; me.stuck = 0; } } else me.stuck = 0;
  me.x = x; me.z = z; const before = Math.floor(me.step); me.step += Math.hypot(x - ox, z - oz) / (sp > 5 ? 1.6 : .85); if (Math.floor(me.step) !== before) foot(sp);
  const h = walk.height(me.x, me.z); me.y += (h - me.y) * (1 - Math.exp(-dt * 9));
  for (const q of doors) { const a = toLocal(q, ox, oz), b = toLocal(q, me.x, me.z); if (Math.abs(b.x) < q.w / 2 + .1 && a.z * b.z <= 0 && a.z !== 0 && Math.abs(me.y - q.y) < 1) { // through
      const p = new THREE.Vector3(me.x, 0, me.z).applyMatrix4(q.T); me.x = p.x; me.z = p.z; me.yaw += Math.PI; [me.vx, me.vz] = [-me.vx, -me.vz]; const g = q.n.clone().multiplyScalar(Math.sign(a.z)); const o = new THREE.Vector3(q.x, 0, q.z).addScaledVector(g, 2.2); if (me.path) { me.path = [[o.x, o.z]]; } me.pass = null; me.through = null; drops.length = 0; ripClear = true; enter(I.next(world, q.leads), q); break; } }
}
let ripClear = true, side = 1, eyeSnap = true;
// in the lost painting only the water has kept its colours. Look straight down into it and it lets you in
let gazing = 0, fallT = 0, told = 0;
function gaze(dt) { if (world.grey && me.y < .1) { told += dt; if (told > 9 && told - dt <= 9) hint('The water still has its colours. Look straight down.', 9000); } if (world.grey && me.y < .1 && me.pitch < -1.0 && !me.path && Math.hypot(me.vx, me.vz) < .4) { if ((gazing += dt) > 1.1) { gazing = 0; state = 'fall'; fallT = 0; yawV = pitchV = 0; me.pitch0 = me.pitch; hint(''); drops.push([me.x, me.z, 9, -.10]); } } else gazing = 0; }
function fall(dt, a) { fallT += dt; Object.assign(lens, walkingLens(a)); const T = 1.7; if (fallT < T) { const k = fallT / T; me.h = 1.68 - 1.62 * k * k * k; me.pitch = me.pitch0 + (-1.5 - me.pitch0) * Math.min(1, k * 1.6); last.u.uDip.value = Math.max(0, (k - .9) / .1); }
  else { if (!me.under) { me.under = true; drops.length = 0; ripClear = true; enter(I.next(world, 1), 'water'); me.pitch = 1.35; me.h = .06; me.yaw = Math.atan2(me.x, me.z + 40);  // come up facing the island
    for (let i = 0; i < 3; i++) drops.push([me.x, me.z, 7 + 5 * i, -.22]); eyeSnap = true; } const k = Math.min(1, (fallT - T) / 3.4), e = 1 - (1 - k) ** 3; me.h = .06 + 1.62 * e; me.pitch = 1.35 - 1.3 * k * k * (3 - 2 * k); last.u.uDip.value = Math.max(0, 1 - (fallT - T) * 5); if (k >= 1) { state = 'walk'; me.under = false; } } }
function foot(sp) { side = -side; const c = Math.cos(me.yaw), s = Math.sin(me.yaw); if (me.y < .1) drops.push([me.x + c * .13 * side + me.vx * .08, me.z - s * .13 * side + me.vz * .08, 2.6, -.075 * Math.min(1.5, .6 + sp * .16)]); listeners.step.forEach(f => f(me.y < .1, sp)); }

// ---------- one frame ----------
const flipM = new THREE.Matrix4().set(.5, 0, 0, .5, 0, .5, 0, .5, 0, 0, .5, .5, 0, 0, 0, 1), v = new THREE.Vector3(), fr = new THREE.Frustum(), pm = new THREE.Matrix4(); let ripT = 0;
function ripples(dt) { ripT = Math.min(ripT + dt, 1 / 20); while (ripT > 1 / 90) { ripT -= 1 / 90; const px = SPAN / 512, nx = Math.round(me.x / px) * px, nz = Math.round(me.z / px) * px; ripple.u.uMove.value.set((nx - ripAt.x) / SPAN, (nz - ripAt.y) / SPAN); if (ripClear) { ripple.u.uMove.value.set(9, 9); ripClear = false; } ripAt.set(nx, nz);
    for (let i = 0; i < 6; i++) { const d = drops.shift(); if (d) ripple.u.uDrop.value[i].set((d[0] - nx) / SPAN + .5, (d[1] - nz) / SPAN + .5, d[2], d[3]); else ripple.u.uDrop.value[i].w = 0; }
    ripple.u.uPrev.value = rip[0].texture; ripple.to(rip[1]); rip.reverse(); } wu.uRipple.value = rip[0].texture; wu.uRippleAt.value.set(ripAt.x, ripAt.y, SPAN, 0); }
const show = (list, on) => list.forEach(o => o.visible = on);

function draw(dt) {
  place(cam); applyLens(cam); U.uClip.value.set(0, 0, 0, -1); U.uFlip.value = 0;
  // the sea's picture of the island. In the lost painting, the water remembers the colours
  water.visible = false; doors.forEach(d => { d.u.uLive.value = 0; }); const up = cam.position.y; const under = world.grey ? I.next(world, 1) : world; I.shade(under); I.use(under); doors.forEach(d => d.u.uFlat.value.copy(I.next(under, d.leads).mean).multiplyScalar(.7));
  mirrorCam.position.set(cam.position.x, -up, cam.position.z); v.set(0, 0, -1).applyQuaternion(cam.quaternion); v.y = -v.y; const t = v.clone().add(mirrorCam.position); mirrorCam.up.set(0, 1, 0).applyQuaternion(cam.quaternion); mirrorCam.up.y *= -1; mirrorCam.lookAt(t); mirrorCam.updateMatrixWorld(true); applyLens(mirrorCam, -1);
  U.uCam.value.copy(mirrorCam.position); U.uFlip.value = 1; if (selfFigure.obj) { selfFigure.obj.visible = (state === 'walk' || state === 'fall' && !me.under) && me.y < .3; const s = Math.sin(me.yaw), c = Math.cos(me.yaw); selfFigure.obj.position.set(me.x - s * 1.9, -1.85 * Math.max(0, Math.min(1, (me.pitch + .42) / .3)), me.z - c * 1.9); selfFigure.obj.rotation.y = me.yaw; }
  I.thin(mirrorCam.position, .55); renderer.setRenderTarget(mirror); renderer.clear(); renderer.render(scene, mirrorCam); if (selfFigure.obj) selfFigure.obj.visible = false; U.uFlip.value = 0; wu.uMirrorM.value.copy(flipM).multiply(mirrorCam.projectionMatrix).multiply(mirrorCam.matrixWorldInverse); water.visible = true;
  // what is behind the nearest doors
  pm.multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse); fr.setFromProjectionMatrix(pm); const seen = doors.map(d => { const l = v.copy(cam.position).applyMatrix4(d.inv); const b = new THREE.Sphere(new THREE.Vector3(d.x, d.y + d.h / 2, d.z), d.h * .62); return { d, z: l.z, r: b.center.distanceTo(cam.position), on: fr.intersectsSphere(b) }; }).filter(q => q.on && q.r < (lite ? 40 : 170) && (q.d.name === 'terrace' || q.z > 0)).sort((a, b) => a.r - b.r).slice(0, lite ? 1 : 2);
  doors.forEach(d => { const l = v.copy(cam.position).applyMatrix4(d.inv).z; d.side = l >= 0 ? 1 : -1; d.q.position.set(0, d.h / 2 + .05, -.09 * d.side).applyMatrix4(d.M); d.q.rotation.y = d.face * Math.PI / 180; d.q.updateMatrixWorld(); });
  seen.forEach(({ d }, i) => { const w = I.next(world, d.leads); I.shade(w); I.use(w); const s = d.side; eye.matrixAutoUpdate = false; eye.matrix.multiplyMatrices(d.T, cam.matrixWorld); eye.matrix.decompose(eye.position, eye.quaternion, eye.scale); eye.updateMatrixWorld(true); eye.matrixWorldInverse.copy(eye.matrixWorld).invert(); applyLens(eye);
    U.uClip.value.set(d.n.x * s, 0, d.n.z * s, (d.n.x * d.x + d.n.z * d.z) * s + .02); U.uCam.value.copy(eye.position); wu.uHasMirror.value = 0; doors.forEach(o => { o.q.visible = o !== d; o.u.uLive.value = 0; o.u.uFlat.value.copy(I.next(w, o.leads).mean).multiplyScalar(.7); });
    let x0 = 1, y0 = 1, x1 = 0, y1 = 0, near = false; for (const a of [-1, 1]) for (const b of [0, 1]) for (const c of [-.12, .12]) { const p = new THREE.Vector4(a * (d.w / 2 + .3), b * (d.h + .3), c, 1).applyMatrix4(d.M).applyMatrix4(pm); if (p.w < .1) { near = true; continue; } const X = p.x / p.w * .5 + .5, Y = p.y / p.w * .5 + .5; x0 = Math.min(x0, X); x1 = Math.max(x1, X); y0 = Math.min(y0, Y); y1 = Math.max(y1, Y); } if (near) x0 = y0 = 0, x1 = y1 = 1; const cl = q => Math.max(0, Math.min(1, q)); [x0, y0, x1, y1] = [x0, y0, x1, y1].map(cl);
    const V = views[i]; V.scissorTest = true; V.scissor.set(Math.floor(x0 * V.width) - 2, Math.floor(y0 * V.height) - 2, Math.ceil((x1 - x0) * V.width) + 4, Math.ceil((y1 - y0) * V.height) + 4); if (x1 > x0 && y1 > y0) { I.thin(eye.position); renderer.setRenderTarget(V); renderer.clear(); renderer.render(scene, eye); } d.view = V.texture; });
  U.uClip.value.set(0, 0, 0, -1); wu.uHasMirror.value = 1; I.use(world); doors.forEach(d => { d.q.visible = true; d.u.uLive.value = 0; d.u.uFlat.value.copy(I.next(world, d.leads).mean).multiplyScalar(.7); }); seen.forEach(({ d }) => { d.u.uLive.value = 1; d.u.uView.value = d.view; });
  wu.uMirror.value = mirror.texture; U.uCam.value.copy(cam.position); I.thin(cam.position); renderer.setRenderTarget(main); renderer.clear(); renderer.render(scene, cam);
  down.u.uT.value = main.texture; down.to(blA); for (let i = 0; i < 2; i++) { blur.u.uT.value = blA.texture; blur.u.uStep.value.set((1 + i) / blA.width, 0); blur.to(blB); blur.u.uT.value = blB.texture; blur.u.uStep.value.set(0, (1 + i) / blA.height); blur.to(blA); }
  lid.u.uT.value = blA.texture; lid.u.uWas.value = lidA.texture; lid.u.uK.value = eyeSnap ? 1 : 1 - Math.exp(-dt * 1.1); eyeSnap = false; lid.to(lidB); [lidA, lidB] = [lidB, lidA]; last.u.uEye.value = lidA.texture; last.u.uOpen.value = state === 'walk' ? Math.min(1, last.u.uOpen.value + dt * .5) : 0;
  last.u.uT.value = main.texture; last.u.uB.value = blA.texture; last.u.uGrain.value = world.grey ? .085 : .022; last.u.uLens.value.set(lens.x, lens.y, lens.sx, lens.sy); last.u.uRes.value.set(W, H); last.to(null);
}

const ease = x => x < 0 ? 0 : x > 1 ? 1 : x * x * x * (x * (x * 6 - 15) + 10), mixl = (a, b, k) => ({ x: a.x + (b.x - a.x) * k, y: a.y + (b.y - a.y) * k, sx: a.sx + (b.sx - a.sx) * k, sy: a.sy + (b.sy - a.sy) * k });
let prev = performance.now(), frames = -10; const fps = [];
function frame(now) {
  const dt = Math.min(.05, (now - prev) / 1000); const real = now - prev; prev = now; renderer.info.reset(); U.uTime.value += dt; last.u.uTime.value = U.uTime.value; const a = W / H;
  if (state === 'painting') { Object.assign(lens, paintingLens(a)); last.u.uFade.value = Math.min(1, last.u.uFade.value + dt); last.u.uPaintMix.value = 1; }
  if (state === 'still') { Object.assign(lens, paintingLens(a)); Object.assign(me, { x: 0, y: 0, z: 70, h: 2.9, yaw: 0, pitch: 0, step: 0 }); }
  if (state === 'open') { const t = (now - t0) / 1000; last.u.uPaintMix.value = calm ? 0 : 1 - ease(t / 4.6); const k = ease((t - 3.4) / 6); Object.assign(lens, mixl(paintingLens(a), walkingLens(a), k)); me.h = 2.9 + (1.68 - 2.9) * k; me.z = 70 - 27 * k; const b = Math.floor(me.step); me.step += k > 0 && k < 1 ? dt * 2.1 : 0; if (Math.floor(me.step) !== b) { me.vz = -2.2; foot(2.4); } if (k >= 1) { state = 'walk'; me.vz = -1; hint(matchMedia('(pointer: coarse)').matches ? 'Drag to look. Tap the water to walk on it.' : 'Drag to look. Click the water to walk on it, or use W A S D.', 9000); } }
  if (state === 'fall') fall(dt, a);
  if (state === 'walk') { Object.assign(lens, walkingLens(a)); move(dt); gaze(dt); if (!dragging) { me.yaw += yawV * .9; me.pitch = Math.max(-1.35, Math.min(1.25, me.pitch + pitchV * .9)); yawV *= Math.exp(-dt * 7); pitchV *= Math.exp(-dt * 7); } else { yawV *= .8; pitchV *= .8; } }
  props.forEach(p => p(dt, U.uTime.value, world)); ripples(dt); draw(dt);
  // slow machine: draw fewer points, not fewer frames
  fps.push(real); if (fps.length > 60) fps.shift(); if (++frames > 14) { const mid = fps.slice(-13).sort((a, b) => a - b)[6]; if (mid > 26 && (!lite || scale > .4)) { if (!lite) { lite = true; U.uLite.value = 1; } else scale = Math.max(.4, scale * .8); frames = 0; resize(); } }
}
const ears = sound(me, listeners); props.push(dt => ears.tick(dt)); $('sound').addEventListener('click', () => { const on = ears.toggle(); $('sound').textContent = on ? 'Sound on' : 'Sound off'; $('sound').setAttribute('aria-pressed', on); }); listeners.enter.push(() => { $('sound').hidden = false; });
try { boat = await loadFigures(I, me, selfFigure, drops); props.push((dt, t) => boat.tick(dt, t, state !== 'painting' && state !== 'still')); } catch (e) { console.warn('no boat today', e); }
worlds.forEach(w => { renderer.initTexture(w.sky); I.shade(w); }); await ears.ready; renderer.setAnimationLoop(frame);  // everything the walk will need, before anyone sets off
const start = () => { if (state !== 'painting') return; state = 'open'; t0 = performance.now(); $('enter').classList.add('gone'); $('enter').disabled = true; $('caption').classList.remove('on'); $('five').classList.remove('on'); setTimeout(() => document.body.classList.remove('intro'), 1700); canvas.focus(); listeners.enter.forEach(f => f()); };
$('enterText').textContent = 'Walk in'; $('enter').disabled = false; $('enter').addEventListener('click', start);
export { scene, I, U, me, props, listeners, renderer };
if (import.meta.env.DEV) window.isle = { me, worlds, I, U, go, lens, renderer, fps: () => 1000 / (fps.reduce((a, b) => a + b, 0) / fps.length), set(o) { state = o.state || 'walk'; if (state === 'walk') { last.u.uPaintMix.value = 0; last.u.uFade.value = 1; me.h = 1.68; eyeSnap = true; last.u.uOpen.value = 1; $('enter').classList.add('gone'); $('caption').classList.remove('on'); $('five').classList.remove('on'); } if (o.paint !== undefined) last.u.uPaintMix.value = o.paint; if (o.world !== undefined) { world = worlds[o.world]; I.shade(world); } Object.assign(me, { path: null, through: null, vx: 0, vz: 0 }, o.me || {}); if (o.me) me.y = walk.height(me.x, me.z); }, get state() { return state; }, get lite() { return lite; }, get scale() { return scale; }, get world() { return world.i; }, get boat() { const p = boat.where; return [p.x, p.z]; } };
