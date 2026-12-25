// 头发、布料和坠饰的物理。取自 tools/viewer/physics.js（角色那边维护），坐标 z 向上。原版只在原地做动作时用；要在地图里走、跑、跳，多改了四处，代码里用同一个词标出：
// floor   地板。原版固定在高度 0；这里是一块会移动和倾斜的平面 [高度, x 方向坡度, y 方向坡度]，每帧放到她脚下。
// outer   外摆永远在短裙外侧。原版只看离哪边近，跑起来外摆会被短裙一会儿往外推、一会儿往里推，翻边的瞬间就是突跳。
// calm    外摆被身体或地板推开时不获得速度，靠近腰部的接触逐渐生效。原版会一直弹跳。
// steady  布条绕自己轴的转角是连续的。原版在相邻两条布交叉时会在一帧里翻面。
// 更新时重新复制那个文件，再把这四处加回去；dev/motion.mjs 会量出有没有漏掉。
const G = 9.81, F = n => new Float64Array(n);

export class Physics {
  constructor(D) {
    const B = D.bones, n = this.n = B.length, ix = {}, J = D.rest; this.hz = D.hz; this.h = 1 / D.hz; this.it = D.iter; B.forEach((b, i) => { ix[b[0]] = i; }); this.names = B.map(b => b[0]); this.ix = ix; this.body = Object.keys(J).filter(k => ix[k] === undefined); const bi = Object.fromEntries(this.body.map((k, i) => [k, i])), nb = this.nb = this.body.length; this.hips = bi.hips;
    this.par = new Int16Array(n); this.anc = new Int16Array(n); for (const k of ['kb', 'fric', 'drag', 'wind', 'mu', 'cl', 'sl', 'rad', 'len', 'phase']) this[k] = F(n); for (const k of ['h0', 't0', 'dir', 'gap', 'x', 'p', 'o', 'v', 'f', 'aH', 'xo']) this[k] = F(3 * n); this.q = F(4 * n); this.qo = F(4 * n); this.tip = new Uint8Array(n).fill(1);
    B.forEach((b, i) => {
      const [name, p, K, drag, fric, wind, mu, lim, rad] = b, r = J[name], k = K * this.h * this.h; this.par[i] = ix[p] === undefined ? -1 : ix[p]; this.anc[i] = this.par[i] < 0 ? bi[p] : -1; if (this.par[i] >= 0) this.tip[this.par[i]] = 0;
      this.kb[i] = k / (1 + k); this.drag[i] = drag; this.fric[i] = Math.min(fric * this.h, .5); this.wind[i] = wind; this.mu[i] = mu; this.cl[i] = Math.cos(lim * Math.PI / 180); this.sl[i] = Math.sin(lim * Math.PI / 180); this.rad[i] = rad; this.h0.set(r.slice(0, 3), 3 * i); this.t0.set(r.slice(3), 3 * i);
      const dx = r[3] - r[0], dy = r[4] - r[1], dz = r[5] - r[2], l = Math.hypot(dx, dy, dz); this.len[i] = l; this.dir.set([dx / l, dy / l, dz / l], 3 * i); this.phase[i] = r[0] * 4 + r[1] * 3; const g = this.par[i]; if (g >= 0) for (let a = 0; a < 3; a++) this.gap[3 * i + a] = r[a] - this.t0[3 * g + a];
    });
    this.gp = new Uint8Array(n); for (let i = 0; i < n; i++) this.gp[i] = Math.hypot(this.gap[3 * i], this.gap[3 * i + 1], this.gap[3 * i + 2]) > 1e-9 ? 1 : 0;
    if (D.support) D.support.forEach((s, i) => this.f.set(s, 3 * i));
    const W = (D.side || []).map((e, i) => [i, ...e]).filter(e => e[1] >= 0); this.tw = new Int16Array(W.flat()); this.ts0 = F(W.length * 3); W.forEach(([, a, b], k) => { for (let c = 0; c < 3; c++) this.ts0[3 * k + c] = this.t0[3 * b + c] - this.t0[3 * a + c]; }); this.qt = F(4 * n);          // links of a cloth turn about their axis with the cloth
    // threads, already sorted into groups that share no particle
    const T = D.threads.flat(); this.nt = T.length; this.ti = new Int16Array(this.nt); this.tj = new Int16Array(this.nt); this.tl = F(this.nt); this.ts = F(this.nt); this.tc = F(this.nt); T.forEach(([i, j, s, c], k) => { this.ti[k] = i; this.tj[k] = j; this.ts[k] = s; this.tc[k] = c; this.tl[k] = Math.hypot(this.t0[3 * i] - this.t0[3 * j], this.t0[3 * i + 1] - this.t0[3 * j + 1], this.t0[3 * i + 2] - this.t0[3 * j + 2]); });
    // colliders: end points bound to bones (body bones first, then physics bones)
    const P = D.pts, C = D.caps, np = this.np = P.length, m = this.m = C.length; this.p0 = F(3 * np); this.pr = F(np); this.wi = new Int16Array(4 * np); this.ww = F(4 * np); for (const k of ['cA', 'cB', 'cP', 'cN', 'cD']) this[k] = F(3 * np); this.ca = new Int16Array(m); this.cb = new Int16Array(m); this.kind = C.map(c => c[2]);
    P.forEach((q, i) => { this.p0.set(q.slice(0, 3), 3 * i); this.pr[i] = q[3]; const w = q[4]; let s = 0; for (let k = 1; k < w.length; k += 2) s += w[k]; for (let k = 0; k < w.length; k += 2) { const b = w[k]; this.wi[4 * i + k / 2] = bi[b] === undefined ? nb + ix[b] : bi[b]; this.ww[4 * i + k / 2] = w[k + 1] / s; } }); this.cn0 = F(3 * m); this.sn = F(3 * m); this.sheet = new Uint8Array(m); this.hair = new Uint8Array(n); B.forEach((b, i) => { this.hair[i] = /^(hair|acc)_/.test(b[0]) ? 1 : 0; }); this.worn = B.map(b => /^(train|streamer)_/.test(b[0])); this.under = C.map(c => c[2] === 'skirt'); this.waist = B.map((b, i) => i).filter(i => /^skirt_/.test(B[i][0]) && this.par[i] < 0);          /* outer: the train is worn over the skirt */ C.forEach((c, j) => { this.ca[j] = c[0]; this.cb[j] = c[1]; if (c.length > 3) { this.sheet[j] = 1; this.cn0.set(c.slice(3, 6), 3 * j); } });
    // pairs of link and collider that may touch; nothing pushes in the modelled pose, a link that starts deep in a collider ignores it
    const L = [], S = [], off = this.off = new Int32Array(n + 1); this.box = F(6 * m); this.sph = F(4 * m); const c = this.c = F(12);
    for (let i = 0; i < n; i++) { const kinds = B[i][9].split(' '); for (let j = 0; j < m; j++) if (kinds.includes(this.kind[j]) && this.sameSide(i, j)) { const a = 3 * this.ca[j], b = 3 * this.cb[j]; this.near(this.h0, 3 * i, this.t0, 3 * i, this.p0, a, this.p0, b); const need = this.pr[this.ca[j]] * (1 - c[1]) + this.pr[this.cb[j]] * c[1] + this.rad[i], v = this.cn0, d = this.sheet[j] && c[3] * v[3 * j] + c[4] * v[3 * j + 1] + c[5] * v[3 * j + 2] < 0 ? -c[2] : c[2], sub = Math.max(need - d + 8e-4, 0); if (sub < .55 * need) { L.push(j); S.push(sub); } } off[i + 1] = L.length; }
    this.pj = new Int16Array(L); this.ps = F(L.length); this.ps.set(S); this.act = new Int32Array(L.length); this.na = new Int16Array(n);
    this.first = []; for (let i = 0; i < n; i++) if (this.par[i] !== i - 1 || !i) this.first.push(i); this.first.push(n);           // start of every run of links
    this.qA = F(4 * nb); this.oA = F(3 * nb); this.qB = F(4 * nb); this.oB = F(3 * nb); this.qS = F(4 * nb); this.oS = F(3 * nb); for (let i = 0; i < nb; i++) this.qA[4 * i + 3] = this.qB[4 * i + 3] = 1;
    this.floor = F(3); this.gust = F(3); this.windk = 1; this.grav = 1; this.t = 0; this.acc = 0; this.grab = -1; this.goal = F(3); this.pull = 0; this.reset();
  }

