// Rachmaninoff wrote his Isle of the Dead after seeing this painting as a black-and-white print.
// So in the lost world, which survives only as a black-and-white photograph, the music thins to an old record.
export function sound(me, listeners) {
  const ext = document.createElement('audio').canPlayType('audio/ogg; codecs=vorbis') ? 'ogg' : 'm4a', base = import.meta.env.BASE_URL + 'sound/'; let C, out, open, old, wind, sea, crackle, on = true; const buf = {}, D = new OfflineAudioContext(2, 1, 48000);  // decodes before the click, so the first step is not a stutter
  const get = async n => { if (!buf[n]) buf[n] = D.decodeAudioData(await (await fetch(`${base}${n}.${ext}`)).arrayBuffer()); return buf[n]; };
  const gain = (v, to) => { const g = C.createGain(); g.gain.value = v; g.connect(to); return g; };
  const loop = async (n, to) => { const s = C.createBufferSource(); s.buffer = await get(n); s.loop = true; s.connect(to); s.start(); };
  const shot = async (n, v, rate = 1, pan = 0) => { if (!C || !on) return; const s = C.createBufferSource(), p = C.createStereoPanner(); s.buffer = await get(n); s.playbackRate.value = rate; p.pan.value = pan; s.connect(p); p.connect(gain(v, out)); s.start(); };
  async function start() {
    if (C) return; C = new AudioContext(); C.resume(); out = gain(on ? 1 : 0, C.destination); const music = gain(0, out); open = gain(1, music); old = gain(0, music);
    const hp = C.createBiquadFilter(), lp = C.createBiquadFilter(), src = gain(1, open); hp.type = 'highpass'; hp.frequency.value = 420; hp.Q.value = 1.2; lp.type = 'lowpass'; lp.frequency.value = 2300; lp.Q.value = 1.6; src.connect(hp); hp.connect(lp); lp.connect(old);
    wind = gain(0, out); sea = gain(0, out); crackle = gain(0, out);
    const n = C.sampleRate * 7, b = C.createBuffer(1, n, C.sampleRate), d = b.getChannelData(0); for (let i = 0; i < 150; i++) { const at = Math.random() * (n - 400) | 0, a = Math.random() ** 4 * .5 + .02, l = 6 + Math.random() * 40; for (let k = 0; k < l * 4; k++) d[at + k] += (Math.random() * 2 - 1) * a * Math.exp(-k / l); } for (let i = 0; i < n; i++) d[i] += (Math.random() * 2 - 1) * .004; const c = C.createBufferSource(); c.buffer = b; c.loop = true; c.connect(crackle); c.start();
    music.gain.linearRampToValueAtTime(0, C.currentTime); music.gain.linearRampToValueAtTime(.85, C.currentTime + 5); loop('isle', src); loop('sea', sea); loop('wind', wind);
  }
  const ease = (g, v, t = 1.2) => g && g.gain.setTargetAtTime(v, C.currentTime, t);
  listeners.enter.push(start); let side = 1, was = -1;
  listeners.step.push((wet, sp) => { side = -side; const k = wet ? 6 : 4; let i; do i = 1 + Math.random() * k | 0; while (i === was); was = i; shot((wet ? 'step' : 'stone') + i, wet ? .55 : .4, .92 + Math.random() * .16, side * .18); });
  listeners.world.push((w, how) => { if (!C) return; ease(old, w.grey ? 1.5 : 0, .5); ease(open, w.grey ? 0 : 1, .5); ease(crackle, w.grey ? .5 : 0, .4); if (how) shot(how === 'water' ? 'step1' : 'knock', how === 'water' ? 1 : .34, how === 'water' ? .45 : 1); });
  let t = 0; const names = ['isle', 'sea', 'wind', 'knock', ...[1, 2, 3, 4, 5, 6].map(i => 'step' + i), ...[1, 2, 3, 4].map(i => 'stone' + i)]; return { ready: Promise.all(names.map(get)).catch(e => console.warn('sound', e)), tick(dt) { if (!C || (t += dt) < .25) return; t = 0; const inside = me.z < -34 ? 1 : 0; ease(sea, inside ? .5 : 1.3); ease(wind, .35 + Math.min(1.4, me.y * .13)); }, toggle() { on = !on; if (C) ease(out, on ? 1 : 0, .08); return on; } };
}
