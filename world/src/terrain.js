// 地面、崖壁、石块、晶石，以及草和花要用的地面图。
import * as THREE from 'three';
import {Kit} from './geo.js';
import {PLAN as P, G, D, random, clamp, mix, smooth, soil, height, paved, pool, inside, edge, polar, noise, fbm, PATHS, pathDist, bearing} from './layout.js';
import {C, flames} from './architecture.js';

const hexmix = (a, b, t) => { const p = parseInt(a.slice(1), 16), q = parseInt(b.slice(1), 16); return [16, 8, 0].map(s => mix(p >> s & 255, q >> s & 255, clamp(t))); };
/** colour of the turf: silver sage with lilac in the hollows */
export function turf(x, z) { const a = fbm(x * .10 + 5, z * .10, 3), b = fbm(x * .37, z * .37 + 9, 2); return hexmix('#7f93a8', '#a3b7a4', .5 + a * .9 + b * .35); }

export function ground(k, seg = 176, rows = 24) {
  const r0 = 13.12, V = []; k.use('#ffffff', 'ground'); for (let j = 0; j <= rows; j++) { const s = j / rows, row = []; for (let i = 0; i < seg; i++) { const a = i / seg * Math.PI * 2, R = edge(a), r = r0 + (R - r0) * (s * .82 + s * s * .18), [x, z] = polar(r, a); let y = soil(x, z); const w = paved(x, z); if (w < 0) y -= .07 * smooth(0, -.3, w); if (Math.abs(x) < P.south.half + .25 && z > P.south.z0 - .6 && z < P.south.z1 + .3) y -= .75; if (Math.abs(x) < P.north.half + .3 && z < P.north.z0 + .5 && z > P.north.z1 - .4) y -= .8; row.push([x, y, z]); } V.push(row); }
  const id = V.map((row, j) => row.map(([x, y, z], i) => { const e = .35, nx = soil(x - e, z) - soil(x + e, z), nz = soil(x, z - e) - soil(x, z + e), w = paved(x, z), t = turf(x, z), rim = smooth(2.6, .2, inside(x, z)), dirt = smooth(.55, -.1, w) * .55, c = [178, 166, 182], q = [150, 144, 178]; k.rgb = t.map((v, n) => mix(mix(v, c[n], dirt), q[n], rim * .7)); return k.v(x, y, z, nx, 2 * e, nz, x, z, 0, 1 - .20 * smooth(.5, -.05, w)); }));
  for (let j = 0; j < rows; j++) for (let i = 0; i < seg; i++) { const n = (i + 1) % seg; k.tri(id[j][i], id[j + 1][n], id[j + 1][i]); k.tri(id[j][i], id[j][n], id[j + 1][n]); }
  // cobbled garden paths, slightly uneven at the edges
  for (const q of PATHS) { k.use(C.stone, 'cobble'); const s = q.s, L = []; let run = 0; for (let i = 0; i < s.length; i++) { const a = s[Math.max(i - 1, 0)], b = s[Math.min(i + 1, s.length - 1)], dx = b[0] - a[0], dz = b[1] - a[1], l = Math.hypot(dx, dz), nx = dz / l, nz = -dx / l; if (i) run += Math.hypot(s[i][0] - s[i - 1][0], s[i][1] - s[i - 1][1]); L.push([-1, -.5, .5, 1].map(t => { const w = q.w * t * (1 + .10 * noise(run * 1.3, t * 5 + q.w * 9)), x = s[i][0] + nx * w, z = s[i][1] + nz * w; return k.v(x, height(x, z) > G - .001 && Math.hypot(x, z) < 13.2 ? G + .012 : soil(x, z) + (Math.abs(t) === 1 ? .012 : .045), z, 0, 1, 0, x, z, 0, Math.abs(t) === 1 ? .72 : 1); })); } for (let i = 0; i + 1 < L.length; i++) for (let j = 0; j < 3; j++) k.quad(L[i][j], L[i + 1][j], L[i + 1][j + 1], L[i][j + 1]); }
}
/** cliffs: leaning rock faces which vanish into the clouds */
export function cliff(k, seg = 120) {
  const lv = [0, .35, 1.1, 2.4, 4.4, 7, 10, 14, 19], V = lv.map((d, j) => Array.from({length: seg}, (_, i) => { const a = i / seg * Math.PI * 2, R = edge(a), t = d / 19, u = Math.sin(a) * 7, v = Math.cos(a) * 7, bulge = 1.5 * noise(u * .8 + 3, v * .8 + d * .22) + 1.0 * noise(u * 2.3, v * 2.3 + d * .5), r = R + (j ? .30 + bulge * smooth(0, 2.4, d) - 7.5 * t * t - 1.2 * t : 0), [x, z] = polar(r, a), [ex, ez] = polar(R, a); return [x, soil(ex, ez) - d - (j ? .35 * noise(u * 3 + j, v * 3) : 0), z]; }));
  for (let j = 0; j + 1 < V.length; j++) for (let i = 0; i < seg; i++) { const a = V[j][i], b = V[j][(i + 1) % seg], c = V[j + 1][(i + 1) % seg], d = V[j + 1][i], t = noise(i * .31, j * .7); k.use(j < 2 ? '#9fa3b0' : t > .1 ? '#a39dc2' : '#938db6', 'rock'); const ao = [1 - .02 * lv[j], 1 - .025 * lv[j + 1]].map(v => clamp(v, .5, 1)); k.poly([a, d, c], 0, [ao[0], ao[1], ao[1]], i * .13); k.poly([a, c, b], 0, [ao[0], ao[1], ao[0]], i * .13); }
}
const free = (x, z, m = .3) => paved(x, z) > m && Math.hypot(x, z) > 13.6;
export function rocks(k, n = 74) {
  const r = random(21); let c = 0, guard = 0; while (c < n && guard++ < 3000) { const a = r() * Math.PI * 2, far = r() < .72, R = edge(a), q = far ? R - r.range(-.2, 3.4) : r.range(14.5, R - 3), [x, z] = polar(q, a), s = (far ? r.range(.35, 1.35) : r.range(.18, .55)); if (!free(x, z, s * .8 + .15) || Math.hypot(x - P.tree.x, z - P.tree.z) < 2.2) continue; k.use(r.pick(['#aaa4c6', '#9e98bd', '#b4aec9']), 'rock'); k.at(x, soil(x, z) - s * .10, z, r() * 6, () => k.rock(s, c + 40, r.range(.55, .95), s > .8 ? 2 : 1), r.range(-.2, .2), r.range(-.2, .2)); c++; }
}
export const GEMS = [[-7.6, -16.6, 1.05], [8.6, -17.4, .9], [23.4, 6.9, 1.35], [22.9, .9, 1.0], [-24.9, -3.6, 1.1], [-15.6, -15.6, .9], [19.2, -17.2, 1.15], [6.0, 24.4, .8], [-6.4, 31.2, .95], [7.4, 38.4, 1.1], [-13.8, 13.4, .9], [15.6, 12.2, .85], [-7.2, 44.6, 1.2], [-17.6, 9.6, .7]];
export function gems(k) { const r = random(55); for (const [x, z, s] of GEMS) k.at(x, soil(x, z) - .08, z, r() * 6, () => { const n = 5 + (r() * 4 | 0); for (let i = 0; i < n; i++) { const a = i ? r() * 6.28 : 0, q = i ? r.range(.16, .42) * s : 0, h = (i ? r.range(.35, .8) : 1.25) * s; k.use(r.pick(['#a9b4f4', '#b9b2f0', '#c6cdf8']), 'plain', 'crystal', r.range(.3, 1)); k.at(Math.sin(a) * q, 0, -Math.cos(a) * q, a, () => k.crystal((i ? r.range(.055, .10) : .125) * s, h, 6, .26), -r.range(.1, .55) * (i ? 1 : .15), 0); } }); }

