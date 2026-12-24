import * as THREE from 'three';
import {OrbitControls} from 'three/addons/controls/OrbitControls.js';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {MeshoptDecoder} from 'three/addons/libs/meshopt_decoder.module.js';
import {RoomEnvironment} from 'three/addons/environments/RoomEnvironment.js';

const $ = s => document.querySelector(s), $$ = s => document.querySelectorAll(s), stage = $('#stage');
const renderer = new THREE.WebGLRenderer({antialias: true, powerPreference: 'high-performance'});
renderer.setPixelRatio(Math.min(devicePixelRatio, 2)); renderer.toneMapping = THREE.NoToneMapping; stage.append(renderer.domElement);
const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(22, 1, .05, 40), controls = new OrbitControls(camera, renderer.domElement);
Object.assign(controls, {enableDamping: true, dampingFactor: .08, minDistance: .3, maxDistance: 9, maxPolarAngle: 2.6, autoRotateSpeed: 1.1});
scene.environment = new THREE.PMREMGenerator(renderer).fromScene(new RoomEnvironment(), .04).texture;

// ------------------------------------------------------------------ garments, in the order in which they are put on
const PARTS = [['Body', '裸模'], ['Base', '贴身打底'], ['Bodice', '衣身'], ['Skirt', '短裙与衬裙'], ['Belt', '双腰带与蝴蝶结'], ['Collar', '翻领与胸饰'], ['Sleeve', '宽袖'], ['Train', '外摆与垂片'], ['Boots', '中筒靴'], ['Choker', '颈带与十字'], ['Hair', '头发'], ['HairAcc', '发饰']];
const GROUP = {Head: 'Body', Face: 'Body', Body: 'Body', Hair_Front: 'Hair', Hair_Back: 'Hair'};
const covered = w => w('Base') || (w('Bodice') && w('Skirt'));                     // nothing on the trunk: the body is shown as a plain porcelain mannequin
const worn = Object.fromEntries(PARTS.map(p => [p[0], true])); let solo = null, mode = 'color', lines = true; const meshes = [];

// ------------------------------------------------------------------ views: azimuth (0 = front, 90 = her left side), target height, framed height
const VIEWS = {three: [28, .87, 1.86], front: [0, .87, 1.86], left: [90, .87, 1.86], back: [180, .87, 1.86], right: [-90, .87, 1.86], bust: [18, 1.30, .92], face: [0, 1.545, .40]};
let goal = null, room = 1, view = 'three';
function pose([az, y, h]) {
  const a = az * Math.PI / 180, narrow = Math.max(1, (h > 1 ? .56 : .92) / camera.aspect), d = h * Math.max(narrow, room) / 2 / Math.tan(camera.fov * Math.PI / 360);
  return {p: new THREE.Vector3(Math.sin(a) * d, y + d * .02, Math.cos(a) * d), t: new THREE.Vector3(0, y, h > 1 ? -.05 : 0)};
}
function go(k, now) {
  view = k; goal = pose(VIEWS[k]); $$('[data-view]').forEach(b => b.setAttribute('aria-pressed', b.dataset.view === k));
  if (now || matchMedia('(prefers-reduced-motion: reduce)').matches) { camera.position.copy(goal.p); controls.target.copy(goal.t); goal = null; }
}
controls.addEventListener('start', () => { goal = null; });
function fit() {
  const w = stage.clientWidth, h = stage.clientHeight, pad = $('nav').offsetHeight + 34, wide = w > 860; room = h / Math.max(h - pad, 200) * (w < 640 ? 1.10 : 1); renderer.setSize(w, h); camera.aspect = w / h;
  camera.setViewOffset(w, h, wide ? 120 : document.body.classList.contains('panel') ? w * .24 : 0, pad / 2 - (w < 640 ? 24 : 0), w, h); camera.updateProjectionMatrix();
}
addEventListener('resize', fit);

