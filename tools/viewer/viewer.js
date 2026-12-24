import * as THREE from 'three';
import {OrbitControls} from 'three/addons/controls/OrbitControls.js';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {MeshoptDecoder} from 'three/addons/libs/meshopt_decoder.module.js';
import {Life, MOODS, ACTS} from './life.js';


const $ = s => document.querySelector(s), $$ = s => document.querySelectorAll(s), stage = $('#stage');
const renderer = new THREE.WebGLRenderer({antialias: true, powerPreference: 'high-performance'});
renderer.setPixelRatio(Math.min(devicePixelRatio, 2)); renderer.toneMapping = THREE.NoToneMapping; stage.append(renderer.domElement);
const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(22, 1, .05, 40), controls = new OrbitControls(camera, renderer.domElement);
Object.assign(controls, {enableDamping: true, dampingFactor: .08, minDistance: .3, maxDistance: 9, maxPolarAngle: 2.6, autoRotateSpeed: 1.1});

// ------------------------------------------------------------------ garments, in the order in which they are put on
const PARTS = [['Body', '底模'], ['Bodice', '衣身'], ['Skirt', '短裙与衬裙'], ['Belt', '双腰带与蝴蝶结'], ['Collar', '翻领与胸饰'], ['Sleeve', '宽袖'], ['Train', '外摆与垂片'], ['Boots', '中筒靴'], ['Choker', '颈带与十字'], ['Hair', '头发'], ['HairAcc', '发饰']];
const GROUP = {Head: 'Body', Face: 'Body', Body: 'Body', Hair_Front: 'Hair', Hair_Back: 'Hair'};
const worn = Object.fromEntries(PARTS.map(p => [p[0], true])); let hair = () => {}, solo = null, mode = 'color', lines = true; const meshes = [];

// ------------------------------------------------------------------ views: azimuth (0 = front, 90 = her left side), target height, framed height
const VIEWS = {three: [28, .87, 1.86], front: [0, .87, 1.86], left: [90, .87, 1.86], back: [180, .87, 1.86], right: [-90, .87, 1.86], bust: [18, 1.30, .92], face: [0, 1.545, .40]};
let goal = null, room = 1, view = 'three';
function pose([az, y, h]) {
  const a = az * Math.PI / 180, narrow = Math.max(1, (h > 1 ? .56 : .92) / camera.aspect), d = h * Math.max(narrow, room) / 2 / Math.tan(camera.fov * Math.PI / 360);
  return {p: new THREE.Vector3(Math.sin(a) * d, y + d * .02, Math.cos(a) * d), t: new THREE.Vector3(0, y, h > 1 ? -.05 : 0)};
}
function go(k, now) {
  view = k; touched = false; goal = pose(VIEWS[k]); $$('[data-view]').forEach(b => b.setAttribute('aria-pressed', b.dataset.view === k));
  if (now || matchMedia('(prefers-reduced-motion: reduce)').matches) { camera.position.copy(goal.p); controls.target.copy(goal.t); goal = null; }
}
let touched = false; controls.addEventListener('start', () => { goal = null; touched = true; });
function fit() {
  const w = stage.clientWidth, h = stage.clientHeight, pad = $('nav').offsetHeight + 34, wide = w > 860; room = h / Math.max(h - pad, 200) * (w < 640 ? 1.10 : 1); renderer.setSize(w, h); camera.aspect = w / h;
  camera.setViewOffset(w, h, wide ? 120 : document.body.classList.contains('panel') ? w * .24 : 0, pad / 2 - (w < 640 ? 24 : 0), w, h); camera.updateProjectionMatrix();
}
new ResizeObserver(() => { fit(); if (!touched) go(view, true); }).observe(stage);          // the frame grows when the page is opened full screen

// ------------------------------------------------------------------ materials of the inspection modes
const MOVE = n => `#include <common>\n#include <morphtarget_pars_vertex>\n#include <skinning_pars_vertex>\n${n}\nvoid main(){\n#include <beginnormal_vertex>\n#include <morphnormal_vertex>\n#include <skinbase_vertex>\n#include <skinnormal_vertex>\n#include <begin_vertex>\n#include <morphtarget_vertex>\n#include <skinning_vertex>\n`;      // position and normal after expression and pose
const clay = side => new THREE.ShaderMaterial({side,                                // plain grey model, light from the upper left of the viewer
  vertexShader: MOVE('varying vec3 n;') + 'n = normalMatrix * objectNormal; gl_Position = projectionMatrix * modelViewMatrix * vec4(transformed, 1.); }',
  fragmentShader: 'varying vec3 n; void main(){ vec3 m = normalize(n) * (gl_FrontFacing ? 1. : -1.); float k = dot(m, normalize(vec3(-.5, .62, .60))) * .5 + .5; vec3 c = mix(vec3(.13, .11, .17), vec3(.76, .73, .79), pow(k, 1.7)); c *= gl_FrontFacing ? 1. : .72; gl_FragColor = vec4(c, 1.); \n#include <colorspace_fragment>\n }'});