/** view from above for grass and lamps. R height, G how much may grow, B tone, A lamp light on the ground */
export const BOX = {x: -33, z: -34, w: 66, d: 90};
export function groundMap(nx = 198, nz = 270) {
  const a = new Uint16Array(nx * nz * 4), H = THREE.DataUtils.toHalfFloat, L = flames(); for (let j = 0; j < nz; j++) for (let i = 0; i < nx; i++) {
    const x = BOX.x + (i + .5) / nx * BOX.w, z = BOX.z + (j + .5) / nz * BOX.d, e = inside(x, z), o = (j * nx + i) * 4; if (e < -.5) { a[o] = H(-3); a[o + 3] = 0; continue; } const w = paved(x, z), g = Math.hypot(x, z) < 13.5 ? 0 : smooth(.02, .42, w) * smooth(.2, 1.2, e) * clamp(.72 + .75 * fbm(x * .16 + 2, z * .16 + 11, 2)); let l = 0; for (const f of L) { const d = (x - f.x) ** 2 + (z - f.z) ** 2; l += Math.exp(-d / 3.2) * f.w; }
    a[o] = H(soil(x, z)); a[o + 1] = H(g * (Math.hypot(x - P.tree.x, z - P.tree.z) < 1.2 ? 0 : 1)); a[o + 2] = H(.5 + .5 * fbm(x * .10 + 5, z * .10, 3) + .2 * fbm(x * .37, z * .37 + 9, 2)); a[o + 3] = H(Math.min(l, 1.5));
  }
  const t = new THREE.DataTexture(a, nx, nz, THREE.RGBAFormat, THREE.HalfFloatType); t.magFilter = t.minFilter = THREE.LinearFilter; t.needsUpdate = true; return t;
}