// ------------------------------------------------------------------ materials of the inspection modes
const clay = side => new THREE.ShaderMaterial({side,                                // plain grey model, light from the upper left of the viewer
  vertexShader: 'varying vec3 n; void main(){ n = normalMatrix * normal; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }',
  fragmentShader: 'varying vec3 n; void main(){ vec3 m = normalize(n) * (gl_FrontFacing ? 1. : -1.); float k = dot(m, normalize(vec3(-.5, .62, .60))) * .5 + .5; vec3 c = mix(vec3(.13, .11, .17), vec3(.76, .73, .79), pow(k, 1.7)); c *= gl_FrontFacing ? 1. : .72; gl_FragColor = vec4(c, 1.); \n#include <colorspace_fragment>\n }'});
const CLAY = {[THREE.FrontSide]: clay(THREE.FrontSide), [THREE.DoubleSide]: clay(THREE.DoubleSide)};
const trueNormals = g => { const q = new THREE.BufferGeometry(); q.setAttribute('position', g.attributes.position); q.setIndex(g.index); q.computeVertexNormals(); return q.attributes.normal; };     // the shading normals of the face are smoothed for the toon look
const GHOST = new THREE.MeshBasicMaterial({color: '#8f83a8', transparent: true, opacity: .16, depthWrite: false, side: THREE.DoubleSide}), WIRE = new THREE.MeshBasicMaterial({color: '#5b4f73', wireframe: true, transparent: true, opacity: .34});
const INK = {Hair: ['#a79dbf', .24], Skin: ['#8c6f7d', .42], Cloth: ['#8e8299', .60], BaseSuit: ['#8e8299', .5], Boot: ['#8e8299', .55], Lining: ['#3a3342', .5], Ribbon: ['#3a3342', .5], Leather: ['#3a3342', .45], Petal: ['#a79dbf', .28], Gold: ['#8b7768', .30], Silver: ['#7d7480', .32], BlackSteel: ['#2f2a36', .28], Patent: ['#2f2a36', .3], Petticoat: ['#5b5264', .45]};
function outline(mesh, name) {                                                    // inverted hull drawn per vertex, the same idea as the outline modifier of the master file
  const k = Object.keys(INK).find(q => name.startsWith(q)); if (!k) return null;
  const m = new THREE.ShaderMaterial({side: THREE.BackSide, uniforms: {ink: {value: new THREE.Color(INK[k][0])}, w: {value: INK[k][1] * 1e-3}, far: {value: k === 'Hair' || k === 'Petal' ? 1 : 0}},
    vertexShader: 'uniform float w, far; void main(){ vec4 p = modelMatrix * vec4(position, 1.); vec3 n = normalize(mat3(modelMatrix) * normal); float d = distance(p.xyz, cameraPosition); float f = mix(1., 1. - smoothstep(1.6, 3.4, d), far); p.xyz += n * w * clamp(d * .55, .35, 1.8) * f; if (f < .02) p = vec4(0., 0., 1e4, 1.); gl_Position = projectionMatrix * viewMatrix * p; }',
    fragmentShader: 'uniform vec3 ink; void main(){ gl_FragColor = vec4(ink, 1.); \n#include <colorspace_fragment>\n }'});
  const o = new THREE.Mesh(mesh.geometry, m); o.frustumCulled = false; mesh.add(o); return o;
}

