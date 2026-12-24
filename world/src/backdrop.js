// 远景：天空、银河、星点、那颗银星、云、云海、远处的浮岛。全部画在庭院后面，深度压在远裁剪面以内，宿主相机的 far 不需要调大。
import * as THREE from 'three';
import {HEAD, SKY, FOG, LIGHT} from './glsl.js';
import {BACK, solid} from './materials.js';
import {Kit} from './geo.js';
import {D, random, fbm, smooth} from './layout.js';

const DEEP = 'if (gl_Position.w > 100.) gl_Position.z = gl_Position.w - .05;';                // beyond 100 m the depth runs on towards infinity: nothing is cut off by the far plane of the host camera
const OUT = '\n#include <colorspace_fragment>\n', V = (...a) => new THREE.Vector3(...a);
export const STAR = {azimuth: 3.4, elevation: 13};                                // 银星：晨昏都在的那一颗
export const toDir = (az, el) => V(Math.sin(az * D) * Math.cos(el * D), Math.sin(el * D), -Math.cos(az * D) * Math.cos(el * D));
const over = {transparent: false, blending: THREE.CustomBlending, blendSrc: THREE.SrcAlphaFactor, blendDst: THREE.OneMinusSrcAlphaFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor, depthWrite: false}, add = {...over, blendDst: THREE.OneFactor};      // blended, yet drawn in the opaque pass and thus before water and glow

