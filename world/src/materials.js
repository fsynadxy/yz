// 材质。全部是自己写的着色器：不用 three 的灯光，也不受宿主场景里灯光的影响。
import * as THREE from 'three';
import {HEAD, SKY, FOG, LIGHT} from './glsl.js';
import {BOX} from './layout.js';

export const BACK = {solid: 0, sky: 10, galaxy: 11, farCloud: 12, isle: 13, midCloud: 14, sea: 15, seaBank: 16, mist: 17, water: 30, ripple: 32, glow: 34, dust: 36};    // drawing order
const OUT = '\n#include <colorspace_fragment>\n';

/** everything built out of stone, metal, crystal, bark and soil */
export function solid(U, T, {soft = true, sway = false, mirror = false, side = THREE.FrontSide} = {}) {
  return new THREE.ShaderMaterial({
    side, ...(mirror && {blending: THREE.CustomBlending, blendSrc: THREE.SrcAlphaFactor, blendDst: THREE.OneMinusSrcAlphaFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor}), defines: {FLOOR: `vec4(${BOX.x}., ${BOX.z}., ${BOX.w}., ${BOX.d}.)`, ...(soft && {SOFT: 1}), ...(sway && {SWAY: 1}), ...(mirror && {MIRROR: 1})}, uniforms: {...U, uTiles: {value: T.tiles}, uFloorAO: {value: T.floor}},
    vertexShader: HEAD + /* glsl */`
      attribute vec4 aN, aCol, aMat; attribute vec2 aUv; attribute float aSway; flat varying float vLayer, vKind; varying vec3 vN, vP; varying vec4 vCol; varying vec2 vUv, vAux;
      void main(){ vec4 p = modelMatrix * vec4(position, 1.); vN = mat3(modelMatrix) * aN.xyz; vUv = aUv; vCol = vec4(toLin(aCol.rgb), aCol.a); vLayer = aMat.x; vKind = aMat.y; vAux = aMat.zw / 255.;
      #ifdef SWAY
        float g = gust(p.xz) * uWind.z, w = aSway; p.xz += uWind.xy * w * w * (.05 + .16 * g) + w * .035 * vec2(sin(uTime * 1.7 + p.x * 2.1 + p.y * .8), cos(uTime * 1.3 + p.z * 2.3 + p.y * .7)); p.y += w * w * .03 * g;
      #endif
      #ifdef MIRROR
        float dp = max(-.59 - p.y, 0.); p.x += sin(p.y * 5.2 + uTime * 1.5) * min(dp, 5.) * .010 + sin(p.y * 13. - uTime * 2.3) * min(dp, 3.) * .006;
      #endif
        vP = p.xyz; gl_Position = projectionMatrix * viewMatrix * p; }`,
    fragmentShader: HEAD + FOG + LIGHT + /* glsl */`
      uniform mediump sampler2DArray uTiles; uniform sampler2D uFloorAO; flat varying float vLayer, vKind; varying vec3 vN, vP; varying vec4 vCol; varying vec2 vUv, vAux;
      void main(){
        vec3 N = normalize(vN + vec3(0., 1e-5, 0.)), V = normalize(cameraPosition - vP), t = texture(uTiles, vec3(vUv, vLayer)).rgb * 2.; if (!gl_FrontFacing) N = -N; float k = vKind, lit, lamp = vAux.x, edge = vAux.y, br = texture(uNoise, vUv * 1.7).b; vec3 alb = vCol.rgb * t, c; float ao = vCol.a; if (vLayer == 2. || vLayer == 4. || vLayer == 6.) ao *= texture(uFloorAO, (vP.xz - FLOOR.xy) / FLOOR.zw).r;
        if (k > 3.5) { c = vCol.rgb * mix(.84, 1.9, uGlow) * mix(.9, 1.06, br); }                        // lamps
        else {
          c = lightUp(alb, vP, N, ao, lamp, 0., lit);
          if (k > .5 && k < 2.5) { vec3 R = reflect(-V, N); float h = R.y * .5 + .5, s = pow(max(dot(R, uSunDir), 0.), 10.); vec3 env = mix(uAmbDn * .55, uAmbUp * 1.9, smoothstep(.30, .72, h + (br - .5) * .18)); c = vCol.rgb * mix(uAoCol, vec3(1.), vCol.a) * (env + uSunCol * (lit * .55 + s * 1.5) + uLamp * lamp * uGlow * .8); if (uEntrance > 0. && lamp > .2 && abs(vP.z + 14.) < 1.) { float y = (vP.y + .5) / 13., q = (uEntrance - .28) / .42; c += (vCol.rgb + .15) * (exp(-sq((y - q) * 5.)) * 2.4 + smoothstep(q, q - .1, y) * smoothstep(1., .72, uEntrance) * 1.1); } }                      // gold and silver
          else if (k > 2.5) { float f = 1. - abs(dot(N, V)), s = pow(max(dot(reflect(-V, N), uSunDir), 0.), 18.); c = vCol.rgb * (uAmbUp * (.75 + .5 * N.y) + uSunCol * (.25 + .55 * lit)); c = mix(c, uAmbUp * 1.25 + uSunCol * .35, f * f * .7) + uSunCol * s * .9 + vCol.rgb * uGlow * (.42 + .5 * f) * mix(.7, 1.2, lamp); }                // crystal
          c += alb * edge * (uSunCol * lit * .50 + uAmbUp * .34) * mix(.45, 1., smoothstep(.30, .65, br));              // painted highlights along the edges
          float f = 1. - max(dot(N, V), 0.); f *= f; c += uRimCol * f * f * (.35 + .65 * max(N.y, 0.)) * vCol.a;
        }
      #ifdef MIRROR
        if (vP.y > -.58) discard; float dp = -.59 - vP.y; c = mix(c, uFogB, .16 + .035 * min(dp, 9.)) * .92; gl_FragColor = vec4(airy(c, vP), smoothstep(8.2, 4.8, dp));          // tall things fade with their depth in the water
      #else
        gl_FragColor = vec4(airy(c, vP), 1.);
      #endif${OUT}}`});
}

