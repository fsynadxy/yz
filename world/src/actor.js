// 给角色用的对接层。角色是无光照卡通材质，明暗已经画好，这里只做三件事：
// 环境色调（站在哪里就带一点那里的颜色）、轮廓光、地面上的影子（影子由场景的着色器画，不增加绘制调用）。不改动角色文件，remove() 之后材质恢复原样。
import * as THREE from 'three';

export const ACTOR_GLSL = {
  vertex: 'varying vec3 vWP, vWN;',
  fragment: /* glsl */`varying vec3 vWP, vWN; uniform vec3 uTintSun, uTintShade, uTintRim, uTintGround, uTintLamp, uSunDir; uniform vec4 uStand;       // uStand: foot height, body height, light 0..1, lamp 0..1
    vec3 worldTone(vec3 c, float amount){ float h = clamp((vWP.y - uStand.x) / uStand.y, 0., 1.); vec3 N = normalize(vWN + 1e-6), V = normalize(cameraPosition - vWP); if (!gl_FrontFacing) N = -N; c *= mix(vec3(1.), mix(uTintShade, uTintSun, uStand.z), amount); c *= mix(vec3(1.), uTintGround * 1.25 + .08, amount * .30 * (1. - smoothstep(0., .55, h))); c += c * uTintLamp * uStand.w;
      float f = clamp(1. - dot(N, V), 0., 1.), b = smoothstep(-.35, .75, dot(N, normalize(vec3(-uSunDir.x, .35, -uSunDir.z)))); return c + uTintRim * f * f * f * b * amount * (.35 + c); }`};

export class Actor {
  /** root: anything with a world position; its materials are only touched when tone is true */
  constructor(world, root, {radius = .42, top = .14, height = 1.62, shadow = 1, contact = .5, tone = true, amount = 1} = {}) {
    Object.assign(this, {world, root, shape: new THREE.Vector4(radius, top, height, contact), shadow, light: 1, lamp: 0, pos: new THREE.Vector3(), saved: []}); const u = world.uniforms; this.u = {uTintSun: u.uActSun, uTintShade: u.uActShade, uTintRim: u.uActRim, uTintGround: u.uActGround, uTintLamp: u.uLamp, uSunDir: u.uSunDir, uStand: {value: new THREE.Vector4(0, height, 1, 0)}}; if (tone) root.traverse(o => { if (o.isMesh) for (const m of [].concat(o.material)) this.patch(m, amount); });
  }
  patch(m, amount = 1) {
    if (!m.isMeshBasicMaterial && !m.isMeshMatcapMaterial || this.saved.some(s => s[0] === m)) return; const old = m.onBeforeCompile, key = m.customProgramCacheKey; this.saved.push([m, old, key]); m.onBeforeCompile = (s, r) => { old.call(m, s, r); Object.assign(s.uniforms, this.u);
      s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\n' + ACTOR_GLSL.vertex).replace('#include <project_vertex>', '#include <project_vertex>\nvWP = (modelMatrix * vec4(transformed, 1.)).xyz;\n#if defined(USE_SKINNING) || defined(USE_ENVMAP) || defined(MATCAP)\nvWN = (vec4(transformedNormal, 0.) * viewMatrix).xyz;\n#else\nvWN = mat3(modelMatrix) * normal;\n#endif\n');
      s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\n' + ACTOR_GLSL.fragment).replace('#include <opaque_fragment>', `#include <opaque_fragment>\ngl_FragColor.rgb = worldTone(gl_FragColor.rgb, ${amount.toFixed(3)});`); }; m.customProgramCacheKey = () => key.call(m) + '|xingchui' + amount; m.needsUpdate = true;
  }
  /** in a jump the shadow leaves her feet */
  update(dt, slot) { this.root.getWorldPosition(this.pos); const p = this.world.probe(this.pos.x, this.pos.z), k = 1 - Math.exp(-6 * dt); this.light += (p.sun - this.light) * k; this.lamp += (p.lamp - this.lamp) * k; const y = this.world.heightAt(this.pos.x, this.pos.z); this.u.uStand.value.set(this.pos.y, this.shape.z, this.light, this.lamp); const lift = this.pos.y - y; this.world.uniforms.uActor.value[slot].set(this.pos.x, lift > .10 ? this.pos.y : y, this.pos.z, this.shadow * Math.max(0, 1 - Math.max(lift - .3, 0) * .7)); this.world.uniforms.uShape.value[slot].copy(this.shape); }
  remove() { for (const [m, f, k] of this.saved) { m.onBeforeCompile = f; m.customProgramCacheKey = k; m.needsUpdate = true; } this.saved = []; const i = this.world.actors.indexOf(this); if (i >= 0) this.world.actors.splice(i, 1); }
}