export function sky(U, T) {
  const s = toDir(STAR.azimuth, STAR.elevation), c = toDir(-6, 30), t = V(.84, .46, .10); t.addScaledVector(c, -t.dot(c)).normalize(); const n = V().crossVectors(c, t), gal = new THREE.Matrix3().set(t.x, t.y, t.z, n.x, n.y, n.z, c.x, c.y, c.z);
  const m = new THREE.Mesh(new THREE.SphereGeometry(1, 40, 24), new THREE.ShaderMaterial({
    side: THREE.BackSide, depthWrite: false, uniforms: {...U, uCirrus: {value: T.cirrus}, uGalaxy: {value: T.galaxy}, uGal: {value: gal}, uStarDir: {value: s}},
    vertexShader: 'varying vec3 vD; void main(){ vD = position; vec4 p = projectionMatrix * vec4(mat3(viewMatrix) * position, 1.); gl_Position = p.xyww; gl_Position.z *= .999999; }',
    fragmentShader: HEAD + SKY + /* glsl */`
      uniform sampler2D uCirrus, uGalaxy; uniform mat3 uGal; uniform vec3 uStarDir, uDiscDir, uDiscCol, uHaloCol, uCirrusCol, uStarCol; uniform vec4 uSkyK; uniform float uMeteor; varying vec3 vD;       // uSkyK: cirrus, galaxy, halo, disc size
      void main(){
        vec3 d = normalize(vD), c = skyRamp(d); float n = texture(uNoise, vec2(atan(d.x, -d.z) * .55, d.y * 1.3)).r - .5; c += n * .022;
        if (uSkyK.y > .003) { vec3 g = uGal * d; vec2 uv = vec2(atan(g.x, g.z) / 6.2831853 + .5, asin(clamp(g.y, -1., 1.)) / .64 * .5 + .5); if (uv.y > 0. && uv.y < 1.) { vec3 q = textureGrad(uGalaxy, uv, vec2(.0005, 0.), vec2(0., .002)).rgb; vec3 h = mix(vec3(.38, .45, .98), vec3(.94, .66, .92), q.g); h = mix(h, vec3(1., .95, .96), pow(q.r, 1.5)); c += h * (q.r * .46 + q.b * .55) * uSkyK.y * smoothstep(.0, .26, d.y); } }
        float y = max(d.y, 0.); vec2 q = d.xz / (y + .13); float ci = texture(uCirrus, q * .085 + vec2(uTime * .0006, .13)).r, c2 = texture(uCirrus, q.yx * .05 + vec2(.4, uTime * .0004)).r; c = mix(c, uCirrusCol, clamp(ci * .85 + c2 * c2 * .7, 0., 1.) * uSkyK.x * smoothstep(.02, .20, d.y));
        float a = dot(d, uDiscDir), h = acos(clamp(a, -1., 1.)); c += uHaloCol * uSkyK.z * (exp(-h * 9.) * .75 + exp(-h * 2.6) * .32); c = mix(c, uDiscCol, smoothstep(uSkyK.w, uSkyK.w * .86, h));
        // now and then a falling star
        if (uMeteor > .01 && d.y > .05) { float n = floor(uTime / 7.), f = fract(uTime / 7.) * 7.; vec2 h = fract(sin(vec2(n * 12.99, n * 78.23)) * 43758.54); if (h.x > .35 && f < 1.1) { float az = (h.y - .5) * 3.6, el = .42 + .35 * h.x; vec3 A = vec3(sin(az) * cos(el), sin(el), -cos(az) * cos(el)), B = normalize(vec3(cos(az), -.55 - h.x * .4, sin(az))); B = normalize(B - A * dot(A, B)); vec3 C = cross(A, B); float u = dot(d, B) - f * .42, v = abs(dot(d, C)); if (dot(d, A) > .5) c += vec3(.85, .90, 1.) * exp(-v * 900.) * smoothstep(-.22, 0., u) * step(u, 0.) * smoothstep(1.1, .5, f) * smoothstep(0., .15, f) * uMeteor; } }
        // the silver star: a point, a long cross of light, a breath of glow
        vec3 r = normalize(cross(vec3(0., 1., 0.), uStarDir)), u = cross(uStarDir, r); vec2 p = vec2(dot(d, r), dot(d, u)); if (dot(d, uStarDir) > 0.) { float l = length(p), tw = 1. + 1.1 * smoothstep(.55, .75, uEntrance) * smoothstep(1., .8, uEntrance) + .10 * sin(uTime * 1.9) + .06 * sin(uTime * 5.3); vec2 e = abs(p);
          float ray = exp(-e.x * 1500.) * exp(-e.y * 26.) + exp(-e.y * 1700.) * exp(-e.x * 44.) * .85; vec2 k = abs(vec2(p.x + p.y, p.x - p.y)) * .7071; ray += (exp(-k.x * 2600.) * exp(-k.y * 120.) + exp(-k.y * 2600.) * exp(-k.x * 120.)) * .5; c += uStarCol * tw * (ray * 1.1 + smoothstep(.0052, .0022, l) + exp(-l * 95.) * .55 + exp(-l * 17.) * .16); }
        gl_FragColor = vec4(toLin(clamp(c, 0., 1.)), 1.);${OUT}}`}));
  m.renderOrder = BACK.sky; m.frustumCulled = false; return m;
}

export function stars(U, n) {
  const r = random(77), P = new Float32Array(n * 3), A = new Float32Array(n * 4), g = new THREE.BufferGeometry(); for (let i = 0; i < n; i++) { let z = r() * 1.06 - .04, a = r() * 6.2832; const s = Math.sqrt(1 - Math.min(z * z, 1)); P.set([Math.cos(a) * s, z, Math.sin(a) * s], i * 3); const b = r() ** 7; A.set([.62 + .5 * r() ** 3 + b * 2.5, r() * 6.28, r(), .30 + .70 * r() ** 1.6 + b], i * 4); }
  g.setAttribute('position', new THREE.BufferAttribute(P, 3)); g.setAttribute('aStar', new THREE.BufferAttribute(A, 4)); const m = new THREE.Points(g, new THREE.ShaderMaterial({...add, uniforms: U,
    vertexShader: HEAD + 'uniform float uPixel, uStars; attribute vec4 aStar; varying vec3 vC; varying float vS; void main(){ vec4 p = projectionMatrix * vec4(mat3(viewMatrix) * position, 1.); gl_Position = p.xyww; gl_Position.z *= .999998; float t = .72 + .28 * sin(uTime * (.8 + aStar.z * 2.) + aStar.y); vS = aStar.x; gl_PointSize = max(aStar.x * 1.75, 1.3) * uPixel * (aStar.x > 2.2 ? 3.2 : 1.); vC = mix(mix(vec3(.72, .80, 1.), vec3(1., .94, .88), aStar.z), vec3(1.), .4) * aStar.w * t * uStars * smoothstep(.0, .30, position.y); if (uStars < .004) gl_Position = vec4(2., 2., 2., 1.); }',
    fragmentShader: 'varying vec3 vC; varying float vS; void main(){ vec2 p = gl_PointCoord * 2. - 1.; float l = length(p), a = pow(max(1. - l, 0.), 1.7) * 1.5; if (vS > 2.2) { vec2 e = abs(p); a = smoothstep(.34, .05, l) + exp(-e.x * 16.) * smoothstep(1., 0., e.y) * .75 + exp(-e.y * 16.) * smoothstep(1., 0., e.x) * .75; } gl_FragColor = vec4(vC, clamp(a, 0., 1.)); }'}));
  m.renderOrder = BACK.galaxy; m.frustumCulled = false; return m;
}

