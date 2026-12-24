import * as THREE from 'three';
import {OrbitControls} from 'three/addons/controls/OrbitControls.js';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {MeshoptDecoder} from 'three/addons/libs/meshopt_decoder.module.js';
import {RoomEnvironment} from 'three/addons/environments/RoomEnvironment.js';

const $ = s => document.querySelector(s), stage = $('#stage');
const renderer = new THREE.WebGLRenderer({antialias: true, powerPreference: 'high-performance'});
renderer.setPixelRatio(Math.min(devicePixelRatio, 2)); renderer.toneMapping = THREE.NoToneMapping; stage.append(renderer.domElement);
const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(22, 1, .05, 40), controls = new OrbitControls(camera, renderer.domElement);
Object.assign(controls, {enableDamping: true, dampingFactor: .08, minDistance: .35, maxDistance: 9, maxPolarAngle: 2.6, autoRotateSpeed: 1.1});
scene.environment = new THREE.PMREMGenerator(renderer).fromScene(new RoomEnvironment(), .04).texture;

// azimuth (deg, 0 = front, 90 = her left side), target height, framed height
const VIEWS = {front: [0, .87, 1.86], three: [28, .87, 1.86], left: [90, .87, 1.86], back: [180, .87, 1.86], right: [-90, .87, 1.86], bust: [18, 1.36, .82], face: [0, 1.535, .40]};
let goal = null, room = 1;
function pose([az, y, h]) {
  const a = az * Math.PI / 180, narrow = Math.max(1, (h > 1 ? .56 : .92) / camera.aspect), d = h * Math.max(narrow, room) / 2 / Math.tan(camera.fov * Math.PI / 360);
  return {p: new THREE.Vector3(Math.sin(a) * d, y + d * .02, Math.cos(a) * d), t: new THREE.Vector3(0, y, h > 1 ? -.05 : 0)};
}
function go(k, now) {
  goal = pose(VIEWS[k]); document.querySelectorAll('[data-view]').forEach(b => b.setAttribute('aria-pressed', b.dataset.view === k));
  if (now || matchMedia('(prefers-reduced-motion: reduce)').matches) { camera.position.copy(goal.p); controls.target.copy(goal.t); goal = null; }
}
controls.addEventListener('start', () => { goal = null; });

// inverted hull drawn per vertex, the same idea as the outline modifier of the master file
const lines = [], INK = {Hair: ['#a79dbf', .24], Skin: ['#8c6f7d', .42], Cloth: ['#8e8299', .60], Boot: ['#8e8299', .55], Lining: ['#3a3342', .5], Ribbon: ['#3a3342', .5], Leather: ['#3a3342', .45], Petal: ['#a79dbf', .28], Gold: ['#8b7768', .30], Silver: ['#7d7480', .32], BlackSteel: ['#2f2a36', .28], Patent: ['#2f2a36', .3], Petticoat: ['#5b5264', .45]};
function outline(mesh) {
  const n = mesh.material.name.replace('YXR_', ''), k = Object.keys(INK).find(q => n.startsWith(q)); if (!k) return;
  const m = new THREE.ShaderMaterial({side: THREE.BackSide, uniforms: {ink: {value: new THREE.Color(INK[k][0])}, w: {value: INK[k][1] * 1e-3}, far: {value: k === 'Hair' || k === 'Petal' ? 1 : 0}},
    vertexShader: 'uniform float w, far; void main(){ vec4 p = modelMatrix * vec4(position, 1.); vec3 n = normalize(mat3(modelMatrix) * normal); float d = distance(p.xyz, cameraPosition); float f = mix(1., 1. - smoothstep(1.6, 3.4, d), far); p.xyz += n * w * clamp(d * .55, .35, 1.8) * f; if (f < .02) p = vec4(0., 0., 1e4, 1.); gl_Position = projectionMatrix * viewMatrix * p; }',
    fragmentShader: 'uniform vec3 ink; void main(){ gl_FragColor = vec4(ink, 1.); \n#include <colorspace_fragment>\n }'});
  const o = new THREE.Mesh(mesh.geometry, m); o.frustumCulled = false; mesh.add(o); lines.push(o);
}

function fit() {
  const w = stage.clientWidth, h = stage.clientHeight; const pad = $('nav').offsetHeight + 34; room = h / Math.max(h - pad, 200) * (w < 640 ? 1.10 : 1.0); renderer.setSize(w, h); camera.aspect = w / h; camera.setViewOffset(w, h, 0, pad / 2 - (w < 640 ? 24 : 0), w, h); camera.updateProjectionMatrix();
}
addEventListener('resize', () => { fit(); });
fit(); go('three', true);

window.createImageBitmap = undefined;          // textures through <img>: also works where a page may not fetch() blob URLs
const raw = atob($('#model').textContent.trim()), buf = new Uint8Array(raw.length); for (let i = 0; i < raw.length; i++) buf[i] = raw.charCodeAt(i);
new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).parse(buf.buffer, '', g => {
  const M = []; g.scene.traverse(o => { if (o.isMesh) M.push(o); });
  for (const o of M) { for (const t of ['map']) if (o.material[t]) o.material[t].anisotropy = 8; if (/Lash/.test(o.material.name)) { o.material.depthWrite = false; o.renderOrder = 2; } outline(o); }
  scene.add(g.scene); $('#load').remove(); window.ready = true;
}, e => { $('#load').textContent = '模型没有载入：' + (e.message || e); });

document.querySelectorAll('[data-view]').forEach(b => b.onclick = () => go(b.dataset.view));
const toggle = (id, on, f) => { const b = $(id); let v = on; b.setAttribute('aria-pressed', v); f(v); b.onclick = () => { v = !v; b.setAttribute('aria-pressed', v); f(v); }; };
toggle('#line', true, v => { window.showLines = v; lines.forEach(o => { o.visible = v; }); });
toggle('#spin', false, v => { controls.autoRotate = v; if (v) goal = null; });
toggle('#dark', false, v => { document.body.classList.toggle('dark', v); scene.background = new THREE.Color(v ? '#2b2733' : '#faf8fb'); });

let last = performance.now();
renderer.setAnimationLoop(now => {
  const dt = Math.min((now - last) / 1000, .25); last = now;
  if (goal) { const k = 1 - Math.exp(-6.5 * dt); camera.position.lerp(goal.p, k); controls.target.lerp(goal.t, k); if (camera.position.distanceTo(goal.p) < .002) goal = null; }
  controls.update(); renderer.render(scene, camera);
});
window.go = go;