const LIN = Float32Array.from({length: 256}, (_, i) => i <= 10 ? i / 3294.6 : ((i / 255 + .055) / 1.055) ** 2.4), ENC = Uint8ClampedArray.from({length: 4096}, (_, i) => { const v = i / 4095; return Math.round(255 * (v <= .0031308 ? v * 12.92 : 1.055 * v ** (1 / 2.4) - .055)); });
const SKINS = new Set(['Skin_Head', 'Skin_Body']), neutral = a => { const c = new Float32Array(a.count * 4).fill(1); for (let i = 0; i < a.count; i++) c[i * 4] = c[i * 4 + 1] = c[i * 4 + 2] = .2126 * a.getX(i) + .7152 * a.getY(i) + .0722 * a.getZ(i); return new THREE.BufferAttribute(c, 4); };          // shade without its rose tint
function porcelain(img) {                                                         // grey copy of the skin for the bare mannequin: same drawing, no skin colour
  const c = document.createElement('canvas'); c.width = img.naturalWidth || img.width; c.height = img.naturalHeight || img.height; const x = c.getContext('2d', {willReadFrequently: true}); x.drawImage(img, 0, 0); const d = x.getImageData(0, 0, c.width, c.height), p = d.data;
  for (let i = 0; i < p.length; i += 4) { const y = (.2126 * LIN[p[i]] + .7152 * LIN[p[i + 1]] + .0722 * LIN[p[i + 2]]) * 4095; p[i] = ENC[y * .879 | 0]; p[i + 1] = ENC[y * .839 | 0]; p[i + 2] = ENC[y * .922 | 0]; }
  x.putImageData(d, 0, 0); const t = new THREE.CanvasTexture(c); t.flipY = false; t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t;
}

// ------------------------------------------------------------------ state -> picture
function update() {
  const all = !solo && PARTS.every(p => worn[p[0]]), open = !all, bare = mode === 'xray' || !covered(k => solo ? solo === k : worn[k]);                  // open: the shade of missing clothes and hair is taken away (second colour set, clean skin)
  for (const r of meshes) {
    const on = solo ? r.part === solo : worn[r.part]; r.mesh.visible = on; const ghost = mode === 'xray' && r.part !== 'Body', drawn = /Iris|EyeWhite|EyeLight|Lash/.test(r.name);
    r.mesh.material = ghost ? GHOST : mode === 'clay' || mode === 'wire' ? (drawn ? r.own : CLAY[r.own.side] || CLAY[THREE.DoubleSide]) : r.own;
    if (r.c1) { if (bare && SKINS.has(r.name) && !r.c2) r.c2 = neutral(r.c1); r.mesh.geometry.setAttribute('color', bare && r.c2 ? r.c2 : open ? r.c1 : r.c0); } if (r.open) { r.own.map = bare && r.grey ? r.grey : open ? r.open : r.map; if (r.line) r.line.material.uniforms.ink.value.set(bare ? '#8b8694' : INK.Skin[0]); }
    const grey = mode === 'clay' || mode === 'wire'; if (grey && !r.n1) r.n1 = trueNormals(r.mesh.geometry); r.mesh.geometry.setAttribute('normal', grey ? r.n1 : r.n0);
    if (r.line) r.line.visible = lines && mode === 'color';
    if (mode === 'wire' && !r.wire && !/Lash/.test(r.name)) { r.wire = new THREE.Mesh(r.mesh.geometry, WIRE); r.wire.renderOrder = 3; r.mesh.add(r.wire); } if (r.wire) r.wire.visible = mode === 'wire';
  }
  $$('#list [data-part]').forEach(b => { const k = b.dataset.part, on = solo ? solo === k : worn[k]; b.setAttribute('aria-pressed', on); }); $$('#list [data-solo]').forEach(b => b.setAttribute('aria-pressed', solo === b.dataset.solo));
  let n = 0; while (n < PARTS.length && worn[PARTS[n][0]]) n++; const step = PARTS.slice(n).every(p => !worn[p[0]]) ? n - 1 : null; if (step !== null) $('#step').value = step;
  $('#steptext').textContent = solo ? '单独查看：' + PARTS.find(p => p[0] === solo)[1] : all ? '全部穿上' : step === 0 ? '裸模，不带任何衣物饰品' : step !== null ? '穿到：' + PARTS[step][1] : '已取下 ' + PARTS.filter(p => !worn[p[0]]).length + ' 件';
  $$('[data-mode]').forEach(b => b.setAttribute('aria-pressed', b.dataset.mode === mode));
}
$('#list').innerHTML = PARTS.map(([k, n], i) => `<li><button data-part="${k}" ${i ? '' : 'disabled'}><span>${n}</span></button><button data-solo="${k}" aria-label="单独查看${n}">单看</button></li>`).join('');
$('#list').onclick = e => {
  const b = e.target.closest('button'); if (!b) return;
  if (b.dataset.solo) solo = solo === b.dataset.solo ? null : b.dataset.solo; else if (solo) { solo = null; } else { const k = b.dataset.part; worn[k] = !worn[k]; if (k === 'Hair' && !worn.Hair) worn.HairAcc = false; if (k === 'HairAcc' && worn.HairAcc) worn.Hair = true; } update();          // the ornaments sit on the hair
};
const upto = n => { solo = null; PARTS.forEach((p, i) => { worn[p[0]] = i <= n; }); update(); };
$('#step').max = PARTS.length - 1; $('#step').value = PARTS.length - 1; $('#step').oninput = e => upto(+e.target.value); $('#all').onclick = () => upto(PARTS.length - 1); $('#none').onclick = () => upto(0);
$$('[data-mode]').forEach(b => b.onclick = () => { mode = b.dataset.mode; update(); });
$$('[data-view]').forEach(b => b.onclick = () => go(b.dataset.view));
const toggle = (id, on, f) => { const b = $(id); let v = on; b.setAttribute('aria-pressed', v); f(v); b.onclick = () => { v = !v; b.setAttribute('aria-pressed', v); f(v); }; };
toggle('#line', true, v => { lines = v; update(); });
toggle('#spin', false, v => { controls.autoRotate = v; if (v) goal = null; });
toggle('#dark', false, v => { document.body.classList.toggle('dark', v); scene.background = new THREE.Color(v ? '#2b2733' : '#faf8fb'); });
$('#open').onclick = () => { const v = document.body.classList.toggle('panel'); $('#open').setAttribute('aria-expanded', v); fit(); };
fit(); go('three', true);