// [azimuth, base elevation, width in degrees, atlas cell, mirrored, speed]. The view towards the ring (azimuth 0) stays open: heads rise to both sides like a pair of curtains
const HEAPS = [
  [-39, 1.0, 42, 0, 0], [37, 1.2, 40, 3, 1], [-68, .6, 46, 1, 1], [70, .4, 52, 0, 1], [104, 1, 40, 2, 0], [-103, .5, 44, 3, 0], [138, .8, 46, 1, 0], [-138, .4, 48, 2, 1], [172, .5, 44, 3, 1], [-172, 1.4, 36, 0, 0],
  [-22, .9, 17, 5, 0], [21, .7, 15, 4, 1], [-52, 1, 18, 6, 1], [55, 1, 16, 7, 0], [88, 1, 18, 5, 0], [-86, 1, 18, 4, 1], [122, .6, 20, 6, 0], [-121, .8, 18, 7, 1], [155, .8, 18, 4, 0], [-155, .6, 20, 5, 1],
  [-20, 21, 26, 8, 0], [24, 17, 24, 9, 0], [48, 27, 28, 10, 1], [-55, 25, 26, 11, 0], [95, 22, 28, 8, 1], [-98, 24, 30, 10, 0], [150, 20, 26, 9, 1], [-150, 26, 28, 11, 1]];
