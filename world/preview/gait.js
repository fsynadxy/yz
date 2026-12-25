// 步态：给出每只脚此刻该在哪里、脚掌翘多高，骨盆和手臂怎么跟。只有数学，不碰骨骼，tools/test-move.mjs 直接检查它。
// 坐标是角色自己的：米，x 向她的左手，y 向上，z 向前，原点在两脚之间的地面。角度绕 x 轴，正数 = 脚尖朝下。
export const clamp = (v, a = 0, b = 1) => v < a ? a : v > b ? b : v, mix = (a, b, t) => a + (b - a) * t, sm = t => { t = clamp(t); return t * t * (3 - 2 * t); }, ramp = (a, b, x) => sm((x - a) / (b - a));
const {sin, cos, PI, max, min, pow} = Math;

// measured on the boots: ankle joint, joint of the toes, tip of the heel
export const FOOT = {ankle: .118, toeZ: .077, toeY: .093, toeH: .025, heelZ: .040}, SPEED = {walk: 1.4, run: 3.5}, THIGH = .30, SHIN = .511, LEG = THIGH + SHIN;
/** how high the ankle has to be over its place in the modelled pose so that heel or toes just touch the ground */
export const need = a => (a > 0 ? FOOT.toeH + FOOT.toeY * cos(a) + FOOT.toeZ * sin(a) : FOOT.ankle * cos(a) - FOOT.heelZ * sin(a)) - FOOT.ankle;
/** how far the ankle moves forward when the foot rolls over toes (or over the heel, for a < 0) that stay where they are */
const roll = a => a > 0 ? FOOT.toeZ * (1 - cos(a)) + FOOT.toeY * sin(a) : FOOT.ankle * sin(a) - FOOT.heelZ * (1 - cos(a));

/** 0 = walking, 1 = running */
export const running = v => ramp(1.7, 2.7, v);
export function stride(v, r = running(v), turn = 0, rise = 0) { const S = mix(.62, .30, r), a = mix(min(.30 + .57 * v, 1.06) * .31, .20 + .042 * v, r) * (1 - .42 * turn); return {S, a, length: 2 * a / S, centre: mix(-.055, -.080, r) + .32 * max(rise, 0)}; }          // S: share of the cycle on the ground, a: half of the way the foot makes there. turn 0..1: shorter and quicker steps in a sharp bend. rise: slope of the way, uphill the feet land further in front

/** one foot. t = 0..1 since it touched down. dy, dz: ankle relative to the modelled pose, pitch: foot, toe: toes against the ground, free: how much the foot just hangs from the shin */
export function foot(t, v, r, o = {}, turn = 0, rise = 0) {
  const {S, a, centre: c} = stride(v, r, turn, rise), light = clamp(v / .9, .25), on = k => mix((k < .14 ? -.10 * (1 - k / .14) : .64 * ramp(.58, 1, k)) * light, mix(.20, .10, sm(k / .35)) + .88 * ramp(.42, 1, k), r); o.down = t < S;
  if (o.down) { const k = t / S, p = on(k); o.pitch = p; o.toe = min(p, 0); o.roll = roll(p); o.dz = c + a - 2 * a * k + o.roll; o.dy = need(p); o.free = 0; o.k = k; return o; }
  const k = (t - S) / (1 - S), p0 = on(1), p1 = on(0), e = sm(pow(k, mix(1, 1.12, r))), up = mix(.066 * sin(PI * (k + .25 * k * (1 - k))) * light, .33 * sin(PI * (k + .75 * k * (1 - k))) * (1 - .50 * k) * clamp(v / 3), r); o.pitch = mix(p0, p1, sm(k * 1.25)); o.toe = mix(0, o.pitch, ramp(0, .25, k) * ramp(1, .8, k)) + min(p1, 0) * ramp(.8, 1, k);
  o.roll = mix(roll(p0), roll(p1), e); o.dz = mix(c - a, c + a, e) + o.roll; o.dy = mix(need(p0), need(p1), sm(k)) + up; o.free = r * pow(sin(PI * k), .7) * .85; o.k = k; return o;
}
/** trunk and arms. phase 0: the left foot touches down */
export function trunk(f, v, r, o = {}) {
  const w = 2 * PI * f, s = clamp(v / 1.2, .2), S = stride(v, r).S; o.y = mix(-.032 * s - .012 * s * cos(2 * w - .25), -.052 - .030 * cos(2 * w - 2 * PI * S), r); o.x = mix(.012 * s, .006, r) * sin(w + .2);
  const c = cos(w + mix(-.30, .62, r)); o.yaw = -mix(.085 * s, .13, r) * c; o.roll = -mix(.030 * s, .020, r) * sin(w); o.twist = mix(.15 * s, .30, r) * c; o.lean = mix(.015, .15, r);          // twist: chest against the hips
  o.arm = mix(.20 * s, .52, r) * c; o.armBase = mix(.03, .02, r); o.elbow = mix(.12, 1.30, r); o.elbowSwing = mix(.06, .30, r); o.out = mix(0, .14, r); o.cross = .30 * r; return o;          // arm > 0: left arm back, which is where it belongs while the left leg is in front
}