const CLAY = {[THREE.FrontSide]: clay(THREE.FrontSide), [THREE.DoubleSide]: clay(THREE.DoubleSide)};
const trueNormals = g => { const q = new THREE.BufferGeometry(); q.setAttribute('position', g.attributes.position); q.setIndex(g.index); q.computeVertexNormals(); return q.attributes.normal; };     // the shading normals of the face are smoothed for the toon look
const GHOST = new THREE.MeshBasicMaterial({color: '#8f83a8', transparent: true, opacity: .16, depthWrite: false, side: THREE.DoubleSide}), WIRE = new THREE.MeshBasicMaterial({color: '#5b4f73', wireframe: true, transparent: true, opacity: .34});
const INK = {Hair: ['#a79dbf', .24], Skin: ['#8c6f7d', .42], Cloth: ['#8e8299', .60], Underwear: ['#8e8299', .5], Boot: ['#8e8299', .55], Lining: ['#3a3342', .5], Ribbon: ['#3a3342', .5], Leather: ['#3a3342', .45], Petal: ['#a79dbf', .28], Gold: ['#8b7768', .30], Silver: ['#7d7480', .32], BlackSteel: ['#2f2a36', .28], Patent: ['#2f2a36', .3], Petticoat: ['#5b5264', .45]};
const twin = (mesh, m) => {                                                        // second skin over the same bones and expressions
  const o = mesh.isSkinnedMesh ? new THREE.SkinnedMesh(mesh.geometry, m) : new THREE.Mesh(mesh.geometry, m); if (mesh.isSkinnedMesh) o.bind(mesh.skeleton, mesh.bindMatrix); if (mesh.morphTargetInfluences) { o.morphTargetInfluences = mesh.morphTargetInfluences; o.morphTargetDictionary = mesh.morphTargetDictionary; } o.frustumCulled = false; mesh.add(o); return o;
};
function outline(mesh, name) {                                                    // inverted hull like the outline modifier of the master file; far strands shrink it back inside of the surface
  const k = Object.keys(INK).find(q => name.startsWith(q)); if (!k) return null;
  const m = new THREE.ShaderMaterial({side: THREE.BackSide, uniforms: {ink: {value: new THREE.Color(INK[k][0])}, w: {value: INK[k][1] * 1e-3}, far: {value: k === 'Hair' || k === 'Petal' ? 1 : 0}, back: {value: /Cloth|Lining|Ribbon|Petticoat/.test(k) ? .006 : 0}},
    vertexShader: MOVE('uniform float w, far, back;') + 'vec4 p = modelMatrix * vec4(transformed, 1.); vec3 n = normalize(mat3(modelMatrix) * objectNormal); float d = distance(p.xyz, cameraPosition), f = mix(1., 1. - 1.5 * smoothstep(1.6, 3.4, d), far); p.xyz += n * w * clamp(d * .55, .35, 1.8) * f; gl_Position = projectionMatrix * viewMatrix * p; vec4 q = projectionMatrix * viewMatrix * vec4(p.xyz + normalize(p.xyz - cameraPosition) * back, 1.); gl_Position.z = q.z / q.w * gl_Position.w; }',          // the lines of cloth lie a little deeper: the inner wall of a squeezed fold cannot draw over the outer one
    fragmentShader: 'uniform vec3 ink; void main(){ gl_FragColor = vec4(ink, 1.); \n#include <colorspace_fragment>\n }'});
  return twin(mesh, m);
}

