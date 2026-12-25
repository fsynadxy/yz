// 动作自检：在真实的单文件预览页里逐帧量她。node dev/motion.mjs
// 一、头、颈、胸、手转得多快，有没有某一帧突然跳动（静态截图看不出抽搐，所以要量）。二、脚踩在地上时有没有滑、有没有悬空或陷进地里。三、外摆、短裙、袖子有没有一帧之内突跳或翻面，短裙有没有盖住腿。
// 帧间隔照真机来：60 帧上下、只精确到毫秒、有长有短。用整齐的 1/60 秒量不出真机上的抖动。
import {createRequire} from 'module'; import http from 'http'; import fs from 'fs'; import path from 'path';
const {chromium} = createRequire('/opt/node22/lib/node_modules/')('playwright'), root = path.resolve(import.meta.dirname, '..'), html = fs.readFileSync(process.env.PAGE || root + '/星垂之庭_网页预览.html'), srv = http.createServer((q, r) => { r.writeHead(200, {'content-type': 'text/html; charset=utf-8'}); r.end(html); }).listen(0);
const b = await chromium.launch({args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist']}); let bad = 0; const ok = (n, v, m) => { if (!v) bad++; console.log(v ? '通过' : '失败', n, m); };

// runs inside of the page: n frames of 1/60 s; f drives her; the first `skip` frames are not counted
const tools = () => {
  app.pause(true); const h = app.hero, W = app.world, V = h.pos.constructor, Q = h.bones.head.quaternion.constructor, deg = 180 / Math.PI, NAMES = ['head', 'neck', 'chest', 'leftHand'];
  let seed = 7; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647, clock = () => Math.round(1000 / 60 + (rnd() - .5) * 1.2) / 1000, S = h.sim, P = S.phys, CLOTH = P.names.map((n, i) => [i, /^train/.test(n) ? '外摆' : /^skirt_\d/.test(n) ? '短裙' : /^sleeve/.test(n) ? '袖子' : '']).filter(e => e[1]), legs = P.kind.map((k, i) => k === 'leg' ? i : -1).filter(i => i >= 0); window.alive = () => new Set(P.ca).size;
  window.go = (x, z, yaw) => { h.place(x, z, yaw, W); seed = 7; for (let i = 0; i < 8; i++) h.update(clock(), W, app.camera); };
  window.watch = (n, f, skip = 0) => {
    const o = Object.fromEntries(NAMES.map(k => [k, {avg: 0, max: 0, jolt: 0}])), foot = {sink: 0, hover: 0, slip: 0}, was = [null, null], q0 = {}, w0 = {}, cloth = {外摆: 0, 短裙: 0, 袖子: 0, flip: 0, bare: 0}, num = {外摆: 0, 短裙: 0, 袖子: 0}, at = {}, sp = {}, tq = {}, inv = new h.bones.hips.matrixWorld.constructor(), hq = new Q();
    for (let i = 0; i < n; i++) {
      const dt = clock(), fps = 1 / dt; f && f(h, i); h.update(dt, W, app.camera); const m = h.mover, count = i >= skip;
      for (const k of NAMES) { const q = h.bones[k].getWorldQuaternion(new Q()); if (q0[k]) { const d = q0[k].clone().invert().premultiply(q); if (d.w < 0) d.set(-d.x, -d.y, -d.z, -d.w); const s = Math.hypot(d.x, d.y, d.z), a = 2 * Math.atan2(s, d.w) * deg * fps, w = new V(d.x, d.y, d.z).multiplyScalar(s > 1e-12 ? a / s : 0); if (count) { o[k].avg += a / (n - Math.max(skip, 1)); o[k].max = Math.max(o[k].max, a); if (w0[k]) o[k].jolt = Math.max(o[k].jolt, w.distanceTo(w0[k])); } w0[k] = w; } q0[k] = q; }          // jolt: change of the turning speed from one frame to the next
      h.legs.forEach((l, k) => {
        const q = l.f.getWorldQuaternion(new Q()).multiply(l.fq.clone().invert()), a = l.f.getWorldPosition(new V()), heel = new V(0, -.118, -.040).applyQuaternion(q).add(a), toe = l.t.getWorldPosition(new V()), gt = toe.y - .025 - W.heightAt(toe.x, toe.z), gh = heel.y - W.heightAt(heel.x, heel.z);
        if (count) foot.sink = Math.max(foot.sink, -gt, -gh); const down = m.state !== 'air' && (h.w > .97 ? l.plan.down : h.w < .03); if (down) { if (count) foot.hover = Math.max(foot.hover, Math.min(gt, gh)); if (count && was[k] && h.w > .97 && l.plan.k > .15) foot.slip = Math.max(foot.slip, Math.hypot(toe.x - was[k].x, toe.z - was[k].z) * fps); was[k] = toe; } else was[k] = null;
      });
      // cloth against the hips: change of speed from one frame to the next, largest turn within one frame, depth of the skirt inside of a thigh
      inv.copy(h.bones.hips.matrixWorld).invert(); h.bones.hips.getWorldQuaternion(hq).invert(); for (const [k, g] of CLOTH) { const b = S.list[k].b, p = new V().setFromMatrixPosition(b.matrixWorld).applyMatrix4(inv), q = b.getWorldQuaternion(new Q()).premultiply(hq); if (at[k]) { const v = p.clone().sub(at[k]).multiplyScalar(fps); if (sp[k] && count) { cloth[g] += v.distanceToSquared(sp[k]); num[g]++; cloth.flip = Math.max(cloth.flip, 2 * Math.acos(Math.min(1, Math.abs(q.dot(tq[k])))) * deg); } sp[k] = v; } at[k] = p; tq[k] = q;
        if (g === '短裙' && count) { const j = 3 * k, u = 3 * P.par[k], c = P.c; for (const n of legs) { P.near(u < 0 ? P.aH : P.x, u < 0 ? j : u, P.x, j, P.cN, 3 * P.ca[n], P.cN, 3 * P.cb[n]); if (c[0] > .5) cloth.bare = Math.max(cloth.bare, P.pr[P.ca[n]] * (1 - c[1]) + P.pr[P.cb[n]] * c[1] - c[2]); } } }
    }
    for (const g in num) cloth[g] = Math.sqrt(cloth[g] / Math.max(num[g], 1)); return {turn: o, foot, cloth};
  };
  window.S = (z, run) => h => h.drive(0, z, run); window.halt = h => h.drive(0, 0);
};
const CASES = {
  待机: `go(0, -5, 0); watch(120); watch(480)`, 走: `go(0, 41, Math.PI); watch(60, S(-1)); watch(240, S(-1))`, 跑: `go(0, 41, Math.PI); watch(70, S(-1, true)); watch(220, S(-1, true))`,
  起跑: `go(0, -5, 0); watch(60, S(1, true))`, 急停: `go(0, -5, 0); watch(60, S(1, true)); watch(90, halt)`, 掉头: `go(0, -5, 0); watch(60, S(1, true)); watch(80, S(-1, true))`,
  原地跳: `go(0, -5, 0); watch(110, (h, i) => i === 3 && h.jump())`, 跑动跳: `go(0, -5.5, 0); watch(60, S(1, true)); watch(80, (h, i) => { h.drive(0, 1, true); if (i === 3) h.jump(); })`,
  走上台阶: `go(0, 23, Math.PI); watch(60, S(-1)); watch(420, S(-1))`, 走下台阶: `go(0, 13, 0); watch(50, S(1)); watch(420, S(1))`, 跑上台阶: `go(0, 24, Math.PI); watch(40, S(-1, true)); watch(200, S(-1, true))`, 跑下台阶: `go(0, 13, 0); watch(50, S(1, true)); watch(190, S(1, true))`, 站在台阶上: `go(0, 16.9, 0); watch(60)`,
  转身中途跑开: `go(0, -5, 0); app.hero.play('转身'); watch(88); watch(60, S(1, true))`, 行礼中途走开: `go(0, -5, 0); app.hero.play('行礼'); watch(70); watch(60, S(1))`,
};
// limits: turning speed of the head in degrees per second, its change within one frame, then feet in metres and m/s
const LIMIT = {待机: [5, 2], 站在台阶上: [5, 2], 掉头: [360, 60], 转身中途跑开: [360, 60]}, REST = [170, 40], CLOTH = {外摆: .75, 短裙: .4, 袖子: .8, flip: 100, bare: .06}, FEET = {sink: .015, hover: .015, slip: .08}, PIVOT = .16;          // in a sharp turn the foot on the ground may turn on its ball
const names = Object.keys(CASES), out = {}, lanes = [0, 1, 2].map(async k => { const p = await b.newPage({viewport: {width: 160, height: 120}}); p.on('pageerror', e => { bad++; console.log('PAGEERROR', e.message); }); await p.goto(`http://127.0.0.1:${srv.address().port}/?quiet&q=low`); await p.waitForFunction(() => window.ready, null, {timeout: 60000}); await p.evaluate(tools); if (!k) ok('碰撞体在工作', await p.evaluate(() => alive()) > 50, ''); for (let i = k; i < names.length; i += 3) out[names[i]] = await p.evaluate(CASES[names[i]]); }); await Promise.all(lanes);
for (const n of names) { const {turn: t, foot: f, cloth: c} = out[n], [max, jolt] = LIMIT[n] || REST, h = t.head; ok(n.padEnd(8, '　'), h.max < max && h.jolt < jolt && f.sink < FEET.sink && f.hover < FEET.hover && f.slip < (n === '掉头' ? PIVOT : FEET.slip) && Object.keys(CLOTH).every(k => c[k] < CLOTH[k]), `头 平均 ${h.avg.toFixed(1)} 最快 ${h.max.toFixed(1)} 度每秒，相邻两帧最多差 ${h.jolt.toFixed(1)}｜胸 ${t.chest.max.toFixed(0)} 手 ${t.leftHand.max.toFixed(0)}｜脚 陷 ${(f.sink * 1000).toFixed(0)} 悬 ${(f.hover * 1000).toFixed(0)} 毫米 滑 ${f.slip.toFixed(3)}｜布 外摆 ${c.外摆.toFixed(2)} 短裙 ${c.短裙.toFixed(2)} 袖 ${c.袖子.toFixed(2)} 翻 ${c.flip.toFixed(0)} 度 透 ${(c.bare * 1000).toFixed(0)} 毫米`); }
console.log(bad ? bad + ' 项失败' : '全部通过'); await b.close(); srv.close(); process.exit(bad ? 1 : 0);