// ------------------------------------------------------------------ jump
export const JUMP = {height: .52, g: 9.81, down: [.15, .05], sink: [.175, .07], rise: .02}; JUMP.speed = Math.sqrt(2 * JUMP.g * JUMP.height);
/** the legs push until the hips have the speed of the jump: no jerk at the moment the feet leave the ground. run: 0 from standing, 1 at full run */
export const push = run => 2 * (mix(...JUMP.sink, run) + JUMP.rise) / JUMP.speed, windup = run => mix(...JUMP.down, run) + push(run);
/** hips during the wind-up: first down, then up with even acceleration */
export function squat(t, run) { const d = mix(...JUMP.down, run), A = mix(...JUMP.sink, run), u = push(run); if (t < d) return -A * sm(t / d); const q = min(t - d, u); return -A + JUMP.speed / u * q * q / 2; }
/** legs in the air. up: 1 at take-off, 0 at the top, -1 at the same height again. reach: 0..1, legs stretch towards the ground. run: 0 from standing, 1 at full run. side: +1 for the leg which goes in front */
export function flight(up, reach, run, side, o = {}) {
  const tuck = ramp(1, .30, up), stand = side > 0 ? [mix(-.02, -.05, tuck), mix(need(.95), .13, tuck), mix(.95, .80, tuck)] : [mix(-.03, -.17, tuck), mix(need(.95), .25, tuck), mix(.95, 1.05, tuck)], leap = side > 0 ? [mix(.12, .29, tuck), mix(.24, .29, tuck), mix(.55, .30, tuck)] : [mix(-.30, -.43, tuck), mix(need(1.0), .27, tuck), mix(1.0, 1.25, tuck)];
  let z = mix(stand[0], leap[0], run), y = mix(stand[1], leap[1], run), p = mix(stand[2], leap[2], run); const Z = mix(side > 0 ? .02 : -.02, side > 0 ? .17 : -.30, run), P = mix(.34, side > 0 ? .20 : .95, run), Yy = side > 0 || run < .5 ? need(P) : mix(need(P), .20, run); o.dz = mix(z, Z, reach); o.dy = mix(y, Yy, reach); o.pitch = mix(p, P, reach); o.toe = o.pitch * (1 - .8 * reach); return o;
}
/** hips sink into a landing and come back: t seconds since the feet touched, k: speed of the fall against that of the jump. They go on at the speed of the fall and slow down from there */
export const cushion = (t, k) => t < 0 || t > .85 ? 0 : -JUMP.speed * k * t * Math.exp(-t / .13) * ramp(.85, .5, t);
