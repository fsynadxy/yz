// 星垂之庭 · 入口。const world = await createWorld({renderer, quality, assets}); scene.add(world.group); 每帧 world.update(dt, camera)。
import * as THREE from 'three';
import {Kit} from './geo.js';
import {loadAssets} from './assets.js';
import {MOODS} from './moods.js';
import {BACK, solid, dial, depthOnly} from './materials.js';
import * as back from './backdrop.js';
import * as arch from './architecture.js';
import * as land from './terrain.js';
import * as flora from './flora.js';
import * as air from './air.js';
import {water} from './water.js';
import {Wind} from './wind.js';
import {Nav} from './nav.js';
import {Actor, ACTOR_GLSL} from './actor.js';
import {HEAD, LIGHT} from './glsl.js';
import {PLAN, G, D, mix, clamp, smooth, height} from './layout.js';

export {MOODS, PLAN, ACTOR_GLSL};
export const QUALITY = {
  high: {tile: 1024, scale: 1, shadow: [2048, 2048], soft: true, grass: 7800, span: 36, flowers: 1, near: 460, motes: 240, petals: 130, stars: 1700, sea: 112, mirror: true, dprMax: 2},
  medium: {tile: 1024, scale: .5, shadow: [2048, 2048], soft: true, grass: 4600, span: 30, flowers: .85, near: 260, motes: 150, petals: 90, stars: 1200, sea: 96, mirror: true, dprMax: 1.75},
  low: {tile: 512, scale: .5, shadow: [1024, 1024], soft: false, grass: 2200, span: 24, flowers: .6, near: 110, motes: 70, petals: 40, stars: 800, sea: 72, mirror: false, dprMax: 1.5},
};
const V3 = THREE.Vector3, col = s => new THREE.Color(s), raw = s => { const c = parseInt(s.slice(1), 16); return new V3((c >> 16) / 255, (c >> 8 & 255) / 255, (c & 255) / 255); };

/** flattens a mood into numbers which can be mixed */
function numbers(m) {
  const lit = ([c, k]) => col(c).multiplyScalar(k), o = {}; const put = (k, v) => { o[k] = v.isColor ? [v.r, v.g, v.b] : v.isVector3 ? [v.x, v.y, v.z] : [].concat(v); };
  put('uSunCol', lit(m.light.sun)); put('uAmbUp', lit(m.light.up)); put('uAmbDn', lit(m.light.down)); put('uAoCol', col(m.light.ao)); put('uFringe', lit(m.light.fringe)); put('uRimCol', lit(m.light.rim)); put('uLamp', lit(m.light.lamp)); for (let i = 0; i < 5; i++) { put('uSkyA' + i, raw(m.sky.a[i])); put('uSkyB' + i, raw(m.sky.b[i])); } put('uSkyE', m.sky.at);
  put('uFogA', col(m.fog.a)); put('uFogB', col(m.fog.b)); put('uMist', col(m.fog.mist)); put('uFog', [m.fog.density, m.fog.power, m.fog.top, m.fog.depth]); put('uFogFar', [m.fog.density * .30, 1.1, -14, 26]); put('uGlow', m.glow); put('uStars', m.stars); put('uStarCol', raw(m.star[0]).multiplyScalar(m.star[1])); put('uDiscCol', raw(m.disc[0])); put('uHaloCol', raw(m.halo[0])); put('uCirrusCol', raw(m.cirrus[0])); put('uSkyK', [m.cirrus[1], m.galaxy, m.halo[1], m.disc[2]]);
  put('uCloudLit', raw(m.cloud.lit)); put('uCloudMid', raw(m.cloud.mid)); put('uCloudShade', raw(m.cloud.shade)); put('uCloudRim', raw(m.cloud.rim)); put('uHaze', m.cloud.haze); put('uSeaLit', raw(m.sea.lit)); put('uSeaMid', raw(m.sea.mid)); put('uSeaShade', raw(m.sea.shade)); put('uDeep', col(m.water.deep)); put('uTint', col(m.water.tint)); put('uSpark', lit(m.water.spark)); put('uLeafGlow', m.leaf.glow); put('uMote', [...col(m.motes[0]).toArray(), m.motes[1]]); put('uPetal', col(m.petals));
  put('uActSun', col(m.actor.tint)); put('uActShade', col(m.actor.shade)); put('uActRim', lit(m.actor.rim)); put('uActGround', col(m.actor.ground)); put('sun', [m.sun.azimuth, m.sun.elevation, m.sun.show]); put('windK', m.windK); return o;
}
const SIZE = {uSkyE: 'array', uFog: 4, uFogFar: 4, uSkyK: 4, uMote: 4};
/** bearing measured from the front of the character (+Z) towards the left of the viewer (-X) */
const lightDir = (az, el, out = new V3()) => out.set(Math.sin(az * D) * Math.cos(el * D), Math.sin(el * D), Math.cos(az * D) * Math.cos(el * D));

