// 星垂之庭 · 入口
//   const world = await createWorld({renderer, quality: 'high', mood: 'night', assets: './assets/'});
//   scene.add(world.group);  每帧：world.update(dt, camera)
// 接口说明见 world/README.md。单位米，Y 向上，登场点在原点，角色面朝 +Z。
import * as THREE from 'three';
import {build, PARTS} from './build.js';
import {AO} from './ao.js';
import {loadAssets} from './assets.js';
import {MOODS} from './moods.js';
import {SPOT_LIST} from './spots.js';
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
import {BOX, PLAN, D, G, mix, clamp, smooth, height} from './layout.js';

export {MOODS, PLAN, ACTOR_GLSL};
/** what each level draws. dpr is only a suggestion for the host */
export const QUALITY = {
  high: {name: '高', tile: 1024, scale: 1, shadow: [2048, 2048], soft: true, lawn: 3400, lawnSpan: 13, grass: 4600, span: 46, flowers: 1, near: 460, motes: 240, petals: 130, stars: 1700, sea: 112, mirror: true, dpr: 2},
  medium: {name: '中', tile: 1024, scale: .5, shadow: [2048, 2048], soft: true, lawn: 2100, lawnSpan: 11, grass: 3000, span: 40, flowers: .85, near: 260, motes: 150, petals: 90, stars: 1200, sea: 96, mirror: true, dpr: 1.75},
  low: {name: '低', tile: 512, scale: .5, shadow: [1024, 1024], soft: false, lawn: 1000, lawnSpan: 9, grass: 1500, span: 34, flowers: .6, near: 110, motes: 70, petals: 40, stars: 800, sea: 72, mirror: false, dpr: 1.5},
};
/** places which suit her: where to stand, which way to face, and a camera that shows both her and the view. yaw 0 faces +Z */
export const SPOTS = SPOT_LIST.map(s => ({id: s.id, name: s.name, position: new THREE.Vector3(s.x, height(s.x, s.z), s.z), yaw: s.yaw * D, camera: {position: new THREE.Vector3(...s.camera), target: new THREE.Vector3(...s.target), fov: s.fov}, note: s.note}));
const V3 = THREE.Vector3, V4 = THREE.Vector4, col = s => new THREE.Color(s), raw = s => { const c = parseInt(s.slice(1), 16); return new V3((c >> 16) / 255, (c >> 8 & 255) / 255, (c & 255) / 255); }, rest = () => new Promise(r => setTimeout(r));

