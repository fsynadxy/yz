import {NodeIO} from '@gltf-transform/core'; import {ALL_EXTENSIONS, EXTMeshoptCompression} from '@gltf-transform/extensions'; import {dedup, prune, weld, reorder, quantize, textureCompress} from '@gltf-transform/functions'; import {MeshoptEncoder, MeshoptDecoder} from 'meshoptimizer'; import sharp from 'sharp'; import fs from 'fs';
await MeshoptEncoder.ready; await MeshoptDecoder.ready;
const io=new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({'meshopt.encoder':MeshoptEncoder,'meshopt.decoder':MeshoptDecoder});
const d=await io.read(process.argv[2] || '../../export/Yinxing_v1_realtime.glb');
await d.transform(dedup(),prune(),weld(),reorder({encoder:MeshoptEncoder}),quantize({quantizePosition:16,quantizeNormal:10,quantizeTexcoord:14,quantizeColor:8}),textureCompress({encoder:sharp,targetFormat:'webp',quality:92,resize:[2048,2048]}));
d.createExtension(EXTMeshoptCompression).setRequired(true).setEncoderOptions({method:EXTMeshoptCompression.EncoderMethod.QUANTIZE});
await io.write('viewer.glb',d); console.log('viewer.glb',(fs.statSync('viewer.glb').size/1e6).toFixed(2),'MB');
