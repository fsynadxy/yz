// 走路、碰撞、寻路、镜头边界。可行走区域先算成一张距离图（每格 0.25 米，存到最近障碍的距离），之后查询都是查表，手机上也很便宜。
import {BOX, PLAN as P, G, D, inside, pool, height, soil, polar, clamp, random, edge, paved, smooth} from './layout.js';
import {GEMS} from './terrain.js';
import {LAMPS} from './architecture.js';
import {CYPRESS} from './flora.js';

/** simple shapes for physics and cameras. cylinder {x, z, r, y0, y1} or box {x, z, hx, hz, ry, y0, y1}. solid: large enough to block the view */
export function colliders() {
  const L = [], cyl = (name, x, z, r, y0, h, solid = false) => L.push({type: 'cylinder', name, x, z, r, y0, y1: y0 + h, solid}), box = (name, x, z, hx, hz, ry, y0, h, solid = false) => L.push({type: 'box', name, x, z, hx, hz, ry, y0, y1: y0 + h, solid});
  const R = P.ring, fx = Math.sqrt(R.r ** 2 - (R.y - G) ** 2) + .12; for (const s of [-1, 1]) { box('星环基座', s * fx, R.z, .81, .81, 0, G, 1.3, true); box('北阶侧墙', s * (P.north.half + .30), (P.north.z0 + P.north.z1) / 2 - .1, .30, 1.35, 0, P.terrace.y, 1.05); box('长阶侧墙', s * (P.south.half + .32), (P.south.z0 + P.south.z1) / 2, .31, 3.05, 0, P.low, 1.75); box('远门', s * 2.09, P.landing.z + P.landing.r - .7, .49, .49, 0, P.low, 3.6, true); }
  for (let i = -5; i <= 5; i++) { const a = i * 20 * D, x = Math.sin(a) * R.r, y = R.y + Math.cos(a) * R.r; if (y > G + 1.6) box('星环', x, R.z, .92 * Math.abs(Math.cos(a)) + .42, .42, 0, y - .92 * Math.abs(Math.sin(a)) - .42, 1.84 * Math.abs(Math.sin(a)) + .84, true); }
  const A = P.arcade, da = (A.a1 - A.a0) / A.bays, w = A.r * Math.sin(da * D / 2); for (let i = 0; i <= A.bays; i++) { const [x, z] = polar(A.r, (A.a0 + da * i) * D); cyl('廊柱', x, z, .46, soil(x, z), i === A.bays ? 1.3 : 2.9); } for (let i = 0; i < A.bays - 1; i++) { const a = (A.a0 + da * (i + .5)) * D, [x, z] = polar(A.r * Math.cos(da * D / 2), a), y = soil(x, z); box('残廊墙', x, z, w, .23, a, y + 4.2, i === A.bays - 2 ? .6 : 1.4, true); }
  for (const l of LAMPS) cyl('灯柱', l.x, l.z, .19, l.y, 2.6); cyl('星树', P.tree.x, P.tree.z, .72, soil(P.tree.x, P.tree.z), 3.6, true); for (const c of CYPRESS) cyl('柏树', c.x, c.z, .42, soil(c.x, c.z), c.h);
  const v = P.pavilion; for (let i = 0; i < 8; i++) { const [x, z] = polar(v.r - .02, (i + .5) * Math.PI / 4); cyl('亭柱', v.x + x, v.z + z, .24, v.y, 2.6); } cyl('圆桌', v.x, v.z, .53, v.y, .76); for (const a of [-52, 128]) { const [x, z] = polar(1.02, a * D); cyl('椅', v.x + x, v.z + z, .24, v.y, .9); }
  const s = P.seat; for (const a of [56, 73, 90, 107, 124]) { const [x, z] = polar(1.95, a * D); box('长椅', s.x + x, s.z + z, .30, .24, -a * D, G, .47); } for (const [x, z, k] of GEMS) cyl('晶石', x, z, .40 * k, soil(x, z), 1.2 * k);
  const t = P.terrace; for (let i = 0; i < 24; i++) { const a = (-142 + 284 * (i + .5) / 24) * D, [x, z] = polar(t.r - .14, a); box('栏杆', x, t.z + z, .74, .16, -a, t.y, 1.0); } return L;
}
/** distance from a point on the ground to a collider */
export const gap = (c, x, z) => { if (c.type === 'cylinder') return Math.hypot(x - c.x, z - c.z) - c.r; const dx = x - c.x, dz = z - c.z, s = Math.sin(c.ry), k = Math.cos(c.ry), u = Math.abs(dx * k - dz * s) - c.hx, v = Math.abs(dx * s + dz * k) - c.hz; return Math.hypot(Math.max(u, 0), Math.max(v, 0)) + Math.min(Math.max(u, v), 0); };

