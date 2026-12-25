// 星垂之庭 · 平面布局。只有数学，不依赖 three：地形、建筑、植被、走路和碰撞都从这里取同一份数据。
// 单位米，Y 向上。登场点在原点，角色面朝 +Z。方位角 a：0 = 北（-Z，星环一侧），90° = 东（+X），180° = 南（+Z，长阶一侧）。
export const D = Math.PI / 180;
export const clamp = (v, a = 0, b = 1) => v < a ? a : v > b ? b : v, mix = (a, b, t) => a + (b - a) * t, smooth = (a, b, x) => { const t = clamp((x - a) / (b - a)); return t * t * (3 - 2 * t); };
export function random(seed) { let s = seed >>> 0; const f = () => { s = s + 0x6D2B79F5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; f.range = (a, b) => a + (b - a) * f(); f.sign = () => f() < .5 ? -1 : 1; f.pick = q => q[f() * q.length | 0]; f.normal = () => Math.sqrt(-2 * Math.log(1 - f())) * Math.cos(6.2831853 * f()); return f; }

// value noise with integer hashing: the same numbers in every browser
const hash = (x, y) => { let h = Math.imul(x, 374761393) + Math.imul(y, 668265263) | 0; h = Math.imul(h ^ h >>> 13, 1274126177); return ((h ^ h >>> 16) >>> 0) / 4294967296; };
export function noise(x, y) { const i = Math.floor(x), j = Math.floor(y); let u = x - i, v = y - j; u = u * u * (3 - 2 * u); v = v * v * (3 - 2 * v); return mix(mix(hash(i, j), hash(i + 1, j), u), mix(hash(i, j + 1), hash(i + 1, j + 1), u), v) * 2 - 1; }
export const fbm = (x, y, n = 3) => { let s = 0, a = 1, t = 0; for (let i = 0; i < n; i++) { s += a * noise(x, y); t += a; a *= .5; x = x * 2.03 + 17.1; y = y * 2.03 - 9.7; } return s / t; };

/** the part of the ground which maps, navigation and the lawn cover */
export const BOX = {x: -33, z: -34, w: 66, d: 90};
export const G = -.42;                                                             // the garden lies three steps below the star dial
export const PLAN = {
  dial: {r: 6, rim: 6.34, n: 3, run: .42, rise: .14},                              // 星盘与三级台阶
  pool: {r0: 8.5, r1: 12.3, water: G - .17, floor: G - .62, kerb: .32, top: G + .15},   // 水庭
  bridge: {n: 2.7, s: 2.4, e: 1.6, w: 1.6},                                        // 桥面半宽
  ring: {z: -14, y: 2.65, r: 4.9, half: .40, depth: .40},                          // 星环
  north: {z0: -15.4, n: 5, run: .42, rise: .14, half: 3.6},                        // 通往云海露台的台阶
  terrace: {z: -22.6, r: 7.2, y: G - .70},                                         // 云海露台
  south: {z0: 15.4, n: 10, run: .42, rise: .14, half: 2.6},                        // 长阶
  low: G - 1.40,                                                                   // 南侧下层花园
  landing: {z: 43.5, r: 4.6},                                                      // 长阶尽头的圆台
  tree: {x: 14.6, z: -12.4},                                                       // 星树
  arcade: {r: 19.4, a0: -66, a1: -25, bays: 5},                                    // 残廊
  pavilion: {x: -20.6, z: 3.4, r: 3.1, y: G + .30},                                // 花亭
  seat: {x: 20.4, z: 4.2, r: 2.6},                                                 // 东侧晶石小台
};
const P = PLAN; P.dial.out = P.dial.rim + P.dial.n * P.dial.run; P.north.z1 = P.north.z0 - P.north.n * P.north.run; P.south.z1 = P.south.z0 + P.south.n * P.south.run;

// outline of the island: radius for each bearing
const EDGE = [[0, 31.2], [18, 29.5], [38, 27], [58, 26.5], [75, 27.5], [90, 28], [108, 26], [126, 25.4], [142, 28.5], [153, 34], [163, 43.5], [171, 50.5], [180, 52], [189, 50.5], [197, 43.5], [207, 34], [218, 28.5], [234, 25.6], [252, 26.5], [270, 29.5], [288, 28.5], [306, 27], [324, 27], [342, 29.5]];
export function edge(a) {
  a = (a / D % 360 + 360) % 360; const n = EDGE.length; let i = n - 1; while (i > 0 && EDGE[i][0] > a) i--;
  const q = k => EDGE[(k + n) % n], a0 = q(i)[0], a1 = i === n - 1 ? 360 : q(i + 1)[0], t = (a - a0) / (a1 - a0), [p0, p1, p2, p3] = [q(i - 1)[1], q(i)[1], q(i + 1)[1], q(i + 2)[1]];
  return .5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (3 * p1 - p0 - 3 * p2 + p3) * t * t * t);
}
export const bearing = (x, z) => Math.atan2(x, -z), polar = (r, a) => [r * Math.sin(a), -r * Math.cos(a)];
export const inside = (x, z) => { const r = Math.hypot(x, z); return r < 20 ? 20 - r + 5 : (edge(bearing(x, z)) - r) * .8; };          // metres to the rim of the island, roughly