/** the star dial: night-blue stone, silver star, gold lines */
export function dial(U, T, {soft = true, half = 6.4} = {}) {
  return new THREE.ShaderMaterial({
    defines: soft ? {SOFT: 1} : {}, uniforms: {...U, uDial: {value: T.dial}, uDark: {value: new THREE.Color('#4a4371')}, uPale: {value: new THREE.Color('#8078ad')}, uSilverA: {value: new THREE.Color('#8d86ae')}, uSilverB: {value: new THREE.Color('#e4def0')}, uGold: {value: new THREE.Color('#d6b87c')}},
    vertexShader: `varying vec3 vP; varying vec2 vD; void main(){ vec4 p = modelMatrix * vec4(position, 1.); vP = p.xyz; vD = position.xz / ${(2 * half).toFixed(2)} + .5; gl_Position = projectionMatrix * viewMatrix * p; }`,
    fragmentShader: HEAD + SKY + FOG + LIGHT + /* glsl */`
      uniform sampler2D uDial; uniform vec3 uDark, uPale, uSilverA, uSilverB, uGold; varying vec3 vP; varying vec2 vD;
      void main(){
        vec3 q = texture(uDial, vD).rgb, V = normalize(cameraPosition - vP), N = vec3(0., 1., 0.); vec2 fw = max(fwidth(q.rg), vec2(.004)); float br = texture(uNoise, vP.xz * .55).b, n = texture(uNoise, vP.xz * .11).r - .5;
        float g = smoothstep(.5 - fw.x, .5 + fw.x, q.r), s = smoothstep(.5 - fw.y, .5 + fw.y, q.g), lit; vec3 alb = mix(uDark, uPale, clamp(q.b + n * .3, 0., 1.)); alb = mix(alb, mix(uSilverA, uSilverB, q.b), s); alb = mix(alb, uGold * mix(.72, 1.1, br), g);
        vec3 c = lightUp(alb, vP, N, 1., 0., 0., lit); vec3 R = reflect(-V, normalize(N + vec3(n * .05, 0., (br - .5) * .05))); float f = pow(1. - max(dot(N, V), 0.), 3.); vec3 sky = toLin(skyRamp(R)); c = mix(c, sky, (.05 + .42 * f) * (1. - g * .5)); // polished stone holds a little of the sky
        c += (uGold * g + uSilverB * s * .28) * pow(max(dot(R, uSunDir), 0.), 14.) * uSunCol * .8; float r = length(vP.xz), wave = exp(-sq((r - uEntrance * 7.5) * 1.4)) * step(.0001, uEntrance) * (1. - uEntrance) * 2.2; c += (uGold * 1.6 * g + uSilverB * s * .7) * (uGlow * .22 + wave + smoothstep(uEntrance * 7.5, uEntrance * 7.5 - 2.5, r) * step(.0001, uEntrance) * (1. - uEntrance) * .9);
        gl_FragColor = vec4(airy(c, vP), 1.);${OUT}}`});
}

/** depth only, for the shadow picture that is taken once per mood */
export const depthOnly = side => new THREE.ShaderMaterial({side, vertexShader: 'void main(){ gl_Position = projectionMatrix * viewMatrix * modelMatrix * vec4(position, 1.); }', fragmentShader: 'void main(){ gl_FragColor = vec4(1.); }', colorWrite: false});
