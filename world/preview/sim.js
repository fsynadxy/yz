// 物理引擎（z 向上）与 three.js 骨骼（y 向上）之间的转接，改自 tools/viewer/life.js 的 Sim。
// 身体每帧以世界坐标交给它，所以走、跑、跳、转身的惯性和迎风都是自然产生的，不需要另外加力。
import * as THREE from 'three';
import {Physics} from './physics.js';
const V = () => new THREE.Vector3(), Q = () => new THREE.Quaternion(), yup = (x, y, z) => new THREE.Vector3(x, z, -y), _a = V(), _b = V(), _s = V(), _q = Q(), _r = Q();

export class Sim {
  /** metres of height which hair and cloth do not notice. The whole scene is handed over lower by this much; a part of the height of a jump in here keeps them from flying over her face */
  ride = 0;
  /** bones have to stand in the modelled pose at the origin */
  constructor(T, bones) {
    this.table = T; const P = this.phys = new Physics(T), q0 = this.q0 = {}, rest = T.rest; this.names = {}; for (const n of P.names) this.names[n] = 1; for (const n in rest) q0[n] = bones[n].getWorldQuaternion(Q()); P.windk = .25;
    this.body = P.body.map(n => ({b: bones[n], i0: q0[n].clone().invert(), h: yup(...rest[n].slice(0, 3))})); this.list = P.names.map((n, i) => { const g = P.par[i], p = g < 0 ? P.body[P.anc[i]] : P.names[g]; return {b: bones[n], g, a: P.anc[i], pre: q0[p].clone().invert(), post: q0[n].clone()}; }); this.pull(); P.reset(); this.push();
  }
  pull() { const P = this.phys; for (let i = 0; i < this.body.length; i++) { const d = this.body[i]; d.b.matrixWorld.decompose(_a, _q, _s); _q.multiply(d.i0); _a.sub(_b.copy(d.h).applyQuaternion(_q)); P.set(i, _q.x, -_q.z, _q.y, _q.w, _a.x, -_a.z, _a.y - this.ride); } }
  push() { const P = this.phys, O = P.qt, B = P.qB; for (let i = 0; i < this.list.length; i++) { const d = this.list[i], e = 4 * i, S = d.g < 0 ? B : O, k = 4 * (d.g < 0 ? d.a : d.g); _r.set(-S[k], -S[k + 2], S[k + 1], S[k + 3]); _q.set(O[e], O[e + 2], -O[e + 1], O[e + 3]); d.b.quaternion.copy(d.pre).multiply(_r).multiply(_q).multiply(d.post); } }          // local = rest(parent)^-1 * parent^-1 * bone * rest(bone)
  /** plane under her feet: height at x, z and its slope in both directions */
  floor(x, z, y, sx, sz) { const f = this.phys.floor; f[1] = sx; f[2] = -sz; f[0] = y - this.ride - sx * x - sz * z; }
  /** air stream of the place in m/s, world axes of the scene */
  wind(x, y, z) { const g = this.phys.gust; g[0] = x; g[1] = -z; g[2] = y; }
  update(dt) { this.pull(); this.phys.update(dt); this.push(); }
  /** steps per second: 120 as made, 60 is enough for slow devices and costs a third less */
  rate(hz) { const P = this.phys; if (P.hz === hz) return; P.hz = hz; P.h = 1 / hz; P.acc = 0; this.table.bones.forEach((b, i) => { const k = b[2] * P.h * P.h; P.kb[i] = k / (1 + k); P.fric[i] = Math.min(b[4] * P.h, .5); }); }
  /** after she has been put somewhere else: everything hangs at rest */
  still() { this.pull(); this.phys.reset(); this.push(); }
}