// ---- signed distances (negative inside)
const box = (x, z, cx, cz, hx, hz) => { const a = Math.abs(x - cx) - hx, b = Math.abs(z - cz) - hz; return Math.hypot(Math.max(a, 0), Math.max(b, 0)) + Math.min(Math.max(a, b), 0); }, disc = (x, z, cx, cz, r) => Math.hypot(x - cx, z - cz) - r;
export const bridgeAt = (x, z) => Math.min(Math.abs(x) - (z < 0 ? P.bridge.n : P.bridge.s), Math.abs(z) - (x < 0 ? P.bridge.w : P.bridge.e));
/** water: negative over the four pools */
export const pool = (x, z) => { const r = Math.hypot(x, z); return Math.max(P.pool.r0 - r, r - P.pool.r1, -bridgeAt(x, z)); };
// paths which wind through the garden: [x, z] points and half width
export const PATHS = [
  {w: 1.05, p: [[-12, 0], [-15.2, .5], [-17.6, 1.9]]}, {w: 1.05, p: [[12, 0], [15.4, .9], [18, 2.8]]},
  {w: .62, p: [[-20.4, 7.2], [-19.4, 11.6], [-15.4, 16.6], [-10.8, 21.4], [-7.6, 26], [-1.4, 29]]}, {w: .62, p: [[20.6, 7], [19.6, 11.6], [15.8, 16.6], [11.2, 21.4], [7.8, 26], [1.4, 29]]},
  {w: .62, p: [[-20.6, -.4], [-19.2, -4.6], [-15.6, -9.4], [-11.4, -13.2], [-6.8, -14.6], [-3.2, -14.4]]}, {w: .62, p: [[20.2, 1.4], [19.6, -3.4], [18.6, -7.4], [15.4, -8.6], [12.2, -10.6], [8.4, -13.8], [3.2, -14.4]]},
];
function polyline(x, z, q) { let best = 1e9; for (let i = 0; i + 1 < q.length; i++) { const [ax, az] = q[i], bx = q[i + 1][0] - ax, bz = q[i + 1][1] - az, t = clamp(((x - ax) * bx + (z - az) * bz) / (bx * bx + bz * bz)); best = Math.min(best, Math.hypot(x - ax - bx * t, z - az - bz * t)); } return best; }
for (const q of PATHS) { const s = []; for (let i = 0; i + 1 < q.p.length; i++) { const k = j => q.p[clamp(j, 0, q.p.length - 1)], [a, b, c, e] = [k(i - 1), k(i), k(i + 1), k(i + 2)]; for (let j = 0; j < 6; j++) { const t = j / 6; s.push([0, 1].map(m => .5 * (2 * b[m] + (c[m] - a[m]) * t + (2 * a[m] - 5 * b[m] + 4 * c[m] - e[m]) * t * t + (3 * b[m] - a[m] - 3 * c[m] + e[m]) * t * t * t))); } } s.push(q.p.at(-1)); q.s = s; }
export const pathDist = (x, z) => { let d = 1e9; for (const q of PATHS) d = Math.min(d, polyline(x, z, q.s) - q.w); return d; };
/** paved ground: negative on stone */
export function paved(x, z) {
  const r = Math.hypot(x, z); let d = Math.min(r - 13.1, box(x, z, 0, -14.3, 5.6, 1.6), box(x, z, 0, (P.north.z0 + P.north.z1) / 2, P.north.half + .5, 1.5), disc(x, z, 0, P.terrace.z, P.terrace.r));
  d = Math.min(d, box(x, z, 0, 14, 3.4, 2), box(x, z, 0, 17.6, P.south.half + .5, 2.6), box(x, z, 0, 31.5, 1.9, 12.6), disc(x, z, 0, P.landing.z, P.landing.r), disc(x, z, P.pavilion.x, P.pavilion.z, P.pavilion.r + .9), disc(x, z, P.seat.x, P.seat.z, P.seat.r));
  return Math.min(d, pathDist(x, z));
}