  sameSide(i, j) {                                                               // rings around the trunk: only the half on the side where the chain hangs
    const q = this.kind[j]; if (q !== 'torso' && q !== 'skirt' && q !== 'train') return true; const a = 3 * this.ca[j], b = 3 * this.cb[j], x = this.p0[a] + this.p0[b], y = this.p0[a + 1] + this.p0[b + 1], u = this.h0[3 * i] + this.t0[3 * i], v = this.h0[3 * i + 1] + this.t0[3 * i + 1]; return x * u + y * v > -.35 * Math.hypot(x, y) * Math.hypot(u, v);
  }

  // ---- body: call set() for every bone of this.body, then update()
  set(k, x, y, z, w, ox, oy, oz) { const q = this.qB, o = this.oB; q[4 * k] = x; q[4 * k + 1] = y; q[4 * k + 2] = z; q[4 * k + 3] = w; o[3 * k] = ox; o[3 * k + 1] = oy; o[3 * k + 2] = oz; }

  reset() {                                                                      // everything rigidly with the body
    const {q, o, x, p, t0} = this; this.qA.set(this.qB); this.oA.set(this.oB); this.qS.set(this.qB); this.oS.set(this.oB);
    for (let i = 0; i < this.n; i++) { const g = this.par[i], a = this.anc[i]; for (let k = 0; k < 4; k++) q[4 * i + k] = g < 0 ? this.qB[4 * a + k] : q[4 * g + k]; for (let k = 0; k < 3; k++) o[3 * i + k] = g < 0 ? this.oB[3 * a + k] : o[3 * g + k]; rot(q, 4 * i, t0, 3 * i, x, 3 * i); for (let k = 0; k < 3; k++) p[3 * i + k] = x[3 * i + k] += o[3 * i + k]; }
    this.fresh = true; this.points(this.qB, this.oB, this.cA); this.cP.set(this.cA); this.cB.set(this.cA); this.acc = 0; this.out(1);
  }

