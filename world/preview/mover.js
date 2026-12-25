// 移动控制：走、跑、跳、转向。输入是方向或路线，输出位置、朝向、速度和状态。只用到 world.nav 与 world.heightAt，可以脱离画面测试，也可以直接拿去给正式角色用。
import {clamp, mix, ramp, SPEED, JUMP, running, stride, windup} from './gait.js';
const TAU = Math.PI * 2, wrap = a => ((a + Math.PI) % TAU + TAU) % TAU - Math.PI, RADIUS = .34;

export class Mover {
  constructor(world) { this.world = world; this.x = this.y = this.z = this.yaw = 0; this.stop(); }
  stop() { Object.assign(this, {speed: 0, omega: 0, pull: 0, vy: 0, vx: 0, vz: 0, ground: 0, base: 0, air: 0, phase: 0, state: 'ground', t: 9, hit: 0, asked: 0, path: null, wish: null, hurry: false, lead: 1, leap: 0, stuck: 0, run: 0, pace: 0, turn: 0, rise: 0}); }
  place(x, z, yaw, world = this.world) { this.world = world; this.stop(); this.x = x; this.z = z; this.yaw = yaw; this.y = this.ground = this.base = world.heightAt(x, z); }
  /** walk or run towards a world direction. amount 0..1 is the speed of the walk */
  drive(x, z, run = false) { const l = Math.hypot(x, z); this.wish = l > .08 ? {x: x / l, z: z / l, n: Math.min(l, 1), run} : null; if (this.wish) this.path = null; }
  follow(path, run = false) { this.path = path && path.length > 1 ? path.slice(1) : null; this.hurry = run; }
  /** remembered for a moment, so that a tap just before the feet touch the ground still counts */
  jump() { this.asked = .16; }
  get moving() { return this.speed > .06 || !!this.wish || !!this.path || this.state !== 'ground'; }
  update(dt) { dt = Math.min(dt, .1); const n = Math.max(1, Math.ceil(dt * 90)); for (let i = 0; i < n; i++) this.tick(dt / n); }
  tick(dt) {
    const W = this.world, up = this.state === 'air'; let tx = 0, tz = 0, want = 0; this.t += dt; this.asked -= dt;
    if (this.wish) { const w = this.wish; tx = w.x; tz = w.z; want = w.run ? SPEED.run : .45 + w.n * (SPEED.walk + .15 - .45); }
    else if (this.path) {
      const P = this.path, to = i => Math.hypot(P[i][0] - this.x, P[i][1] - this.z); while (P.length && to(0) < (P.length === 1 ? .05 : .28 + .10 * this.speed)) P.shift(); if (!P.length) this.path = null; else {
        const l = to(0), dx = P[0][0] - this.x, dz = P[0][1] - this.z, top = this.hurry ? SPEED.run : SPEED.walk; tx = dx / l; tz = dz / l; let left = l; for (let i = 1; i < P.length; i++) left += Math.hypot(P[i][0] - P[i - 1][0], P[i][1] - P[i - 1][1]); want = Math.min(top, .28 + Math.sqrt(5.2 * Math.max(left - .04, 0)));
        if (P.length > 1) { const bend = Math.abs(wrap(Math.atan2(P[1][0] - P[0][0], P[1][1] - P[0][1]) - Math.atan2(dx, dz))); want = Math.min(want, mix(top, 1.5, ramp(.4, 1.3, bend)) + l * 1.6); } } }          // slower into the bends
    // slope of the way, then stairs: the speed at which one step of hers is one tread, or two treads at a run
    { const e = .30, sx = Math.sin(this.yaw) * e, sz = Math.cos(this.yaw) * e, s = clamp((W.heightAt(this.x + sx, this.z + sz, true) - W.heightAt(this.x - sx, this.z - sz, true)) / (2 * e), -.4, .4); this.rise += ((up ? 0 : s) - this.rise) * (1 - Math.exp(-9 * dt)); if (want > .95 && !up) want = Math.min(want, mix(SPEED.run, want > 1.8 ? 2.4 : .95, ramp(.10, .24, Math.abs(s)))); }
    // ---- heading: quick on the spot, wide at a run; a sharp turn has to slow down first
    let d = want ? wrap(Math.atan2(tx, tz) - this.yaw) : 0; if (Math.abs(d) > 2.2 && d * this.omega < 0 && Math.abs(this.omega) > .6) d -= Math.sign(d) * TAU;          // almost behind her: she goes on turning the way she already does
    const fast = clamp(this.speed / SPEED.run), rate = up ? 1.3 : mix(5.4, 3.9, fast), goal = clamp(d * mix(10, 7, fast), -rate, rate); this.omega += (goal - this.omega) * (1 - Math.exp(-(up ? 6 : 12.5) * dt)); if (!want && Math.abs(this.omega) < .02) this.omega = 0; this.yaw = wrap(this.yaw + this.omega * dt);
    if (this.state === 'ground' || this.state === 'land') {
      const sharp = Math.abs(d); if (want) want *= sharp > 1.9 ? (this.speed > 1.2 ? 0 : .15) : clamp(Math.cos(sharp) * 1.25, .15, 1); if (this.state === 'land' && this.leap < .3 && this.t < .16) want *= .35;
      const old = this.speed, rise = mix(3.4, 4.6, ramp(.8, 2.2, want)); this.speed = want > old ? Math.min(want, old + rise * dt) : Math.max(want, old - mix(5.2, 6.4, ramp(1.2, 3, old)) * dt); if (this.speed < .02 && !want) this.speed = 0;
      const nx = this.x + Math.sin(this.yaw) * this.speed * dt, nz = this.z + Math.cos(this.yaw) * this.speed * dt; this.shift(nx, nz, dt); if (dt > 0) this.pull += ((this.speed - old) / dt - this.pull) * (1 - Math.exp(-11 * dt)); this.vx = Math.sin(this.yaw) * this.speed; this.vz = Math.cos(this.yaw) * this.speed;
      const g = W.heightAt(this.x, this.z, true), exact = W.heightAt(this.x, this.z), still = ramp(.5, .1, this.speed), to = mix(g, exact, still); this.y = Math.abs(to - this.y) > .5 ? to : this.y + (to - this.y) * (1 - Math.exp(-(16 + 5 * this.speed) * dt)); this.ground = this.y; this.air = 0;
      if (this.state === 'land' && this.t > .85) this.state = 'ground'; if (this.asked > 0 && (this.state === 'ground' || this.t > .20)) { this.state = 'crouch'; this.t = 0; this.leap = ramp(1.0, 2.6, this.speed); this.asked = 0; }
    } else if (this.state === 'crouch') {
      this.shift(this.x + this.vx * dt, this.z + this.vz * dt, dt); this.vx = Math.sin(this.yaw) * this.speed; this.vz = Math.cos(this.yaw) * this.speed; const g = W.heightAt(this.x, this.z, true); this.y += (mix(g, W.heightAt(this.x, this.z), ramp(.5, .1, this.speed)) - this.y) * (1 - Math.exp(-20 * dt)); this.ground = this.y;
      if (this.t >= windup(this.leap)) { this.state = 'air'; this.t = 0; this.vy = JUMP.speed; this.from = this.y; this.lead = this.phase < .5 ? -1 : 1; }          // the leg that is swinging forward goes in front
    } else {
      // the speed of the take-off carries on; only a little of it can be changed in the air
      if (want) { const k = Math.min(1, 2.2 * dt), s = Math.max(Math.hypot(this.vx, this.vz), Math.min(want, 1.1)); this.vx += (Math.sin(this.yaw) * s - this.vx) * k; this.vz += (Math.cos(this.yaw) * s - this.vz) * k; } this.shift(this.x + this.vx * dt, this.z + this.vz * dt, dt); this.speed = Math.max(0, Math.sin(this.yaw) * this.vx + Math.cos(this.yaw) * this.vz); this.pull *= Math.exp(-6 * dt);
      this.y += this.vy * dt - .5 * JUMP.g * dt * dt; this.vy -= JUMP.g * dt; const g = mix(W.heightAt(this.x, this.z, true), W.heightAt(this.x, this.z), ramp(.5, .1, this.speed)); this.ground = g; this.air = Math.max(0, this.y - g);
      if (this.y <= g && (this.vy < 0 || this.y < g - .02)) { this.hit = clamp(-this.vy / JUMP.speed, .25, 1.3); this.y = g; this.vy = 0; this.air = 0; this.state = 'land'; this.t = 0; this.leap = ramp(1.0, 2.6, this.speed); this.phase = this.lead > 0 ? .03 : .53; }
    }
    // ---- the cycle of the legs runs exactly as fast as the ground passes, so planted feet do not slide. Turning on the spot takes small steps
    this.run += (running(this.speed) - this.run) * (1 - Math.exp(-9 * dt)); const spin = Math.abs(this.omega), v = this.pace = Math.max(this.speed, Math.min(spin * .22, 1)); this.turn += (ramp(1, 4.2, spin) - this.turn) * (1 - Math.exp(-10 * dt)); if (this.state !== 'air' && v > .05) this.phase = (this.phase + v / stride(v, this.run, this.turn).length * dt) % 1;
    this.base += (this.ground - this.base) * (1 - Math.exp(-7 * dt));                                    // calm height for the camera: follows the floor, not the jumps
  }
  /** moves inside of the walkable area, slides along walls, loses the speed that a wall takes away. In the air the same limits hold, so nobody can jump out */
  shift(nx, nz, dt) {
    const ox = this.x, oz = this.z, [x, z] = this.world.nav.slide(ox, oz, nx, nz, RADIUS), want = Math.hypot(nx - ox, nz - oz); this.x = x; this.z = z; if (want < 1e-5) { this.stuck = 0; return; } const real = Math.hypot(x - ox, z - oz), k = real / want;
    if (k < .92) { const s = Math.max(.12, k); if (this.state === 'air') { this.vx = (x - ox) / dt; this.vz = (z - oz) / dt; } else this.speed = Math.max(this.speed * (1 - (1 - s) * Math.min(1, 14 * dt)), 0); } this.stuck = k < .15 ? this.stuck + dt : 0; if (this.stuck > .7 && this.path) { this.path = null; this.stuck = 0; }
  }
  /** seconds until the feet touch the ground again */
  get fall() { return this.state === 'air' ? (this.vy + Math.sqrt(Math.max(0, this.vy * this.vy + 2 * JUMP.g * this.air))) / JUMP.g : 0; }
}