const CELL = i => i < 4 ? [i % 2 * .5, Math.floor(i / 2) * .25, .5, .25] : i < 8 ? [(i - 4) % 2 * .25, .75 + Math.floor((i - 4) / 2) * .125, .25, .125] : [.5 + (i - 8) % 2 * .25, .75 + Math.floor((i - 8) / 2) * .125, .25, .125];
export const CLOUD = /* glsl */`
uniform sampler2D uClouds; uniform vec3 uCloudLit, uCloudMid, uCloudShade, uCloudRim, uDiscDir; uniform float uHaze;
// heads in front of the light: the body turns dark and only the edge which looks towards the sun or the moon shines
vec3 cloudCol(vec3 q, vec2 uv, vec3 d, float flip, float reach, float back){
  vec3 b = mix(uCloudShade, uCloudMid, smoothstep(.08, .85, q.g)), c = mix(b, uCloudLit, smoothstep(.08, .92, q.r) * (1. - .72 * back)); if (back < .01) return c;
  vec3 r = normalize(cross(d, vec3(0., 1., 0.))), u = cross(r, d), w = uDiscDir - d; vec2 l = normalize(vec2(dot(w, r) * flip, -dot(w, u)) + 1e-4); float e = q.b - textureLod(uClouds, uv + l * reach, 3.).b * .7 - textureLod(uClouds, uv + l * reach * 2.4, 4.).b * .3; return mix(c, uCloudRim, clamp(e * 1.15, 0., .9) * back * (.55 + .45 * q.g)); }
`;
export function clouds(U, T) {
  const n = HEAPS.length, P = [], Q = [], A = [], I = []; HEAPS.forEach(([az, el, w, cell, flip], i) => { const [u, v, uw, vh] = CELL(cell), h = w * .5; for (const [x, y] of [[-.5, 0], [.5, 0], [.5, 1], [-.5, 1]]) { P.push(az + x * w, el - h * .13 + y * h, i); const X = flip ? .5 - x : x + .5; Q.push(u + (X * .996 + .002) * uw, v + (1 - y) * vh * .996 + .002 * vh); A.push(cell > 7 ? .55 : 1, (cell > 7 ? .010 : cell > 3 ? .006 : .0035) * (flip ? -1 : 1)); } const k = i * 4; I.push(k, k + 1, k + 2, k, k + 2, k + 3); });
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(Q, 2)); g.setAttribute('aK', new THREE.Float32BufferAttribute(A, 2)); g.setIndex(I);
  const m = new THREE.Mesh(g, new THREE.ShaderMaterial({...over, side: THREE.DoubleSide, uniforms: {...U, uClouds: {value: T.clouds}},
    vertexShader: HEAD + /* glsl */`attribute vec2 aK; varying vec2 vUv; varying vec3 vD; varying float vA, vF; void main(){ vF = sign(aK.y); float az = radians(position.x + sin(uTime * abs(aK.y) + position.z) * 3.), el = radians(position.y); vD = vec3(sin(az) * cos(el), sin(el), -cos(az) * cos(el)); vUv = uv; vA = aK.x; vec4 p = projectionMatrix * vec4(mat3(viewMatrix) * vD, 1.); gl_Position = p.xyww; gl_Position.z *= .999997; }`,
    fragmentShader: HEAD + SKY + CLOUD + /* glsl */`varying vec2 vUv; varying vec3 vD; varying float vA, vF; void main(){ vec3 q = texture(uClouds, vUv).rgb; if (q.b < .004) discard; vec3 d = normalize(vD); float back = smoothstep(.30, .95, dot(normalize(d.xz), uSunXZ)); vec3 c = cloudCol(q, vUv, d, vF, .011, back), s = skyRamp(vec3(d.x, max(d.y, .03), d.z)); c = mix(c, s, clamp(uHaze * smoothstep(.34, .0, d.y) + .05 + .13 * (1. - back), 0., 1.)); gl_FragColor = vec4(toLin(c), q.b * vA);${OUT}}`}));
  m.renderOrder = BACK.farCloud; m.frustumCulled = false; return m;
}

