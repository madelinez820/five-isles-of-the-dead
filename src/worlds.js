import * as THREE from 'three';
import { LIGHT, rockVert, rockFrag, leafVert, leafFrag, depthLeafFrag, scrubVert, scrubFrag, skyVert, skyFrag } from './shaders.js';

// One island, five paintings. The order is the order the doors take you through.
export const YEARS = [
  { year: '1883', nth: 3, line: 'The third of five paintings. Now in Berlin, Germany', tint: [1.12, 1.15, 1.30], a: [.62, .36, .13], b: [.44, .45, .46], rock: [.30, .55, .5, 0], leaf: [.30, .29, .22], fog: .0006, scrub: [.75, .6, .45] },
  { year: '1884', nth: 4, line: 'The fourth of five paintings. It burned in the Second World War. Only a black-and-white photograph is left', tint: [.95, .93, .9], a: [.75, .72, .66], b: [.10, .10, .10], rock: [.4, .6, .7, 0], leaf: [.28, .28, .24], fog: .0009, scrub: [.6, .5, .4], grey: 1 },
  { year: '1886', nth: 5, line: 'The last of five paintings. Now in Leipzig, Germany', tint: [1.0, .90, .78], a: [.34, .13, .07], b: [.92, .86, .70], rock: [.95, .75, .8, 0], leaf: [.26, .27, .19], fog: .0006, scrub: [.95, .55, .3] },
  { year: '1880', nth: 1, line: 'The first of five paintings. Now in Basel, Switzerland', tint: [1.0, .66, .36], a: [.40, .16, .05], b: [.16, .10, .06], rock: [1.0, .5, .5, 0], leaf: [.28, .27, .18], fog: .0006, scrub: [.6, .42, .25] },
  { year: '1880', nth: 2, line: 'The second of five paintings. Now in New York', tint: [.92, .42, .24], a: [.34, .10, .04], b: [.12, .06, .04], rock: [.9, .5, .5, 0], leaf: [.26, .20, .14], fog: .0007, scrub: [.6, .3, .18] },
];
const base = import.meta.env.BASE_URL + 'isle/';
const bin = async (n, T) => new T(await (await fetch(base + n + '.bin')).arrayBuffer());
const json = async n => (await fetch(base + n + '.json')).json();
const img = src => new Promise((ok, no) => { const i = new Image(); i.onload = () => ok(i); i.onerror = no; i.src = base + src; });
export async function texture(src, { srgb = false, repeat = false, flip = true, mips = true } = {}) {
  const t = new THREE.Texture(await img(src)); t.flipY = flip; t.wrapS = repeat ? THREE.RepeatWrapping : THREE.ClampToEdgeWrapping; t.wrapT = repeat === 'x' ? THREE.ClampToEdgeWrapping : t.wrapS;
  t.generateMipmaps = mips; t.minFilter = mips ? THREE.LinearMipmapLinearFilter : THREE.LinearFilter; t.anisotropy = 8; if (srgb) t.colorSpace = THREE.SRGBColorSpace; t.needsUpdate = true; return t;
}
function stack(images, size) { // many scans, one texture
  const c = document.createElement('canvas'); c.width = c.height = size; const g = c.getContext('2d', { willReadFrequently: true }); const d = new Uint8Array(size * size * 4 * images.length);
  images.forEach((im, i) => { g.setTransform(1, 0, 0, -1, 0, size); g.drawImage(im, 0, 0, size, size); d.set(g.getImageData(0, 0, size, size).data, size * size * 4 * i); });
  const t = new THREE.DataArrayTexture(d, size, size, images.length); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter; t.generateMipmaps = true; t.anisotropy = 8; t.needsUpdate = true; return t;
}