  points(qb, ob, out) {
    const {np, nb, wi, ww, p0, q, o} = this;
    for (let i = 0; i < np; i++) { let X = 0, Y = 0, Z = 0; for (let k = 4 * i; k < 4 * i + 4; k++) { const w = ww[k]; if (!w) continue; const b = wi[k], own = b >= nb, Q = own ? q : qb, O = own ? o : ob, e = own ? b - nb : b; rot(Q, 4 * e, p0, 3 * i, tmp, 0); X += w * (tmp[0] + O[3 * e]); Y += w * (tmp[1] + O[3 * e + 1]); Z += w * (tmp[2] + O[3 * e + 2]); } out[3 * i] = X; out[3 * i + 1] = Y; out[3 * i + 2] = Z; }
  }

  outward() {                                                                    // outward direction of the surface pieces, turned with the first bone of their first point
    const {m, nb, wi, ca, cn0, sn, sheet, q, qB} = this; for (let j = 0; j < m; j++) if (sheet[j]) { const b = wi[4 * ca[j]]; if (b < nb) rot(qB, 4 * b, cn0, 3 * j, sn, 3 * j); else rot(q, 4 * (b - nb), cn0, 3 * j, sn, 3 * j); }
  }

  near(H, h, X, x, A, a, B, b) {                                                 // closest points of two segments -> c: s, u, distance, difference, point on the collider axis
    const c = this.c, d1x = X[x] - H[h], d1y = X[x + 1] - H[h + 1], d1z = X[x + 2] - H[h + 2], d2x = B[b] - A[a], d2y = B[b + 1] - A[a + 1], d2z = B[b + 2] - A[a + 2], rx = H[h] - A[a], ry = H[h + 1] - A[a + 1], rz = H[h + 2] - A[a + 2];
    const aa = d1x * d1x + d1y * d1y + d1z * d1z + 1e-12, e = d2x * d2x + d2y * d2y + d2z * d2z + 1e-12, f = d2x * rx + d2y * ry + d2z * rz, cc = d1x * rx + d1y * ry + d1z * rz, bb = d1x * d2x + d1y * d2y + d1z * d2z, den = aa * e - bb * bb;
    let s = den > 1e-12 ? clamp((bb * f - cc * e) / den) : .5, u = (bb * s + f) / e; if (u < 0) { u = 0; s = clamp(-cc / aa); } else if (u > 1) { u = 1; s = clamp((bb - cc) / aa); }
    const x_ = rx + d1x * s - d2x * u, y_ = ry + d1y * s - d2y * u, z_ = rz + d1z * s - d2z * u; c[0] = s; c[1] = u; c[2] = Math.sqrt(x_ * x_ + y_ * y_ + z_ * z_); c[3] = x_; c[4] = y_; c[5] = z_;
  }

