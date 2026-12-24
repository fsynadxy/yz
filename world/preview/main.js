// 网页预览：镜头、触摸与键盘操控、占位角色、氛围与画质切换。地图本身在 ../src，这里只是它的一个使用者。
import * as THREE from 'three';
import {createWorld, QUALITY, SPOTS} from '../src/index.js';
import {BOX, PLAN, paved, pool, inside, clamp, mix, smooth} from '../src/layout.js';
import {loadPlaceholder} from './placeholder.js';

const $ = s => document.querySelector(s), $$ = s => [...document.querySelectorAll(s)], data = id => $('#' + id).textContent.trim(), stage = $('#stage'), still = matchMedia('(prefers-reduced-motion: reduce)').matches, touch = matchMedia('(pointer: coarse)').matches, V3 = THREE.Vector3;
const store = {get(k, d) { try { return localStorage.getItem('xingchui.' + k) ?? d; } catch { return d; } }, set(k, v) { try { localStorage.setItem('xingchui.' + k, v); } catch { /* private window */ } }}, query = new URLSearchParams(location.search);
const say = t => { $('#load p').textContent = t; }, fail = e => { console.error(e); document.body.classList.add('failed'); say('没有载入：' + (e?.message || e)); };

// ------------------------------------------------------------------ renderer
let renderer; try { renderer = new THREE.WebGLRenderer({antialias: true, powerPreference: 'high-performance'}); } catch (e) { fail('这个浏览器没有开启 WebGL 2'); throw e; }
renderer.toneMapping = THREE.NoToneMapping; renderer.setClearColor('#2b2f6c'); stage.append(renderer.domElement); const canvas = renderer.domElement, scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(34, 1, .1, 400);
canvas.addEventListener('webglcontextlost', e => { e.preventDefault(); $('#load').hidden = false; say('画面被系统收回了，请刷新页面'); });
/** phones start with the middle level, tablets and computers with the high one; the resolution then follows the measured frame time */
const guess = () => { const s = Math.min(screen.width, screen.height), c = navigator.hardwareConcurrency || 4; return touch && s < 600 ? 'medium' : c <= 2 ? 'low' : 'high'; };
let world, hero, choice = query.get('q') || store.get('quality', 'auto'), quality = choice in QUALITY ? choice : guess(), scale = 1, W = 1, H = 1;
function resize() { W = stage.clientWidth; H = stage.clientHeight; renderer.setPixelRatio(clamp(Math.min(devicePixelRatio || 1, QUALITY[quality].dpr, Math.sqrt(4.6e6 / Math.max(W * H, 1))) * scale, .6, 2)); renderer.setSize(W, H, false); camera.aspect = W / Math.max(H, 1); rig.fov = mix(34, 52, clamp((1.25 - camera.aspect) / .8)); const low = H - $('nav').getBoundingClientRect().top; camera.setViewOffset(W, H, 0, low * .42, W, H); }          // the picture moves up, the buttons do not stand on her feet