export async function createWorld({renderer, quality = 'high', mood = 'night', assets = './assets/', progress} = {}) {
  const Q = {...QUALITY[quality in QUALITY ? quality : 'high']}, T = await loadAssets(assets, {tile: Q.tile, scale: Q.scale, aniso: Math.min(8, renderer.capabilities.getMaxAnisotropy()), progress}), group = new THREE.Group(); group.name = '星垂之庭';
  // ---- shared uniforms
  const N = Object.fromEntries(Object.entries(MOODS).map(([k, m]) => [k, numbers(m)])), now = structuredClone(N[mood]), U = {uTime: {value: 0}, uWind: {value: new THREE.Vector4(1, 0, .5, 0)}, uSunXZ: {value: new THREE.Vector2()}, uSunDir: {value: new V3()}, uDiscDir: {value: new V3()}, uShadowOn: {value: 1}, uShadow: {value: null}, uShadowM: {value: new THREE.Matrix4()}, uActor: {value: [new THREE.Vector4(), new THREE.Vector4()]}, uShape: {value: [new THREE.Vector4(.42, .14, 1.62, .5), new THREE.Vector4(.42, .14, 1.62, .5)]}, uNoise: {value: T.noise}, uPixel: {value: 1}, uEntrance: {value: 0}, uSkyA: {value: Array.from({length: 5}, () => new V3())}, uSkyB: {value: Array.from({length: 5}, () => new V3())}};
  for (const [k, v] of Object.entries(now)) if (k.startsWith('u') && !/^uSky[AB]\d/.test(k)) U[k] = {value: SIZE[k] === 'array' ? v.slice() : SIZE[k] === 4 ? new THREE.Vector4(...v) : v.length === 3 ? new V3(...v) : v[0]};
  const push = () => { for (const [k, v] of Object.entries(now)) { const m = /^uSky([AB])(\d)/.exec(k); if (m) U['uSky' + m[1]].value[+m[2]].fromArray(v); else if (U[k]) { if (Array.isArray(U[k].value)) U[k].value = v.slice(); else if (U[k].value?.isVector4 || U[k].value?.isVector3) U[k].value.fromArray(v); else U[k].value = v[0]; } } };
  // ---- static building kits
  const S = solid(U, T, {soft: Q.soft}), SW = solid(U, T, {soft: Q.soft, sway: true}), kits = {}, kit = (name, ...f) => { const k = kits[name] = new Kit(); f.forEach(q => q(k)); return k; }, casters = [];
  const addKit = (name, k, mat = S, cast = true) => { const m = new THREE.Mesh(k.geometry(), mat); m.name = name; m.renderOrder = BACK.solid; group.add(m); if (cast) casters.push(m); return m; };
  addKit('庭心', kit('court', arch.court)); const ringMesh = addKit('星环', kit('ring', arch.ring)); addKit('垂星', kit('pendants', arch.pendants), SW); addKit('露台', kit('north', arch.north)); addKit('长阶', kit('south', arch.south)); addKit('残廊', kit('arcade', arch.arcade)); addKit('花亭', kit('pavilion', arch.pavilion, arch.seat)); addKit('灯', kit('lamps', arch.lamps));
  let tips; addKit('星树', kit('tree', k => { tips = flora.starTree(k); })); addKit('地面', kit('ground', k => land.ground(k)), S, false); addKit('崖壁', kit('cliff', k => land.cliff(k)), S, false); addKit('石与晶', kit('rocks', k => land.rocks(k), land.gems));
  const disc = new THREE.Mesh(new THREE.CircleGeometry(PLAN.dial.r, 96).rotateX(-Math.PI / 2), dial(U, T, {soft: Q.soft})); disc.name = '星盘'; group.add(disc);
  // ---- plants
  const leafM = flora.foliage(U, T, Q.soft), crown = flora.cardMesh(flora.crown(tips), leafM, T, '树冠'), shrubK = new Kit(), shrubC = flora.shrubs(shrubK), shrub = flora.cardMesh(shrubC, leafM, T, '灌木与藤花'); addKit('木', shrubK); group.add(crown, shrub); casters.push(crown, shrub);
  const map = land.groundMap(), grass = flora.grass(U, T, map, {count: Q.grass, span: Q.span}), flowers = new flora.Flowers(U, T, {near: Q.near, k: Q.flowers, soft: Q.soft}); group.add(grass, flowers.mesh, flowers.far);
  // ---- water with its mirrored world
  const [deep, top] = water(U, T); group.add(deep, top); if (Q.mirror) { const M = solid(U, T, {soft: false, mirror: true}), g = new THREE.Group(); g.name = '倒影'; g.matrixAutoUpdate = false; g.matrix.makeScale(1, -1, 1).setPosition(0, PLAN.pool.water * 2, 0); g.matrixWorldNeedsUpdate = true; for (const n of ['星环', '星树', '残廊']) { const src = group.getObjectByName(n), m = new THREE.Mesh(src.geometry, M); m.name = n + '倒影'; m.renderOrder = BACK.water - 9; g.add(m); } group.add(g); }
  // ---- backdrop and air
  const seaM = back.cloudSea(U, T, Q.sea), far = [back.sky(U, T), back.stars(U, Q.stars), back.clouds(U, T), back.isles(U, T), ...seaM]; group.add(...far); const halo = air.halos(U), dust = air.motes(U, Q.motes), petal = air.petals(U, Q.petals); group.add(halo, dust, petal);
  group.traverse(o => { o.matrixAutoUpdate = false; });

  // ---- shadow picture: taken once for each mood, then only looked up
  const depth = new THREE.DepthTexture(...Q.shadow, THREE.UnsignedIntType); depth.compareFunction = THREE.LessEqualCompare; depth.minFilter = depth.magFilter = THREE.LinearFilter; const rt = new THREE.WebGLRenderTarget(...Q.shadow, {depthTexture: depth, format: THREE.RedFormat, generateMipmaps: false, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter}), sScene = new THREE.Scene(), sCam = new THREE.OrthographicCamera(), dm = depthOnly(THREE.DoubleSide); for (const m of casters) { const o = new THREE.Mesh(m.geometry, m.userData.depth || dm); o.matrixAutoUpdate = false; o.frustumCulled = false; sScene.add(o); } U.uShadow.value = depth;
  const sunNow = new V3(); function shoot() {
    const L = sunNow.copy(U.uSunDir.value), box = new THREE.Box3(new V3(-31, -2, -31), new V3(31, 13, 50)); sCam.position.copy(L).multiplyScalar(90).add(new V3(0, 0, 6)); sCam.up.set(0, 1, 0); sCam.lookAt(0, 0, 6); sCam.updateMatrixWorld(); const v = new V3(), b = new THREE.Box3(); for (let i = 0; i < 8; i++) b.expandByPoint(v.set(i & 1 ? box.max.x : box.min.x, i & 2 ? box.max.y : box.min.y, i & 4 ? box.max.z : box.min.z).applyMatrix4(sCam.matrixWorldInverse)); Object.assign(sCam, {left: b.min.x, right: b.max.x, bottom: b.min.y, top: b.max.y, near: -b.max.z - 5, far: -b.min.z + 5}); sCam.updateProjectionMatrix();
    const old = renderer.getRenderTarget(), ac = renderer.autoClear, xr = renderer.xr.enabled; renderer.xr.enabled = false; renderer.autoClear = true; renderer.setRenderTarget(rt); renderer.clear(); renderer.render(sScene, sCam); renderer.setRenderTarget(old); renderer.autoClear = ac; renderer.xr.enabled = xr; U.uShadowM.value.set(.5, 0, 0, .5, 0, .5, 0, .5, 0, 0, .5, .5, 0, 0, 0, 1).multiply(sCam.projectionMatrix).multiply(sCam.matrixWorldInverse);
  }
  // ---- light probes: is the head of a character in the sun or under the tree? One small picture, read back once for each mood
  const nav = new Nav(), PW = 66, PH = 90, prt = new THREE.WebGLRenderTarget(PW, PH, {depthBuffer: false, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter, generateMipmaps: false}), pix = new Uint8Array(PW * PH * 4), pScene = new THREE.Scene(), pCam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1), flames = arch.flames(); pScene.add(new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.ShaderMaterial({defines: {SOFT: 1}, uniforms: {...U, uGround: {value: map}, uBox: {value: new THREE.Vector4(land.BOX.x, land.BOX.z, land.BOX.w, land.BOX.d)}}, depthTest: false, vertexShader: 'varying vec2 vQ; void main(){ vQ = uv; gl_Position = vec4(position.xy, 0., 1.); }', fragmentShader: HEAD + LIGHT + 'uniform sampler2D uGround; uniform vec4 uBox; varying vec2 vQ; void main(){ float y = max(texture(uGround, vQ).r, -2.); vec3 p = vec3(uBox.x + vQ.x * uBox.z, y, uBox.y + vQ.y * uBox.w); float s = 0.; for (int i = 0; i < 3; i++) s += castShadow(p + vec3(0., .5 + .55 * float(i), 0.), vec3(0.)); gl_FragColor = vec4(s / 3.); }'}))); pScene.children[0].frustumCulled = false;
  const feel = () => { const old = renderer.getRenderTarget(); renderer.setRenderTarget(prt); renderer.render(pScene, pCam); renderer.readRenderTargetPixels(prt, 0, 0, PW, PH, pix); renderer.setRenderTarget(old); };
  /** light at a place: sun 0..1, lamp 0..1 */
  const probe = (x, z, out = {}) => { const u = clamp((x - land.BOX.x) / land.BOX.w * PW - .5, 0, PW - 1.001), v = clamp((z - land.BOX.z) / land.BOX.d * PH - .5, 0, PH - 1.001), i = u | 0, j = v | 0, a = u - i, b = v - j, g = (i, j) => pix[(j * PW + i) * 4] / 255; out.sun = mix(mix(g(i, j), g(i + 1, j), a), mix(g(i, j + 1), g(i + 1, j + 1), a), b); let l = 0; for (const f of flames) l += Math.exp(-((x - f.x) ** 2 + (z - f.z) ** 2) / 3.4) * f.w; out.lamp = Math.min(l, 1.2) * now.uGlow[0] * .30; return out; };
  const actors = [], wind = new Wind(); let current = mood, fade = null; const aim = () => { const [az, el, show] = now.sun; lightDir(az, el, U.uSunDir.value); lightDir(az, show, U.uDiscDir.value); U.uSunXZ.value.set(U.uSunDir.value.x, U.uSunDir.value.z).normalize(); }; aim(); push(); shoot(); feel();

  const camPos = new V3(); function update(dt, camera) {
    U.uTime.value += dt; wind.update(dt, now.windK[0]); U.uWind.value.set(wind.dir.x, wind.dir.z, wind.strength, wind.phase); renderer.getDrawingBufferSize(_v2); U.uPixel.value = _v2.y / 900 * (camera.fov ? 35 / camera.fov : 1) ** .5;
    if (fade) { fade.t = Math.min(1, fade.t + dt / fade.time); const k = smooth(0, 1, fade.t); for (const n in now) for (let i = 0; i < now[n].length; i++) now[n][i] = mix(fade.from[n][i], fade.to[n][i], k); U.uShadowOn.value = clamp(Math.abs(fade.t - .5) * 5 - .5); if (fade.t >= .5 && !fade.shot) { fade.shot = true; now.sun.splice(0, 3, ...fade.to.sun); aim(); shoot(); feel(); } else if (!fade.shot) now.sun.splice(0, 3, ...fade.from.sun); else now.sun.splice(0, 3, ...fade.to.sun); push(); if (fade.t >= 1) { U.uShadowOn.value = 1; fade = null; } }
    camera.getWorldPosition(camPos); grass.centre.set(camPos.x, camPos.z); if (camera.isPerspectiveCamera) { const e = camera.matrixWorld.elements, f = -Q.span * .30 * clamp(1.2 - Math.abs(e[9]) * .6, 0, 1); grass.centre.x += e[8] * f; grass.centre.y += e[10] * f; } flowers.update(camPos); for (let i = 0; i < 2; i++) if (actors[i]) actors[i].update(dt, i); else U.uActor.value[i].w = 0;
  }
  const world = {group, update, wind, nav, actors, probe, uniforms: U, textures: T, quality, kits, heightAt: height, addActor(root, o) { const a = new Actor(world, root, o); actors.push(a); return a; }, get mood() { return current; }, setMood(k, time = 2.4) { if (!(k in N) || k === current) return; current = k; if (!time) { Object.assign(now, structuredClone(N[k])); fade = null; aim(); push(); shoot(); feel(); return; } fade = {t: 0, time, from: structuredClone(now), to: N[k]}; }};
  return world;
}
const _v2 = new THREE.Vector2();