/** flattens a mood into lists of numbers which can be mixed */
function numbers(m) {
  const lit = ([c, k]) => col(c).multiplyScalar(k), o = {}, put = (k, v) => { o[k] = v.isColor ? [v.r, v.g, v.b] : v.isVector3 ? [v.x, v.y, v.z] : [].concat(v); };
  put('uSunCol', lit(m.light.sun)); put('uAmbUp', lit(m.light.up)); put('uAmbDn', lit(m.light.down)); put('uAoCol', col(m.light.ao)); put('uFringe', lit(m.light.fringe)); put('uRimCol', lit(m.light.rim)); put('uLamp', lit(m.light.lamp)); for (let i = 0; i < 5; i++) { put('uSkyA' + i, raw(m.sky.a[i])); put('uSkyB' + i, raw(m.sky.b[i])); } put('uSkyE', m.sky.at);
  put('uFogA', col(m.fog.a)); put('uFogB', col(m.fog.b)); put('uMist', col(m.fog.mist)); put('uFog', [m.fog.density, m.fog.power, m.fog.top, m.fog.depth]); put('uFogFar', [m.fog.density * .30, 1.1, -14, 26]); put('uGlow', m.glow); put('uStars', m.stars); put('uStarCol', raw(m.star[0]).multiplyScalar(m.star[1])); put('uDiscCol', raw(m.disc[0])); put('uHaloCol', raw(m.halo[0])); put('uCirrusCol', raw(m.cirrus[0])); put('uSkyK', [m.cirrus[1], m.galaxy, m.halo[1], m.disc[2]]);
  put('uCloudLit', raw(m.cloud.lit)); put('uCloudMid', raw(m.cloud.mid)); put('uCloudShade', raw(m.cloud.shade)); put('uCloudRim', raw(m.cloud.rim)); put('uHaze', m.cloud.haze); put('uSeaLit', raw(m.sea.lit)); put('uSeaMid', raw(m.sea.mid)); put('uSeaShade', raw(m.sea.shade)); put('uDeep', col(m.water.deep)); put('uTint', col(m.water.tint)); put('uSpark', lit(m.water.spark)); put('uLeafGlow', m.leaf.glow); put('uMote', [...col(m.motes[0]).toArray(), m.motes[1]]); put('uPetal', col(m.petals)); put('uShaft', lit(m.shaft)); put('uMeteor', m.meteor);
  put('uActSun', col(m.actor.tint)); put('uActShade', col(m.actor.shade)); put('uActRim', lit(m.actor.rim)); put('uActGround', col(m.actor.ground)); put('sun', [m.sun.azimuth, m.sun.elevation, m.sun.show]); put('windK', m.windK); return o;
}
const LIST = ['uSkyE'], FOUR = ['uFog', 'uFogFar', 'uSkyK', 'uMote'];
/** multiplies the baked occlusion into the vertices; without a matching bake the building simply stays lighter */
function shadeKits(kits) { for (const [n, s] of Object.entries(AO.parts)) { const k = kits[n], a = atob(s); if (!k || a.length !== k.C.length / 4) { console.warn('星垂之庭：遮蔽数据与模型不一致，请重新运行 npm run bake:ao（' + n + '）'); continue; } for (let i = 0; i < a.length; i++) k.C[i * 4 + 3] *= a.charCodeAt(i) / 255; } }
/** azimuth from the front of the character (+Z) towards +X; the moods use negative values: the light comes from the upper left of the viewer, like the light painted on her */
const lightDir = (az, el, out = new V3()) => out.set(Math.sin(az * D) * Math.cos(el * D), Math.sin(el * D), Math.cos(az * D) * Math.cos(el * D));
const _v2 = new THREE.Vector2(), _v3 = new V3();