// ------------------------------------------------------------------ camera on a leash
const rig = {yaw: .17, pitch: -.04, dist: 5.3, gy: 0, gp: 0, target: new V3(0, 1.12, 0), fov: 34, spare: 0, move: null, follow: true, near: 5.3};
const back = (y, p, d, t, out = new V3()) => out.set(t.x + Math.sin(y) * Math.cos(p) * d, t.y + Math.sin(p) * d, t.z + Math.cos(y) * Math.cos(p) * d), height = d => mix(1.42, 1.08, smooth(1.1, 4.2, d));
/** glides to a view. to: {yaw, pitch, dist, target?} */
const glide = (to, seconds = 1.6) => { const d = (to.yaw - rig.yaw + Math.PI * 3) % (Math.PI * 2) - Math.PI; if (still) seconds = 0; if (!seconds) { Object.assign(rig, {pitch: to.pitch, dist: to.dist, yaw: to.yaw, move: null, gy: 0, gp: 0}); return; } rig.move = {t: 0, seconds, from: {yaw: rig.yaw, pitch: rig.pitch, dist: rig.dist}, to: {yaw: rig.yaw + d, pitch: to.pitch, dist: to.dist}}; };
const viewOf = s => { const d = s.camera.position.clone().sub(s.camera.target), l = d.length(); return {yaw: Math.atan2(d.x, d.z) * (camera.aspect < .8 && s.id === 'dial' ? .35 : 1), pitch: Math.asin(d.y / l), dist: l * (camera.aspect < .8 ? .95 : 1)}; };
function moveCamera(dt) {
  if (rig.move) { const m = rig.move; m.t = Math.min(1, m.t + dt / m.seconds); const k = 1 - (1 - m.t) ** 3; for (const n of ['yaw', 'pitch', 'dist']) rig[n] = mix(m.from[n], m.to[n], k); if (m.t >= 1) rig.move = null; }
  else if (!fingers.size) { const f = Math.exp(-6 * dt), g = (1 - f) / 6; rig.yaw += rig.gy * g; rig.pitch += rig.gp * g; rig.gy *= f; rig.gp *= f; }          // glides on after the finger is lifted, the same way at any frame rate const lim = world.view; rig.pitch = clamp(rig.pitch, Math.PI / 2 - lim.maxPolar, Math.PI / 2 - lim.minPolar); rig.dist = clamp(rig.dist, lim.minDistance + .25, lim.maxDistance);
  if (rig.follow && hero) { _t.copy(hero.pos).setY(hero.pos.y + height(rig.dist)); rig.target.lerp(_t, hero.still2 ? 1 : 1 - Math.exp(-9 * dt)); hero.still2 = false; } camera.fov = mix(camera.fov, rig.fov * (rig.dist < 2 ? .92 : 1), 1 - Math.exp(-8 * dt)); back(rig.yaw, rig.pitch, rig.dist, rig.target, camera.position); world.view.clamp(camera.position, rig.target);
  const real = camera.position.distanceTo(rig.target); rig.near = real < rig.near ? real : Math.min(real, rig.near + dt * 4); if (rig.near < real - .001) camera.position.lerpVectors(rig.target, camera.position, rig.near / real); camera.lookAt(rig.target); camera.updateProjectionMatrix(); camera.updateMatrixWorld();
}
const _t = new V3();

