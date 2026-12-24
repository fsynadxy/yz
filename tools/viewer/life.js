// 银星 - everything that moves: clips, spring bones, expressions, blinking, speech, gaze, skeleton display.
import * as THREE from 'three';
const V = () => new THREE.Vector3(), Q = () => new THREE.Quaternion(), yup = (x, y, z) => new THREE.Vector3(x, z, -y), rand = (a, b) => a + Math.random() * (b - a), ease = (v, to, k) => v + (to - v) * k;

// ------------------------------------------------------------------ spring bones: the same steps as scripts/yx_spring.py
export class Springs {
  constructor(T, bones) {
    this.bone = bones; this.D = {}; this.list = []; this.t = 0; this.rest = 0; const has = {};
    for (const [n, r] of Object.entries(T.rest)) if (bones[n]) this.D[n] = {b: bones[n], h: yup(...r.slice(0, 3)), e: yup(...r.slice(3)), q0: bones[n].getWorldQuaternion(Q()), R: Q(), o: V()};
    for (const [k, p, n, stiff, drag, g, rad, cols, wind, lim] of T.chains) for (let i = 0; i < n; i++) {
      const d = this.D[`${k}_${i + 1}`]; if (!d) continue; const dir = d.e.clone().sub(d.h), s = Object.assign(d, {par: this.D[i ? `${k}_${i}` : p], stiff, drag, g, rad, kinds: cols.split(' '), wind: wind * (1 + i) / 4, cos: Math.cos(lim * Math.PI / 180), sin: Math.sin(lim * Math.PI / 180), len: dir.length(), dir: dir.clone().normalize(), cur: d.e.clone(), prev: d.e.clone(), ph: d.h.x * 4 - d.h.z * 3, spring: true});
      s.qi = s.par.q0.clone().invert(); this.list.push(s); has[`${k}_${i + 1}`] = 1;
    }
    this.names = has; this.body = Object.values(this.D).filter(d => !d.spring);
    this.caps = T.caps.map(([b, a, e, r, kind]) => { const d = this.D[b], at = q => Array.isArray(q) ? yup(...q) : d.h.clone().lerp(d.e, q); return {d, a0: at(a), b0: at(e), a: V(), b: V(), r, kind}; });
    for (const s of this.list) s.cap = this.caps.filter(c => s.kinds.includes(c.kind)).map(c => ({c, r: Math.min(c.r + s.rad, .985 * s.e.distanceTo(Springs.near(s.e, c.a0, c.b0, V())))}));
  }
  static near(p, a, b, out) { const x = b.x - a.x, y = b.y - a.y, z = b.z - a.z, u = Math.min(1, Math.max(0, ((p.x - a.x) * x + (p.y - a.y) * y + (p.z - a.z) * z) / (x * x + y * y + z * z))); return out.set(a.x + x * u, a.y + y * u, a.z + z * u); }
  pull() { for (const d of this.body) { d.b.matrixWorld.decompose(_a, _q, _s); d.R.copy(_q).multiply(_r.copy(d.q0).invert()); d.o.copy(_a).sub(_b.copy(d.h).applyQuaternion(d.R)); } for (const c of this.caps) { c.a.copy(c.a0).applyQuaternion(c.d.R).add(c.d.o); c.b.copy(c.b0).applyQuaternion(c.d.R).add(c.d.o); } }
  step(wind) {
    this.t += 1 / 60; const t = this.t * 2 * Math.PI;
    for (const s of this.list) {
      const p = s.par; _h.copy(s.h).applyQuaternion(p.R).add(p.o); _own.copy(s.dir).applyQuaternion(p.R); _goal.copy(_own).multiplyScalar(1 - s.g).addScaledVector(s.dir, s.g).normalize();
      const a = Math.sin(.25 * t + s.ph) * .00055 * s.wind * wind, b = Math.sin(.6 * t + 1.7 * s.ph) * .00055 * s.wind * wind; _x.copy(s.cur).addScaledVector(_a.copy(s.cur).sub(s.prev), 1 - s.drag).addScaledVector(_a.copy(_h).addScaledVector(_goal, s.len).sub(s.cur), s.stiff);
      _x.x += .55 * a + .45 * b; _x.z -= .5 * a + .25 * b; _x.y += .05 * b; _x.sub(_h).setLength(s.len).add(_h);
      for (const {c, r} of s.cap) { Springs.near(_x, c.a, c.b, _b); const d = _x.distanceTo(_b); if (d < r) { _x.sub(_b).multiplyScalar(r / Math.max(d, 1e-6)).add(_b); _x.sub(_h).setLength(s.len).add(_h); } }
      _n.copy(_x).sub(_h).normalize(); const k = _own.dot(_n); if (k < s.cos) { _a.copy(_n).addScaledVector(_own, -k).normalize(); _n.copy(_own).multiplyScalar(s.cos).addScaledVector(_a, s.sin); _x.copy(_h).addScaledVector(_n, s.len); }
      s.prev.copy(s.cur); s.cur.copy(_x); s.R.setFromUnitVectors(_own, _n).multiply(p.R); s.o.copy(_h).sub(_a.copy(s.h).applyQuaternion(s.R));
    }
  }
  push() { for (const s of this.list) { const p = s.par; s.b.quaternion.copy(p.R).multiply(p.q0).invert().multiply(_q.copy(s.R).multiply(s.q0)); } }
  reset() { for (const s of this.list) { const p = s.par; s.R.copy(p.R); s.o.copy(p.o); s.cur.copy(s.e).applyQuaternion(s.R).add(s.o); s.prev.copy(s.cur); } }
  update(dt, wind = 1) { this.pull(); this.rest = Math.min(this.rest + dt, 5 / 60); while (this.rest >= 1 / 60) { this.step(wind); this.rest -= 1 / 60; } this.push(); }
}
const _a = V(), _b = V(), _s = V(), _h = V(), _x = V(), _n = V(), _own = V(), _goal = V(), _q = Q(), _r = Q();

