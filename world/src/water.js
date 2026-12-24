// 水庭。三层：先画水面里的天空与池底，再画建筑和树的倒影（真实几何翻转，只在水面处可见），最后是波光。
import * as THREE from 'three';
import {HEAD, SKY, FOG, LIGHT} from './glsl.js';
import {BACK} from './materials.js';
import {poolOutlines} from './architecture.js';
import {PLAN as P} from './layout.js';

const OUT = '\n#include <colorspace_fragment>\n';
export function water(U, T) {
  const p = [], ix = []; let base = 0; for (const o of poolOutlines(.02)) { const n = o.length / 2, m = 5; for (let i = 0; i < n; i++) { const a = o[i], b = o[o.length - 1 - i]; for (let j = 0; j <= m; j++) { const t = j / m; p.push(a[0] + (b[0] - a[0]) * t, P.pool.water, a[1] + (b[1] - a[1]) * t); } } for (let i = 0; i + 1 < n; i++) for (let j = 0; j < m; j++) { const a = base + i * (m + 1) + j, b = a + m + 1; ix.push(a, b, a + 1, b, b + 1, a + 1); } base += n * (m + 1); }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3)); g.setIndex(ix); const vs = 'varying vec3 vP; void main(){ vP = position; gl_Position = projectionMatrix * viewMatrix * vec4(position, 1.); }', u = {...U, uTiles: {value: T.tiles}, uGalaxy: {value: T.galaxy}};
  const RIP = /* glsl */`vec2 ripple(vec2 q){ vec2 w = uWind.xy * uTime; vec4 a = texture(uNoise, q * .13 + w * .012), b = texture(uNoise, q * .31 - w.yx * .021 + .37); return vec2(a.r + b.r - 1., a.g * .5 + b.g * .5 - .32); }`;
  const deep = new THREE.Mesh(g, new THREE.ShaderMaterial({side: THREE.DoubleSide, depthWrite: false, uniforms: u, vertexShader: vs, fragmentShader: HEAD + SKY + FOG + LIGHT + RIP + /* glsl */`
    uniform mediump sampler2DArray uTiles; uniform sampler2D uGalaxy; uniform vec3 uDeep, uTint; uniform float uStars; varying vec3 vP;
    void main(){ vec3 V = normalize(cameraPosition - vP); vec2 r = ripple(vP.xz); vec3 N = normalize(vec3(r.x * .10, 1., r.y * .10)), R = reflect(-V, N); R.y = abs(R.y); float f = .08 + .92 * pow(1. - max(dot(N, V), 0.), 2.6);
      vec2 q = vP.xz - V.xz / max(V.y, .25) * .30 + r * .06; vec3 t = texture(uTiles, vec3(q / 2.4, 7.)).rgb * 2., bed = t * uDeep * (.80 + .55 * pow(texture(uNoise, q * .13 + uTime * .011).g * texture(uNoise, q.yx * .16 - uTime * .009).g, .8)); vec2 a = actors(vP); bed *= mix(.6, 1., castShadow(vP, vec3(0., 1., 0.)) * a.x);
      vec3 s = toLin(skyRamp(R)); if (uStars > .01) { vec2 k = vP.xz * .9 + R.xz * 2.; float st = pow(texture(uGalaxy, vec2(k.x * .021, k.y * .085)).b, 1.4); s += vec3(.8, .86, 1.) * st * 1.1 * uStars; } gl_FragColor = vec4(airy(mix(bed, mix(s, uTint, .28), clamp(f * 1.15, 0., .95)), vP), 1.);${OUT}}`}));
  const top = new THREE.Mesh(g, new THREE.ShaderMaterial({side: THREE.DoubleSide, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: u, vertexShader: vs, fragmentShader: HEAD + SKY + LIGHT + RIP + /* glsl */`
    uniform vec3 uSpark; varying vec3 vP; void main(){ vec3 V = normalize(cameraPosition - vP); vec2 r = ripple(vP.xz * 1.6 + 3.1); vec3 N = normalize(vec3(r.x * .34, 1., r.y * .34)); float s = pow(max(dot(reflect(-V, N), normalize(uSunDir * vec3(1., .45, 1.))), 0.), 60.), c = texture(uNoise, vP.xz * .42 + r * .05 + uWind.xy * uTime * .01).g, l = smoothstep(.70, 1., c) * .07 * pow(1. - max(V.y, 0.), 2.); float e = length(vP.xz), rim = smoothstep(.30, .0, min(e - ${P.pool.r0.toFixed(2)}, ${P.pool.r1.toFixed(2)} - e)) * smoothstep(.45, .7, c + .2 * sin(uTime * .7 + e * 9.)) * .30; gl_FragColor = vec4(uSpark * (s * 1.4 + l + rim), 1.);${OUT}}`}));
  deep.renderOrder = BACK.water - 10; top.renderOrder = BACK.ripple; deep.name = '水面'; top.name = '波光'; return [deep, top];
}