/** the sea of clouds below the island: a mesh which rolls slowly, and rows of heads towards the horizon */
export function cloudSea(U, T, seg = 112) {
  const R = [24]; while (R.at(-1) < 1400) R.push(R.at(-1) * 1.105 + .4); const P = [], I = [], n = seg; R.forEach(r => { for (let k = 0; k < n; k++) { const a = k / n * 6.2831853; P.push(Math.sin(a) * r, 0, -Math.cos(a) * r); } }); for (let j = 0; j + 1 < R.length; j++) for (let k = 0; k < n; k++) { const a = j * n + k, b = j * n + (k + 1) % n; I.push(a, b, a + n, b, b + n, a + n); }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setIndex(I); const u = {...U, uSea: {value: T.sea}, uClouds: {value: T.clouds}};
  const a = new THREE.Mesh(g, new THREE.ShaderMaterial({uniforms: u, side: THREE.DoubleSide,
    vertexShader: HEAD + /* glsl */`uniform sampler2D uSea; varying vec3 vP; varying vec2 vS; void main(){ vec3 p = position; float r = length(p.xz); vS = p.xz / 210. + vec2(uTime * .0011, uTime * .0006); float lod = clamp(log2(r / 60.) + 1., 0., 6.), h = textureLod(uSea, vS, lod).b * .8 + textureLod(uSea, vS * 2.7 + .31, lod + 1.).b * .2; p.y = -21.5 + h * 14.5 * smoothstep(18., 60., r) + smoothstep(120., 900., r) * 3.; vP = p; gl_Position = projectionMatrix * viewMatrix * vec4(p, 1.); ${DEEP} }`,
    fragmentShader: HEAD + SKY + /* glsl */`uniform sampler2D uSea; uniform vec3 uSeaLit, uSeaMid, uSeaShade; varying vec3 vP; varying vec2 vS; void main(){ vec3 q = texture(uSea, vS).rgb, w = texture(uSea, vS * 2.7 + .31).rgb, d = vP - cameraPosition; float l = length(d), lit = q.r * .72 + w.r * .28 * (.4 + q.r); vec3 c = mix(uSeaShade, uSeaMid, smoothstep(.15, .80, q.g * .7 + w.g * .3)); c = mix(c, uSeaLit, smoothstep(.22, .95, lit)); vec3 e = normalize(vec3(d.x, max(abs(d.y) * .02, .0), d.z)); e.y = .004; vec3 s = skyRamp(e); c = mix(c, s, (1. - exp(-pow(l * .0042, 1.25)))); gl_FragColor = vec4(toLin(c), 1.);${OUT}}`}));
  a.renderOrder = BACK.sea; a.frustumCulled = false;
  const p = [], q = [], k = [], ix = []; let base = 0; for (const [r, y, h, rep, row, off, haze] of [[1150, -40, 150, 3, 0, .10, .74], [760, -34, 100, 3, 1, .42, .62], [480, -28, 60, 3, 0, .77, .48], [300, -23, 34, 4, 1, .15, .34], [190, -19, 19, 4, 0, .55, .22], [118, -17, 11, 4, 1, .9, .12]]) { const s = 72; for (let i = 0; i <= s; i++) { const t = i / s * 6.2831853; for (const v of [0, 1]) { p.push(Math.sin(t) * r, y + v * h, -Math.cos(t) * r); q.push(i / s * rep + off, (row ? .625 : .5) + (1 - v) * .123 + .001); k.push(haze, .0006 / Math.sqrt(r / 100)); } } for (let i = 0; i < s; i++) { const j = base + i * 2; ix.push(j, j + 2, j + 1, j + 1, j + 2, j + 3); } base += (s + 1) * 2; }
  const b = new THREE.BufferGeometry(); b.setAttribute('position', new THREE.Float32BufferAttribute(p, 3)); b.setAttribute('uv', new THREE.Float32BufferAttribute(q, 2)); b.setAttribute('aK', new THREE.Float32BufferAttribute(k, 2)); b.setIndex(ix);
  const c = new THREE.Mesh(b, new THREE.ShaderMaterial({...over, side: THREE.DoubleSide, uniforms: u,
    vertexShader: HEAD + `attribute vec2 aK; varying vec2 vUv; varying vec3 vP; varying float vH; void main(){ vUv = vec2(uv.x + uTime * aK.y, uv.y); vH = aK.x; vP = position; gl_Position = projectionMatrix * viewMatrix * vec4(position, 1.); ${DEEP} }`,
    fragmentShader: HEAD + SKY + CLOUD + /* glsl */`varying vec2 vUv; varying vec3 vP; varying float vH; void main(){ vec3 q = texture(uClouds, vUv).rgb; if (q.b < .004) discard; vec3 d = normalize(vP - cameraPosition); float back = smoothstep(.30, .95, dot(normalize(d.xz), uSunXZ)); vec3 c = cloudCol(q, vUv, d, 1., .006, back); d.y = max(d.y, .004); c = mix(c, skyRamp(d), min(vH + .16 * (1. - back), 1.)); gl_FragColor = vec4(toLin(c), q.b * .94);${OUT}}`}));
  c.renderOrder = BACK.seaBank; c.frustumCulled = false; return [a, c];
}