// ------------------------------------------------------------------ touch, mouse, keys
const fingers = new Map(); let pinch = 0, tap = null, moved = 0; canvas.style.touchAction = 'none';
canvas.addEventListener('pointerdown', e => { canvas.setPointerCapture(e.pointerId); fingers.set(e.pointerId, [e.clientX, e.clientY]); rig.move = null; rig.gy = rig.gp = 0; moved = e.timeStamp; tap = fingers.size === 1 && e.button === 0 ? {x: e.clientX, y: e.clientY, t: e.timeStamp} : null; if (fingers.size === 2) { const [a, b] = [...fingers.values()]; pinch = Math.hypot(a[0] - b[0], a[1] - b[1]); } closePanels(); });
canvas.addEventListener('pointermove', e => {
  const p = fingers.get(e.pointerId); if (!p) return; const dx = e.clientX - p[0], dy = e.clientY - p[1]; p[0] = e.clientX; p[1] = e.clientY; if (tap && Math.hypot(e.clientX - tap.x, e.clientY - tap.y) > 9) tap = null;
  if (fingers.size === 1) { const k = 3.4 / Math.min(W, H, 900); const t = Math.max(8, e.timeStamp - moved) / 1000; rig.yaw -= dx * k; rig.pitch += dy * k * .8; rig.gy = clamp(mix(rig.gy, -dx * k / t, .5), -4, 4); rig.gp = clamp(mix(rig.gp, dy * k * .8 / t, .5), -2, 2); moved = e.timeStamp; } else if (fingers.size === 2) { const [a, b] = [...fingers.values()], d = Math.hypot(a[0] - b[0], a[1] - b[1]); if (pinch > 10 && d > 10) rig.dist *= pinch / d; pinch = d; rig.yaw -= dx * .0022; rig.gy = rig.gp = 0; }
});
const lift = e => { fingers.delete(e.pointerId); if (tap && e.type === 'pointerup' && e.timeStamp - tap.t < 400) walkTo(e.clientX, e.clientY); tap = null; if (fingers.size || e.timeStamp - moved > 90) rig.gy = rig.gp = 0; if (fingers.size === 2) { const [a, b] = [...fingers.values()]; pinch = Math.hypot(a[0] - b[0], a[1] - b[1]); } }; canvas.addEventListener('pointerup', lift); canvas.addEventListener('pointercancel', lift);
canvas.addEventListener('wheel', e => { e.preventDefault(); rig.move = null; rig.dist *= Math.exp(clamp(e.deltaY, -160, 160) * (e.ctrlKey ? .006 : .0011)); }, {passive: false}); canvas.addEventListener('contextmenu', e => e.preventDefault()); for (const n of ['gesturestart', 'gesturechange']) document.addEventListener(n, e => e.preventDefault());
/** where a tap meets the ground: marches along the ray over the height field */
function ground(px, py) { const o = camera.position, d = new V3(px / W * 2 - 1, 1 - py / H * 2, .5).unproject(camera).sub(o).normalize(); let a = 0; for (let t = .4; t < 60; t += .2) { const x = o.x + d.x * t, y = o.y + d.y * t, z = o.z + d.z * t; if (y < world.heightAt(x, z)) { let b = t; for (let i = 0; i < 12; i++) { const m = (a + b) / 2; if (o.y + d.y * m < world.heightAt(o.x + d.x * m, o.z + d.z * m)) b = m; else a = m; } return inside(o.x + d.x * b, o.z + d.z * b) > -1 ? [o.x + d.x * b, o.z + d.z * b] : null; } a = t; } return null; }
const marker = new THREE.Mesh(new THREE.RingGeometry(.15, .19, 40).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({color: '#fff2d2', transparent: true, opacity: 0, depthWrite: false})); marker.renderOrder = 40;
function walkTo(px, py) { if (!hero || !hero.root.visible || busy) return; const r = canvas.getBoundingClientRect(), g = ground(px - r.left, py - r.top); if (!g) return; const p = world.nav.path(hero.pos.x, hero.pos.z, ...g); if (!p) return; const [x, z] = p.at(-1); marker.position.set(x, world.heightAt(x, z) + .025, z); marker.life = 1.4; hero.follow(p); setSpot(''); }
const keys = new Set(), MOVE = {KeyW: [0, 1], ArrowUp: [0, 1], KeyS: [0, -1], ArrowDown: [0, -1], KeyA: [-1, 0], ArrowLeft: [-1, 0], KeyD: [1, 0], ArrowRight: [1, 0]}; addEventListener('keydown', e => { if (e.ctrlKey || e.metaKey || e.altKey) { keys.clear(); return; } if (e.target.closest?.('button, input, [role=listbox]') && !/^Key/.test(e.code)) return; if (MOVE[e.code]) { keys.add(e.code); e.preventDefault(); } }); addEventListener('keyup', e => keys.delete(e.code)); addEventListener('blur', () => { keys.clear(); fingers.clear(); });
const pad = $('#pad'), knob = $('#pad i'), stick = {id: null, x: 0, y: 0}; const hold = e => { const r = pad.getBoundingClientRect(), m = r.width / 2; let x = (e.clientX - r.left - m) / (m * .72), y = (e.clientY - r.top - m) / (m * .72); const l = Math.hypot(x, y); if (l > 1) { x /= l; y /= l; } stick.x = x; stick.y = y; knob.style.transform = `translate(${x * m * .62}px, ${y * m * .62}px)`; };
pad.addEventListener('pointerdown', e => { e.preventDefault(); stick.id = e.pointerId; pad.setPointerCapture(e.pointerId); hold(e); closePanels(); }); pad.addEventListener('pointermove', e => { if (e.pointerId === stick.id) hold(e); }); for (const n of ['pointerup', 'pointercancel', 'lostpointercapture']) pad.addEventListener(n, e => { if (e.pointerId !== stick.id) return; stick.id = null; stick.x = stick.y = 0; knob.style.transform = ''; });
function steer(dt) {
  let x = stick.x, y = -stick.y; for (const k of keys) { x += MOVE[k][0]; y += MOVE[k][1]; } const l = Math.hypot(x, y); if (!hero || busy) return; if (l < .1) { hero.drive(0, 0); return; } if (l > 1) { x /= l; y /= l; } const s = Math.sin(rig.yaw), c = Math.cos(rig.yaw); hero.drive(-s * y + c * x, -c * y - s * x); setSpot(''); rig.move = null;
  if (!fingers.size) rig.yaw -= x * dt * .55 * Math.min(1, l);                                          // the camera drifts along behind her
}

