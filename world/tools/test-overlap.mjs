// 找重叠的面：两层平行的表面几乎在同一个平面上、又都露在外面，在真机上会闪烁（z-fighting）。node tools/test-overlap.mjs [-v]
// 从上往下、从四个方向水平打密集的射线，找间隔小于 GAP 的两层。嵌线和星形花纹有意高出地面 3 毫米以上，不算。
import * as THREE from 'three'; import {MeshBVH} from 'three-mesh-bvh'; import {build, PARTS} from '../src/build.js'; import {BOX, inside} from '../src/layout.js';
const GAP = .0025, STEP = .06, {kits} = build(), P = [], I = [], own = []; for (const [n] of PARTS) { if (n === '木') continue; const k = kits[n], o = P.length / 3; for (const v of k.P) P.push(v); for (let i = 0; i < k.I.length; i += 3) { I.push(k.I[i] + o, k.I[i + 1] + o, k.I[i + 2] + o); own.push(n); } }
const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(P), 3)); g.setIndex(I); const bvh = new MeshBVH(g, {indirect: true}), ray = new THREE.Ray(), cells = {}; let n = 0;
const look = (ox, oy, oz, dx, dy, dz, far) => {
  ray.origin.set(ox, oy, oz); ray.direction.set(dx, dy, dz); const h = bvh.raycast(ray, THREE.DoubleSide, 0, far).sort((a, b) => a.distance - b.distance);
  for (let i = 0; i + 1 < h.length; i++) {
    const a = h[i], b = h[i + 1], d = b.distance - a.distance; if (d > GAP || a.faceIndex === b.faceIndex || a.face.normal.dot(b.face.normal) < .9995 || a.face.normal.dot(ray.direction) > -.3) continue; if (i && a.distance - h[i - 1].distance < .04) continue;          // something lies right in front: nobody sees it
    const c = a.point; if (inside(c.x, c.z) < -1) continue; const key = [own[a.faceIndex], own[b.faceIndex]].sort().join(' 与 '), id = key + '|' + a.face.normal.toArray().map(v => Math.round(v * 4)) + '|' + [c.x, c.y, c.z].map(w => Math.round(w / 1.2)).join(','), s = cells[id] ||= {key, n: 0, d: 0, box: [9e9, -9e9, 9e9, -9e9, 9e9, -9e9], nor: a.face.normal.toArray().map(v => +v.toFixed(1)).join(',')}; s.n++; s.d = Math.max(s.d, d); [c.x, c.y, c.z].forEach((w, j) => { s.box[2 * j] = Math.min(s.box[2 * j], w); s.box[2 * j + 1] = Math.max(s.box[2 * j + 1], w); }); n++;
  }
};
for (let x = BOX.x; x < BOX.x + BOX.w; x += STEP) for (let z = BOX.z; z < BOX.z + BOX.d; z += STEP) if (inside(x, z) > -.5) look(x + .0113, 30, z + .0077, 0, -1, 0, 60);
for (let y = -2.4; y < 7; y += .07) { for (let x = BOX.x; x < BOX.x + BOX.w; x += .07) { look(x + .0113, y + .0037, BOX.z - 1, 0, 0, 1, BOX.d + 2); look(x + .0113, y + .0037, BOX.z + BOX.d + 1, 0, 0, -1, BOX.d + 2); } for (let z = BOX.z; z < BOX.z + BOX.d; z += .07) { look(BOX.x - 1, y + .0037, z + .0077, 1, 0, 0, BOX.w + 2); look(BOX.x + BOX.w + 1, y + .0037, z + .0077, -1, 0, 0, BOX.w + 2); } }
const C = Object.values(cells).filter(c => c.n > 1).sort((a, b) => b.n - a.n), F = (a, d) => a.map(v => v.toFixed(d)).join('..'); if (process.argv.includes('-v')) for (const c of C.slice(0, 80)) console.log('  ', c.key, c.n, '点 朝向', c.nor, 'x', F(c.box.slice(0, 2), 2), 'y', F(c.box.slice(2, 4), 3), 'z', F(c.box.slice(4), 2), '间隔', (c.d * 1000).toFixed(2)); const sum = C.reduce((s, c) => s + c.n, 0);
console.log(C.length ? `失败 ${C.length} 片重叠，共 ${sum} 个采样点` : '通过 没有会闪烁的重叠面'); process.exit(C.length ? 1 : 0);
