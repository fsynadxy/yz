// 角色在地图里的驱动：读入压好的最新实时版，动作用文件里的待机、挥手、行礼、转身；走、跑、跳在动作之上现场算。
// mover.js 决定她在哪里、多快；gait.js 决定脚和身体该在哪里；这里把它们装到骨骼上（两段式反向动力学），再交给物理（sim.js）带动头发、布料和坠饰。
import * as THREE from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {MeshoptDecoder} from '../node_modules/meshoptimizer/meshopt_decoder_reference.js';                    // plain JavaScript: some pages do not allow WebAssembly
import {Sim} from './sim.js';
import {Mover} from './mover.js';
import * as G from './gait.js';

const {clamp, mix, ramp} = G, V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), Q = () => new THREE.Quaternion(), ease = (a, b, k) => a + (b - a) * k, X = V(1, 0, 0), Y = V(0, 1, 0), Z = V(0, 0, 1);
const _a = V(), _b = V(), _c = V(), _d = V(), _h = V(), _k = V(), _n = V(), _s = V(), _q = Q(), _r = Q(), _p = Q(), _u = Q(), _w = Q(), _e = new THREE.Euler();
const MATCAP = {Gold: 'Gold', GoldBorder: 'Gold', Silver: 'Silver', BlackSteel: 'Black', Patent: 'Black', Pearl: 'Pearl', Crystal: 'Crystal'}, ONCE = ['挥手', '行礼', '转身'];