export async function loadIsle(renderer, progress) {
  const isle = await json('isle'), skies = await json('skies'), plants = await json('plants'); let done = 0; const total = 42, tick = p => p.then(r => { progress(Math.min(1, ++done / total)); return r; });
  // ---- uniforms shared by everything; a world is a set of values for them
  const U = { uSh: { value: Array.from({ length: 9 }, () => new THREE.Vector3()) }, uSunDir: { value: new THREE.Vector3() }, uSunCol: { value: new THREE.Vector3() }, uFogCol: { value: new THREE.Vector3() }, uCam: { value: new THREE.Vector3() }, uShadowM: { value: new THREE.Matrix4() }, uShadow: { value: null }, uSky: { value: null },
    uGrey: { value: 0 }, uTime: { value: 0 }, uFlip: { value: 0 }, uFogK: { value: .001 }, uClip: { value: new THREE.Vector4(0, 0, 0, -1) }, uGlow: { value: [0, 1, 2].map(() => new THREE.Vector4()) }, uGlowCol: { value: [0, 1, 2].map(() => new THREE.Vector3()) },
    uTint: { value: new THREE.Vector3() }, uStainA: { value: new THREE.Vector3() }, uStainB: { value: new THREE.Vector3() }, uRock: { value: new THREE.Vector4() }, uLeaf: { value: new THREE.Vector3() }, uSway: { value: 1 }, uLite: { value: 0 }, uLs: { value: isle.lightScale } };
  const uScrub = { value: new THREE.Vector3() };
  const mat = (v, f, u = {}, o = {}) => new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, vertexShader: 'precision highp float;\n' + v, fragmentShader: f, uniforms: { ...U, ...u }, ...o });
  const scene = new THREE.Scene(); scene.matrixWorldAutoUpdate = true;

  // ---- rock and masonry
  const A = isle.files, T = { uint16: Uint16Array, int8: Int8Array, uint8: Uint8Array, uint32: Uint32Array, float32: Float32Array }, get = n => tick(bin(n, T[A[n][0]]));
  const [pos, nor, way, mix, la, lb, lc, tri] = await Promise.all(['pos', 'nor', 'way', 'mix', 'la', 'lb', 'lc', 'tri'].map(get));
  const names = ['rock0', 'rock1', 'rock2', 'stone', 'plaster', 'ground', 'path'];
  const [cols, nors] = await Promise.all([Promise.all(names.map(n => tick(img(n + '_c.webp')))), Promise.all(names.map(n => tick(img(n + '_n.webp'))))]);
  const rockMat = mat(rockVert, rockFrag, { uCol: { value: stack(cols, 2048) }, uNor: { value: stack(nors, 2048) }, uLo: { value: new THREE.Vector3(...isle.lo) }, uSize: { value: new THREE.Vector3(...isle.hi.map((h, i) => h - isle.lo[i])) } });
  const attr = { position: new THREE.BufferAttribute(pos, 4, true), aNor: new THREE.BufferAttribute(nor, 4, true), aWay: new THREE.BufferAttribute(way, 4, true), aMix: new THREE.BufferAttribute(mix, 4, true), aLa: new THREE.BufferAttribute(la, 4, true), aLb: new THREE.BufferAttribute(lb, 4, true), aLc: new THREE.BufferAttribute(lc, 4, true) };
  const index = new THREE.BufferAttribute(tri, 1), rocks = new THREE.Group(), CH = 24000 * 3;
  for (let s = 0; s < tri.length; s += CH) { // pieces, so what is behind you costs nothing
    const g = new THREE.BufferGeometry(); for (const k in attr) g.setAttribute(k, attr[k]); g.setIndex(index); const n = Math.min(CH, tri.length - s); g.setDrawRange(s, n); const b = new THREE.Box3(), p = new THREE.Vector3();
    for (let i = s; i < s + n; i += 3) { const v = tri[i] * 4; b.expandByPoint(p.set(pos[v], pos[v + 1], pos[v + 2]).divideScalar(65535).multiply(rockMat.uniforms.uSize.value).add(rockMat.uniforms.uLo.value)); }
    g.boundingSphere = b.getBoundingSphere(new THREE.Sphere()); g.boundingSphere.radius += 1; rocks.add(new THREE.Mesh(g, rockMat));
  }
  scene.add(rocks);

  // ---- cypresses
  const [leaf, leafL, leafT] = await Promise.all(['leaf', 'leaf_light', 'leaf_tree'].map(get)); const spray = await tick(texture('spray.png'));
  const leafMat = mat(leafVert, leafFrag, { uSpray: { value: spray } }, { side: THREE.DoubleSide, alphaToCoverage: true });
  const depthMat = mat(leafVert, depthLeafFrag, { uSpray: { value: spray } }, { side: THREE.DoubleSide, colorWrite: false });
  const crowns = new THREE.Group(), nTrees = isle.trees.length, by = Array.from({ length: nTrees }, () => []); leafT.forEach((t, i) => by[t].push(i));
  const inst = (g, ids, src, light) => { const a = new Float32Array(ids.length * 4), b = new Float32Array(ids.length * 4), A1 = new Int8Array(ids.length * 4), B1 = new Int8Array(ids.length * 4), C1 = new Int8Array(ids.length * 4);
    ids.forEach((id, k) => { for (let j = 0; j < 4; j++) { a[k * 4 + j] = src[id * 8 + j]; b[k * 4 + j] = src[id * 8 + 4 + j]; A1[k * 4 + j] = light[id * 12 + j]; B1[k * 4 + j] = light[id * 12 + 4 + j]; } C1[k * 4] = light[id * 12 + 8]; });
    g.setAttribute('aP', new THREE.InstancedBufferAttribute(a, 4)); g.setAttribute('aN', new THREE.InstancedBufferAttribute(b, 4)); g.setAttribute('aA', new THREE.InstancedBufferAttribute(A1, 4, true)); g.setAttribute('aB', new THREE.InstancedBufferAttribute(B1, 4, true)); g.setAttribute('aC', new THREE.InstancedBufferAttribute(C1, 4, true)); };
  const card = new THREE.PlaneGeometry(1, 1, 2, 3);
  isle.trees.forEach(([x, z, h, r, b], k) => { const g = new THREE.InstancedBufferGeometry(); g.setIndex(card.index); g.setAttribute('position', card.attributes.position); inst(g, by[k], leaf, leafL); g.instanceCount = by[k].length; g.boundingSphere = new THREE.Sphere(new THREE.Vector3(x, h / 2 + 1.5, z), h / 2 + 3); const m = new THREE.Mesh(g, leafMat); m.userData.all = by[k].length; crowns.add(m); });
  scene.add(crowns);
  // trunks, in the same rock shader's stone channel would look wrong: plain bark
  const trunkMat = mat(`in vec3 aL; out vec3 vW, vN; void main(){ vec4 w = modelMatrix * vec4(position, 1.); vW = w.xyz; vN = mat3(modelMatrix) * normal; gl_Position = projectionMatrix * viewMatrix * w; }`, LIGHT + `in vec3 vW, vN; out vec4 o; void main(){ cut(vW); vec3 n = normalize(vN); float a = atan(n.z, n.x); float b = fbm(vec3(a * 5., vW.y * .55, vW.x)); float rib = smoothstep(.3, .7, b); vec3 c = mix(vec3(.05, .036, .026), vec3(.22, .17, .13), rib); vec3 l = irradiance(n) * .28 + uSunCol * max(dot(n, uSunDir), 0.) * sunlit(vW, n, .003) + doorlight(vW, n); o = vec4(plate(air(c * l, vW)), 1.); }`);
  isle.trees.forEach(([x, z, h, r, b], k) => { const g = new THREE.CylinderGeometry(.10 * r, .17 * r, h * .5, 40, 12); const p = g.attributes.position; for (let i = 0; i < p.count; i++) { const y = p.getY(i), a = Math.atan2(p.getZ(i), p.getX(i)), f = 1 + .13 * Math.sin(a * 3 + k + y * .25) + .05 * Math.sin(a * 5 - y * .3) + .3 * (1 + .35 * Math.sin(a * 4 + k)) * Math.exp(-(y + h * .25) * 1.4); p.setX(i, p.getX(i) * f + Math.sin(y * .3 + k) * .1); p.setZ(i, p.getZ(i) * f); } g.computeVertexNormals(); const m = new THREE.Mesh(g, trunkMat); m.position.set(x, 1.4 + h * .25, z); scene.add(m); });

  // ---- scrub
  const scrub = new THREE.Group();
  await Promise.all(isle.scrub.map(async name => { const [q, l, t] = [await get('scrub_' + name), await get('scrub_' + name + '_light'), await tick(texture(name + '.webp', { flip: false, repeat: true }))]; const kinds = plants[name].kinds;
    const m = mat(scrubVert, scrubFrag, { uMap: { value: t }, uLeaf: name === 'grass_medium_02' || name === 'wild_rooibos_bush' ? uScrub : { value: new THREE.Vector3(.6, .62, .5) } }, { side: THREE.DoubleSide, alphaToCoverage: true });
    const shape = async f => { const v = await bin(f + '.v', Float32Array), n = await bin(f + '.f', Uint32Array), ib = new THREE.InterleavedBuffer(v, 8); return { position: new THREE.InterleavedBufferAttribute(ib, 3, 0), aNor: new THREE.InterleavedBufferAttribute(ib, 3, 3), aUv: new THREE.InterleavedBufferAttribute(ib, 2, 6), index: new THREE.BufferAttribute(n, 1) }; };
    await Promise.all(kinds.map(async (_, k) => { const shapes = await Promise.all([shape(`${name}_${k}`), shape(`${name}_${k}_far`)]);
      // planted in patches: a patch behind you costs nothing, a patch far away uses the lighter plant
      const patches = {}; for (let i = 0; i < q.length / 6; i++) if (q[i * 6 + 5] % kinds.length === k) (patches[[q[i * 6], q[i * 6 + 1], q[i * 6 + 2]].map(v => Math.floor(v / 14))] ||= []).push(i);
      for (const ids of Object.values(patches)) { const n = ids.length, P = new Float32Array(n * 4), R = new Float32Array(n * 2), a = new Int8Array(n * 4), b = new Int8Array(n * 4), c = new Int8Array(n * 4), box = new THREE.Box3();
        ids.forEach((id, j) => { for (let e = 0; e < 4; e++) { P[j * 4 + e] = q[id * 6 + e]; a[j * 4 + e] = l[id * 12 + e]; b[j * 4 + e] = l[id * 12 + 4 + e]; } R[j * 2] = q[id * 6 + 4]; c[j * 4] = l[id * 12 + 8]; box.expandByPoint(new THREE.Vector3(P[j * 4], P[j * 4 + 1], P[j * 4 + 2])); });
        const own = { aP: new THREE.InstancedBufferAttribute(P, 4), aR: new THREE.InstancedBufferAttribute(R, 2), aA: new THREE.InstancedBufferAttribute(a, 4, true), aB: new THREE.InstancedBufferAttribute(b, 4, true), aC: new THREE.InstancedBufferAttribute(c, 4, true) }, ball = box.getBoundingSphere(new THREE.Sphere()); ball.radius += 3;
        shapes.forEach(({ index, ...rest }, far) => { const g = new THREE.InstancedBufferGeometry(); for (const [key, v] of Object.entries({ ...rest, ...own })) g.setAttribute(key, v); g.setIndex(index); g.instanceCount = n; g.boundingSphere = ball; const mesh = new THREE.Mesh(g, m); mesh.userData.far = far; scrub.add(mesh); }); } })); }));
  scene.add(scrub);

  // ---- sky
  const tri3 = new THREE.BufferGeometry(); tri3.setAttribute('position', new THREE.BufferAttribute(new Float32Array([-1, -1, 0, 3, -1, 0, -1, 3, 0]), 3));
  const skyMat = mat(skyVert, skyFrag, { uInvPV: { value: new THREE.Matrix4() } }, { depthWrite: false, depthFunc: THREE.LessEqualDepth }); const dome = new THREE.Mesh(tri3, skyMat); dome.frustumCulled = false; dome.renderOrder = 10; scene.add(dome);
  dome.onBeforeRender = (_, __, cam) => { skyMat.uniforms.uInvPV.value.multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse).invert(); skyMat.uniformsNeedUpdate = true; };

  // ---- the five worlds: sky, light, and one shadow map each
  const sunCam = new THREE.OrthographicCamera(-62, 62, 62, -62, 1, 260); const worlds = [];
  for (let i = 0; i < YEARS.length; i++) { const Y = YEARS[i], K = skies[i]; const key = K.year; const skyT = await tick(texture(`sky_${key}.webp`, { repeat: 'x' })); const sun = new THREE.Vector3(...K.sun);
    sunCam.position.set(0, 12, -32).addScaledVector(sun, 130); sunCam.lookAt(0, 12, -32); sunCam.updateMatrixWorld(); sunCam.updateProjectionMatrix();
    const rt = new THREE.WebGLRenderTarget(4096, 4096, { depthTexture: new THREE.DepthTexture(4096, 4096, THREE.FloatType), generateMipmaps: false }); rt.depthTexture.minFilter = rt.depthTexture.magFilter = THREE.NearestFilter;
    worlds.push({ ...Y, i, sky: skyT, sh: K.sh.map(v => new THREE.Vector3(...v)), sun, sunCol: new THREE.Vector3(...K.sunCol).multiplyScalar(K.sunK), low: new THREE.Vector3(...K.low), mean: new THREE.Vector3(...K.mean), shadow: rt, shadowM: new THREE.Matrix4().multiplyMatrices(sunCam.projectionMatrix, sunCam.matrixWorldInverse), cam: sunCam.clone(), ready: false }); }
  function shade(w) { // shadows never move, so each world needs them drawn once
    if (w.ready) return; w.ready = true; thin(); dome.visible = false; const hold = crowns.children.map(m => m.material); crowns.children.forEach(m => m.material = depthMat); U.uSway.value = 0; const c = U.uClip.value.clone(), f = U.uFlip.value; U.uClip.value.set(0, 0, 0, -1); U.uFlip.value = 0; const hid = []; scene.traverse(o => { if (o.userData.noShadow && o.visible) { hid.push(o); o.visible = false; } });
    U.uShadow.value = null; w.cam.updateMatrixWorld(); renderer.setRenderTarget(w.shadow); renderer.clear(); renderer.render(scene, w.cam); renderer.setRenderTarget(null); crowns.children.forEach((m, k) => m.material = hold[k]); dome.visible = true; U.uSway.value = 1; U.uClip.value.copy(c); U.uFlip.value = f; hid.forEach(o => o.visible = true); }
  function thin(at, k = 1) { const lite = at && U.uLite.value; if (lite) k *= .6; // what is far away needs fewer leaves. No place given: everything in full
    crowns.children.forEach(c => { const d = at ? at.distanceTo(c.geometry.boundingSphere.center) - 6 : 0; c.geometry.instanceCount = Math.floor(c.userData.all * k * Math.max(.5, Math.min(1, 1.25 - d / 80))); });
    scrub.children.forEach(m => { const b = m.geometry.boundingSphere, far = at && at.distanceTo(b.center) - b.radius > 14 * k ? 1 : 0; m.visible = m.userData.far === far && !(lite && k < .5); }); }
  const next = (w, k) => worlds[(w.i + k) % worlds.length];
  function use(w) { for (let k = 0; k < 9; k++) U.uSh.value[k].copy(w.sh[k]); U.uSunDir.value.copy(w.sun); U.uSunCol.value.copy(w.sunCol); U.uFogCol.value.copy(w.low); U.uShadow.value = w.shadow.depthTexture; U.uShadowM.value.copy(w.shadowM); U.uSky.value = w.sky; U.uGrey.value = w.grey ? 1 : 0; U.uFogK.value = w.fog; U.uTint.value.set(...w.tint); U.uStainA.value.set(...w.a); U.uStainB.value.set(...w.b); U.uRock.value.set(...w.rock); U.uLeaf.value.set(...w.leaf); uScrub.value.set(...w.scrub);
    isle.doors.forEach((d, k) => { const n = next(w, d.leads), a = d.face * Math.PI / 180; U.uGlow.value[k].set(d.x + Math.sin(a) * .9, d.y + d.h * .5, d.z + Math.cos(a) * .9, d.w * d.h * .26); U.uGlowCol.value[k].copy(n.mean).multiplyScalar(1.6).addScaledVector(n.sunCol, .12); if (n.grey) { const g = U.uGlowCol.value[k]; g.setScalar((g.x + g.y + g.z) / 3); } }); }
  isle.doors.forEach((d, k) => d.leads = [1, 3, 2][k]);
  return { isle, scene, U, mat, worlds, use, shade, thin, next, crowns, scrub, rocks, dome, tri3, trunkMat };
}