  broad(steps) {                                                                      // pairs that can touch within the next frame: boxes of whole chains first, then of links
    const {m, box, cA, cB, ca, cb, pr, par, x, aH, h0, rad, off, pj, act, na, first, fresh, p, sph, sn} = this;
    for (let j = 0; j < m; j++) { const a = 3 * ca[j], b = 3 * cb[j], r = Math.max(pr[ca[j]], pr[cb[j]]); for (let k = 0; k < 3; k++) { const q = -.06 * sn[3 * j + k]; box[6 * j + k] = Math.min(cA[a + k], cA[b + k], cB[a + k], cB[b + k]) - r + Math.min(q, 0); box[6 * j + 3 + k] = Math.max(cA[a + k], cA[b + k], cB[a + k], cB[b + k]) + r + Math.max(q, 0); sph[4 * j + k] = (box[6 * j + k] + box[6 * j + 3 + k]) / 2; } const u = box[6 * j + 3] - box[6 * j] - 2 * r, v = box[6 * j + 4] - box[6 * j + 1] - 2 * r, w = box[6 * j + 5] - box[6 * j + 2] - 2 * r; sph[4 * j + 3] = Math.sqrt(u * u + v * v + w * w) / 2 + r; }
    for (let c = 0; c + 1 < first.length; c++) {
      const i0 = first[c], i1 = first[c + 1]; let x0 = 1e9, y0 = 1e9, z0 = 1e9, x1 = -1e9, y1 = -1e9, z1 = -1e9;
      for (let i = i0; i < i1; i++) { const e = 3 * i, g = par[i], H = g < 0 ? (fresh ? h0 : aH) : x, h = g < 0 ? e : 3 * g, w = rad[i] + (reach[i] = .015 + 2 * steps * Math.max(Math.abs(x[e] - p[e]), Math.abs(x[e + 1] - p[e + 1]), Math.abs(x[e + 2] - p[e + 2]), g < 0 ? 0 : Math.max(Math.abs(x[h] - p[h]), Math.abs(x[h + 1] - p[h + 1]), Math.abs(x[h + 2] - p[h + 2])))); x0 = Math.min(x0, H[h] - w, x[e] - w); x1 = Math.max(x1, H[h] + w, x[e] + w); y0 = Math.min(y0, H[h + 1] - w, x[e + 1] - w); y1 = Math.max(y1, H[h + 1] + w, x[e + 1] + w); z0 = Math.min(z0, H[h + 2] - w, x[e + 2] - w); z1 = Math.max(z1, H[h + 2] + w, x[e + 2] + w); na[i] = 0; }
      if (off[i1] === off[i0]) continue; for (let j = 0; j < m; j++) hit[j] = box[6 * j] < x1 && box[6 * j + 3] > x0 && box[6 * j + 1] < y1 && box[6 * j + 4] > y0 && box[6 * j + 2] < z1 && box[6 * j + 5] > z0 ? 1 : 0;
      for (let i = i0; i < i1; i++) {
        const e = 3 * i, g = par[i], H = g < 0 ? (fresh ? h0 : aH) : x, h = g < 0 ? e : 3 * g, w = rad[i] + reach[i], mx = (H[h] + x[e]) / 2, my = (H[h + 1] + x[e + 1]) / 2, mz = (H[h + 2] + x[e + 2]) / 2, half = this.len[i] / 2 + w, ax = Math.min(H[h], x[e]) - w, bx = Math.max(H[h], x[e]) + w, ay = Math.min(H[h + 1], x[e + 1]) - w, by = Math.max(H[h + 1], x[e + 1]) + w, az = Math.min(H[h + 2], x[e + 2]) - w, bz = Math.max(H[h + 2], x[e + 2]) + w; let k = off[i];
        for (let l = off[i]; l < off[i + 1]; l++) { const j = pj[l]; if (hit[j] && box[6 * j] < bx && box[6 * j + 3] > ax && box[6 * j + 1] < by && box[6 * j + 4] > ay && box[6 * j + 2] < bz && box[6 * j + 5] > az) { const u = sph[4 * j] - mx, v = sph[4 * j + 1] - my, z = sph[4 * j + 2] - mz, r = sph[4 * j + 3] + half; if (u * u + v * v + z * z < r * r) act[k++] = l; } } na[i] = k - off[i];
      }
    }
  }

