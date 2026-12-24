// 贴图载入。图片只走 <img>，不用 fetch，也不生成 blob 地址，所以在严格的内容安全策略下也能用。
// 多通道贴图存成上下排列的灰度图，这里重新拼回 RGBA：每个通道都清晰，文件也小。
import * as THREE from 'three';

export const FILES = ['floor', 'clouds', 'cloudsea', 'dial', 'flora', 'galaxy', 'noise', 'cirrus', 't_plain', 't_wall', 't_paving', 't_rock', 't_ground', 't_bark', 't_cobble', 't_mosaic'];
const image = url => new Promise((ok, no) => { const i = new Image(); i.decoding = 'async'; i.onload = () => ok(i); i.onerror = () => no(new Error('贴图没有载入：' + String(url).slice(0, 60))); i.src = url; });
const pixels = (img, w, h) => { const c = document.createElement('canvas'); c.width = w; c.height = h; const x = c.getContext('2d', {willReadFrequently: true}); x.imageSmoothingQuality = 'high'; x.drawImage(img, 0, 0, w, h); const d = x.getImageData(0, 0, w, h).data; c.width = c.height = 0; return d; };
const tune = (t, {wrapS = THREE.RepeatWrapping, wrapT = THREE.RepeatWrapping, aniso = 1, mips = true} = {}) => { t.wrapS = wrapS; t.wrapT = wrapT; t.magFilter = THREE.LinearFilter; t.minFilter = mips ? THREE.LinearMipmapLinearFilter : THREE.LinearFilter; t.generateMipmaps = mips; t.anisotropy = aniso; t.needsUpdate = true; return t; };

/** n grey planes under one another -> RGBA */
function planar(img, n, k, opt, fill = 255) { if (n === 1) { const w = Math.round(img.naturalWidth * k), h = Math.round(img.naturalHeight * k), d = pixels(img, w, h), o = new Uint8Array(w * h); for (let i = 0; i < o.length; i++) o[i] = d[i * 4]; const t = tune(new THREE.DataTexture(o, w, h, THREE.RedFormat), opt); t.unpackAlignment = 1; return t; } const w = Math.round(img.naturalWidth * k), h = Math.round(img.naturalHeight / n * k), d = pixels(img, w, h * n), o = new Uint8Array(w * h * 4).fill(fill), s = w * h * 4; for (let c = 0; c < n; c++) for (let i = 0, j = c * s; i < s; i += 4, j += 4) o[i + c] = d[j]; return tune(new THREE.DataTexture(o, w, h, THREE.RGBAFormat), opt); }

/** src: folder prefix ending in "/", or an object {name: url} */
export async function loadAssets(src, {tile = 1024, scale = 1, aniso = 8, progress = () => {}} = {}) {
  const url = n => typeof src === 'string' ? src + n + '.webp' : src[n]; let done = 0; const I = Object.fromEntries(await Promise.all(FILES.map(async n => { const i = await image(url(n)); progress(++done / FILES.length); return [n, i]; }))), clamp = THREE.ClampToEdgeWrapping, T = {};
  T.clouds = planar(I.clouds, 3, scale, {wrapT: clamp, aniso: 2}); T.sea = planar(I.cloudsea, 3, scale, {aniso}); T.dial = planar(I.dial, 3, scale, {wrapS: clamp, wrapT: clamp, aniso}); T.flora = planar(I.flora, 3, scale, {wrapS: clamp, wrapT: clamp, aniso: 4}); T.galaxy = planar(I.galaxy, 3, scale, {wrapT: clamp}); T.noise = planar(I.noise, 3, 1, {}); T.cirrus = planar(I.cirrus, 1, scale, {aniso: 4}); T.floor = planar(I.floor, 1, 1, {wrapS: clamp, wrapT: clamp});
  const L = FILES.filter(n => n.startsWith('t_')), a = new Uint8Array(tile * tile * 4 * L.length); L.forEach((n, i) => a.set(pixels(I[n], tile, tile), i * tile * tile * 4)); T.tiles = tune(new THREE.DataArrayTexture(a, tile, tile, L.length), {aniso}); T.tiles.colorSpace = THREE.SRGBColorSpace; T.tiles.needsUpdate = true;
  T.dispose = () => Object.values(T).forEach(t => t.isTexture && t.dispose()); return T;
}
