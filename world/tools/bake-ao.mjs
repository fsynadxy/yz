// 离线烘焙环境遮蔽：建筑每个顶点一个值（src/ao.js），地面一张俯视图（assets/floor.webp）。改过模型之后重跑：npm run bake:ao
import * as THREE from 'three'; import {MeshBVH} from 'three-mesh-bvh'; import {Worker, isMainThread, parentPort, workerData} from 'worker_threads'; import fs from 'fs'; import sharp from 'sharp';
import {build, PARTS} from '../src/build.js'; import {BOX, height, inside, random, clamp} from '../src/layout.js';
const RAYS = 56, FAR = 2.6, N = 4, CELL = .2, nx = Math.round(BOX.w / CELL), nz = Math.round(BOX.d / CELL);
const {kits} = build(), jobs = PARTS.filter(p => p[1]).map(p => p[0]);
if (isMainThread) {
  const t = Date.now(), W = await Promise.all(Array.from({length: N}, (_, i) => new Promise((ok, no) => { const w = new Worker(new URL(import.meta.url), {workerData: i}); w.on('message', ok); w.on('error', no); }))), parts = {}; let total = 0;
  for (const n of jobs) { const c = kits[n].P.length / 3, a = new Uint8Array(c); for (const w of W) { const q = w.parts[n]; for (let i = w.i, k = 0; i < c; i += N, k++) a[i] = q[k]; } parts[n] = Buffer.from(a).toString('base64'); total += c; }
  fs.writeFileSync(new URL('../src/ao.js', import.meta.url), `// 由 tools/bake-ao.mjs 生成，不要手改。每个顶点一个字节的环境遮蔽。\nexport const AO = ${JSON.stringify({parts})};\n`);
  const f = Buffer.alloc(nx * nz); for (const w of W) w.floor.forEach((v, k) => { f[w.i + k * N] = v; }); await sharp(f, {raw: {width: nx, height: nz, channels: 1}}).blur(.7).webp({quality: 90}).toFile(new URL('../assets/floor.webp', import.meta.url).pathname); console.log('顶点', total, '地面', nx, 'x', nz, '用时', ((Date.now() - t) / 1000).toFixed(1), 's');
} else {
  // everything that can stand in the way
  const P = [], I = []; for (const [n] of PARTS) { if (n === '垂星' || n === '木') continue; const k = kits[n], o = P.length / 3; for (const v of k.P) P.push(v); for (const v of k.I) I.push(v + o); } const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(P), 3)); g.setIndex(I); const bvh = new MeshBVH(g), r = random(5 + workerData);
  const dirs = Array.from({length: RAYS}, (_, i) => { const u = (i + .5) / RAYS, a = i * 2.399963, s = Math.sqrt(u); return [Math.cos(a) * s, Math.sin(a) * s, Math.sqrt(1 - u)]; }), ray = new THREE.Ray(), n = new THREE.Vector3(), t = new THREE.Vector3(), b = new THREE.Vector3();
  const see = (x, y, z, nx, ny, nz) => { n.set(nx, ny, nz); t.set(Math.abs(n.y) > .9 ? 1 : 0, Math.abs(n.y) > .9 ? 0 : 1, 0).cross(n).normalize(); b.crossVectors(n, t); const a = r() * 6.283, ca = Math.cos(a), sa = Math.sin(a); let s = 0; ray.origin.set(x, y, z).addScaledVector(n, .012); for (const [u, v, w] of dirs) { const p = u * ca - v * sa, q = u * sa + v * ca; ray.direction.set(t.x * p + b.x * q + n.x * w, t.y * p + b.y * q + n.y * w, t.z * p + b.z * q + n.z * w); const h = bvh.raycastFirst(ray, THREE.DoubleSide, 0, FAR); s += h ? Math.pow(clamp(h.distance / FAR), .7) : 1; } return s / RAYS; };
  // floors (paving, cobble, turf) have few vertices and take their shade from the map instead
  const parts = {}; for (const m of jobs) { const k = kits[m], c = k.P.length / 3, a = []; for (let i = workerData; i < c; i += N) { if ([2, 4, 6].includes(k.M[i * 4])) { a.push(255); continue; } const v = see(          k.P[i * 3], k.P[i * 3 + 1], k.P[i * 3 + 2], k.N[i * 3], k.N[i * 3 + 1], k.N[i * 3 + 2]); a.push(Math.round(clamp(.10 + v * .96) * 255)); } parts[m] = a; }
  const floor = []; for (let i = workerData; i < nx * nz; i += N) { const x = BOX.x + (i % nx + .5) * CELL, z = BOX.z + ((i / nx | 0) + .5) * CELL; floor.push(inside(x, z) < -.3 ? 255 : Math.round(clamp(.06 + see(x, height(x, z) + .05, z, 0, 1, 0)) * 255)); } parentPort.postMessage({i: workerData, parts, floor});
}