export async function loadHero({glb, physics, balls}) {
  const raw = Uint8Array.from(atob(glb), c => c.charCodeAt(0)), old = window.createImageBitmap; window.createImageBitmap = undefined;                                                // textures through <img>: works where a page may not fetch() blob addresses
  try { const g = await new Promise((ok, no) => new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).parse(raw.buffer, '', ok, no)); return new Hero(g, physics, balls); } finally { window.createImageBitmap = old; }
}
export class Hero {
  constructor(g, table, balls) {
    this.root = new THREE.Group(); this.root.name = '银星'; this.model = g.scene; this.root.add(g.scene); this.faces = []; const tl = new THREE.TextureLoader(), ball = {}; for (const k in balls) ball[k] = Object.assign(tl.load(balls[k]), {colorSpace: THREE.SRGBColorSpace});
    g.scene.traverse(o => {
      if (!o.isMesh) return; o.frustumCulled = false; const n = o.material.name.replace('YXR_', ''), m = o.material; if (MATCAP[n]) o.material = new THREE.MeshMatcapMaterial({matcap: ball[MATCAP[n]], side: m.side, vertexColors: true, color: n === 'GoldBorder' ? '#fbf1e2' : '#ffffff'}); if (m.map) m.map.anisotropy = 4; if (/Lash/.test(n)) { m.depthWrite = false; o.renderOrder = 2; } if (o.morphTargetDictionary) this.faces.push(o);
      let q = o; while (q && !/^Yinxing_/.test(q.name)) q = q.parent; if (q && /Train/.test(q.name) && n === 'Lining') this.tuck(o);
    });
    this.bones = {}; g.scene.updateMatrixWorld(true); g.scene.traverse(o => { if (o.isBone) this.bones[o.name] = o; }); const B = this.bones, at = b => b.getWorldPosition(V()), wq = b => b.getWorldQuaternion(Q()); this.sim = new Sim(table, B);
    this.mixer = new THREE.AnimationMixer(g.scene); this.act = {}; for (const c of g.animations) this.act[c.name] = Object.assign(this.mixer.clipAction(c), {w: 0, w0: 0}); for (const k of ONCE) if (this.act[k]) { this.act[k].setLoop(THREE.LoopOnce); this.act[k].clampWhenFinished = true; } this.mixer.addEventListener('finished', e => { if (e.action === this.now) this.play('待机', .5); });
    this.legs = ['left', 'right'].map((s, i) => { const u = B[s + 'UpperLeg'], l = B[s + 'LowerLeg'], f = B[s + 'Foot'], t = B[s + 'Toes'], H = at(u), K = at(l), A = at(f); return {u, l, f, t, uq: wq(u), lq: wq(l), fq: wq(f), tq: wq(t), L1: H.distanceTo(K), L2: K.distanceTo(A), d1: K.clone().sub(H).normalize(), d2: A.clone().sub(K).normalize(), ank: A, off: i * .5, side: i ? -1 : 1, from: 0, land: 0, high: 0, level: 0, was: false, up: false, ox: 0, oz: 0, oy: 0, psi: 0, gx: 0, gz: 0, gyaw: 0, plan: {}, air: {}, p: V(), q: Q(), tw: Q(), pole: V()}; });
    // whatever is added on top of a clip is taken off again before the next frame: the mixer only writes values which change
    this.base = {}; for (const k of ['hips', 'spine', 'chest', 'upperChest', 'neck', 'head', ...['left', 'right'].flatMap(s => ['UpperArm', 'LowerArm', 'Hand', 'UpperLeg', 'LowerLeg', 'Foot', 'Toes'].map(n => s + n))]) this.base[k] = B[k].quaternion.clone(); this.hip = B.hips.position.clone(); this.hq = wq(B.hips).invert(); this.spin = this.rate = this.over = 0; this.eyes = ['leftEye', 'rightEye'].map(k => ({b: B[k], pi: B[k].parent.getWorldQuaternion(Q()).invert(), q0: wq(B[k])}));
    this.mover = new Mover({heightAt: () => 0, nav: {slide: (a, b, c, d) => [c, d]}}); this.pos = this.root.position; this.w = 0; this.fly = 0; this.sink = 0; this.low = 0; this.go = false; this.first = this.legs[0]; this.lean = 0; this.roll = 0; this.bt = -1; this.next = 1.5; this.look = [0, 0]; this.wt = this.wt2 = this.bow = this.led = this.wing = 0; this.beat = 0; this.fade = null; this.trunk = {}; this.lift = 0; this.name = this.due = ''; this.play('待机');
  }
  /** the outer wall of the lining of the train lies 3 cm deeper than drawn, so a squeezed fold never lets it through the cloth in front (same as in tools/viewer) */
  tuck(o) {
    const g = o.geometry, n = g.attributes.normal, p = new Float32Array(n.count), v = V(); o.updateWorldMatrix(true, false); for (let i = 0; i < n.count; i++) { o.getVertexPosition(i, v); p[i] = v.x * n.getX(i) + v.z * n.getZ(i) > 0 ? .03 : 0; } g.setAttribute('push', new THREE.BufferAttribute(p, 1));
    o.material.onBeforeCompile = s => { s.vertexShader = 'attribute float push;\n' + s.vertexShader.replace('#include <project_vertex>', '#include <project_vertex>\n{ vec4 q = projectionMatrix * (mvPosition + vec4(normalize(mvPosition.xyz) * push, 0.)); gl_Position.z = q.z / q.w * gl_Position.w; }'); }; o.material.customProgramCacheKey = () => 'tuck';
  }
  /** changes over to a clip with weights that start and end softly: a linear cross-fade would jerk the head at both ends */
  play(k, fade = .35) { const a = this.act[k], b = this.now; if (!a || a === b && (k === '待机' || a.time < a.getClip().duration - .2)) return; for (const n in this.act) { const c = this.act[n]; c.w0 = c.w; } if (!(a.w > 0) || k !== '待机') { a.reset(); if (a === b) a.w0 = 0; } a.enabled = true; a.play(); this.now = a; this.name = k; this.fade = b ? {t: 0, d: fade} : null; if (!b) this.weigh(1); }
  /** a gesture asked for while she is on her way: she stops first */
  gesture(k) { this.mover.follow(null); this.mover.drive(0, 0); this.due = k; }
  weigh(k) { let rest = 0; for (const n in this.act) { const c = this.act[n]; if (c !== this.now) { c.w = c.w0 * (1 - k); rest += c.w; if (!c.w && c.isRunning()) c.stop(); } } this.now.w = 1 - rest; for (const n in this.act) this.act[n].setEffectiveWeight(this.act[n].w); }
  get yaw() { return this.mover.yaw; } get speed() { return this.mover.speed; } get path() { return this.mover.path; }
  place(x, z, yaw, world) { this.world = world; this.mover.place(x, z, yaw, world); this.fresh = true; this.spin = this.rate = this.over = this.wt = this.wt2 = this.bow = this.led = this.wing = this.w = this.fly = this.sink = this.low = this.lean = this.roll = 0; this.go = false; this.due = ''; for (const l of this.legs) { l.level = l.ox = l.oz = l.oy = 0; l.was = l.up = false; l.from = l.land = l.high = this.mover.y; } this.pos.set(x, this.mover.y, z); }
  follow(path, run) { this.mover.follow(path, run); } drive(x, z, run) { this.mover.drive(x, z, run); } jump() { this.mover.jump(); }
  /** extra turn round an axis of the character, on top of the pose */
  bend(b, axis, angle) { if (Math.abs(angle) < 1e-5) return; b.parent.getWorldQuaternion(_p); _q.setFromAxisAngle(axis, angle); b.quaternion.premultiply(_r.copy(_p).invert().multiply(_q).multiply(_p)); b.updateMatrixWorld(true); }

