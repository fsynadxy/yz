// 银星 - everything that moves: clips, physics, expressions, blinking, speech, gaze, skeleton display.
import * as THREE from 'three';
import {Physics} from './physics.js';
const V = () => new THREE.Vector3(), Q = () => new THREE.Quaternion(), yup = (x, y, z) => new THREE.Vector3(x, z, -y), rand = (a, b) => a + Math.random() * (b - a), ease = (v, to, k) => v + (to - v) * k;

// ------------------------------------------------------------------ physics (physics.js, z up) on the bones of the scene (y up)
export class Sim {
  constructor(T, bones) {
    const P = this.phys = new Physics(T), q0 = this.q0 = {}, rest = T.rest; this.names = {}; for (const n of P.names) this.names[n] = 1; for (const n in rest) q0[n] = bones[n].getWorldQuaternion(Q());
    this.body = P.body.map(n => ({b: bones[n], i0: q0[n].clone().invert(), h: yup(...rest[n].slice(0, 3))})); this.list = P.names.map((n, i) => { const g = P.par[i], p = g < 0 ? P.body[P.anc[i]] : P.names[g]; return {b: bones[n], g, a: P.anc[i], pre: q0[p].clone().invert(), post: q0[n].clone()}; });
    this.dir = [2.2, .9, 0]; this.puff = 9; this.level = .25; this.pull(); P.reset(); this.push();
  }
  pull() { const P = this.phys; this.body.forEach((d, i) => { d.b.matrixWorld.decompose(_a, _q, _s); _q.multiply(d.i0); _a.sub(_b.copy(d.h).applyQuaternion(_q)); P.set(i, _q.x, -_q.z, _q.y, _q.w, _a.x, -_a.z, _a.y); }); }
  push() {                                                                       // local = rest(parent)^-1 * parent^-1 * bone * rest(bone)
    const P = this.phys, O = P.qo, B = P.qB; for (let i = 0; i < this.list.length; i++) { const d = this.list[i], e = 4 * i, S = d.g < 0 ? B : O, k = 4 * (d.g < 0 ? d.a : d.g); _r.set(-S[k], -S[k + 2], S[k + 1], S[k + 3]); _q.set(O[e], O[e + 2], -O[e + 1], O[e + 3]); d.b.quaternion.copy(d.pre).multiply(_r).multiply(_q).multiply(d.post); }
  }
  gust() { const a = Math.random() < .5 ? 1 : -1; this.dir[0] = a * rand(2.4, 3.4); this.dir[1] = rand(.4, 1.6); this.dir[2] = rand(0, .7); this.puff = 0; }
  update(dt) {
    const P = this.phys, w = this.level, k = Math.max(0, w - .25) / .75, t = this.puff += dt, e = t < 2.4 ? Math.sin(Math.min(t / .5, 1) * Math.PI / 2) * (t < .9 ? 1 : Math.max(0, 1 - (t - .9) / 1.5)) * (.8 + .2 * Math.sin(t * 9)) : 0; P.windk = w < .25 ? 4 * w : 1 + 5 * k;
    P.gust[0] = 3.6 * k + e * this.dir[0]; P.gust[1] = 1.5 * k + e * this.dir[1]; P.gust[2] = e * this.dir[2]; this.pull(); P.update(dt); this.push();
  }
  still() { this.pull(); this.phys.reset(); this.push(); }
  // ---- pulling with mouse or finger: the nearest particle on the screen that is not hidden by the body
  pick(x, y, camera, w, h, reach) {
    const P = this.phys; let best = reach, hit = -1; _b.copy(camera.position); eye[0] = _b.x; eye[1] = -_b.z; eye[2] = _b.y;
    for (let i = 0; i < P.n; i++) {
      if (P.bare && P.bare[i]) continue; const j = 3 * i; _a.set(P.x[j], P.x[j + 2], -P.x[j + 1]).project(camera); if (_a.z > 1) continue; const d = Math.hypot((_a.x * .5 + .5) * w - x, (.5 - _a.y * .5) * h - y); if (d >= best) continue; let free = true;
      for (let c = 0; c < P.m && free; c++) { const q = P.kind[c]; if (q === 'train' || q === 'sleeve' || q === 'fore') continue; P.near(eye, 0, P.x, j, P.cA, 3 * P.ca[c], P.cA, 3 * P.cb[c]); if (P.c[0] < .985 && P.c[2] < .55 * P.pr[P.ca[c]]) free = false; } if (free) { best = d; hit = i; }
    }
    return hit;
  }
  grab(i, camera) { const P = this.phys; P.grab = i; if (i >= 0) { P.goal.set(P.x.subarray(3 * i, 3 * i + 3)); this.at = _a.set(P.x[3 * i], P.x[3 * i + 2], -P.x[3 * i + 1]).clone(); this.nz = camera.getWorldDirection(V()); } }
  drag(x, y, camera, w, h) { const P = this.phys; if (P.grab < 0) return; _a.set(x / w * 2 - 1, 1 - y / h * 2, .5).unproject(camera).sub(camera.position).normalize(); const t = _b.copy(this.at).sub(camera.position).dot(this.nz) / _a.dot(this.nz); _a.multiplyScalar(t).add(camera.position); P.goal[0] = _a.x; P.goal[1] = -_a.z; P.goal[2] = Math.max(_a.y, .02); }
}
const _a = V(), _b = V(), _s = V(), _q = Q(), _r = Q(), eye = new Float64Array(3);

