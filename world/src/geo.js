// 建模工具：把所有静态构件堆进一份顶点数据。每个顶点带 法线、贴图坐标（米）、颜色 + 遮蔽、材质编号 + 类别 + 灯光 + 棱边。
import * as THREE from 'three';
import {clamp, random, fbm} from './layout.js';

export const TILE = {plain: 0, wall: 1, paving: 2, rock: 3, ground: 4, bark: 5, cobble: 6, mosaic: 7}, METRES = [2.2, 2.4, 4, 6.5, 4.6, 1.7, 3, 2.4];   // one repeat of each painted tile
export const KIND = {stone: 0, gold: 1, silver: 2, crystal: 3, light: 4, leaf: 5};
const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), _p = V(), _n = V(), _a = V(), _b = V(), _c = V(), _m = new THREE.Matrix4(), _q = new THREE.Quaternion(), _e = new THREE.Euler(), _s = V(1, 1, 1);

export class Kit {
  constructor() { this.P = []; this.N = []; this.U = []; this.C = []; this.M = []; this.W = []; this.I = []; this.m = new THREE.Matrix4(); this.nm = new THREE.Matrix3(); this.stack = []; this.flip = false; this.rgb = [200, 200, 200]; this.layer = 0; this.kind = 0; this.lamp = 0; this.sway = 0; this.uvk = 1 / METRES[0]; this.shade = null; }
  /** colour, painted tile and kind for everything that follows */
  use(hex, tile = 'plain', kind = 'stone', lamp = 0) { const c = parseInt(hex.slice(1), 16); this.rgb = [c >> 16, c >> 8 & 255, c & 255]; this.layer = TILE[tile]; this.kind = KIND[kind]; this.lamp = lamp; this.uvk = 1 / METRES[this.layer]; return this; }
  /** runs f with the origin moved to x, y, z and turned by ry (rx, rz) */
  at(x, y, z, ry, f, rx = 0, rz = 0, s = 1) { this.stack.push([this.m.clone(), this.flip]); this.m.multiply(_m.compose(_p.set(x, y, z), _q.setFromEuler(_e.set(rx, ry, rz, 'YXZ')), typeof s === 'number' ? _s.set(s, s, s) : _s.set(...s))); this.flip = this.m.determinant() < 0; this.nm.getNormalMatrix(this.m); f(this); [this.m, this.flip] = this.stack.pop(); this.nm.getNormalMatrix(this.m); return this; }
  v(x, y, z, nx, ny, nz, u, w, edge = 0, ao = 1) {
    _p.set(x, y, z).applyMatrix4(this.m); _n.set(nx, ny, nz).applyMatrix3(this.nm).normalize(); const i = this.P.length / 3; this.P.push(_p.x, _p.y, _p.z); this.N.push(_n.x, _n.y, _n.z); this.U.push(u * this.uvk, w * this.uvk); if (this.shade) ao *= this.shade(_p, _n);
    this.C.push(this.rgb[0], this.rgb[1], this.rgb[2], clamp(ao) * 255); this.M.push(this.layer, this.kind, clamp(this.lamp) * 255, clamp(edge) * 255); this.W.push(this.sway); return i;
  }
  tri(a, b, c) { if (this.flip) this.I.push(a, c, b); else this.I.push(a, b, c); }
  quad(a, b, c, d) { this.tri(a, b, c); this.tri(a, c, d); }
  /** flat polygon, corners as [x, y, z] in counter-clockwise order, edge and ao per corner */
  poly(q, edge = 0, ao = 1, uvo = 0) {
    _a.set(...q[1]).sub(_c.set(...q[0])); _b.set(...q[2]).sub(_c); _a.cross(_b).normalize(); const nx = _a.x, ny = _a.y, nz = _a.z, ax = Math.abs(nx), ay = Math.abs(ny), az = Math.abs(nz);
    const id = q.map(([x, y, z], i) => { const [u, w] = ay > ax && ay > az ? [x, z] : ax > az ? [nx > 0 ? -z : z, y] : [nz > 0 ? x : -x, y]; return this.v(x, y, z, nx, ny, nz, u + uvo, w, Array.isArray(edge) ? edge[i] : edge, Array.isArray(ao) ? ao[i] : ao); }); for (let i = 1; i + 1 < q.length; i++) this.tri(id[0], id[i], id[i + 1]); return id;
  }
  /** block standing on y = 0, bevelled edges catch the light */
  box(w, h, d, b = 0, uvo = 0, ao0 = 1) {
    const x = w / 2, z = d / 2; if (!b) { this.poly([[-x, 0, z], [x, 0, z], [x, h, z], [-x, h, z]], 0, [ao0, ao0, 1, 1], uvo); this.poly([[x, 0, -z], [-x, 0, -z], [-x, h, -z], [x, h, -z]], 0, [ao0, ao0, 1, 1], uvo); this.poly([[x, 0, z], [x, 0, -z], [x, h, -z], [x, h, z]], 0, [ao0, ao0, 1, 1], uvo); this.poly([[-x, 0, -z], [-x, 0, z], [-x, h, z], [-x, h, -z]], 0, [ao0, ao0, 1, 1], uvo); this.poly([[-x, h, z], [x, h, z], [x, h, -z], [-x, h, -z]], 0, 1, uvo); return this; }
    const X = x - b, Z = z - b, H = h - b, a = [ao0, ao0, 1, 1];
    this.poly([[-X, 0, z], [X, 0, z], [X, H, z], [-X, H, z]], 0, a, uvo); this.poly([[X, 0, -z], [-X, 0, -z], [-X, H, -z], [X, H, -z]], 0, a, uvo); this.poly([[x, 0, Z], [x, 0, -Z], [x, H, -Z], [x, H, Z]], 0, a, uvo); this.poly([[-x, 0, -Z], [-x, 0, Z], [-x, H, Z], [-x, H, -Z]], 0, a, uvo); this.poly([[-X, h, Z], [X, h, Z], [X, h, -Z], [-X, h, -Z]], 0, 1, uvo);
    this.poly([[-X, H, z], [X, H, z], [X, h, Z], [-X, h, Z]], 1); this.poly([[X, H, -z], [-X, H, -z], [-X, h, -Z], [X, h, -Z]], 1); this.poly([[x, H, Z], [x, H, -Z], [X, h, -Z], [X, h, Z]], 1); this.poly([[-x, H, -Z], [-x, H, Z], [-X, h, Z], [-X, h, -Z]], 1);
    for (const [sx, sz] of [[1, 1], [1, -1], [-1, -1], [-1, 1]]) { const p = [sx * X, 0, sz * z], q = [sx * x, 0, sz * Z], P = [sx * X, H, sz * z], Q = [sx * x, H, sz * Z], T = [sx * X, h, sz * Z]; if (sx * sz > 0) { this.poly([p, q, Q, P], 1, a); this.poly([P, Q, T], 1); } else { this.poly([q, p, P, Q], 1, a); this.poly([Q, P, T], 1); } }
    return this;
  }
  /** turned shape. profile: [radius, y, edge?] from the bottom up (outside to the right). a0, a1: bearing range */
  lathe(q, n = 24, {a0 = 0, a1 = Math.PI * 2, smooth = 0, caps = false, ao = null, flat = false} = {}) {
    const seg = []; for (let i = 0; i + 1 < q.length; i++) { const dr = q[i + 1][0] - q[i][0], dy = q[i + 1][1] - q[i][1], l = Math.hypot(dr, dy) || 1; seg.push([dy / l, -dr / l, l]); }
    let run = 0; for (let i = 0; i < seg.length; i++) {
      const [p0, p1] = [q[i], q[i + 1]], [nr, ny, l] = seg[i], near = (j, k) => { const s = seg[j]; return s && smooth && s[0] * nr + s[1] * ny > Math.cos(smooth) ? [s[0] + nr, s[1] + ny] : [nr, ny]; }, n0 = near(i - 1), n1 = near(i + 1), rm = Math.max(p0[0], p1[0]), eg = l < .10 && (p0[2] || p1[2]) ? Math.max(p0[2] || 0, p1[2] || 0) : 0; if (l < 1e-6) continue; const id = [];          // only narrow bevels catch a highlight
      for (let k = 0; k <= n; k++) {
        const a = a0 + (a1 - a0) * k / n, s = Math.sin(a), c = -Math.cos(a);
        if (flat && k < n) { const m = a0 + (a1 - a0) * (k + .5) / n, ms = Math.sin(m), mc = -Math.cos(m), a2 = a0 + (a1 - a0) * (k + 1) / n, s2 = Math.sin(a2), c2 = -Math.cos(a2), f = (p, S, Cc, nn, u) => this.v(p[0] * S, p[1], p[0] * Cc, nn[0] * ms, nn[1], nn[0] * mc, u * rm, run + (p === p1 ? l : 0), eg, ao ? ao(p[1], a) : 1); const A = f(p0, s, c, n0, a), B = f(p0, s2, c2, n0, a2), Cq = f(p1, s2, c2, n1, a2), Dq = f(p1, s, c, n1, a); this.quad(A, Dq, Cq, B); }
        if (!flat) id.push(this.v(p0[0] * s, p0[1], p0[0] * c, n0[0] * s, n0[1], n0[0] * c, a * rm, run, eg, ao ? ao(p0[1], a) : 1), this.v(p1[0] * s, p1[1], p1[0] * c, n1[0] * s, n1[1], n1[0] * c, a * rm, run + l, eg, ao ? ao(p1[1], a) : 1));
      }
      if (!flat) for (let k = 0; k < n; k++) { const j = k * 2; if (p0[0] > 1e-5) this.tri(id[j], id[j + 1], id[j + 2]); if (p1[0] > 1e-5) this.tri(id[j + 1], id[j + 3], id[j + 2]); } run += l;
    }
    if (caps) for (const [a, s] of [[a0, 1], [a1, -1]]) { const S = Math.sin(a), C = -Math.cos(a), pts = q.map(p => new THREE.Vector2(p[0], p[1])), T = THREE.ShapeUtils.triangulateShape(THREE.ShapeUtils.isClockWise(pts) ? pts.slice().reverse() : pts, []), pp = THREE.ShapeUtils.isClockWise(pts) ? pts.slice().reverse() : pts, id = pp.map(p => this.v(p.x * S, p.y, p.x * C, -Math.cos(a) * s, 0, -Math.sin(a) * s, p.x, p.y)); for (const t of T) { _a.set(0, 0, 0); const [i, j, k] = t; if (s > 0) this.tri(id[i], id[k], id[j]); else this.tri(id[i], id[j], id[k]); } }
    return this;
  }
  /** flat ring or disc facing up, texture laid out as seen from above */
  ringTop(r0, r1, y, n = 48, a0 = 0, a1 = Math.PI * 2, e0 = 0, e1 = 0, rows = 1) {
    let prev = null; for (let j = 0; j <= rows; j++) { const r = r0 + (r1 - r0) * j / rows, id = []; for (let k = 0; k <= n; k++) { const a = a0 + (a1 - a0) * k / n, x = r * Math.sin(a), z = -r * Math.cos(a); id.push(this.v(x, y, z, 0, 1, 0, x, z, j === 0 ? e0 : j === rows ? e1 : 0)); } if (prev) for (let k = 0; k < n; k++) { if (r0 > 0 || j > 1) this.tri(prev[k], prev[k + 1], id[k]); this.tri(prev[k + 1], id[k + 1], id[k]); } prev = id; } return this;
  }
  /** moulding along a path. path: [x, y, z] points, prof: [side, up, edge?] in either direction. up: direction which stays upright */
  sweep(path, prof, {closed = false, up = [0, 1, 0], caps = true, hard = .5, ao = null} = {}) {
    let area = 0; prof.forEach((p, i) => { const q = prof[(i + 1) % prof.length]; area += p[0] * q[1] - q[0] * p[1]; }); if (area < 0) prof = prof.slice().reverse();          // the outside has to lie on the right hand of the outline
    const n = path.length, U = V(...up), pts = path.map(p => V(...p)), T = [], L = [0]; for (let i = 0; i < n; i++) { const a = pts[closed ? (i - 1 + n) % n : Math.max(i - 1, 0)], b = pts[i], c = pts[closed ? (i + 1) % n : Math.min(i + 1, n - 1)], d0 = V().subVectors(b, a), d1 = V().subVectors(c, b); if (d0.lengthSq() < 1e-12) d0.copy(d1); if (d1.lengthSq() < 1e-12) d1.copy(d0); d0.normalize(); d1.normalize(); T.push([d0, d1]); if (i) L.push(L[i - 1] + pts[i].distanceTo(pts[i - 1])); } if (closed) L.push(L[n - 1] + pts[0].distanceTo(pts[n - 1]));
    const frame = (i, k) => { const [d0, d1] = T[i], sharp = d0.dot(d1) < hard, d = sharp ? (k ? d1 : d0) : V().addVectors(d0, d1).normalize(), m = V().addVectors(d0, d1).normalize(), S = V().crossVectors(d, U).normalize(), Sm = V().crossVectors(m, U).normalize(), w = 1 / Math.max(.35, m.dot(d1)); return {S, Sm, w, B: V().crossVectors(S, d).normalize()}; };
    let run = 0; for (let j = 0; j + 1 < prof.length; j++) {
      const p = prof[j], q = prof[j + 1], ds = q[0] - p[0], du = q[1] - p[1], l = Math.hypot(ds, du); if (l < 1e-6) continue; const ns = du / l, nu = -ds / l, eg = l < .10 && (p[2] || q[2]) ? 1 : 0;
      for (let i = 0; i < (closed ? n : n - 1); i++) { const i1 = (i + 1) % n, f0 = frame(i, 1), f1 = frame(i1, 0), put = (f, k, r, len, e) => { const x = pts[k]; return this.v(x.x + f.Sm.x * r[0] * f.w + f.B.x * r[1], x.y + f.Sm.y * r[0] * f.w + f.B.y * r[1], x.z + f.Sm.z * r[0] * f.w + f.B.z * r[1], f.S.x * ns + f.B.x * nu, f.S.y * ns + f.B.y * nu, f.S.z * ns + f.B.z * nu, len, run + e, eg, ao ? ao(r[1]) : 1); }; const a = put(f0, i, p, L[i], 0), b = put(f1, i1, p, L[i + 1], 0), c = put(f1, i1, q, L[i + 1], l), d = put(f0, i, q, L[i], l); this.quad(a, b, c, d); }
      run += l;
    }
    if (caps && !closed) for (const [i, k, s] of [[0, 1, -1], [n - 1, 0, 1]]) { const f = frame(i, k), d = T[i][k], x = pts[i], P2 = prof.map(r => new THREE.Vector2(r[0], r[1])); if (P2[0].distanceTo(P2.at(-1)) < 1e-6) P2.pop(); const cw = THREE.ShapeUtils.isClockWise(P2), o = cw ? P2.slice().reverse() : P2, id = o.map(r => this.v(x.x + f.S.x * r.x + f.B.x * r.y, x.y + f.S.y * r.x + f.B.y * r.y, x.z + f.S.z * r.x + f.B.z * r.y, d.x * s, d.y * s, d.z * s, r.x, r.y)); for (const t of THREE.ShapeUtils.triangulateShape(o, [])) if (s > 0) this.tri(id[t[0]], id[t[2]], id[t[1]]); else this.tri(id[t[0]], id[t[1]], id[t[2]]); }
    return this;
  }
  /** flat shape with thickness along z. outer and holes: [x, y] points */
  extrude(outer, holes = [], depth = .2, b = .02, ao = null) {
    const ccw = q => { const p = q.map(r => new THREE.Vector2(r[0], r[1])); return THREE.ShapeUtils.isClockWise(p) ? p.reverse() : p; }, O = ccw(outer), H = holes.map(h => ccw(h).reverse()), z = depth / 2;
    const inset = q => q.map((p, i) => { const a = q[(i - 1 + q.length) % q.length], c = q[(i + 1) % q.length], d0 = p.clone().sub(a).normalize(), d1 = c.clone().sub(p).normalize(), n0 = new THREE.Vector2(-d0.y, d0.x), n1 = new THREE.Vector2(-d1.y, d1.x), m = n0.clone().add(n1); if (m.lengthSq() < 1e-6) m.copy(n0); m.normalize(); return p.clone().addScaledVector(m, b / Math.max(.4, m.dot(n0))); });
    const Oi = b ? inset(O) : O, Hi = b ? H.map(inset) : H, all = [Oi, ...Hi].flat(), T = THREE.ShapeUtils.triangulateShape(Oi, Hi), g = p => ao ? ao(p.x, p.y) : 1;
    for (const s of [1, -1]) { const id = all.map(p => this.v(p.x, p.y, s * z, 0, 0, s, s * p.x, p.y, 0, g(p))); for (const t of T) if (s > 0) this.tri(id[t[0]], id[t[1]], id[t[2]]); else this.tri(id[t[0]], id[t[2]], id[t[1]]); }
    const rim = (q, qi) => { const n = q.length; let run = 0; for (let i = 0; i < n; i++) { const p = q[i], r = q[(i + 1) % n], pi = qi[i], ri = qi[(i + 1) % n], d = r.clone().sub(p), l = d.length(); if (l < 1e-6) continue; d.divideScalar(l); const nx = d.y, ny = -d.x, zz = z - b, near = k => { const u = q[(k + n) % n], w = q[(k + 1 + n) % n], e = w.clone().sub(u).normalize(); return [e.y, -e.x]; }, m = (a) => { const [ex, ey] = near(a); return ex * nx + ey * ny > .80 ? [nx + ex, ny + ey] : [nx, ny]; }, n0 = m(i - 1), n1 = m(i + 1);
      this.quad(this.v(p.x, p.y, zz, n0[0], n0[1], 0, run, zz, 0, g(p)), this.v(p.x, p.y, -zz, n0[0], n0[1], 0, run, -zz, 0, g(p)), this.v(r.x, r.y, -zz, n1[0], n1[1], 0, run + l, -zz, 0, g(r)), this.v(r.x, r.y, zz, n1[0], n1[1], 0, run + l, zz, 0, g(r)));
      if (b) { this.quad(this.v(pi.x, pi.y, z, n0[0], n0[1], 1, run, z, 1, g(p)), this.v(p.x, p.y, zz, n0[0], n0[1], 1, run, zz, 1, g(p)), this.v(r.x, r.y, zz, n1[0], n1[1], 1, run + l, zz, 1, g(r)), this.v(ri.x, ri.y, z, n1[0], n1[1], 1, run + l, z, 1, g(r))); this.quad(this.v(p.x, p.y, -zz, n0[0], n0[1], -1, run, zz, 1, g(p)), this.v(pi.x, pi.y, -z, n0[0], n0[1], -1, run, z, 1, g(p)), this.v(ri.x, ri.y, -z, n1[0], n1[1], -1, run + l, z, 1, g(r)), this.v(r.x, r.y, -zz, n1[0], n1[1], -1, run + l, zz, 1, g(r))); } run += l; } };
    rim(O, Oi); H.forEach((h, i) => rim(h, Hi[i])); return this;
  }
  /** round pipe with changing thickness: branches, chains, cords */
  tube(path, rad, sides = 6, ao = null) {
    const pts = path.map(p => p.isVector3 ? p : V(...p)), n = pts.length, N0 = V(), t = V(), s = V(), rows = []; let run = 0; t.subVectors(pts[1], pts[0]).normalize(); N0.set(Math.abs(t.y) > .9 ? 1 : 0, Math.abs(t.y) > .9 ? 0 : 1, 0).cross(t).normalize();
    for (let i = 0; i < n; i++) { t.subVectors(pts[Math.min(i + 1, n - 1)], pts[Math.max(i - 1, 0)]).normalize(); N0.addScaledVector(t, -N0.dot(t)).normalize(); s.crossVectors(t, N0); if (i) run += pts[i].distanceTo(pts[i - 1]); const r = typeof rad === 'function' ? rad(i / (n - 1)) : Array.isArray(rad) ? rad[i] : rad, id = []; for (let k = 0; k <= sides; k++) { const a = k / sides * Math.PI * 2, c = Math.cos(a), q = Math.sin(a), nx = N0.x * c + s.x * q, ny = N0.y * c + s.y * q, nz = N0.z * c + s.z * q; id.push(this.v(pts[i].x + nx * r, pts[i].y + ny * r, pts[i].z + nz * r, nx, ny, nz, k / sides * Math.max(.3, Math.round(r * 6.28 / METRES[this.layer] + .5) * METRES[this.layer]), run, 0, ao ? ao(i / (n - 1)) : 1)); } rows.push(id); }
    for (let i = 0; i + 1 < n; i++) for (let k = 0; k < sides; k++) this.quad(rows[i][k], rows[i][k + 1], rows[i + 1][k + 1], rows[i + 1][k]); return this;
  }
  /** four-pointed star with ridges, facing +z and -z: the same cut as the gold stars on her dress. arms: up, right, down, left */
  star([u, r, d, l], waist, depth) {
    const w = waist, T = [[0, u], [r, 0], [0, -d], [-l, 0]], W = [[w, w], [w, -w], [-w, -w], [-w, w]]; for (const s of [1, -1]) for (let i = 0; i < 4; i++) { const [tx, ty] = T[i], [ax, ay] = W[i], [bx, by] = W[(i + 3) % 4], c = [0, 0, s * depth], t = [tx, ty, 0], a = [ax, ay, 0], b = [bx, by, 0]; if (s > 0) { this.poly([c, a, t], [1, 0, 1]); this.poly([c, t, b], [1, 1, 0]); } else { this.poly([c, t, a], [1, 1, 0]); this.poly([c, b, t], [1, 0, 1]); } } return this;
  }
  /** pointed prism standing on y = 0 */
  crystal(r, h, sides = 6, tip = .28, foot = .8) { return this.lathe([[r * foot, 0], [r, h * (1 - tip) * .5, .4], [r * .94, h * (1 - tip), 1], [0, h, 1]], sides, {flat: true, a0: .3, a1: .3 + Math.PI * 2}); }
  /** needle like the silver ornaments in her hair: slim, four-sided, with a small star at the knot */
  needle(h, r, star = true) {
    this.lathe([[r * .55, 0], [r * .50, h * .10], [r * 1.05, h * .14, 1], [r * .42, h * .19], [r * .34, h * .40], [r * .80, h * .44, 1], [r * .26, h * .50], [r * .17, h * .72], [r * .40, h * .745, 1], [r * .13, h * .78], [0, h, 1]], 4, {flat: true, a0: Math.PI / 4, a1: Math.PI * 2.25}); if (star) this.at(0, h * .44, 0, 0, k => k.star([r * 3.1, r * 2.2, r * 3.1, r * 2.2], r * .42, r * .9)); return this;
  }
  /** broken stone */
  rock(r, seed, squash = .7, detail = 1) {
    const g = new THREE.IcosahedronGeometry(1, detail), p = g.attributes.position, f = random(seed), dir = Array.from({length: 7}, () => V(f() * 2 - 1, (f() * 2 - 1) * .7, f() * 2 - 1).normalize()), cut = dir.map(() => f.range(.62, .96)), q = []; for (let i = 0; i < p.count; i++) { _a.fromBufferAttribute(p, i); let s = 1; dir.forEach((d, k) => { const t = _a.dot(d); if (t > cut[k]) s = Math.min(s, cut[k] / t); }); const n = 1 + .07 * fbm(_a.x * 2.7 + seed, _a.y * 2.7 + _a.z * 2.1, 2); q.push([_a.x * s * n * r, Math.max(_a.y * s * n * squash, -.35) * r, _a.z * s * n * r]); }
    for (let i = 0; i < q.length; i += 3) { const lo = Math.min(q[i][1], q[i + 1][1], q[i + 2][1]); if (lo <= -.349 * r && Math.max(q[i][1], q[i + 1][1], q[i + 2][1]) <= -.349 * r) continue; this.poly([q[i], q[i + 1], q[i + 2]], 0, [q[i], q[i + 1], q[i + 2]].map(k => clamp(.45 + k[1] / r * .8 + .3))); } g.dispose(); return this;
  }
  get triangles() { return this.I.length / 3; }
  geometry() {
    const g = new THREE.BufferGeometry(), n = this.P.length / 3, N = new Int8Array(n * 4); for (let i = 0; i < n; i++) for (let k = 0; k < 3; k++) N[i * 4 + k] = Math.round(this.N[i * 3 + k] * 127);
    g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(this.P), 3)); g.setAttribute('aN', new THREE.BufferAttribute(N, 4, true)); g.setAttribute('aUv', new THREE.BufferAttribute(new Float32Array(this.U), 2)); g.setAttribute('aCol', new THREE.BufferAttribute(new Uint8Array(this.C), 4, true)); g.setAttribute('aMat', new THREE.BufferAttribute(new Uint8Array(this.M), 4, false)); if (this.W.some(w => w)) g.setAttribute('aSway', new THREE.BufferAttribute(new Float32Array(this.W), 1));
    g.setIndex(new THREE.BufferAttribute(n > 65535 ? new Uint32Array(this.I) : new Uint16Array(this.I), 1)); g.computeBoundingSphere(); g.computeBoundingBox(); return g;
  }
}
/** arc of points in the ground plane */
export const arc = (r, a0, a1, n, y = 0) => Array.from({length: n + 1}, (_, i) => { const a = a0 + (a1 - a0) * i / n; return [r * Math.sin(a), y, -r * Math.cos(a)]; });