export class Nav {
  constructor(cell = .25) {
    const C = this.colliders = colliders(), nx = this.nx = Math.round(BOX.w / cell), nz = this.nz = Math.round(BOX.d / cell), f = this.field = new Float32Array(nx * nz); this.cell = cell; this.origin = {x: BOX.x, z: BOX.z};
    for (let j = 0; j < nz; j++) for (let i = 0; i < nx; i++) { const x = BOX.x + (i + .5) * cell, z = BOX.z + (j + .5) * cell, t = Math.hypot(x, z - P.terrace.z), e = Math.min(inside(x, z) - .85, z < -20.5 && t > P.terrace.r - .1 ? t - P.terrace.r - 2.6 : 9); f[j * nx + i] = e < -1.5 ? -1.5 : Math.min(e, Math.abs(z) < 13 && Math.abs(x) < 13 ? pool(x, z) - .18 : 9, 4); }
    for (const c of C) { if (c.y0 > height(c.x, c.z) + 1.9) continue; const m = (c.r || Math.hypot(c.hx, c.hz)) + 1.6, i0 = Math.max(0, Math.floor((c.x - m - BOX.x) / cell)), i1 = Math.min(nx - 1, Math.ceil((c.x + m - BOX.x) / cell)), j0 = Math.max(0, Math.floor((c.z - m - BOX.z) / cell)), j1 = Math.min(nz - 1, Math.ceil((c.z + m - BOX.z) / cell)); for (let j = j0; j <= j1; j++) for (let i = i0; i <= i1; i++) { const d = gap(c, BOX.x + (i + .5) * cell, BOX.z + (j + .5) * cell), o = j * nx + i; if (d < f[o]) f[o] = d; } }
  }
  /** metres of free ground around a point, negative where nobody can stand */
  free(x, z) { const u = clamp((x - BOX.x) / this.cell - .5, 0, this.nx - 1.001), v = clamp((z - BOX.z) / this.cell - .5, 0, this.nz - 1.001), i = u | 0, j = v | 0, a = u - i, b = v - j, f = this.field, o = j * this.nx + i; return (f[o] * (1 - a) + f[o + 1] * a) * (1 - b) + (f[o + this.nx] * (1 - a) + f[o + this.nx + 1] * a) * b; }
  walkable(x, z, r = .35) { return this.free(x, z) >= r; }
  /** pushes a point out of walls, water and off the rim: returns [x, z] */
  resolve(x, z, r = .35) { for (let n = 0; n < 8; n++) { const d = this.free(x, z); if (d >= r - .002) break; const e = .12, gx = this.free(x + e, z) - this.free(x - e, z), gz = this.free(x, z + e) - this.free(x, z - e), l = Math.hypot(gx, gz); if (l < 1e-5) { const k = Math.hypot(x, z) || 1; x -= x / k * .2; z -= z / k * .2; continue; } const s = Math.min(r - d, .6); x += gx / l * s; z += gz / l * s; }
    if (this.free(x, z) < r - .03) for (let q = .25; q < 9; q += .25) for (let i = 0; i < 16; i++) { const a = i * Math.PI / 8, u = x + Math.sin(a) * q, v = z + Math.cos(a) * q; if (this.free(u, v) >= r) return [u, v]; } return [x, z]; }          // wedged between two things: the nearest free place
  /** moves from a to b in small steps and slides along obstacles, so fast motion cannot jump through a wall */
  slide(ax, az, bx, bz, r = .35) { const n = Math.max(1, Math.ceil(Math.hypot(bx - ax, bz - az) / .12)), sx = (bx - ax) / n, sz = (bz - az) / n; let x = ax, z = az; for (let i = 0; i < n; i++) [x, z] = this.resolve(x + sx, z + sz, r); return [x, z]; }
  clear(ax, az, bx, bz, r) { const n = Math.ceil(Math.hypot(bx - ax, bz - az) / .2); for (let i = 0; i <= n; i++) { const t = n ? i / n : 0; if (this.free(ax + (bx - ax) * t, az + (bz - az) * t) < r) return false; } return true; }
  /** way round pools and walls: list of [x, z] including the goal, or null */
  path(ax, az, bx, bz, r = .35) {
    [ax, az] = this.resolve(ax, az, r); [bx, bz] = this.resolve(bx, bz, r); if (this.clear(ax, az, bx, bz, r * .96)) return [[ax, az], [bx, bz]]; return this.search(ax, az, bx, bz, r, .16) || this.search(ax, az, bx, bz, r, 0);
  }
  search(ax, az, bx, bz, r, spare) {
    const c = .5, nx = Math.floor(BOX.w / c), nz = Math.floor(BOX.d / c), id = (x, z) => clamp(Math.floor((z - BOX.z) / c), 0, nz - 1) * nx + clamp(Math.floor((x - BOX.x) / c), 0, nx - 1), X = o => BOX.x + (o % nx + .5) * c, Z = o => BOX.z + ((o / nx | 0) + .5) * c, s = id(ax, az), t = id(bx, bz), stone = this.stone ||= Uint8Array.from({length: nx * nz}, (_, o) => this.free(X(o), Z(o)) > 0 && paved(X(o), Z(o)) < 0 ? 1 : 0), cost = new Float64Array(nx * nz).fill(1e9), done = new Uint8Array(nx * nz), from = new Int32Array(nx * nz).fill(-1), heap = [[0, s]]; cost[s] = 0;
    const up = v => { let i = heap.push(v) - 1; while (i) { const p = i - 1 >> 1; if (heap[p][0] <= heap[i][0]) break; [heap[p], heap[i]] = [heap[i], heap[p]]; i = p; } }, pop = () => { const v = heap[0], e = heap.pop(); if (heap.length) { heap[0] = e; let i = 0; for (;;) { let m = i, a = i * 2 + 1; for (const q of [a, a + 1]) if (q < heap.length && heap[q][0] < heap[m][0]) m = q; if (m === i) break; [heap[m], heap[i]] = [heap[i], heap[m]]; i = m; } } return v; };
    while (heap.length) { const [, o] = pop(); if (o === t) break; if (done[o]) continue; done[o] = 1; const i = o % nx, j = o / nx | 0; for (let dz = -1; dz <= 1; dz++) for (let dx = -1; dx <= 1; dx++) { if (!dx && !dz) continue; const u = i + dx, v = j + dz; if (u < 0 || v < 0 || u >= nx || v >= nz) continue; const q = v * nx + u, d = this.free(X(q), Z(q)); if (d < r + spare && q !== t && Math.hypot(X(q) - ax, Z(q) - az) > .9 && Math.hypot(X(q) - bx, Z(q) - bz) > .9 || d < r * .8 && q !== t) continue; const n = cost[o] + (dx && dz ? 1.414 : 1) * (1 + .35 * smooth(1.1, r, d)) * (stone[q] ? 1 : 1.25); if (n < cost[q]) { cost[q] = n; from[q] = o; up([n + Math.hypot(X(q) - bx, Z(q) - bz) / c, q]); } } }
    if (from[t] < 0) return null; const L = [[bx, bz]]; for (let o = from[t]; o !== s && o >= 0; o = from[o]) L.push([X(o), Z(o)]); L.push([ax, az]); L.reverse(); const out = [L[0]]; let i = 0; while (i < L.length - 1) { let j = Math.min(L.length - 1, i + 40); while (j > i + 1 && !this.clear(...L[i], ...L[j], r * .96)) j--; out.push(L[j]); i = j; } return out;
  }
  /** keeps a camera above the ground, inside of the scenery and out of walls. p and target: {x, y, z}, p is changed */
  clampCamera(p, target, {margin = .28, outside = 5} = {}) {
    const e = inside(p.x, p.z); if (e < -outside) { const a = Math.atan2(p.x, -p.z), r = edge(a) + outside / .8, k = Math.hypot(p.x, p.z); p.x *= r / k; p.z *= r / k; } const h = e > 0 ? height(p.x, p.z) : -2.2; if (p.y < h + margin) p.y = h + margin; if (p.y > 26) p.y = 26;
    let t = 1; const dx = p.x - target.x, dy = p.y - target.y, dz = p.z - target.z; for (const c of this.colliders) { if (!c.solid) continue; const h = Math.min(hit(c, target, dx, dy, dz, margin), hit(c, target, dx, dy, dz, .06)); if (h < t) t = h; } if (t < 1) { t = Math.max(t, .05); p.x = target.x + dx * t; p.z = target.z + dz * t; p.y = Math.max(target.y + dy * t, height(p.x, p.z) + margin); } return p;
  }
}
/** share of the way from o along d until a collider (grown by m) is met */
function hit(c, o, dx, dy, dz, m) {
  let a = 0, b = 1; const slab = (p, d, lo, hi) => { if (Math.abs(d) < 1e-7) { if (p < lo || p > hi) a = 2; return; } let u = (lo - p) / d, v = (hi - p) / d; if (u > v) [u, v] = [v, u]; if (u > a) a = u; if (v < b) b = v; }; slab(o.y, dy, c.y0 - m, c.y1 + m); const x = o.x - c.x, z = o.z - c.z;
  if (c.type === 'box') { const s = Math.sin(c.ry), k = Math.cos(c.ry); slab(x * k - z * s, dx * k - dz * s, -c.hx - m, c.hx + m); slab(x * s + z * k, dx * s + dz * k, -c.hz - m, c.hz + m); } else { const r = c.r + m, A = dx * dx + dz * dz, B = x * dx + z * dz, C = x * x + z * z - r * r, q = B * B - A * C; if (q < 0 || A < 1e-9) { if (C > 0) return 2; } else { const s = Math.sqrt(q); a = Math.max(a, (-B - s) / A); b = Math.min(b, (-B + s) / A); } } return a <= b && a > 0 ? a : 2;
}