/** floating isles with spires, shapes only: they live in the haze */
export function isles(U, T) {
  const k = new Kit(), TAU = Math.PI * 2;
  const isle = (az, dist, y, s, seed, towers, squash = 1) => { const x = Math.sin(az * D) * dist, z = -Math.cos(az * D) * dist; k.at(x, y, z, -az * D, () => {
    const r = random(seed * 97 | 0), n = 34, m = 9, wob = a => 1 + .26 * fbm(Math.cos(a) * 1.4 + seed, Math.sin(a) * 1.4 + 3, 3) + .10 * fbm(Math.cos(a) * 5 + seed, Math.sin(a) * 5, 2), spikes = Array.from({length: 7}, (_, i) => { const a = r() * TAU, q = i ? r.range(.2, .72) : .08; return [Math.sin(a) * q, Math.cos(a) * q, i ? r.range(.35, .95) : 1.35, i ? r.range(.10, .22) : .34]; });
    const top = (u, v, q) => (.20 * (1 - q * q) + .09 * fbm(u * 3 + seed, v * 3, 3)) * smooth(1.06, .7, q) + .05 * fbm(Math.atan2(u, v) * 2.4 + seed, q * 2, 2) * smooth(.6, 1, q), low = (u, v, q) => { let h = .10 + .20 * (1 - q); for (const [cx, cz, d, w] of spikes) h += d * Math.exp(-((u - cx) ** 2 + (v - cz) ** 2) / (w * w * 1.3)); return -h * smooth(1.04, .72, q) * (1 + .30 * fbm(u * 5 + seed, v * 5, 2)) - .05 * smooth(1, .9, q); };
    const pt = (j, i, f) => { const q = (j / m) ** .8, a = i / n * TAU, w = q * wob(a), u = Math.sin(a) * w, v = -Math.cos(a) * w * squash; return [u * s, f(u, v, q) * s, v * s]; };
    for (let j = 0; j < m; j++) for (let i = 0; i < n; i++) { const tone = fbm(i * .5 + seed * 5, j * .6, 2); k.use(j > 6 ? '#b9b2cf' : tone > .1 ? '#93a5b4' : '#8397ab', 'ground'); k.uvk = .03; let a = pt(j, i, top), b = pt(j, i + 1, top), c = pt(j + 1, i + 1, top), d = pt(j + 1, i, top); if (j) k.poly([a, b, c]); k.poly([a, c, d]); k.use(tone > 0 ? '#a59fc6' : '#8f89b5', 'rock'); k.uvk = .022; a = pt(j, i, low); b = pt(j, i + 1, low); c = pt(j + 1, i + 1, low); d = pt(j + 1, i, low); const ao = [.62 + .035 * j, .62 + .035 * (j + 1)]; k.poly([a, d, c], 0, [ao[0], ao[1], ao[1]]); if (j) k.poly([a, c, b], 0, [ao[0], ao[1], ao[0]]); }
    for (let i = 0; i < 9; i++) { const a = r() * TAU, q = r.range(.35, .86), u = Math.sin(a) * q, v = -Math.cos(a) * q * squash, h = r.range(.05, .11) * s; k.use('#8794b4', 'ground'); k.uvk = .05; k.at(u * s, top(u, v, q) * s - .01 * s, v * s, 0, () => k.lathe([[h * .30, 0], [h * .42, h * .45], [h * .22, h * 1.2], [0, h * 1.9]], 6, {smooth: 1})); }
    for (const [tx, tz, h, w, hall] of towers) k.at(tx * s, top(tx, tz, Math.hypot(tx, tz)) * s - .03 * s, tz * s, .35, () => { const H = h * s, W = w * s, wall = '#c9c4de', roof = '#8781b4'; k.use(wall, 'plain'); k.uvk = .05;
      if (hall) { k.box(W * 2, H * .42, W * hall, W * .06); k.use(roof, 'plain'); k.uvk = .05; const y = H * .42, hx = W * 1.12, hz = W * hall * .52, R = H; k.poly([[-hx, y, hz], [hx, y, hz], [0, R, hz * .96]]); k.poly([[hx, y, -hz], [-hx, y, -hz], [0, R, -hz * .96]]); k.poly([[hx, y, hz], [hx, y, -hz], [0, R, -hz * .96], [0, R, hz * .96]]); k.poly([[-hx, y, -hz], [-hx, y, hz], [0, R, hz * .96], [0, R, -hz * .96]]); return; }
      k.lathe([[W * 1.2, 0], [W, H * .08], [W * .94, H * .38], [W * 1.12, H * .40, 1], [W * 1.08, H * .43], [W * .82, H * .45], [W * .78, H * .56], [W * .92, H * .575, 1], [W * .88, H * .595]], 8, {flat: true}); k.use(roof, 'plain'); k.uvk = .05; k.lathe([[W * .84, H * .595], [W * .40, H * .78], [W * .14, H * 1.0], [0, H * 1.26]], 8, {flat: true}); k.use(wall, 'plain'); for (let i = 0; i < 4; i++) k.at(Math.sin(i * TAU / 4 + .785) * W * .86, H * .40, Math.cos(i * TAU / 4 + .785) * W * .86, 0, () => k.lathe([[W * .16, 0], [W * .13, H * .10], [0, H * .24]], 4, {flat: true}));
      k.use('#ffdca4', 'plain', 'light', 1); for (let i = 0; i < 8; i++) if ((i * 5 + seed * 7 | 0) % 3) k.at(0, H * (.16 + .13 * (i % 2)), 0, i * TAU / 8 + TAU / 16, () => k.poly([[-.12 * W, 0, W * .94], [.12 * W, 0, W * .94], [.12 * W, .045 * H, W * .935], [0, .075 * H, W * .93], [-.12 * W, .045 * H, W * .935]])); }); }); };
  // the cathedral stands under the silver star
  isle(7, 335, 1, 47, 1.3, [[0, -.02, 1.75, .088], [-.17, .10, 1.10, .062], [.17, .10, 1.18, .062], [0, .24, .52, .13, 2.6], [-.31, -.02, .82, .050], [.31, .00, .90, .050], [-.44, .10, .54, .042], [.46, .06, .62, .042], [-.10, -.22, .95, .046], [.12, -.24, .86, .046], [.60, -.10, .40, .034], [-.60, -.06, .44, .034]]);
  isle(-13, 430, 34, 20, 2.1, [[0, 0, 1.25, .085], [.24, .06, .72, .06]]); isle(-33, 380, 30, 20, 3.7, [[0, 0, 1.05, .085]]); isle(58, 300, 12, 36, 4.4, [[0, 0, 1.35, .080], [-.26, .1, .85, .06], [.27, .12, .95, .055], [0, .22, .36, .12, 2.2]]); isle(-78, 270, 10, 33, 5.2, [[.1, 0, 1.2, .085], [-.25, .14, .85, .06], [.34, .05, .7, .05]]);
  isle(136, 290, 34, 22, 6.6, [[0, 0, 1.15, .09]]); isle(-157, 330, 10, 40, 7.9, [[0, 0, 1.55, .08], [.26, .04, 1.0, .06], [-.28, .1, .85, .06], [0, .24, .4, .12, 2.4]]); isle(176, 460, 52, 21, 8.8, [[0, 0, 1.0, .08]]); isle(104, 215, 4, 15, 11.7, [[0, 0, 1.0, .09]]);
  for (const [az, d, y, s, q] of [[33, 150, 9, 5, 21.3], [-47, 165, 13, 6, 22.9], [-22, 230, 4, 6, 23.1], [82, 140, 8, 5.5, 24.7], [-112, 150, 6, 7, 25.3], [160, 170, 12, 6, 26.1]]) isle(az, d, y, s, q, []);
  const m = solid({...U, uFog: U.uFogFar}, T, {soft: false}); m.vertexShader = m.vertexShader.replace('gl_Position = projectionMatrix * viewMatrix * p; }', 'gl_Position = projectionMatrix * viewMatrix * p; ' + DEEP + ' }'); const o = new THREE.Mesh(k.geometry(), m); o.renderOrder = BACK.isle; o.frustumCulled = false; o.name = '浮岛'; return o;
}
