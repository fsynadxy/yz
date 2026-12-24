// 打印 GLB 的网格、包围盒、材质与骨骼，只读。用法：node tools/inspect-glb.mjs [文件]
import {NodeIO} from '@gltf-transform/core'; import {ALL_EXTENSIONS} from '@gltf-transform/extensions';
const d = await new NodeIO().registerExtensions(ALL_EXTENSIONS).read(process.argv[2] || new URL('../../export/Yinxing_v1_realtime.glb', import.meta.url).pathname), r = d.getRoot();
let tri = 0;
for (const m of r.listMeshes()) {
  let t = 0; const min = [9, 9, 9], max = [-9, -9, -9];
  for (const p of m.listPrimitives()) { t += p.getIndices().getCount() / 3; const a = p.getAttribute('POSITION'), lo = a.getMin([]), hi = a.getMax([]); for (let i = 0; i < 3; i++) { min[i] = Math.min(min[i], lo[i]); max[i] = Math.max(max[i], hi[i]); } }
  tri += t; console.log(m.getName().padEnd(22), String(t).padStart(7), min.map(x => x.toFixed(2)).join(' '), '|', max.map(x => x.toFixed(2)).join(' '), '| prims', m.listPrimitives().length);
}
console.log('tri', tri, '| clips', r.listAnimations().map(a => a.getName() + ':' + a.listChannels().length).join(' '));
console.log('textures', r.listTextures().map(t => t.getName() + ' ' + t.getSize() + ' ' + (t.getImage().byteLength / 1e3 | 0) + 'k').join(' | '));
console.log('materials', r.listMaterials().map(m => m.getName() + (m.getDoubleSided() ? '/2' : '') + '/' + m.getAlphaMode()).join(' '));
console.log('bones', r.listNodes().map(n => n.getName()).filter(n => !/^(hair|acc|skirt|train|streamer|bow|sleeve|choker)_/.test(n)).join(' '));