// ---- heights
const slopeS = z => smooth(15.2, 20.2, z);
/** soil without the paving */
export function soil(x, z) {
  const r = Math.hypot(x, z), e = inside(x, z), free = smooth(.2, 3.2, paved(x, z)); let h = G - 1.40 * slopeS(z + free * 1.6 * noise(x * .16, z * .16)) - .72 * smooth(-14.8, -18.4, z + free * 1.2 * noise(x * .2 + 7, z * .2));
  h += free * (.20 * fbm(x * .11 + 3, z * .11, 3) + .10); h += .62 * Math.exp(-(((x - P.tree.x) ** 2 + (z - P.tree.z) ** 2) / 11)) * free; h += free * .55 * smooth(24, 34, z) * smooth(7, 13, Math.abs(x));
  return h - (1 - smooth(-.5, 3.4, e)) ** 2 * 1.15 * smooth(0, 1.5, paved(x, z)) - (r < 13.2 ? .06 : 0);
}
// a flight of steps: t counts treads from the upper edge. Exact: the tread itself. Smooth: a ramp through the middle of the treads, half a step early, so the body is never more than half a step off
const steps = (t, n, rise, smoothSteps) => smoothSteps ? rise * clamp(t + .5, 0, n) : t <= 0 ? 0 : rise * Math.min(Math.floor(t) + 1, n);
/** height of the surface that feet stand on. smoothSteps: stairs as ramps (for moving the body), otherwise the exact tread (for placing feet) */
export function height(x, z, smoothSteps = false) {
  const r = Math.hypot(x, z), d = P.dial; if (r < d.out + .3) return -steps((r - d.rim) / d.run, d.n, d.rise, smoothSteps);
  if (r < 13.1) return G;
  const n = P.north, s = P.south, lip = .24; if (Math.abs(x) < n.half + .2 && z < n.z0 + lip && z > n.z1) return G - steps((n.z0 - z) / n.run, n.n, n.rise, smoothSteps);
  if (Math.hypot(x, z - P.terrace.z) < P.terrace.r && z <= n.z1 + .8) return P.terrace.y; if (Math.abs(x) < n.half + 2 && z < n.z0 + .01 && z <= n.z1) return P.terrace.y; if (Math.abs(x) < 5.6 && z <= -13 && z >= n.z0) return G;
  if (Math.abs(x) < s.half + .2 && z > s.z0 - lip && z < s.z1) return G - steps((z - s.z0) / s.run, s.n, s.rise, smoothSteps);
  if (Math.abs(x) < 3.4 && z >= 12 && z <= s.z0) return G; if (Math.abs(x) < 3.5 && z >= s.z1 && z < s.z1 + 1.3) return P.low; if (Math.abs(x) < 1.9 && z >= s.z1 && z < 44) return P.low; if (Math.hypot(x, z - P.landing.z) < P.landing.r) return P.low;
  const v = P.pavilion, q = Math.hypot(x - v.x, z - v.z); if (q < v.r + .84) return v.y - steps((q - v.r) / .42, 2, .15, smoothSteps);
  const w = P.seat; if (Math.hypot(x - w.x, z - w.z) < w.r) return G + .02;
  return soil(x, z) + (pathDist(x, z) < 0 ? .03 : 0);
}