// ------------------------------------------------------------------ expressions
export const MOODS = [['', '自然'], ['happy', '微笑'], ['joy', '开心'], ['relaxed', '放松'], ['sad', '难过'], ['angry', '生气'], ['surprised', '惊讶']], ACTS = [['待机', '待机'], ['挥手', '挥手'], ['行礼', '行礼'], ['说话', '说话'], ['', '静止']];
const LID = {happy: .80, joy: 0, relaxed: .56, sad: .78, angry: .70, surprised: 1.12}, MOUTH = {joy: .30, surprised: .45}, VOWELS = ['aa', 'ih', 'ou', 'ee', 'oh'];           // what is left for blinking and speech on top of a mood

export class Life {
  constructor(gltf, table, faces) {
    this.root = gltf.scene; this.faces = faces; this.bones = {}; gltf.scene.updateMatrixWorld(true); gltf.scene.traverse(o => { if (o.isBone) this.bones[o.name] = o; }); this.springs = new Springs(table, this.bones); this.q0 = Object.fromEntries(Object.entries(this.bones).map(([k, b]) => [k, b.quaternion.clone()]));
    this.mixer = new THREE.AnimationMixer(gltf.scene); this.act = {}; for (const c of gltf.animations) { c.tracks = c.tracks.filter(t => !this.springs.names[t.name.split('.')[0]]); this.act[c.name] = this.mixer.clipAction(c); } for (const k of ['挥手', '行礼']) if (this.act[k]) { this.act[k].setLoop(THREE.LoopOnce); this.act[k].clampWhenFinished = true; }
    this.mixer.addEventListener('finished', e => { if (e.action === this.now) this.play('待机'); }); this.now = null; this.name = ''; this.on = {blink: true, gaze: true, sway: true}; this.w = {}; this.mood = ''; this.power = 1; this.next = 1.6; this.bt = -1; this.v = {k: 'aa', w: 0, t: 0}; this.look = [0, 0]; this.onchange = () => {};
    const p = this.springs.D; this.axes = {}; for (const k of ['neck', 'head', 'leftEye', 'rightEye']) { const b = this.bones[k]; this.axes[k] = {b, base: b.quaternion.clone(), pi: b.parent.getWorldQuaternion(Q()).invert(), q0: p[k].q0}; }
  }
  play(k) {
    const a = k ? this.act[k] : null, b = this.now; this.name = k; this.now = a;
    if (a && a !== b) { a.reset(); a.enabled = true; a.setEffectiveWeight(1).play(); if (b) a.crossFadeFrom(b, .45, false); else a.fadeIn(.45); } else if (a) { a.reset().play(); } else if (b) b.fadeOut(.35);
    this.onchange();
  }
  rot(k, yaw, pitch, add) { const x = this.axes[k]; _e.set(pitch, yaw, 0, 'YXZ'); _r.copy(x.pi).multiply(_q.setFromEuler(_e)).multiply(x.q0); if (add) x.b.quaternion.copy(_r.multiply(_q.copy(this.q0[k]).invert()).multiply(x.b.quaternion)); else x.b.quaternion.copy(_r); }          // turn in model axes on top of the clip
  update(dt, camera) {
    for (const k of ['neck', 'head']) { const x = this.axes[k]; x.b.quaternion.copy(x.base); }
    this.mixer.update(dt); for (const k of ['neck', 'head']) this.axes[k].base.copy(this.axes[k].b.quaternion); const talk = this.name === '说话', f = {};
    // gaze: eyes first, the head follows a little
    _a.copy(camera.position).sub(_b.set(0, 1.545, .04)); let yaw = Math.atan2(_a.x, _a.z), pitch = Math.atan2(_a.y, Math.hypot(_a.x, _a.z)); const see = this.on.gaze && Math.abs(yaw) < 1.45 && this.name !== '行礼'; if (!see) yaw = pitch = 0; const k = 1 - Math.exp(-5 * dt), c = (v, m) => Math.max(-m, Math.min(m, v));
    this.look[0] = ease(this.look[0], yaw, k); this.look[1] = ease(this.look[1], pitch, k); const [y, p] = this.look; this.rot('neck', c(y * .20, .16), 0, true); this.rot('head', c(y * .28, .24), -c(p * .30, .12), true); for (const e of ['leftEye', 'rightEye']) this.rot(e, c(y * .52, .13), -c(p * .55, .07));
    // mood
    for (const [m] of MOODS) if (m) { this.w[m] = ease(this.w[m] || 0, m === this.mood ? this.power : 0, 1 - Math.exp(-9 * dt)); f[m] = this.w[m] < .003 ? 0 : this.w[m]; }
    let lid = 1, open = 1; for (const m in LID) lid += (LID[m] - 1) * (f[m] || 0); for (const m in MOUTH) open += (MOUTH[m] - 1) * (f[m] || 0);
    // blinking: 70 ms down, 40 ms shut, 130 ms up
    if (this.on.blink) { this.next -= dt; if (this.next < 0 && this.bt < 0) { this.bt = 0; this.next = Math.random() < .15 ? .28 : rand(2.2, 5.5); } } if (this.bt >= 0) { this.bt += dt; const b = this.bt; f.blink = lid * (b < .07 ? b / .07 : b < .11 ? 1 : Math.max(0, 1 - (b - .11) / .13)); if (b > .24) this.bt = -1; } else f.blink = 0;
    // speech: syllables of 90 - 190 ms with short pauses
    const v = this.v; v.t -= dt; if (v.t < 0) { v.gap = !v.gap && Math.random() < .16; v.k = VOWELS[Math.random() * 5 | 0]; v.to = v.gap ? 0 : rand(.45, .95); v.t = v.gap ? rand(.15, .45) : rand(.09, .19); } for (const m of VOWELS) { this.w[m] = ease(this.w[m] || 0, talk && m === v.k ? v.to * open : 0, 1 - Math.exp(-22 * dt)); f[m] = this.w[m] < .003 ? 0 : this.w[m]; }
    for (const m of this.faces) for (const n in f) { const i = m.morphTargetDictionary[n]; if (i !== undefined) m.morphTargetInfluences[i] = f[n]; }
    this.root.updateMatrixWorld(true); if (this.on.sway) this.springs.update(dt); else { this.springs.pull(); this.springs.reset(); this.springs.push(); } this.draw();
  }
  // ---- skeleton
  skeleton(scene) {
    const kind = n => /^(hair|acc)_/.test(n) ? '#7d6bd6' : this.springs.names[n] ? '#2f9a8f' : /Thumb|Index|Middle|Ring|Little/.test(n) ? '#d08a2e' : '#d0466e', D = Object.entries(this.springs.D).filter(([n]) => !/Eye$/.test(n)); this.sk = D.map(d => d[1]); const g = new THREE.BufferGeometry(), C = new Float32Array(D.length * 6), j = new THREE.BufferGeometry(), J = new Float32Array(D.length * 3), c = new THREE.Color();
    D.forEach(([n], i) => { c.set(kind(n)).toArray(C, i * 6); c.toArray(C, i * 6 + 3); c.toArray(J, i * 3); }); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(D.length * 6), 3)); g.setAttribute('color', new THREE.BufferAttribute(C, 3)); j.setAttribute('position', new THREE.BufferAttribute(new Float32Array(D.length * 3), 3)); j.setAttribute('color', new THREE.BufferAttribute(J, 3));
    const o = {vertexColors: true, depthTest: false, transparent: true, toneMapped: false}; this.lines = new THREE.LineSegments(g, new THREE.LineBasicMaterial(o)); this.dots = new THREE.Points(j, new THREE.PointsMaterial({...o, size: 5 * Math.min(devicePixelRatio, 2), sizeAttenuation: false})); for (const q of [this.lines, this.dots]) { q.renderOrder = 9; q.frustumCulled = false; q.visible = false; scene.add(q); }
  }
  draw() {
    if (!this.lines || !this.lines.visible) return; const A = this.lines.geometry.attributes.position, B = this.dots.geometry.attributes.position;
    this.sk.forEach((d, i) => { _a.copy(d.h).applyQuaternion(d.R).add(d.o); _b.copy(d.e).applyQuaternion(d.R).add(d.o); A.setXYZ(i * 2, _a.x, _a.y, _a.z); A.setXYZ(i * 2 + 1, _b.x, _b.y, _b.z); B.setXYZ(i, _a.x, _a.y, _a.z); }); A.needsUpdate = B.needsUpdate = true;
  }
}
const _e = new THREE.Euler();