// ------------------------------------------------------------------ model
window.createImageBitmap = undefined;                                              // textures through <img>: also works where a page may not fetch() blob URLs
const SKIN = JSON.parse($('#skins').textContent), raw = atob($('#model').textContent.trim()), buf = new Uint8Array(raw.length); for (let i = 0; i < raw.length; i++) buf[i] = raw.charCodeAt(i);
new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).parse(buf.buffer, '', g => {
  const M = []; g.scene.traverse(o => { if (o.isMesh) M.push(o); });
  for (const o of M) {
    let q = o; while (q && !/^Yinxing_/.test(q.name)) q = q.parent; const key = (q ? q.name : o.name).replace(/^Yinxing_/, '').replace(/_\d+$/, ''), name = o.material.name.replace('YXR_', ''); o.material = o.material.clone(); if (o.material.map) o.material.map.anisotropy = 8;
    if (/Lash/.test(name)) { o.material.depthWrite = false; o.renderOrder = 2; }
    const r = {mesh: o, own: o.material, map: o.material.map, name, part: GROUP[key] || key, c0: o.geometry.attributes.color, c1: o.geometry.attributes.color_1, n0: o.geometry.attributes.normal, line: outline(o, name)}, s = SKIN[name];
    if (s) { r.open = new THREE.TextureLoader().load(s, t => { r.grey = porcelain(t.image); update(); }); r.open.flipY = false; r.open.colorSpace = THREE.SRGBColorSpace; r.open.anisotropy = 8; }
    meshes.push(r);
  }
  scene.add(g.scene); update(); $('#load').remove(); window.ready = true;
}, e => { $('#load').textContent = '模型没有载入：' + (e.message || e); });

let last = performance.now();
renderer.setAnimationLoop(now => {
  const dt = Math.min((now - last) / 1000, .25); last = now;
  if (goal) { const k = 1 - Math.exp(-6.5 * dt); camera.position.lerp(goal.p, k); controls.target.lerp(goal.t, k); if (camera.position.distanceTo(goal.p) < .002) goal = null; }
  controls.update(); renderer.render(scene, camera);
});
