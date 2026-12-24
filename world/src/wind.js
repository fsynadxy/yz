// 风。一个方向、一个强度，阵风是沿风向移动的波。草、花、垂饰的着色器用同一个公式（glsl.js 里的 gust），
// 所以一阵风先吹弯远处的草，再吹到她的头发，时间对得上。
const S = Math.sin;
export class Wind {
  constructor() { this.angle = 2.5; this.base = 1; this.time = 0; this.phase = 0; this.dir = {x: 0, y: 0, z: 0}; this.strength = 0; this.gust = 0; this.update(0, 1); }
  update(dt, k) { this.time += dt; const t = this.time, a = 2.45 + .30 * S(t * .043) + .16 * S(t * .117 + 1.3); this.dir.x = S(a) * 1; this.dir.z = Math.cos(a); this.base = k * (.62 + .26 * S(t * .071) + .12 * S(t * .19 + 2)); this.phase += dt * (.75 + .5 * this.base); this.strength = this.base; }
  /** 0..1, how strong the gust is at this place right now */
  gustAt(x, z) { const a = x * this.dir.x + z * this.dir.z, b = -x * this.dir.z + z * this.dir.x, t = this.phase; return .5 + .25 * S(a * .22 - t + .8 * S(b * .13 + t * .11)) + .15 * S(a * .47 - t * 1.7 + b * .21) + .10 * S(a * .91 - t * 2.9 - b * .33); }
  /** air speed at a place in m/s, written into out {x, y, z} */
  at(x, z, out = {}) { const g = this.gustAt(x, z), v = this.base * (.5 + 2.9 * g * g); out.x = this.dir.x * v; out.y = .10 * v * S(this.time * 1.3 + x * .5); out.z = this.dir.z * v; out.gust = g; out.speed = v; return out; }
}