  step(s) {
    const {n, h, it, x, p, v, q, o, par, anc, h0, t0, dir, gap, len, kb, fric, drag, wind, mu, cl, sl, rad, f, aH, phase, qA, qB, oA, oB, qS, oS, nb, c, np, cA, cB, cP, cN, cD, ca, cb, pr, off, act, na, pj, ps, gust, windk, gp, sheet, sn, hair, floor, worn, under, waist} = this;          // floor
    for (let b = 0; b < nb; b++) {                                               // body between the last two poses
      const e = 4 * b, g = 3 * b, sg = qA[e] * qB[e] + qA[e + 1] * qB[e + 1] + qA[e + 2] * qB[e + 2] + qA[e + 3] * qB[e + 3] < 0 ? -1 : 1, r = 1 - s; let l = 0; for (let k = 0; k < 4; k++) { const w = qA[e + k] * r + sg * qB[e + k] * s; qS[e + k] = w; l += w * w; } l = 1 / Math.sqrt(l); for (let k = 0; k < 4; k++) qS[e + k] *= l; for (let k = 0; k < 3; k++) oS[g + k] = oA[g + k] * r + oB[g + k] * s;
    }
    const e = 4 * this.hips, hw = qS[e + 3], hz = qS[e + 2], hl = Math.hypot(hw, hz) || 1, C = (hw * hw - hz * hz) / (hl * hl), S = 2 * hw * hz / (hl * hl), t = this.t * 2 * Math.PI;
    for (let i = 0; i < n; i++) if (par[i] < 0) { const a = anc[i], j = 3 * i; rot(qS, 4 * a, h0, j, tmp, 0); for (let k = 0; k < 3; k++) { const w = tmp[k] + oS[3 * a + k]; v[j + k] = this.fresh ? 0 : (w - aH[j + k]) / h; aH[j + k] = w; } }          // v: here the speed of the root, below the own speed
    for (let i = n - 1; i >= 0; i--) {                                           // forces; children first, their inner friction needs the old speed of the parent
      const j = 3 * i, g = 3 * par[i], root = g < 0, fr = fric[i], k = drag[i] * h, w1 = Math.sin(.25 * t + .35 * phase[i]), w2 = Math.sin(.6 * t + 1.7 * phase[i]), w3 = Math.sin(1.15 * t + 2.9 * phase[i]), w = windk * wind[i];
      tmp[0] = w * (.22 * w1 + .12 * w2) + wind[i] * gust[0]; tmp[1] = w * (.14 * w1 + .07 * w3) + wind[i] * gust[1]; tmp[2] = w * .03 * w2 + wind[i] * gust[2]; tmp[3] = f[j] * C - f[j + 1] * S; tmp[4] = f[j] * S + f[j + 1] * C; tmp[5] = f[j + 2] - G * this.grav; let l = 0;
      for (let a = 0; a < 3; a++) { let u = (x[j + a] - p[j + a]) / h; const up = root ? v[j + a] : (x[g + a] - p[g + a]) / h; u += (up - u) * fr; u = (u + k * tmp[a]) / (1 + k) + tmp[3 + a] * h; v[j + a] = u; l += u * u; }
      if (l > 81) { l = 9 / Math.sqrt(l); v[j] *= l; v[j + 1] *= l; v[j + 2] *= l; }
    }
    for (let j = 0; j < 3 * n; j++) { p[j] = x[j]; x[j] += v[j] * h; } for (let k = 0; k < 3 * np; k++) { const w = cA[k] + (cB[k] - cA[k]) * s; cD[k] = w - cP[k]; cN[k] = cP[k] = w; } this.fresh = false;
    let wx = 0, wy = 0, wz = 0; for (const i of waist) { wx += aH[3 * i]; wy += aH[3 * i + 1]; wz += aH[3 * i + 2]; } wx /= waist.length; wy /= waist.length; wz /= waist.length; rot(qS, 4 * this.hips, UP, 0, tmp, 0); const ax = tmp[0], ay = tmp[1], az = tmp[2];          // outer: middle of the waist and its axis
    for (let r = 0; r < it; r++) {
      for (let i = 0; i < n; i++) {                                              // bending and length, from the root to the tip
        const j = 3 * i, g = par[i], root = g < 0; let hx, hy, hz, Q = q, e = 4 * g; if (root) { hx = aH[j]; hy = aH[j + 1]; hz = aH[j + 2]; Q = qS; e = 4 * anc[i]; } else { hx = x[3 * g]; hy = x[3 * g + 1]; hz = x[3 * g + 2]; if (gp[i]) { rot(q, e, gap, j, tmp, 0); hx += tmp[0]; hy += tmp[1]; hz += tmp[2]; } }
        rot(Q, e, dir, j, tmp, 0); const ox = tmp[0], oy = tmp[1], oz = tmp[2], L = len[i], k = kb[i]; let X = x[j], Y = x[j + 1], Z = x[j + 2]; X += (hx + ox * L - X) * k; Y += (hy + oy * L - Y) * k; Z += (hz + oz * L - Z) * k;
        if (i === this.grab) { const u = this.goal; let gx = u[0] - X, gy = u[1] - Y, gz = u[2] - Z; const w = Math.min(.35, .02 / (Math.hypot(gx, gy, gz) || 1)); X += gx * w; Y += gy * w; Z += gz * w; }
        let dx = X - hx, dy = Y - hy, dz = Z - hz; const l = Math.sqrt(dx * dx + dy * dy + dz * dz), w = (l - L) / (l > 1e-9 ? l : 1e-9) / (root ? 1 : 2); dx *= w; dy *= w; dz *= w; X -= dx; Y -= dy; Z -= dz; x[j] = X; x[j + 1] = Y; x[j + 2] = Z; if (!root) { x[3 * g] += dx; x[3 * g + 1] += dy; x[3 * g + 2] += dz; hx += dx; hy += dy; hz += dz; }
        turn(ox, oy, oz, X - hx, Y - hy, Z - hz, Q, e, q, 4 * i);
      }
      for (let k = 0; k < this.nt; k++) { const a = 3 * this.ti[k], b = 3 * this.tj[k], dx = x[a] - x[b], dy = x[a + 1] - x[b + 1], dz = x[a + 2] - x[b + 2], l = Math.sqrt(dx * dx + dy * dy + dz * dz), e = l - this.tl[k], w = (e > 0 ? this.ts[k] : this.tc[k]) * e / (l > 1e-9 ? l : 1e-9) * .5; x[a] -= dx * w; x[a + 1] -= dy * w; x[a + 2] -= dz * w; x[b] += dx * w; x[b + 1] += dy * w; x[b + 2] += dz * w; }
      for (let i = 0; i < n; i++) {                                              // contact: the deepest collider of every link, then the floor
        const j = 3 * i, g = 3 * par[i], root = g < 0, H = root ? aH : x, hh = root ? j : g; let best = 0, bs = 0, bu = 0, bd = 0, bj = -1, nx = 0, ny = 0, nz = 0, sd = .07, sj = -1, sin = false, su = 0, ss = 0, sl_ = 0;
        for (let k = off[i], e = k + na[i]; k < e; k++) { const l = act[k], m = pj[l], A = ca[m], B = cb[m]; this.near(H, hh, x, j, cN, 3 * A, cN, 3 * B); if (root && worn[i] && c[0] <= .12) continue; /* calm */
          if (worn[i] && under[m]) {                                              // outer: the skirt always pushes the train outwards, also when it has slipped inside. Otherwise it jumps from one side to the other
            const u = c[1], v = 1 - u, qx = cN[3 * A] * v + cN[3 * B] * u - wx, qy = cN[3 * A + 1] * v + cN[3 * B + 1] * u - wy, qz = cN[3 * A + 2] * v + cN[3 * B + 2] * u - wz, f = qx * ax + qy * ay + qz * az; let ox = qx - f * ax, oy = qy - f * ay, oz = qz - f * az; const ol = 1 / Math.max(Math.hypot(ox, oy, oz), 1e-6); ox *= ol; oy *= ol; oz *= ol;
            const sid = c[3] * ox + c[4] * oy + c[5] * oz, R = pr[A] * v + pr[B] * u, side = Math.sqrt(Math.max(c[2] * c[2] - sid * sid, 0)); if (side > R + rad[i]) continue; const dep = Math.sqrt((R + rad[i]) ** 2 - side * side) - ps[l] - sid; if (dep > best) { best = dep; bj = m; bs = c[0]; bu = u; bd = 1; nx = ox; ny = oy; nz = oz; } continue;
          }
          const dep = pr[A] * (1 - c[1]) + pr[B] * c[1] + rad[i] - ps[l] - c[2]; if (hair[i] && sheet[m]) { const sid = c[3] * sn[3 * m] + c[4] * sn[3 * m + 1] + c[5] * sn[3 * m + 2], inside = sid < 0; if (c[2] < sd) { sd = c[2]; const e = pr[A] + .02; sin = inside && sd * sd - sid * sid < e * e; if (sin) { sj = m; ss = c[0]; su = c[1]; sl_ = l; } } if (inside) continue; } if (dep > best) { best = dep; bj = m; bs = c[0]; bu = c[1]; bd = c[2]; nx = c[3]; ny = c[4]; nz = c[5]; } }
        if (sin) { bj = sj; bs = ss; bu = su; bd = 1; nx = sn[3 * sj]; ny = sn[3 * sj + 1]; nz = sn[3 * sj + 2]; best = sd + pr[ca[sj]] * (1 - su) + pr[cb[sj]] * su + rad[i] - ps[sl_]; }          // behind the nearest surface piece: inside of the figure
        if (bj >= 0 && (!root || bs > .12)) {
          const l = 1 / Math.max(bd, 1e-6), bx = bs, bh = root ? 0 : 1 - bs, w = Math.max(bx * bx + bh * bh, .02), lam = Math.min(best, .02) / w * (root && worn[i] ? Math.min(1, (bs - .12) / .38) : 1) /* calm */, A = 3 * ca[bj], B = 3 * cb[bj]; nx *= l; ny *= l; nz *= l;
          let rx = bx * (x[j] - p[j]), ry = bx * (x[j + 1] - p[j + 1]), rz = bx * (x[j + 2] - p[j + 2]); if (!root) { rx += bh * (x[g] - p[g]); ry += bh * (x[g + 1] - p[g + 1]); rz += bh * (x[g + 2] - p[g + 2]); } const z = bx + bh, iu = 1 - bu; rx -= (cD[A] * iu + cD[B] * bu) * z; ry -= (cD[A + 1] * iu + cD[B + 1] * bu) * z; rz -= (cD[A + 2] * iu + cD[B + 2] * bu) * z;
          const rn = rx * nx + ry * ny + rz * nz, up = (rn + lam * w) / w; rx -= rn * nx; ry -= rn * ny; rz -= rn * nz; const lt = Math.sqrt(rx * rx + ry * ry + rz * rz), fr = Math.min(1, mu[i] * best / Math.max(lt, 1e-9)) / w, mx = nx * lam - rx * fr, my = ny * lam - ry * fr, mz = nz * lam - rz * fr; x[j] += mx * bx; x[j + 1] += my * bx; x[j + 2] += mz * bx; if (!root) { x[g] += mx * bh; x[g + 1] += my * bh; x[g + 2] += mz * bh; }
          if (up > 0 && worn[i]) for (let a = 0; a < 3; a++) { const e = up * (a ? a > 1 ? nz : ny : nx); p[j + a] += e * bx; if (!root) p[g + a] += e * bh; }          // calm: being pushed out of the body gives the train no speed away from it, otherwise it bounces on skirt and legs and never rests
          if (sin) for (let a = 0; a < 3; a++) { const e = lam * (a ? a > 1 ? nz : ny : nx); p[j + a] += e * bx; if (!root) p[g + a] += e * bh; }          // getting out of the body gives no speed
        }
        const fz = floor[0] + floor[1] * x[j] + floor[2] * x[j + 1] + .012; if (x[j + 2] < fz) { x[j + 2] += Math.min(fz - x[j + 2], .008); if (p[j + 2] < x[j + 2]) p[j + 2] = x[j + 2]; x[j] -= (x[j] - p[j]) * .25; x[j + 1] -= (x[j + 1] - p[j + 1]) * .25; }          // floor; calm: lifts gently and without speed, a hem that cannot bend any further would be thrown about
      }
    }
    for (let i = 0; i < n; i++) {                                                // exact lengths, bend limit, final orientation
      const j = 3 * i, g = par[i], root = g < 0; let hx, hy, hz, Q = q, e = 4 * g; if (root) { hx = aH[j]; hy = aH[j + 1]; hz = aH[j + 2]; Q = qS; e = 4 * anc[i]; } else { hx = x[3 * g]; hy = x[3 * g + 1]; hz = x[3 * g + 2]; if (gp[i]) { rot(q, e, gap, j, tmp, 0); hx += tmp[0]; hy += tmp[1]; hz += tmp[2]; } }
      rot(Q, e, dir, j, tmp, 0); const ox = tmp[0], oy = tmp[1], oz = tmp[2]; let dx = x[j] - hx, dy = x[j + 1] - hy, dz = x[j + 2] - hz, l = 1 / Math.max(Math.sqrt(dx * dx + dy * dy + dz * dz), 1e-12); dx *= l; dy *= l; dz *= l; const k = ox * dx + oy * dy + oz * dz;
      if (k < cl[i]) { let ax = dx - ox * k, ay = dy - oy * k, az = dz - oz * k; const m = sl[i] / Math.max(Math.sqrt(ax * ax + ay * ay + az * az), 1e-12); dx = ox * cl[i] + ax * m; dy = oy * cl[i] + ay * m; dz = oz * cl[i] + az * m; }
      x[j] = hx + dx * len[i]; x[j + 1] = hy + dy * len[i]; x[j + 2] = hz + dz * len[i]; turn(ox, oy, oz, dx, dy, dz, Q, e, q, 4 * i); rot(q, 4 * i, h0, j, tmp, 0); o[j] = hx - tmp[0]; o[j + 1] = hy - tmp[1]; o[j + 2] = hz - tmp[2];
    }
  }

