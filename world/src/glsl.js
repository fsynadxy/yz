// 公共着色片段。所有材质共用一组参数（uniforms），切换氛围时只改这一组数。
export const HEAD = /* glsl */`
uniform float uTime, uGlow, uShadowOn, uEntrance; uniform vec4 uWind, uFog; uniform vec2 uSunXZ;
uniform vec3 uSunDir, uSunCol, uAmbUp, uAmbDn, uAoCol, uFringe, uRimCol, uFogA, uFogB, uMist, uLamp;
uniform sampler2D uNoise;
// the language leaves pow of a negative number and smoothstep with swapped edges undefined, and phones answer differently: both get a definite form here
float power(float a, float b){ return pow(max(a, 0.), b); }
float ramp(float a, float b, float x){ float t = clamp((x - a) / (b - a), 0., 1.); return t * t * (3. - 2. * t); }
float sq(float x){ return x * x; }
#define pow(a, b) power(a, b)
#define smoothstep(a, b, x) ramp(a, b, x)
vec3 toLin(vec3 c){ return c * (c * (c * .305306011 + .682171111) + .012522878); }
// travelling gusts. The same sum of sines runs in wind.js, so hair, cloth and grass answer to one wind
float gust(vec2 p){ float a = dot(p, uWind.xy), b = dot(p, vec2(-uWind.y, uWind.x)), t = uWind.w; return .5 + .25 * sin(a * .22 - t + .8 * sin(b * .13 + t * .11)) + .15 * sin(a * .47 - t * 1.7 + b * .21) + .10 * sin(a * .91 - t * 2.9 - b * .33); }
`;

export const SKY = /* glsl */`
uniform vec3 uSkyA[5], uSkyB[5]; uniform float uSkyE[5];
// colours in display space: A towards the light, B away from it
vec3 skyRamp(vec3 d){ float e = d.y, s = smoothstep(-.80, .95, dot(normalize(d.xz + vec2(1e-5)), uSunXZ)); vec3 a = uSkyA[0], b = uSkyB[0]; for (int i = 1; i < 5; i++) { float k = smoothstep(uSkyE[i - 1], uSkyE[i], e); a = mix(a, uSkyA[i], k); b = mix(b, uSkyB[i], k); } return mix(b, a, s); }
`;

export const FOG = /* glsl */`
vec3 fogTint(vec3 d){ float s = dot(normalize(d.xz + vec2(1e-5)), uSunXZ) * .5 + .5; return mix(uFogB, uFogA, s * s); }
vec3 airy(vec3 c, vec3 P){ vec3 d = P - cameraPosition; float l = length(d), f = 1. - exp(-pow(l * uFog.x, uFog.y)), m = smoothstep(uFog.z, uFog.z - uFog.w, P.y); c = mix(c, fogTint(d), f); return mix(c, uMist, m * m * (3. - 2. * m)); }
`;

export const LIGHT = /* glsl */`
uniform highp sampler2DShadow uShadow; uniform mat4 uShadowM; uniform vec4 uActor[2], uShape[2];
#ifdef CARD
varying float vShade;
#endif
float castShadow(vec3 P, vec3 N, float w){
  vec3 s = (uShadowM * vec4(P + N * .07, 1.)).xyz; if (s.x < .002 || s.y < .002 || s.x > .998 || s.y > .998 || s.z > .999) return 1.;
  float n = w * 1.1 + (texture(uNoise, P.xz * .31 + P.y * .23).b - .5) * .16; vec2 r = vec2(.00052, .00036); s.xy += n * r * 3.4; s.z -= .0006;          // the edge of every shadow wanders a little, with a trace of dry brush. w: slow noise, -.5 to .5
  #ifdef SOFT
  float q = texture(uShadow, s) * 2.; q += texture(uShadow, s + vec3(r.x, r.y * .5, 0.)) + texture(uShadow, s + vec3(-r.x, -r.y * .5, 0.)) + texture(uShadow, s + vec3(-r.x * .5, r.y, 0.)) + texture(uShadow, s + vec3(r.x * .5, -r.y, 0.)); q /= 6.;
  #else
  float q = (texture(uShadow, s + vec3(r.x, r.y, 0.) * .6) + texture(uShadow, s - vec3(r.x, r.y, 0.) * .6)) * .5;
  #endif
  return mix(1., q, uShadowOn);
}
// stalks give way where a character walks
vec2 part(vec2 q){ vec2 o = vec2(0.); for (int i = 0; i < 2; i++) { vec2 d = q - uActor[i].xz; float l = length(d); o += d / max(l, .05) * smoothstep(.85, .15, l) * step(.01, uActor[i].w); } return o; }
// characters are drawn without lights: a soft cone stands in for them. x: light left in their shadow, y: light left where they touch the ground
vec2 actors(vec3 P){
  vec2 o = vec2(1.);
  for (int i = 0; i < 2; i++) {
    float k = uActor[i].w; if (k <= 0.) continue; vec3 w = P - uActor[i].xyz; float H = uShape[i].z; if (dot(w.xz, w.xz) > 36. || w.y > H + .3) continue;
    float b = uSunDir.y, e = w.y, t = max((b * e - dot(uSunDir, w)) / max(1. - b * b, .05), 0.), h = clamp(e + b * t, 0., H), u = h / H; t = max(dot(vec3(0., h, 0.) - w, uSunDir), 0.); float d = length(w + uSunDir * t - vec3(0., h, 0.)), r = mix(uShape[i].x, uShape[i].y, smoothstep(0., 1., u));
    o.x *= 1. - k * smoothstep(r * 1.22 + t * .05, r * .70, d) * smoothstep(-.4, -.02, w.y + .38); float c = dot(w.xz, w.xz) / (uShape[i].x * uShape[i].x); o.y *= 1. - k * uShape[i].w * exp(-c * 1.5) * exp(-max(-w.y, 0.) * 5.);
  } return o;
}
// four taps wide apart: the soft shade over a whole tuft or cluster, for vertex shaders
float shadeAt(vec3 P){ vec3 s = (uShadowM * vec4(P, 1.)).xyz; if (s.x < .004 || s.y < .004 || s.x > .996 || s.y > .996 || s.z > .999) return 1.; s.z -= .001; vec2 r = vec2(.0050, .0034); return mix(1., .25 * (textureLod(uShadow, s + vec3(r.x, r.y * .4, 0.), 0.) + textureLod(uShadow, s + vec3(-r.x, -r.y * .4, 0.), 0.) + textureLod(uShadow, s + vec3(-r.x * .4, r.y, 0.), 0.) + textureLod(uShadow, s + vec3(r.x * .4, -r.y, 0.), 0.)), uShadowOn); }
vec3 lightUp(vec3 alb, vec3 P, vec3 N, float ao, float lamp, float wrap, out float lit){
  vec2 a = actors(P); float n = texture(uNoise, P.xz * .19 + P.y * .15).r - .5, nl = dot(N, uSunDir) + n * .24; lit = smoothstep(.02 - wrap, .46 - wrap * .3, nl) * a.x;
  #ifdef CARD
  lit *= vShade;
  #else
  if (lit > .001) lit *= castShadow(P, N, n);
  #endif
  vec3 amb = mix(uAmbDn, uAmbUp, N.y * .5 + .5) * mix(uAoCol, vec3(1.), ao) * mix(uAoCol, vec3(1.), a.y); return alb * (amb + uSunCol * lit + uFringe * (lit * (1. - lit) * 4.) + uLamp * (lamp * uGlow));
}
`;