// ------------------------------------------------------------------ panels and buttons
let busy = false, spot = 'dial'; const press = (sel, key, v) => $$(sel).forEach(b => b.setAttribute('aria-pressed', b.dataset[key] === v)), veil = $('#veil'), wait = s => new Promise(r => setTimeout(r, s * 1000)), setSpot = id => { if (spot !== id) { spot = id; press('[data-spot]', 'spot', id); } };
const closePanels = () => { for (const [b, p] of [['#set', '#sheet'], ['#mapbtn', '#map']]) { $(p).hidden = true; $(b).setAttribute('aria-expanded', false); } }, panel = (b, p) => { $(b).onclick = () => { const open = $(p).hidden; closePanels(); $(p).hidden = !open; $(b).setAttribute('aria-expanded', open); if (open && p === '#map') plan(); }; };
$('#spots').innerHTML = SPOTS.map(s => `<button data-spot="${s.id}">${s.name}</button>`).join('');
async function goSpot(id, cut) {
  const s = SPOTS.find(q => q.id === id); if (!s || busy) return; busy = true; closePanels(); if (!cut) { veil.classList.add('on'); await wait(still ? .05 : .28); } hero?.place(s.position.x, s.position.z, s.yaw, world); if (hero) hero.still2 = true; rig.follow = true; glide(viewOf(s), 0); rig.target.copy(s.position); rig.target.y += height(rig.dist); rig.near = 99; setSpot(id); veil.classList.remove('on'); busy = false;
}
$('#spots').onclick = e => { const b = e.target.closest('[data-spot]'); if (b) { b.scrollIntoView({inline: 'center', block: 'nearest', behavior: still ? 'auto' : 'smooth'}); goSpot(b.dataset.spot); } };
const setMood = (k, s = still ? 0 : 2.4) => { world.setMood(k, s); press('[data-mood]', 'mood', k); document.body.dataset.mood = k; store.set('mood', k); }; $$('[data-mood]').forEach(b => b.onclick = () => world && setMood(b.dataset.mood));
$('#enter').onclick = () => entrance(); $$('[data-act]').forEach(b => b.onclick = () => { hero?.follow(null); hero?.play(b.dataset.act); });
$$('[data-q]').forEach(b => b.onclick = () => rebuild(b.dataset.q)); const flag = (id, on, f) => { const b = $(id), set = v => { b.setAttribute('aria-pressed', v); f(v); }; b.onclick = () => set(b.getAttribute('aria-pressed') !== 'true'); set(on); };
let stats = false; flag('#who', true, v => { if (hero) { hero.root.visible = v; world.actors.forEach(a => { a.shadow = v ? 1 : 0; }); } }); flag('#info', query.has('info') || store.get('info', '0') === '1', v => { stats = v; $('#meter').hidden = !v; store.set('info', v ? '1' : '0'); }); panel('#set', '#sheet'); panel('#mapbtn', '#map');

/** she arrives: a column of light on the dial, the ring lights up, the camera comes closer */
async function entrance() {
  if (busy || !hero) return; busy = true; closePanels(); hero.play('待机'); hero.place(0, 0, 0, world); hero.still2 = true; hero.root.visible = false; const s = SPOTS[0], v = viewOf(s); setSpot('dial'); rig.follow = true; rig.target.set(0, 1.3, 0); rig.near = 99; world.actors.forEach(a => { a.shadow = 0; }); glide({yaw: v.yaw + .42, pitch: .10, dist: Math.min(11.5, v.dist * 2.1)}, 0); glide(v, 5.2);
  await world.entrance(still ? 1.2 : 5, k => { const a = smooth(.30, .42, k); hero.root.visible = k > .32; hero.lift = (1 - smooth(.32, .66, k)) * .42; world.actors.forEach(q => { q.shadow = a; }); }); hero.lift = 0; $('#who').setAttribute('aria-pressed', true); busy = false;
}

