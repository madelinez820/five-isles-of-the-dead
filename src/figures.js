// The boat, its rower, the one in white. The one in white is also what the water shows when you look for yourself.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { figVert, figFrag } from './shaders.js';
export async function loadFigures(I, me, self, drops) {
  const L = new GLTFLoader(), base = import.meta.env.BASE_URL + 'figures/', load = n => L.loadAsync(base + n + '.glb').catch(() => L.loadAsync(base + n + '.glb')).catch(e => (console.warn('figure', n, e), { scene: new THREE.Group(), animations: [] })); const [fig, boat, rower] = await Promise.all(['figure', 'boat', 'rower'].map(load));
  const white = new THREE.DataTexture(new Uint8Array([255, 255, 255, 255]), 1, 1); white.needsUpdate = true;
  const TONE = { white_linen: 1.0, pall_linen: .74, garland: .7, worn_cloth: 3.4, skin: 2.3 };  // measured against his whites
  const dress = (root, lift) => root.traverse(o => { if (!o.isMesh) return; const m = o.material; if (m.map) m.map.anisotropy = 8; o.material = I.mat(figVert, figFrag, { uMap: { value: m.map || white }, uTone: { value: new THREE.Color().setScalar(TONE[m.name] || 1) }, uCloth: { value: lift }, uNorm: { value: m.normalMap || white }, uBump: { value: m.normalMap ? 1 : 0 }, uOcc: { value: m.aoMap || white }, uGhost: { value: 0 }, uFoot: { value: 0 } }, { side: THREE.DoubleSide, vertexColors: !!o.geometry.attributes.color }); o.frustumCulled = false; o.userData.noShadow = true; });
  dress(fig.scene, 1); dress(boat.scene, 0); dress(rower.scene, .3);
  const g = new THREE.Group(), stand = fig.scene.clone(true); g.add(boat.scene, rower.scene, stand); I.scene.add(g); const at = boat.scene.getObjectByName('stand'), seat = boat.scene.getObjectByName('seat'); stand.position.set(0, .026, -.2); if (at) at.getWorldPosition(stand.position); 
  const mirror = fig.scene.clone(true); mirror.visible = false; I.scene.add(mirror); self.obj = mirror; mirror.traverse(o => { o.frustumCulled = false; if (o.isMesh) { const m = o.material; o.material = m.clone(); Object.assign(o.material.uniforms, m.uniforms, { uGhost: { value: 1 }, uFoot: { get value() { return Math.max(0, mirror.position.y); } } }); } });  // your own hem comes apart in the water
  const mix = new THREE.AnimationMixer(rower.scene), row = rower.animations[0] && mix.clipAction(rower.animations[0]); row?.play(); const LOOP = rower.animations[0]?.duration || 5;
  // from where he painted it to the foot of the steps
  const A = [-5.9, 23.4], B = [-4.2, -28.2]; let s = 0, turn = 0, clock = 0; const len = Math.hypot(B[0] - A[0], B[1] - A[1]), way = Math.atan2(B[0] - A[0], B[1] - A[1]);
  return { reset(k = 0) { s = k; }, get where() { return g.position; }, tick(dt, t, moving) {
    const left = len - s, v = moving ? .52 * Math.min(1, left / 6) : 0; const pull = .55 + .9 * Math.max(0, Math.sin((clock / LOOP) * Math.PI * 2)); s = Math.min(len, s + v * pull * dt); if (left > .3) { mix.update(dt * (moving ? 1 : .0)); clock += moving ? dt : 0; }
    const k = s / len; g.position.set(A[0] + (B[0] - A[0]) * k, Math.sin(t * .9) * .014, A[1] + (B[1] - A[1]) * k); g.rotation.set(Math.sin(t * .8) * .008, way, Math.sin(t * .63 + 1) * .016, 'YXZ');
    // come close and it turns, slowly, to look at you. There is nothing under the cloth to look with
    const dx = me.x - g.position.x, dz = me.z - g.position.z, d = Math.hypot(dx, dz); let want = d < 7 ? Math.atan2(dx, dz) - way : 0; want = Math.atan2(Math.sin(want), Math.cos(want)); turn += (want - turn) * (1 - Math.exp(-dt * .7)); stand.rotation.y = turn;
    if (left > .5 && moving && Math.random() < dt * 3) { const c = Math.cos(way), q = Math.sin(way); for (const e of [-1, 1]) drops.push([g.position.x + c * .7 * e - q * 1.2, g.position.z - q * .7 * e - c * 1.2, 4, -.012]); }
  } };
}