// ------------------------------------------------------------------ expressions
export const MOODS = [['', '自然'], ['happy', '微笑'], ['joy', '开心'], ['relaxed', '放松'], ['sad', '难过'], ['angry', '生气'], ['surprised', '惊讶']], ACTS = [['待机', '待机'], ['挥手', '挥手'], ['行礼', '行礼'], ['说话', '说话'], ['转身', '转身'], ['', '静止']];
const LID = {happy: .80, joy: 0, relaxed: .56, sad: .78, angry: .70, surprised: 1.12}, MOUTH = {joy: .30, surprised: .45}, VOWELS = ['aa', 'ih', 'ou', 'ee', 'oh'];           // what is left for blinking and speech on top of a mood

export class Life {
  constructor(gltf, table, faces) {
    this.root = gltf.scene; this.faces = faces; this.bones = {}; gltf.scene.updateMatrixWorld(true); gltf.scene.traverse(o => { if (o.isBone) this.bones[o.name] = o; }); this.sim = new Sim(table, this.bones); this.q0 = Object.fromEntries(Object.entries(this.bones).map(([k, b]) => [k, b.quaternion.clone()]));
    this.mixer = new THREE.AnimationMixer(gltf.scene); this.act = {}; for (const c of gltf.animations) { c.tracks = c.tracks.filter(t => !this.sim.names[t.name.split('.')[0]]); this.act[c.name] = this.mixer.clipAction(c); } for (const k of ['挥手', '行礼', '转身']) if (this.act[k]) { this.act[k].setLoop(THREE.LoopOnce); this.act[k].clampWhenFinished = true; }
    this.mixer.addEventListener('finished', e => { if (e.action === this.now) this.play('待机'); }); this.now = null; this.name = ''; this.on = {blink: true, gaze: true, sway: true}; this.w = {}; this.mood = ''; this.power = 1; this.next = 1.6; this.bt = -1; this.v = {k: 'aa', w: 0, t: 0}; this.look = [0, 0]; this.onchange = () => {};
    const p = this.sim.q0; this.axes = {}; for (const k of ['neck', 'head', 'leftEye', 'rightEye']) { const b = this.bones[k]; this.axes[k] = {b, base: b.quaternion.clone(), pi: b.parent.getWorldQuaternion(Q()).invert(), q0: p[k]}; }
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
    _a.copy(camera.position).sub(_b.set(0, 1.545, .04)); let yaw = Math.atan2(_a.x, _a.z), pitch = Math.atan2(_a.y, Math.hypot(_a.x, _a.z)); const see = this.on.gaze && Math.abs(yaw) < 1.45 && this.name !== '行礼' && this.name !== '转身'; if (!see) yaw = pitch = 0; const k = 1 - Math.exp(-5 * dt), c = (v, m) => Math.max(-m, Math.min(m, v));
    this.look[0] = ease(this.look[0], yaw, k); this.look[1] = ease(this.look[1], pitch, k); const [y, p] = this.look; this.rot('neck', c(y * .20, .16), 0, true); this.rot('head', c(y * .28, .24), -c(p * .30, .12), true); for (const e of ['leftEye', 'rightEye']) this.rot(e, c(y * .52, .13), -c(p * .55, .07));
    // mood
    for (const [m] of MOODS) if (m) { this.w[m] = ease(this.w[m] || 0, m === this.mood ? this.power : 0, 1 - Math.exp(-9 * dt)); f[m] = this.w[m] < .003 ? 0 : this.w[m]; }
    let lid = 1, open = 1; for (const m in LID) lid += (LID[m] - 1) * (f[m] || 0); for (const m in MOUTH) open += (MOUTH[m] - 1) * (f[m] || 0);
    // blinking: 70 ms down, 40 ms shut, 130 ms up
    if (this.on.blink) { this.next -= dt; if (this.next < 0 && this.bt < 0) { this.bt = 0; this.next = Math.random() < .15 ? .28 : rand(2.2, 5.5); } } if (this.bt >= 0) { this.bt += dt; const b = this.bt; f.blink = lid * (b < .07 ? b / .07 : b < .11 ? 1 : Math.max(0, 1 - (b - .11) / .13)); if (b > .24) this.bt = -1; } else f.blink = 0;
    // speech: syllables of 90 - 190 ms with short pauses
    const v = this.v; v.t -= dt; if (v.t < 0) { v.gap = !v.gap && Math.random() < .16; v.k = VOWELS[Math.random() * 5 | 0]; v.to = v.gap ? 0 : rand(.45, .95); v.t = v.gap ? rand(.15, .45) : rand(.09, .19); } for (const m of VOWELS) { this.w[m] = ease(this.w[m] || 0, talk && m === v.k ? v.to * open : 0, 1 - Math.exp(-22 * dt)); f[m] = this.w[m] < .003 ? 0 : this.w[m]; }
    for (const m of this.faces) for (const n in f) { const i = m.morphTargetDictionary[n]; if (i !== undefined) m.morphTargetInfluences[i] = f[n]; }
    this.root.updateMatrixWorld(true); if (this.on.sway) this.sim.update(dt); else this.sim.still(); this.draw();
  }
  // ---- skeleton and colliders
  skeleton(scene, rest) {
    const kind = n => /^(hair|acc)_/.test(n) ? '#7d6bd6' : this.sim.names[n] ? '#2f9a8f' : /Thumb|Index|Middle|Ring|Little/.test(n) ? '#d08a2e' : '#d0466e', D = Object.keys(rest).filter(n => !/Eye$/.test(n)); this.sk = D.map(n => { const r = rest[n]; return {b: this.bones[n], l: Math.hypot(r[3] - r[0], r[4] - r[1], r[5] - r[2])}; }); const g = new THREE.BufferGeometry(), C = new Float32Array(D.length * 6), j = new THREE.BufferGeometry(), J = new Float32Array(D.length * 3), c = new THREE.Color();
    D.forEach((n, i) => { c.set(kind(n)).toArray(C, i * 6); c.toArray(C, i * 6 + 3); c.toArray(J, i * 3); }); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(D.length * 6), 3)); g.setAttribute('color', new THREE.BufferAttribute(C, 3)); j.setAttribute('position', new THREE.BufferAttribute(new Float32Array(D.length * 3), 3)); j.setAttribute('color', new THREE.BufferAttribute(J, 3));
    const o = {vertexColors: true, depthTest: false, transparent: true, toneMapped: false}; this.lines = new THREE.LineSegments(g, new THREE.LineBasicMaterial(o)); this.dots = new THREE.Points(j, new THREE.PointsMaterial({...o, size: 4 * Math.min(devicePixelRatio, 2), sizeAttenuation: false}));
    const P = this.sim.phys, u = new THREE.InstancedBufferGeometry(), t = new THREE.CylinderGeometry(1, 1, 1, 14, 1, true); u.index = t.index; u.setAttribute('position', t.attributes.position); u.instanceCount = P.m; for (const k of ['A', 'B']) u.setAttribute(k, new THREE.InstancedBufferAttribute(new Float32Array(4 * P.m), 4));          // tapered capsules, drawn as open tubes
    this.shell = new THREE.Mesh(u, new THREE.ShaderMaterial({transparent: true, depthWrite: false, side: THREE.DoubleSide, vertexShader: 'attribute vec4 A, B; varying float e; void main(){ vec3 d = B.xyz - A.xyz; float l = max(length(d), 1e-5); d /= l; vec3 s = normalize(cross(d, abs(d.y) < .9 ? vec3(0., 1., 0.) : vec3(1., 0., 0.))), t = cross(d, s); float k = position.y + .5; vec3 n = s * position.x + t * position.z; vec4 p = viewMatrix * vec4(mix(A.xyz, B.xyz, k) + n * mix(A.w, B.w, k), 1.); e = abs(normalize((viewMatrix * vec4(n, 0.)).xyz).z); gl_Position = projectionMatrix * p; }',
      fragmentShader: 'varying float e; void main(){ gl_FragColor = vec4(.16, .60, .72, mix(.55, .10, e)); }'}));
    for (const q of [this.lines, this.dots, this.shell]) { q.renderOrder = q === this.shell ? 8 : 9; q.frustumCulled = false; q.visible = false; scene.add(q); }
  }
  show(v) { for (const q of [this.lines, this.dots, this.shell]) q.visible = v; }
  draw() {
    if (!this.lines || !this.lines.visible) return; this.root.updateMatrixWorld(true); const A = this.lines.geometry.attributes.position, B = this.dots.geometry.attributes.position;
    this.sk.forEach((d, i) => { _a.setFromMatrixPosition(d.b.matrixWorld); _b.set(0, d.l, 0).applyMatrix4(d.b.matrixWorld); A.setXYZ(i * 2, _a.x, _a.y, _a.z); A.setXYZ(i * 2 + 1, _b.x, _b.y, _b.z); B.setXYZ(i, _a.x, _a.y, _a.z); }); A.needsUpdate = B.needsUpdate = true;
    const P = this.sim.phys, g = this.shell.geometry.attributes; for (let c = 0; c < P.m; c++) for (const [k, i] of [['A', P.ca[c]], ['B', P.cb[c]]]) g[k].setXYZW(c, P.cA[3 * i], P.cA[3 * i + 2], -P.cA[3 * i + 1], P.pr[i]); g.A.needsUpdate = g.B.needsUpdate = true;
  }
}
const _e = new THREE.Euler();
