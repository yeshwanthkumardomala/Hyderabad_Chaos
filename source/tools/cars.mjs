import {NodeIO} from '@gltf-transform/core';import {ALL_EXTENSIONS} from '@gltf-transform/extensions';import {dedup,prune,weld,join,flatten,textureCompress,meshopt,clearNodeTransform} from '@gltf-transform/functions';import {MeshoptEncoder,MeshoptDecoder} from 'meshoptimizer';import sharp from 'sharp';import fs from 'fs';
await MeshoptEncoder.ready;await MeshoptDecoder.ready;const io=new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({'meshopt.encoder':MeshoptEncoder,'meshopt.decoder':MeshoptDecoder});
for(const [out,body,wh] of [['hatch','Hatchback Body',/^Wheek$/],['suv2','SUV Body',/^(Wheel_6|Body_7)$/]]){const d=await io.read('src/n30.glb');const r=d.getRoot();
 const keep=new Set();let bn;for(const n of r.listNodes()){if(!n.getMesh())continue;const pr=n.getMesh().listPrimitives();const par=n.getParentNode();if(par.getName()==body){keep.add(n);bn=n}else if(pr.some(p=>wh.test(p.getMaterial()?.getName()||'')))keep.add(n)}
 const M=bn.getWorldMatrix();for(const n of r.listNodes())if(n.getMesh()&&!keep.has(n))n.setMesh(null);
 // long axis from wheel centres
 await d.transform(flatten());let W=[];for(const n of r.listNodes())if(n.getMesh()&&/^Wheel/.test(n.getName())&&!/_Body_/.test(n.getName())){const m=n.getWorldMatrix();W.push([m[12],m[14]])}
 const D=(a,b)=>Math.hypot(a[0]-b[0],a[1]-b[1]);let ds=W.slice(1).map(w=>[D(W[0],w),w]).sort((a,b)=>a[0]-b[0]);const w=ds[1][1];const yaw=Math.atan2(w[0]-W[0][0],w[1]-W[0][1]);console.log(out,keep.size,'wheels',W.length,'dists',ds.map(x=>x[0].toFixed(2)),'yaw',yaw.toFixed(2));
 const s=r.listScenes()[0];const R=d.createNode('R').setRotation([0,Math.sin(-yaw/2),0,Math.cos(-yaw/2)]);for(const c of s.listChildren()){s.removeChild(c);R.addChild(c)}s.addChild(R);
 for(const m of r.listMaterials()){m.setNormalTexture(null);}
 await d.transform(flatten());for(const n of r.listNodes())if(n.getMesh())clearNodeTransform(n);await d.transform(dedup(),prune(),join({keepNamed:false}),weld(),textureCompress({encoder:sharp,targetFormat:'webp',resize:[512,512],quality:82}),prune());
 let i=0;for(const t of r.listTextures()){await sharp(t.getImage()).png().toFile(`tx/z_${out}_${i++}.png`)}
 await d.transform(meshopt({encoder:MeshoptEncoder,quantizePosition:16}));await io.write(`as/${out}.glb`,d);console.log(fs.statSync(`as/${out}.glb`).size>>10,'KB')}
// bike logo textures
const p=await io.read('as/pulsar.glb');let i=0;for(const t of p.getRoot().listTextures()){if([0,3,7,10].includes(i))await sharp(t.getImage()).png().toFile(`tx/p_${i}.png`);i++}
