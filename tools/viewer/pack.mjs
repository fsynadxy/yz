import {NodeIO} from '@gltf-transform/core'; import {ALL_EXTENSIONS, EXTMeshoptCompression} from '@gltf-transform/extensions'; import {dedup, prune, weld, reorder, resample, quantize, textureCompress} from '@gltf-transform/functions'; import {MeshoptEncoder, MeshoptDecoder} from 'meshoptimizer'; import sharp from 'sharp'; import fs from 'fs';
await MeshoptEncoder.ready; await MeshoptDecoder.ready;
const io=new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({'meshopt.encoder':MeshoptEncoder,'meshopt.decoder':MeshoptDecoder});
const d=await io.read(process.argv[2] || '../../export/Yinxing_v1_realtime.glb');
// hair and cloth are simulated in the viewer, their baked tracks are not needed there
for (const a of d.getRoot().listAnimations()) for (const c of a.listChannels()) if (/^(hair|acc|skirt|train|streamer|bow|sleeve|choker)_/.test(c.getTargetNode()?.getName() || '')) { const q = c.getSampler(); c.dispose(); q.dispose(); }
let n = 0; for (const m of d.getRoot().listMeshes()) for (const p of m.listPrimitives()) n += p.getIndices().getCount() / 3; fs.writeFileSync('tris.txt', String(n));
await d.transform(resample(), dedup(),prune({keepAttributes:true}),weld(),reorder({encoder:MeshoptEncoder}),quantize({quantizationVolume:'scene',quantizePosition:16,quantizeNormal:10,quantizeTexcoord:14,quantizeColor:8}),textureCompress({encoder:sharp,targetFormat:'webp',quality:92,resize:[2048,2048]}));
d.createExtension(EXTMeshoptCompression).setRequired(true).setEncoderOptions({method:EXTMeshoptCompression.EncoderMethod.QUANTIZE});
await io.write('viewer.glb',d); console.log('viewer.glb',(fs.statSync('viewer.glb').size/1e6).toFixed(2),'MB');
const S = {}, T = process.argv[3] || '../../textures/src';                         // skin without the shadows of clothes and hair, for the inspection views
for (const [k, f, n] of [['Skin_Head', 'T_YX_Skin_Head_base.png', 2048], ['Skin_Body', 'T_YX_Skin_Body_base.png', 1024]]) S[k] = 'data:image/webp;base64,' + (await sharp(T + '/' + f).resize(n, n).webp({quality: 90}).toBuffer()).toString('base64');
for (const k of ['Gold', 'Silver', 'Black', 'Pearl', 'Crystal']) S['MC_' + k] = 'data:image/webp;base64,' + (await sharp(T + '/../T_YX_MC_' + k + '.png').resize(256, 256).webp({quality: 92}).toBuffer()).toString('base64');
fs.writeFileSync('skins.json', JSON.stringify(S)); console.log('skins.json', (fs.statSync('skins.json').size / 1e6).toFixed(2), 'MB');