// ------------------------------------------------------------------ plan of the garden, tap to travel
const sheet = $('#map canvas'), MW = 264, MH = 360; let printed = null; function plan() {
  sheet.width = MW; sheet.height = MH; const g = sheet.getContext('2d'); if (!printed) { printed = g.createImageData(MW, MH); for (let j = 0; j < MH; j++) for (let i = 0; i < MW; i++) { const x = BOX.x + (i + .5) / MW * BOX.w, z = BOX.z + (j + .5) / MH * BOX.d, e = inside(x, z), o = (j * MW + i) * 4, r = Math.hypot(x, z), f = world.nav.free(x, z); let c = [0, 0, 0, 0]; if (e > 0) { c = r < PLAN.dial.r ? [84, 77, 130, 255] : r < 14 && pool(x, z) < 0 ? [118, 137, 214, 255] : paved(x, z) < 0 ? [226, 219, 236, 255] : [158, 186, 184, 255]; if (f < .05 && pool(x, z) > .2) c = c.map((v, n) => n < 3 ? v * .72 : 255); c[3] = 255 * clamp(e * 1.6); } printed.data.set(c, o); } }
  g.putImageData(printed, 0, 0); const P = (x, z) => [(x - BOX.x) / BOX.w * MW, (z - BOX.z) / BOX.d * MH], star = (x, y, r, k = .26, a = 0) => { g.beginPath(); for (let i = 0; i < 8; i++) { const q = i % 2 ? r * k * 1.4 : r, t = i * Math.PI / 4 + a; g.lineTo(x + Math.sin(t) * q, y - Math.cos(t) * q); } g.closePath(); g.fill(); }; g.fillStyle = '#efeaf6'; star(...P(0, 0), 20, .14); g.fillStyle = '#e8cf97'; for (const s of SPOTS) star(...P(s.position.x, s.position.z), 6); if (hero) { const [x, y] = P(hero.pos.x, hero.pos.z), a = hero.yaw; g.fillStyle = '#fff'; g.strokeStyle = '#4a4371'; g.lineWidth = 2; g.beginPath(); g.moveTo(x + Math.sin(a) * 11, y + Math.cos(a) * 11); g.lineTo(x + Math.sin(a + 2.5) * 8, y + Math.cos(a + 2.5) * 8); g.lineTo(x + Math.sin(a - 2.5) * 8, y + Math.cos(a - 2.5) * 8); g.closePath(); g.fill(); g.stroke(); }
}
sheet.onclick = e => { if (!hero || busy) return; const r = sheet.getBoundingClientRect(), x = BOX.x + (e.clientX - r.left) / r.width * BOX.w, z = BOX.z + (e.clientY - r.top) / r.height * BOX.d; if (inside(x, z) < .5) return; const p = world.nav.path(hero.pos.x, hero.pos.z, x, z); if (p) { hero.follow(p); setSpot(''); closePanels(); } };