  advance(steps) {                                                               // the body goes from its last pose to the new one in so many substeps
    this.points(this.qB, this.oB, this.cB); this.outward(); this.broad(steps); for (let i = 1; i <= steps; i++) { this.t += this.h; this.step(i / steps); } this.cA.set(this.cB); this.qA.set(this.qB); this.oA.set(this.oB);
  }

  update(dt) {                                                                   // any frame rate; after a pause only the last tenth of a second is made up for
    let far = 0; for (let b = 0; b < 3 * this.nb; b++) far = Math.max(far, Math.abs(this.oB[b] - this.oA[b])); if (dt > .6 && far > .5) { this.reset(); return; }
    this.acc = Math.min(this.acc + dt, .1); const k = Math.floor(this.acc * this.hz + 1e-6); if (k) { this.advance(k); this.acc -= k * this.h; } this.out(Math.min(1, this.acc * this.hz + (this.acc < 1e-5 ? 1 : 0)));
  }

  out(a) {                                                                       // orientation for drawing, between the last two substeps; hangs exactly on the present pose of the body
    const {n, par, anc, x, p, xo, dir, q, qo, qB, gp} = this; if (a >= 1) xo.set(x); else for (let j = 0; j < 3 * n; j++) xo[j] = p[j] + (x[j] - p[j]) * a;
    for (let i = 0; i < n; i++) { const g = par[i], j = 3 * i; if (g < 0) { mulrel(q, 4 * i, this.qS, qB, 4 * anc[i], qo, 4 * i); continue; } if (gp[i] || a >= 1) { mulrel2(q, 4 * i, q, qo, 4 * g, qo, 4 * i); continue; } rot(qo, 4 * g, dir, j, tmp, 0); turn(tmp[0], tmp[1], tmp[2], xo[j] - xo[3 * g], xo[j + 1] - xo[3 * g + 1], xo[j + 2] - xo[3 * g + 2], qo, 4 * g, qo, 4 * i); }
    const {tw, ts0, qt} = this; qt.set(qo);
    for (let k = 0; k < tw.length / 3; k++) {
      const i = tw[3 * k], a = 3 * tw[3 * k + 1], b = 3 * tw[3 * k + 2]; rot(qo, 4 * i, dir, 3 * i, tmp, 0); const nx = tmp[0], ny = tmp[1], nz = tmp[2]; rot(qo, 4 * i, ts0, 3 * k, tmp, 0); let sx = xo[b] - xo[a], sy = xo[b + 1] - xo[a + 1], sz = xo[b + 2] - xo[a + 2], u = sx * nx + sy * ny + sz * nz; sx -= u * nx; sy -= u * ny; sz -= u * nz;
      let tx = tmp[0], ty = tmp[1], tz = tmp[2]; u = tx * nx + ty * ny + tz * nz; tx -= u * nx; ty -= u * ny; tz -= u * nz; const L = Math.hypot(ts0[3 * k], ts0[3 * k + 1], ts0[3 * k + 2]), m = Math.min(Math.sqrt(sx * sx + sy * sy + sz * sz), Math.sqrt(tx * tx + ty * ty + tz * tz)), cr = (ty * sz - tz * sy) * nx + (tz * sx - tx * sz) * ny + (tx * sy - ty * sx) * nz;
      const h = Math.atan2(cr, Math.abs(tx * sx + ty * sy + tz * sz)) * clamp(m / (.25 * L) - .4) / 2,          /* steady: grows to a quarter turn and back to none when the neighbours change sides. Up to half a turn it would jump from one face of the cloth to the other */
        w = Math.sin(h); mul(nx * w, ny * w, nz * w, Math.cos(h), qo, 4 * i, qt, 4 * i);
    }
  }
}