export async function createWorld({renderer, quality = 'high', mood = 'night', assets = './assets/', progress = () => {}} = {}) {
  if (!(quality in QUALITY)) quality = 'high'; if (!(mood in MOODS)) mood = 'night';
  const Q = QUALITY[quality], T = await loadAssets(assets, {tile: Q.tile, scale: Q.scale, aniso: Math.min(8, renderer.capabilities.getMaxAnisotropy()), progress: p => progress(p * .6)}), group = new THREE.Group(); group.name = '星垂之庭'; await rest();

  // ---- uniforms, shared by reference between all materials
  const N = Object.fromEntries(Object.entries(MOODS).map(([k, m]) => [k, numbers(m)])), now = structuredClone(N[mood]), five = () => Array.from({length: 5}, () => new V3()), shape = () => new V4(.42, .14, 1.62, .5);
  const U = {uTime: {value: 0}, uWind: {value: new V4(1, 0, .5, 0)}, uSunXZ: {value: new THREE.Vector2()}, uSunDir: {value: new V3()}, uDiscDir: {value: new V3()}, uShadowOn: {value: 1}, uShadow: {value: null}, uShadowM: {value: new THREE.Matrix4()}, uActor: {value: [new V4(), new V4()]}, uShape: {value: [shape(), shape()]}, uNoise: {value: T.noise}, uPixel: {value: 1}, uEntrance: {value: 0}, uSkyA: {value: five()}, uSkyB: {value: five()}};
  for (const [k, v] of Object.entries(now)) if (k[0] === 'u' && !/^uSky[AB]\d/.test(k)) U[k] = {value: LIST.includes(k) ? v.slice() : FOUR.includes(k) ? new V4(...v) : v.length === 3 ? new V3(...v) : v[0]};
  const push = () => { for (const [k, v] of Object.entries(now)) { const m = /^uSky([AB])(\d)/.exec(k), u = U[k]; if (m) U['uSky' + m[1]].value[+m[2]].fromArray(v); else if (!u) continue; else if (Array.isArray(u.value)) u.value = v.slice(); else if (u.value?.fromArray) u.value.fromArray(v); else u.value = v[0]; } };

  // ---- buildings, ground, trees
  const {kits, bushes, crown: blossom} = build(), casters = [], S = solid(U, T, {soft: Q.soft}), SW = solid(U, T, {soft: Q.soft, sway: true}); shadeKits(kits); progress(.75); await rest();
  for (const [name, , cast, sway] of PARTS) { const m = new THREE.Mesh(kits[name].geometry(), sway ? SW : S); m.name = name; m.renderOrder = BACK.solid; group.add(m); if (cast) casters.push(m); }
  const plate = new THREE.Mesh(new THREE.CircleGeometry(PLAN.dial.r, 96).rotateX(-Math.PI / 2), dial(U, T, {soft: Q.soft})); plate.name = '星盘'; group.add(plate);
  const leaf = flora.foliage(U, T), crown = flora.cardMesh(blossom, leaf, T, '树冠'), shrub = flora.cardMesh(bushes, leaf, T, '灌木与藤花'); group.add(crown, shrub); casters.push(crown, shrub); progress(.82); await rest();
  const map = land.groundMap(), lawn = [flora.grass(U, T, map, {count: Q.lawn, span: Q.lawnSpan}), flora.grass(U, T, map, {count: Q.grass, span: Q.span, big: true})], flowers = new flora.Flowers(U, T, {near: Q.near, k: Q.flowers, soft: Q.soft}); group.add(...lawn, flowers.mesh, flowers.far, flora.lotus(U, Q.soft)); progress(.9); await rest();
  // ---- water, and the buildings once more upside down below it
  group.add(...water(U, T)); if (Q.mirror) { const M = solid(U, T, {soft: false, mirror: true}), g = new THREE.Group(); g.name = '倒影'; g.matrix.makeScale(1, -1, 1).setPosition(0, PLAN.pool.water * 2, 0); g.matrix.decompose(g.position, g.quaternion, g.scale); for (const n of ['星环', '星树', '残廊']) { const m = new THREE.Mesh(group.getObjectByName(n).geometry, M); m.name = n + '倒影'; m.renderOrder = BACK.water - 9; g.add(m); } const c = new THREE.Mesh(crown.geometry, flora.foliage(U, T, true)); c.name = '树冠倒影'; c.renderOrder = BACK.water - 8; c.frustumCulled = false; group.add(g, c); }
  // ---- sky, clouds, isles, particles
  group.add(back.sky(U, T), back.stars(U, Q.stars), back.clouds(U, T), back.isles(U, T), ...back.cloudSea(U, T, Q.sea), air.halos(U), air.motes(U, Q.motes), air.petals(U, Q.petals), air.shafts(U)); const beam = air.beam(U); group.add(beam);
  group.traverse(o => { o.updateMatrix(); o.matrixAutoUpdate = false; });

  // ---- shadow picture of everything that does not move: taken once for each mood, afterwards it is only looked up
  const depth = new THREE.DepthTexture(...Q.shadow, THREE.UnsignedIntType); depth.compareFunction = THREE.LessEqualCompare; depth.minFilter = depth.magFilter = THREE.LinearFilter; U.uShadow.value = depth; const plain = {generateMipmaps: false, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter};
  const rt = new THREE.WebGLRenderTarget(...Q.shadow, {depthTexture: depth, format: THREE.RedFormat, ...plain}), sScene = new THREE.Scene(), sCam = new THREE.OrthographicCamera(), dm = depthOnly(THREE.DoubleSide); for (const m of casters) { const o = new THREE.Mesh(m.geometry, m.userData.depth || dm); o.matrixAutoUpdate = false; o.frustumCulled = false; sScene.add(o); }
  // light probes: is a head at this place in the sun or under the tree? A small picture which is read back once
  const PW = BOX.w, PH = BOX.d, prt = new THREE.WebGLRenderTarget(PW, PH, {depthBuffer: false, ...plain}), pix = new Uint8Array(PW * PH * 4), pScene = new THREE.Scene(), pCam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1), flames = arch.flames(), pMesh = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.ShaderMaterial({defines: {SOFT: 1}, uniforms: {...U, uGround: {value: map}, uBox: {value: new V4(BOX.x, BOX.z, BOX.w, BOX.d)}}, depthTest: false, vertexShader: 'varying vec2 vQ; void main(){ vQ = uv; gl_Position = vec4(position.xy, 0., 1.); }',
    fragmentShader: HEAD + LIGHT + 'uniform sampler2D uGround; uniform vec4 uBox; varying vec2 vQ; void main(){ float y = max(texture(uGround, vQ).r, -2.), s = 0.; vec3 p = vec3(uBox.x + vQ.x * uBox.z, y, uBox.y + vQ.y * uBox.w); for (int i = 0; i < 3; i++) s += castShadow(p + vec3(0., .5 + .55 * float(i), 0.), vec3(0.), 0.); gl_FragColor = vec4(s / 3.); }'})); pMesh.frustumCulled = false; pScene.add(pMesh);
  function shoot() {
    const L = U.uSunDir.value, a = new V3(-31, -2, -31), b = new V3(31, 13, 50), box = new THREE.Box3(); sCam.position.copy(L).multiplyScalar(90).add(_v3.set(0, 0, 6)); sCam.lookAt(0, 0, 6); sCam.updateMatrixWorld(); for (let i = 0; i < 8; i++) box.expandByPoint(_v3.set(i & 1 ? b.x : a.x, i & 2 ? b.y : a.y, i & 4 ? b.z : a.z).applyMatrix4(sCam.matrixWorldInverse)); Object.assign(sCam, {left: box.min.x, right: box.max.x, bottom: box.min.y, top: box.max.y, near: -box.max.z - 5, far: -box.min.z + 5}); sCam.updateProjectionMatrix();
    const old = renderer.getRenderTarget(), ac = renderer.autoClear, xr = renderer.xr.enabled; renderer.xr.enabled = false; renderer.autoClear = true; renderer.setRenderTarget(rt); renderer.render(sScene, sCam); U.uShadowM.value.set(.5, 0, 0, .5, 0, .5, 0, .5, 0, 0, .5, .5, 0, 0, 0, 1).multiply(sCam.projectionMatrix).multiply(sCam.matrixWorldInverse);
    const on = U.uShadowOn.value; U.uShadowOn.value = 1; renderer.setRenderTarget(prt); renderer.render(pScene, pCam); renderer.readRenderTargetPixels(prt, 0, 0, PW, PH, pix); U.uShadowOn.value = on; renderer.setRenderTarget(old); renderer.autoClear = ac; renderer.xr.enabled = xr;
  }
  const aim = () => { const [az, el, show] = now.sun; lightDir(az, el, U.uSunDir.value); lightDir(az, show, U.uDiscDir.value); U.uSunXZ.value.set(U.uSunDir.value.x, U.uSunDir.value.z).normalize(); };
  const nav = new Nav(), wind = new Wind(), actors = []; let current = mood, fade = null, show = null, dead = false; aim(); push(); shoot(); progress(1);

  const world = {
    group, quality, wind, nav, actors, uniforms: U, moods: Object.fromEntries(Object.entries(MOODS).map(([k, m]) => [k, m.name])), colliders: nav.colliders,
    get mood() { return current; },
    /** where she appears: 6 m of level floor around it */
    spawn: {position: new V3(0, 0, 0), yaw: 0, facing: new V3(0, 0, 1), flat: PLAN.dial.r}, spots: SPOTS,
    /** height of the ground. smooth: stairs count as ramps, for the body; exact treads are for the feet */
    heightAt: (x, z, smoothSteps = false) => height(x, z, smoothSteps),
    /** limits for an orbit camera. clamp(position, target) also keeps it out of the ground and of walls */
    view: {near: .1, far: 400, minDistance: .55, maxDistance: 12, minPolar: .30, maxPolar: 1.80, clamp: (p, target, o) => nav.clampCamera(p, target, o)},
    /** light for characters and other things of the host. The colours are live: they change with the mood */
    light: {direction: U.uSunDir.value, color: U.uSunCol.value, sky: U.uAmbUp.value, ground: U.uAmbDn.value, shade: U.uAoCol.value, rim: U.uActRim.value, tint: U.uActSun.value, tintShade: U.uActShade.value, bounce: U.uActGround.value, fog: U.uFogB.value, lamp: U.uLamp.value, lamps: flames.map(f => new V3(f.x, f.y, f.z))},
    /** light at a place: sun 0..1 (0 in the shade), lamp 0..1 */
    probe(x, z, out = {}) { const u = clamp((x - BOX.x) / BOX.w * PW - .5, 0, PW - 1.001), v = clamp((z - BOX.z) / BOX.d * PH - .5, 0, PH - 1.001), i = u | 0, j = v | 0, a = u - i, b = v - j, g = (i, j) => pix[(j * PW + i) * 4] / 255; out.sun = mix(mix(g(i, j), g(i + 1, j), a), mix(g(i, j + 1), g(i + 1, j + 1), a), b); let l = 0; for (const f of flames) l += Math.exp(-((x - f.x) ** 2 + (z - f.z) ** 2) / 3.4) * f.w; out.lamp = Math.min(l, 1.2) * now.uGlow[0] * .30; return out; },
    /** ties a character to the place: shadow on the ground, grass that gives way, tone of the surroundings. Two at a time */
    addActor(root, options) { const a = new Actor(world, root, options); actors.push(a); return a; },
    setMood(k, seconds = 2.4) { if (!(k in N) || k === current) return; current = k; if (seconds > 0) { fade = {t: 0, seconds, from: structuredClone(now), to: N[k]}; return; } fade = null; Object.assign(now, structuredClone(N[k])); U.uShadowOn.value = 1; aim(); push(); shoot(); },
    /** light runs out over the dial and up the ring. Resolves when it is over; at(0..1) is called every frame */
    entrance(seconds = 4.2, at) { show?.done(); return new Promise(done => { show = {t: 0, seconds, at, done}; }); },
    update(dt, camera) {
      if (dead) return; dt = Math.min(dt, 1); U.uTime.value += dt; wind.update(dt, now.windK[0]); U.uWind.value.set(wind.dir.x, wind.dir.z, wind.strength, wind.phase); renderer.getDrawingBufferSize(_v2); U.uPixel.value = Math.max(_v2.y / 900, .6);
      if (fade) { fade.t = Math.min(1, fade.t + dt / fade.seconds); const k = smooth(0, 1, fade.t); for (const n in now) if (n !== 'sun') for (let i = 0; i < now[n].length; i++) now[n][i] = mix(fade.from[n][i], fade.to[n][i], k); const s = clamp(Math.abs(fade.t - .5) * 5 - .5), c = U.uShadowOn.value; U.uShadowOn.value = s < c ? s : Math.min(s, c + dt * 3); if (fade.t >= .5 && !fade.turned) { fade.turned = true; now.sun = fade.to.sun.slice(); aim(); shoot(); } push(); if (fade.t >= 1) fade = null; } else if (U.uShadowOn.value < 1) U.uShadowOn.value = Math.min(1, U.uShadowOn.value + dt * 3);          // shadows melt away, the light turns, they come back; also when the mood is changed again half way
      if (show) { show.t = Math.min(1, show.t + dt / show.seconds); U.uEntrance.value = show.t; show.at?.(show.t); if (show.t >= 1) { const s = show; show = null; U.uEntrance.value = 0; s.done(); } } beam.visible = U.uEntrance.value > 0;
      camera.getWorldPosition(_v3); const e = camera.matrixWorld.elements, l = Math.hypot(e[8], e[10]) || 1; for (const g of lawn) { const f = -g.material.uniforms.uSpan.value * .34; g.centre.set(_v3.x + e[8] / l * f, _v3.z + e[10] / l * f); } flowers.update(_v3);          // most of the lawn lies in front of the camera
      for (let i = 0; i < 2; i++) if (actors[i]) actors[i].update(dt, i); else U.uActor.value[i].w = 0;
    },
    dispose() { if (dead) return; dead = true; show?.done(); for (const a of actors.slice()) a.remove(); group.removeFromParent(); const seen = new Set(), free = o => { if (o && !seen.has(o)) { seen.add(o); o.dispose(); } }; for (const s of [group, sScene, pScene]) s.traverse(o => { free(o.geometry); if (o.material) free(o.material); if (o.userData.depth) free(o.userData.depth); }); map.dispose(); T.dispose(); depth.dispose(); rt.dispose(); prt.dispose(); },
  };
  return world;
}