// ------------------------------------------------------------------ frame loop, resolution follows the frame time
let last = performance.now(), sum = 0, frames = 0, slow = 0, fast = 0, mean = 0, ticks = 0, running = false, trial = null, floor = 0;
function pace(dt) {
  sum += dt; frames++; if (sum < 1) return; mean = sum / frames; sum = frames = 0; ticks++; if (stats) { const i = renderer.info.render; $('#meter').textContent = `${Math.round(1 / mean)} 帧 ｜ ${i.calls} 次绘制 ｜ ${(i.triangles / 1e4).toFixed(1)} 万面 ｜ ${canvas.width}×${canvas.height} ｜ 画质${QUALITY[quality].name}`; } if (choice !== 'auto' || ticks < 3 || document.hidden || busy) return;
  // slower than 38 frames: draw fewer pixels and look whether that helped. If it did not, the pace is set by something else (battery saver, a 30 Hz limit) and the picture stays sharp
  if (trial) { if (++trial.n < 2) return; if (mean > trial.mean * .92) { scale = trial.scale; floor = trial.mean * 1.25; resize(); } trial = null; slow = 0; return; } slow = mean > Math.max(1 / 38, floor) ? slow + 1 : 0; fast = mean < 1 / 56 ? fast + 1 : 0;
  if (slow >= 2 && scale > .6) { trial = {mean, scale, n: 0}; scale = Math.max(.55, scale * .8); resize(); } else if (slow >= 4 && quality !== 'low') { slow = 0; scale = .9; rebuild(quality === 'high' ? 'medium' : 'low', true); } else if (fast >= 8 && scale < 1) { scale = Math.min(1, scale * 1.12); fast = 0; resize(); }
}
function frame(now) { const dt = clamp((now - last) / 1000, 0, .25); last = now; if (!running) return; pace(dt); if (!running) return; tick(dt); renderer.render(scene, camera); }          // a change of size clears the canvas, so it has to come before drawing
function tick(dt) { steer(dt); if (hero) { hero.model.position.y = hero.lift || 0; hero.update(dt, world, camera); } moveCamera(dt); world.update(dt, camera); if (marker.life > 0) { marker.life -= dt; marker.material.opacity = Math.min(1, marker.life) * .9; marker.scale.setScalar(1.5 - .5 * Math.min(1, marker.life)); } else marker.material.opacity = 0; }

// ------------------------------------------------------------------ start
const files = JSON.parse(data('assets')); async function make(q) { quality = q; const w = await createWorld({renderer, quality: q, mood: store.get('mood', 'night'), assets: files, progress: p => { $('#load b').style.width = (12 + p * 60) + '%'; }}); scene.add(w.group); return w; }
async function rebuild(q, silent) {
  if (busy) return; if (!silent) { choice = q; store.set('quality', q); press('[data-q]', 'q', q); if (q === 'auto') { q = guess(); } scale = 1; } if (q === quality) { resize(); return; } busy = true; veil.classList.add('on'); await wait(.3); running = false; const mood = world.mood, old = world; old.dispose(); store.set('mood', mood); try { world = await make(q); if (hero) world.addActor(hero.root); expose(); resize(); } catch (e) { fail(e); return; } running = true; last = performance.now(); veil.classList.remove('on'); busy = false;
}
const expose = () => { window.app = {world, hero, rig, camera, scene, renderer, goSpot, entrance, setMood, tick, rebuild, walkTo, ground, get busy() { return busy; }, get quality() { return quality; }, shot() { renderer.render(scene, camera); }, pause(v) { running = !v; last = performance.now(); }}; };
(async () => {
  resize(); new ResizeObserver(() => { resize(); if (running) renderer.render(scene, camera); }).observe(stage); say('正在展开云海…'); world = await make(quality); say('正在请她过来…'); await new Promise(r => setTimeout(r)); const g = await loadPlaceholder({glb: data('model'), springs: JSON.parse(data('springs')), balls: JSON.parse(data('balls'))}).catch(e => { console.error(e); return null; }); if (g) { hero = g; scene.add(hero.root); world.addActor(hero.root); hero.place(0, 0, 0, world); } $('#load b').style.width = '88%'; scene.add(marker);
  const m = query.get('mood') || store.get('mood', 'night'); setMood(m in world.moods ? m : 'night', 0); press('[data-q]', 'q', choice in QUALITY ? choice : 'auto'); press('[data-spot]', 'spot', 'dial'); document.body.classList.toggle('touch', touch); expose(); await goSpot('dial', true); tick(1 / 60); if (renderer.extensions.has('KHR_parallel_shader_compile')) await renderer.compileAsync(scene, camera).catch(() => {}); renderer.render(scene, camera); $('#load').hidden = true; running = true; last = performance.now(); renderer.setAnimationLoop(frame); window.ready = true; if (!still && !query.has('quiet')) entrance();
})().catch(fail);