// ---- small helpers on flat arrays; quaternions x y z w
const UP = Float64Array.of(0, 0, 1), tmp = F(8), hit = new Uint8Array(2048), reach = F(2048), clamp = v => v < 0 ? 0 : v > 1 ? 1 : v;
function rot(Q, e, V, i, O, k) { const x = Q[e], y = Q[e + 1], z = Q[e + 2], w = Q[e + 3], a = V[i], b = V[i + 1], c = V[i + 2], tx = 2 * (y * c - z * b), ty = 2 * (z * a - x * c), tz = 2 * (x * b - y * a); O[k] = a + w * tx + y * tz - z * ty; O[k + 1] = b + w * ty + z * tx - x * tz; O[k + 2] = c + w * tz + x * ty - y * tx; }
function mul(ax, ay, az, aw, Q, e, O, k) { const x = Q[e], y = Q[e + 1], z = Q[e + 2], w = Q[e + 3], X = aw * x + ax * w + ay * z - az * y, Y = aw * y - ax * z + ay * w + az * x, Z = aw * z + ax * y - ay * x + az * w, W = aw * w - ax * x - ay * y - az * z, l = 1 / Math.sqrt(X * X + Y * Y + Z * Z + W * W); O[k] = X * l; O[k + 1] = Y * l; O[k + 2] = Z * l; O[k + 3] = W * l; }
function turn(ax, ay, az, bx, by, bz, Q, e, O, k) { const l = 1 / Math.max(Math.sqrt(bx * bx + by * by + bz * bz), 1e-12); bx *= l; by *= l; bz *= l; const w = 1 + Math.max(ax * bx + ay * by + az * bz, -.9999); mul(ay * bz - az * by, az * bx - ax * bz, ax * by - ay * bx, w, Q, e, O, k); }          // shortest turn a -> b, then on top of Q
function mulrel(q, i, P, N, e, O, k) { const x = -P[e], y = -P[e + 1], z = -P[e + 2], w = P[e + 3]; mul(x, y, z, w, q, i, T, 0); mul(N[e], N[e + 1], N[e + 2], N[e + 3], T, 0, O, k); }          // N * P^-1 * q: the same bend on the present pose of the parent
function mulrel2(q, i, P, N, e, O, k) { mulrel(q, i, P, N, e, O, k); }
const T = F(4);