  update(dt, world, camera) {
    dt = clamp(dt, 0, .1); this.world = world; const m = this.mover, B = this.bones; m.world = world; if (this.due) { if (m.wish || m.path) this.due = ''; else if (!m.moving) { this.play(this.due); this.due = ''; } }
    // a gesture gives way as soon as she moves. In the middle of 转身 she goes on from the direction she faces: the mover takes the turn over and the fading clip loses it
    if (m.moving && ONCE.includes(this.name)) { if (this.name === '转身') { m.yaw += this.spin; m.omega = this.rate; this.over = .45; } this.play('待机', .32); } m.update(dt);
    // ---- pose, in the space of the character
    this.root.position.set(0, 0, 0); this.root.rotation.set(0, 0, 0); this.model.position.y = 0; for (const k in this.base) B[k].quaternion.copy(this.base[k]); B.hips.position.copy(this.hip); if (this.fade) { const f = this.fade; f.t += dt; this.weigh(G.sm(f.t / f.d)); if (f.t >= f.d) this.fade = null; } this.mixer.update(dt); for (const k in this.base) this.base[k].copy(B[k].quaternion); this.hip.copy(B.hips.position); this.root.updateMatrixWorld(true);
    if (this.name === '转身' || this.over > 0) { _a.set(0, 0, 1).applyQuaternion(B.hips.getWorldQuaternion(_q).multiply(this.hq)); const y = Math.atan2(_a.x, _a.z), d = y - this.spin; if (dt > 0) this.rate = Math.atan2(Math.sin(d), Math.cos(d)) / dt; this.spin = y; if (this.over > 0) { this.bend(B.hips, Y, -y * G.sm(this.over * 10)); this.over -= dt; } } else this.spin = this.rate = 0;
    this.move(dt, world); this.gaze(dt, camera); this.face(dt);
    // ---- into the world, then hair and cloth
    this.root.position.set(m.x, m.y + this.lift, m.z); this.root.rotation.y = m.yaw; this.root.updateMatrixWorld(true); const S = this.sim, e = .34, h = (x, z) => world.heightAt(x, z, true), w = world.wind.at(m.x, m.z, _wind); S.ride = CALM * (m.y + this.sink); S.floor(m.x, m.z, m.ground, clamp((h(m.x + e, m.z) - h(m.x - e, m.z)) / (2 * e), -.5, .5), clamp((h(m.x, m.z + e) - h(m.x, m.z - e)) / (2 * e), -.5, .5)); S.wind(w.x, w.y, w.z);
    if (this.fresh) { S.still(); this.fresh = false; } else S.update(dt); this.root.updateMatrixWorld(true);
  }
  /** legs, trunk and arms for walking, running, jumping and landing */
  move(dt, world) {
    const m = this.mover, B = this.bones, air = m.state === 'air', crouch = m.state === 'crouch', v = m.pace, r = m.run, k = (a, t) => 1 - Math.exp(-(a) * t), run = m.leap;
    const go = !air && v > .07; if (go && !this.go && this.w < .05) { m.phase = Math.random() < .5 ? .64 : .14; for (const l of this.legs) l.was = l.up = false; } if (!go && this.go) { const [a, b] = this.legs, far = l => (l.was ? 0 : 1) + Math.hypot(l.p.x - l.ank.x, l.p.z - l.ank.z); this.first = far(a) > far(b) ? a : b; } this.go = go;          // which foot steps back first when she stops: the one in the air, or the one further away
    this.w = go ? ease(this.w, 1, k(9, dt)) : Math.max(0, this.w - dt / (air ? .12 : .46)); this.fly = ease(this.fly, air ? 1 : 0, k(air ? 26 : 15, dt)); if (this.fly < .002) this.fly = 0; const w = this.w * (1 - this.fly), f = this.fly, wing = this.wing = ease(this.wing, f, k(12, dt));          // wing: the arms open a moment after take-off and fold after the landing
    this.wt = ease(this.wt, go ? 1 : 0, k(air ? 9 : 12, dt)); this.wt2 = ease(this.wt2, this.wt, k(14, dt)); const u = this.wt2; if (u < .05) this.beat = m.phase; else { const step = air ? 0 : v / G.stride(v, r, m.turn).length * dt, d = m.phase - this.beat - step; this.beat += step + (d - Math.round(d)) * k(7, dt); } const T = G.trunk(this.beat, v, r, this.trunk);          // trunk and arms come and go more slowly than the feet and keep an even beat when the feet have to hurry
    const soft = m.state === 'land' ? G.cushion(m.t, m.hit * mix(1, .62, run)) : 0; this.sink = crouch ? G.squat(m.t, run) : air ? ease(this.sink, 0, k(5, dt)) : m.state === 'land' ? soft : ease(this.sink, 0, k(12, dt));
    // speeding up leans her forward, braking backwards, a bend leans her inwards
    this.lean = ease(this.lean, clamp(Math.atan(m.pull / 9.81) * .50, -.17, .24) * (air ? .3 : 1), k(9, dt)); this.roll = ease(this.roll, clamp(-Math.atan(m.speed * m.omega / 9.81) * .62, -.24, .24), k(8, dt)); const squat = this.bow = ease(this.bow, -Math.min(this.sink, 0) / .175, k(16, dt)), up = clamp(m.vy / G.JUMP.speed, -1, 1), reach = air ? ramp(.17, .015, m.fall) : 1, lean = u * (T.lean + m.rise * (m.rise > 0 ? .26 : .12)) + this.lean + .30 * squat + wing * mix(.03, .12, run);
    // the feet of the clip, before the hips move
    for (const l of this.legs) { l.f.getWorldPosition(l.p); l.u.getWorldPosition(_h); l.l.getWorldPosition(_k); l.f.getWorldQuaternion(l.q); l.t.getWorldQuaternion(l.tw); _a.copy(l.p).sub(_h).normalize(); l.pole.copy(_k).sub(_h); l.pole.addScaledVector(_a, -l.pole.dot(_a)); l.free = 0; }          // pole: which way the knee points in the clip
    B.hips.position.y += w * T.y + this.sink; B.hips.position.x += w * T.x; B.hips.updateMatrixWorld(true);
    // ---- where the feet go: clip, gait and flight, one after the other. H: height at a place in the space of the character
    const cy = Math.cos(m.yaw), sy = Math.sin(m.yaw), wx = (x, z) => m.x + x * cy + z * sy, wz = (x, z) => m.z - x * sy + z * cy, W = (x, z) => { const h = world.heightAt(x, z); return Math.abs(h - m.y) > .60 ? m.y : h; }, H = (x, z) => W(wx(x, z), wz(x, z)), TOE = G.FOOT.toeZ, S = G.stride(v, r, m.turn, m.rise); let need = 0, near = 2, slip = 0;
    /** room for a whole foot around a spot for the ball of the foot: how far to move it along the way until toes, ball and heel are on one tread. Going down it keeps clear of the edge behind it, so the heel is past the edge in time */
    const seat = (x, z) => { const back = H(x, z) < H(x, z - .42) - .05 ? .20 : .14; let best = 0, score = 9; for (let i = 0; i < 13; i++) { const s = (i % 2 ? -1 : 1) * Math.ceil(i / 2) * .035, a = H(x, z + s), b = H(x, z + s + .09), c = H(x, z + s - back), e = Math.abs(a - b) + Math.abs(a - c); if (e < score - .015) { score = e; best = s; if (e < .02) break; } } return best; };
    for (const l of this.legs) {
      let t = (m.phase + l.off) % 1; if (l.up && t < S.S && t > S.S * .4) t = S.S + 1e-4;          // a foot that has left the ground does not come back before its swing is over
      const g = G.foot(t, v, r, l.plan, m.turn, m.rise); l.level = ease(l.level, air ? 0 : H(l.p.x, l.p.z) - m.y, k(14, dt)); l.psi = 0;
      let lw = w; if (!go && w > 0 && !f) lw = G.sm(l === this.first ? w * 2 - 1 : w * 2); if (!air) l.p.y += l.level * (1 - lw);                                 // standing on a stair: each foot on its own tread
      if (lw) {
        const x0 = l.ank.x * mix(.60, .45, r), ball = l.ank.z + g.dz - g.roll + TOE; let ox, oz, psi, gy;
        if (g.down) {                                                            // a planted foot stays where it was put down, however she speeds up, brakes or turns
          if (!l.was) { if (!l.up) { l.gx = wx(x0, ball); l.gz = wz(x0, ball); } l.gyaw = m.yaw; l.from = W(l.gx, l.gz); } const dx = l.gx - m.x, dz = l.gz - m.z; ox = dx * cy - dz * sy - x0; oz = dx * sy + dz * cy - ball; if (g.k < near) { near = g.k; slip = oz; } const d = Math.hypot(ox, oz), far = .30; if (d > far) { ox *= far / d; oz *= far / d; l.gx = wx(x0 + ox, ball + oz); l.gz = wz(x0 + ox, ball + oz); }
          psi = clamp(Math.atan2(Math.sin(l.gyaw - m.yaw), Math.cos(l.gyaw - m.yaw)), -.7, .7); l.ox = ox; l.oz = oz; l.oy = psi; l.land = l.high = l.from; gy = l.from; l.up = false;
        } else {                                                                 // a swinging foot lets go of the old place and flies to the next one, which is chosen in the world while there is time
          // where the body will be when the foot lands, on a curve if she is turning
          const q = 1 - G.sm(g.k * 1.5), time = (1 - t) * S.length / Math.max(v, .3), da = clamp(m.omega * time, -1.3, 1.3), way = m.speed * time, bent = Math.abs(da) > .02, fx = bent ? (1 - Math.cos(da)) / da * way : 0, fz = bent ? Math.sin(da) / da * way : way, zl = l.ank.z + S.centre + S.a + TOE, px = x0 * Math.cos(da) + zl * Math.sin(da) + fx, pz = zl * Math.cos(da) - x0 * Math.sin(da) + fz;
          if (g.k < .74) { const z = pz + seat(px, pz), a = l.up ? k(g.k < .25 ? 60 : 24, dt) : 1; l.gx = ease(l.gx, wx(px, z), a); l.gz = ease(l.gz, wz(px, z), a); }
          const dx = l.gx - m.x, dz = l.gz - m.z, ex = clamp(dx * cy - dz * sy - px, -.14, .14), ez = clamp(dx * sy + dz * cy - pz, -.26, .26), sh = G.sm((g.k - .15) / .75), z = ball + l.oz * q + ez * sh; l.gx = wx(px + ex, pz + ez); l.gz = wz(px + ex, pz + ez); l.up = true;
          ox = l.ox * q + ex * sh; oz = z - ball; psi = l.oy * q; l.land = ease(l.land, W(l.gx, l.gz), k(26, dt));
          const over = Math.max(H(x0 + ox, z), H(x0 + ox, z + .10), H(x0 + ox, z + .24 * (1 - g.k)), H(x0 + ox, z - .13)); l.high = ease(l.high, over, k(over > l.high ? 46 : 18, dt)); gy = Math.max(mix(l.from, l.land, G.sm(g.k * 1.1)), mix(l.high, l.land, G.sm((g.k - .82) / .18)) - Math.max(0, g.dy - G.need(g.pitch) - .015));
          // the hips get ready for a foot that lands lower than they stand: they sink during the swing, not at the moment it touches down
          if (!air && g.k > .2) { l.u.getWorldPosition(_h); const L = (l.L1 + l.L2) * .993, a = l.ank.z + S.centre + S.a - _h.z, drop = world.heightAt(wx(fx, fz), wz(fx, fz), true) - l.land; need = Math.max(need, (_h.y + drop - l.ank.y - G.need(-.10) - Math.sqrt(L * L - a * a)) * G.sm((g.k - .2) / .7)); }
        }
        l.was = g.down; l.psi = psi * lw; _b.set(x0 + ox - Math.sin(psi) * (TOE - g.roll), l.ank.y + g.dy + clamp(gy - m.y, -.55, .55), ball + oz - Math.cos(psi) * (TOE - g.roll));          // the ball of the foot is the pivot, the ankle rolls over it in the direction of the foot
        const step = go ? 0 : Math.min(.05, .3 * Math.hypot(_b.x - l.p.x, _b.z - l.p.z)) * Math.sin(Math.PI * lw); l.p.lerp(_b, lw); if (step) l.p.y = Math.max(l.p.y, l.ank.y + l.level * (1 - lw)) + step; _w.setFromAxisAngle(Y, psi); l.q.slerp(_u.copy(_w).multiply(_q.setFromAxisAngle(X, g.pitch)).multiply(l.fq), lw); l.tw.slerp(_u.copy(_w).multiply(_q.setFromAxisAngle(X, g.toe)).multiply(l.tq), lw); l.free = g.free * lw;
      } else { l.was = l.up = false; l.ox = l.oz = l.oy = 0; l.from = l.land = l.high = m.y; }
      if (f) { const a = G.flight(up, reach, run, l.side * (run > .3 ? m.lead : 1), l.air); _b.set(l.ank.x * mix(1, .7, run), l.ank.y + a.dy, l.ank.z + a.dz); l.p.lerp(_b, f); l.q.slerp(_q.setFromAxisAngle(X, a.pitch).multiply(l.fq), f); l.tw.slerp(_q.setFromAxisAngle(X, a.toe).multiply(l.tq), f); if (air) l.was = l.up = false;
        _w.copy(l.fq).invert().premultiply(l.q); const low = l.p.y + Math.min(_a.set(0, -G.FOOT.ankle, G.FOOT.toeZ).applyQuaternion(_w).y, _b.set(0, -G.FOOT.ankle, -G.FOOT.heelZ).applyQuaternion(_w).y) - H(l.p.x, l.p.z) + m.y; if (low < 0) l.p.y -= Math.max(low, -.05); }          // toes push off the ground, not through it
      // a foot on the ground which the leg cannot reach pulls the hips down a little
      if (!air) { l.u.getWorldPosition(_h); const L = (l.L1 + l.L2) * .993, dx = l.p.x - _h.x, dz = l.p.z - _h.z, flat = L * L - dx * dx - dz * dz; if (g.down || lw < .5) need = Math.max(need, _h.y - l.p.y - Math.sqrt(Math.max(flat, .04))); }
    }
    this.low = ease(this.low, clamp(need, 0, .20), k(need > this.low ? 45 : 4.5, dt)); if (this.low > .0004) { B.hips.position.y -= this.low; B.hips.updateMatrixWorld(true); }
    // the foot on the ground sets the time of the step: while she brakes or speeds up the cycle keeps to the place where it really stands, so it lifts off instead of being dragged along
    if (go && near < 1) { const step = v / S.length * dt; m.phase = (m.phase + clamp(-slip * S.S / (2 * S.a) * k(18, dt), -.6 * step, 1.5 * step + .012)) % 1; }
    // ---- trunk and arms
    this.bend(B.hips, Y, u * T.yaw); this.bend(B.hips, Z, u * T.roll + this.roll * .45); this.bend(B.hips, X, lean * .42); this.bend(B.spine, X, lean * .33); this.bend(B.spine, Z, -u * T.roll + this.roll * .35); this.bend(B.chest, X, lean * .25); this.bend(B.chest, Y, u * (T.twist - T.yaw)); this.bend(B.neck, X, -lean * .34); this.bend(B.head, X, -lean * .34); this.bend(B.head, Z, -this.roll * .4); this.bend(B.neck, Y, -u * T.twist * .55);
    const g = wing, swing = g * ramp(-.2, .9, up), wide = g * mix(.62, .42, run) * mix(.75, 1, 1 - Math.abs(up)); for (const [s, i] of [['left', 1], ['right', -1]]) { const lead = i === m.lead ? 1 : -1; this.bend(B[s + 'UpperArm'], X, u * (T.armBase + i * T.arm) + .42 * squat * (crouch ? 1 : .25) + g * mix(-.18 - .38 * swing / Math.max(g, .01), lead * .42 - .10, run)); this.bend(B[s + 'UpperArm'], Z, i * (u * T.out + wide + .10 * squat)); this.bend(B[s + 'LowerArm'], X, -(u * (T.elbow - i * T.elbowSwing * Math.sign(T.arm || 1) * Math.min(1, Math.abs(T.arm) * 2)) + .35 * squat + g * mix(.30, .62, run))); this.bend(B[s + 'LowerArm'], Y, -i * (u * T.cross + g * .12)); }
    // ---- legs
    for (const l of this.legs) this.reach(l);
  }
  /** two bones from the hip to a target for the ankle. The knee keeps the direction of the clip while the leg is straight and points forward when it bends */
  reach(l) {
    l.u.getWorldPosition(_h); _b.copy(l.p).sub(_h); const L = l.L1 + l.L2, d = clamp(_b.length(), .16, L * .9985); _b.normalize(); const flex = 1 - d / L, kp = ramp(.004, .09, flex); _c.copy(l.pole); if (_c.lengthSq() < 1e-8) _c.set(0, 0, 1); _c.normalize().lerp(_d.set(-l.side * .16 + l.psi * .5, 0, 1), kp); _c.addScaledVector(_b, -_c.dot(_b)).normalize();
    const cosA = clamp((l.L1 ** 2 + d * d - l.L2 ** 2) / (2 * l.L1 * d), -1, 1), sinA = Math.sqrt(1 - cosA * cosA); _n.copy(_b).multiplyScalar(cosA).addScaledVector(_c, sinA); _k.copy(_h).addScaledVector(_n, l.L1); _s.copy(_h).addScaledVector(_b, d).sub(_k).normalize();
    const put = (b, q) => { b.parent.getWorldQuaternion(_p); b.quaternion.copy(_p.invert().multiply(q)); b.updateMatrixWorld(true); }; this.aim(l.u, l.l, _n, put); this.aim(l.l, l.f, _s, put); if (l.free) { _u.setFromUnitVectors(l.d2, _s).multiply(_w.setFromAxisAngle(X, .42)).multiply(l.fq); l.q.slerp(_u, l.free); l.tw.slerp(_u.copy(l.q).multiply(_w.copy(l.fq).invert()).multiply(l.tq), l.free); } put(l.f, l.q); put(l.t, l.tw);
  }
  /** turns a bone so that its end points along a direction, without twisting it */
  aim(b, end, dir, put) { b.getWorldPosition(_a); end.getWorldPosition(_d); _d.sub(_a).normalize(); _u.setFromUnitVectors(_d, dir).multiply(b.getWorldQuaternion(_w)); put(b, _u); }
  gaze(dt, camera) {
    const m = this.mover; camera.getWorldPosition(_a); const dx = _a.x - m.x, dz = _a.z - m.z, c = Math.cos(m.yaw), s = Math.sin(m.yaw), x = dx * c - dz * s, z = dx * s + dz * c, y = _a.y - m.y - 1.545; let u = Math.atan2(x, z), p = Math.atan2(y, Math.hypot(x, z)); if (Math.abs(u) > 1.35 || Math.hypot(x, z) > 9 || this.name === '行礼' || this.name === '转身' || m.moving) { u = 0; p = 0; } const k = 1 - Math.exp(-4 * dt); this.look[0] = ease(this.look[0], u, k); this.look[1] = ease(this.look[1], p, k); [u, p] = this.look; const lead = this.led = ease(this.led, clamp(m.omega * .06, -.22, .22) * this.wt2, 1 - Math.exp(-7 * dt));          // looks into the bend
    this.bend(this.bones.neck, Y, clamp(u * .22, -.18, .18) + lead * .5); this.bend(this.bones.head, Y, clamp(u * .30, -.26, .26) + lead * .5); this.bend(this.bones.head, X, -clamp(p * .30, -.14, .14)); for (const e of this.eyes) { _e.set(-clamp(p * .5, -.07, .07), clamp(u * .5, -.13, .13), 0, 'YXZ'); e.b.quaternion.copy(e.pi).multiply(_q.setFromEuler(_e)).multiply(e.q0); }
  }
  face(dt) { this.next -= dt; if (this.next < 0 && this.bt < 0) { this.bt = 0; this.next = Math.random() < .15 ? .28 : 2.2 + Math.random() * 3.3; } let f = 0; if (this.bt >= 0) { this.bt += dt; const b = this.bt; f = b < .07 ? b / .07 : b < .11 ? 1 : Math.max(0, 1 - (b - .11) / .13); if (b > .24) this.bt = -1; } for (const m of this.faces) { const i = m.morphTargetDictionary; if (i.blink !== undefined) m.morphTargetInfluences[i.blink] = f; if (i.happy !== undefined) m.morphTargetInfluences[i.happy] = .12; } }
}
const _wind = {}, CALM = .55;          // share of her ups and downs that hair and cloth are spared