// ------------------------------------------------------------------ state -> picture
function update() {
  const all = !solo && PARTS.every(p => worn[p[0]]), open = !all;                  // open: the shade of missing clothes and hair is taken away (second colour set, clean skin)
  for (const r of meshes) {
    const on = solo ? r.part === solo : worn[r.part]; r.mesh.visible = on; const ghost = mode === 'xray' && r.part !== 'Body', drawn = /Iris|EyeWhite|EyeLight|Lash/.test(r.name);
    r.mesh.material = ghost ? GHOST : mode === 'clay' || mode === 'wire' ? (drawn ? r.own : CLAY[r.own.side] || CLAY[THREE.DoubleSide]) : r.own;
    if (r.c1) r.mesh.geometry.setAttribute('color', open ? r.c1 : r.c0); if (r.open) r.own.map = open ? r.open : r.map;
    const grey = mode === 'clay' || mode === 'wire'; if (grey && !r.n1) r.n1 = trueNormals(r.mesh.geometry); r.mesh.geometry.setAttribute('normal', grey ? r.n1 : r.n0);
    if (r.line) r.line.visible = lines && mode === 'color';
    if (mode === 'wire' && !r.wire && !/Lash/.test(r.name)) { r.wire = twin(r.mesh, WIRE); r.wire.renderOrder = 3; } if (r.wire) r.wire.visible = mode === 'wire';
  }
  $$('#list [data-part]').forEach(b => { const k = b.dataset.part, on = solo ? solo === k : worn[k]; b.setAttribute('aria-pressed', on); }); $$('#list [data-solo]').forEach(b => b.setAttribute('aria-pressed', solo === b.dataset.solo));
  let n = 0; while (n < PARTS.length && worn[PARTS[n][0]]) n++; const step = PARTS.slice(n).every(p => !worn[p[0]]) ? n - 1 : null; if (step !== null) $('#step').value = step;
  $('#steptext').textContent = solo ? '单独查看：' + PARTS.find(p => p[0] === solo)[1] : all ? '全部穿上' : step === 0 ? '底模，只有普通内衣' : step !== null ? '穿到：' + PARTS[step][1] : '已取下 ' + PARTS.filter(p => !worn[p[0]]).length + ' 件';
  $$('[data-mode]').forEach(b => b.setAttribute('aria-pressed', b.dataset.mode === mode)); hair();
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
// ------------------------------------------------------------------ clips, expressions, gaze
let life = null; const press = (sel, key, v) => $$(sel).forEach(b => b.setAttribute('aria-pressed', b.dataset[key] === v));
$('#acts').innerHTML = ACTS.map(([k, n]) => `<button data-act="${k}">${n}</button>`).join(''); $('#moods').innerHTML = MOODS.map(([k, n]) => `<button data-mood="${k}">${n}</button>`).join('');
$$('[data-act]').forEach(b => b.onclick = () => life && life.play(b.dataset.act)); $$('[data-mood]').forEach(b => b.onclick = () => { if (life) { life.mood = b.dataset.mood; press('[data-mood]', 'mood', life.mood); } });
$('#power').oninput = e => { if (life) life.power = +e.target.value; };
$$('[data-tab]').forEach(b => b.onclick = () => { $$('[data-tab]').forEach(q => q.setAttribute('aria-selected', q === b)); $$('[data-pane]').forEach(q => { q.hidden = q.dataset.pane !== b.dataset.tab; }); });
// ---- physics: wind, gravity, pulling at hair and cloth
$('#windk').oninput = e => { if (life) life.sim.level = +e.target.value; }; $('#gravk').oninput = e => { if (life) life.sim.phys.grav = +e.target.value; }; $('#puff').onclick = () => { if (life) life.sim.gust(); };
const hold = {id: -1}, xy = e => { const r = renderer.domElement.getBoundingClientRect(); return [e.clientX - r.left, e.clientY - r.top, r.width, r.height]; }, seek = e => { const [x, y, w, h] = xy(e); return life && life.on.tug && life.on.sway ? life.sim.pick(x, y, camera, w, h, e.pointerType === 'touch' ? 26 : 16) : -1; };
stage.addEventListener('pointerdown', e => { if (hold.id >= 0 || !e.isPrimary || e.button) return; const i = seek(e); if (i < 0) return; hold.id = e.pointerId; controls.enabled = false; life.sim.grab(i, camera); stage.setPointerCapture(e.pointerId); stage.style.cursor = 'grabbing'; e.stopPropagation(); }, true);
stage.addEventListener('pointermove', e => { if (hold.id === e.pointerId) { const [x, y, w, h] = xy(e); life.sim.drag(x, y, camera, w, h); } else if (e.pointerType === 'mouse' && !e.buttons) stage.style.cursor = seek(e) < 0 ? '' : 'grab'; });
for (const k of ['pointerup', 'pointercancel', 'lostpointercapture']) stage.addEventListener(k, e => { if (hold.id !== e.pointerId) return; hold.id = -1; life.sim.grab(-1); controls.enabled = true; stage.style.cursor = ''; });
const KIND = {hair: 'Hair', acc: 'HairAcc', skirt: 'Skirt', train: 'Train', streamer: 'Train', bow: 'Belt', sleeve: 'Sleeve', choker: 'Choker'}; hair = () => { if (life) { const P = life.sim.phys; P.bare = P.names.map(n => { const k = KIND[n.split('_')[0]]; return !(solo ? solo === k : worn[k]) || /fringe|side|ahoge/.test(n); }); } };          // what is taken off cannot be pulled
fit(); go("three", true); window.cam = camera; window.ctl = controls;

// ------------------------------------------------------------------ model
window.createImageBitmap = undefined;                                              // textures through <img>: also works where a page may not fetch() blob URLs
// ornaments: the same painted spheres as in the master file, no reflections needed
const MATCAP = {Gold: 'MC_Gold', GoldBorder: 'MC_Gold', Silver: 'MC_Silver', BlackSteel: 'MC_Black', Patent: 'MC_Black', Pearl: 'MC_Pearl', Crystal: 'MC_Crystal'}, BALLS = {}, ball = k => BALLS[k] ||= Object.assign(new THREE.TextureLoader().load(SKIN[k]), {colorSpace: THREE.SRGBColorSpace});
const SKIN = JSON.parse($('#skins').textContent), raw = atob($('#model').textContent.trim()), buf = new Uint8Array(raw.length); for (let i = 0; i < raw.length; i++) buf[i] = raw.charCodeAt(i);
new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).parse(buf.buffer, '', g => {
  const M = []; g.scene.traverse(o => { if (o.isMesh) M.push(o); });
  for (const o of M) {
    o.frustumCulled = false;
    let q = o; while (q && !/^Yinxing_/.test(q.name)) q = q.parent; const key = (q ? q.name : o.name).replace(/^Yinxing_/, '').replace(/_\d+$/, ''), name = o.material.name.replace('YXR_', ''); o.material = MATCAP[name] ? new THREE.MeshMatcapMaterial({matcap: ball(MATCAP[name]), side: o.material.side, vertexColors: true, color: name === 'GoldBorder' ? '#fbf1e2' : '#ffffff'}) : o.material.clone(); if (o.material.map) o.material.map.anisotropy = 8;
    if (/Lash/.test(name)) { o.material.depthWrite = false; o.renderOrder = 2; }
    const under = key === 'Train' && name === 'Lining'; if (under) {               // the outer wall of the train lining lies 3 cm deeper than drawn: a squeezed fold never lets it through the cloth in front
      const g = o.geometry, n = g.attributes.normal, p = new Float32Array(n.count), v = new THREE.Vector3(); o.updateWorldMatrix(true, false); for (let i = 0; i < n.count; i++) { o.getVertexPosition(i, v); p[i] = v.x * n.getX(i) + v.z * n.getZ(i) > 0 ? .03 : 0; } g.setAttribute('push', new THREE.BufferAttribute(p, 1));
      o.material.onBeforeCompile = s => { s.vertexShader = 'attribute float push;\n' + s.vertexShader.replace('#include <project_vertex>', '#include <project_vertex>\n{ vec4 q = projectionMatrix * (mvPosition + vec4(normalize(mvPosition.xyz) * push, 0.)); gl_Position.z = q.z / q.w * gl_Position.w; }'); };
    }
    const r = {mesh: o, own: o.material, map: o.material.map, name, part: GROUP[key] || key, c0: o.geometry.attributes.color, c1: o.geometry.attributes.color_1, n0: o.geometry.attributes.normal, line: under ? null : outline(o, name)}, s = SKIN[name];
    if (s) { r.open = new THREE.TextureLoader().load(s); r.open.flipY = false; r.open.colorSpace = THREE.SRGBColorSpace; r.open.anisotropy = 8; }
    meshes.push(r);
  }
  const TABLE = JSON.parse($('#physics').textContent); scene.add(g.scene); life = window.life = new Life(g, TABLE, M.filter(o => o.morphTargetDictionary)); life.skeleton(scene, TABLE.rest); hair(); life.onchange = () => press('[data-act]', 'act', life.name);
  for (const k of ['blink', 'gaze', 'sway', 'tug']) toggle('#' + k, true, v => { life.on[k] = v; }); toggle('#bones', false, v => life.show(v));
  press('[data-mood]', 'mood', ''); life.play(matchMedia('(prefers-reduced-motion: reduce)').matches ? '' : '待机'); update(); $('#load').remove(); window.ready = true;
}, e => { $('#load').textContent = '模型没有载入：' + (e.message || e); });

let last = performance.now();
renderer.setAnimationLoop(now => {
  const dt = Math.min((now - last) / 1000, .25); last = now;
  if (goal) { const k = 1 - Math.exp(-6.5 * dt); camera.position.lerp(goal.p, k); controls.target.lerp(goal.t, k); if (camera.position.distanceTo(goal.p) < .002) goal = null; }
  controls.update(); if (life && !window.hold) life.update(dt, camera); renderer.render(scene, camera);
});
