import * as T from 'three';
import {GLTFLoader} from 'three/examples/jsm/loaders/GLTFLoader.js';
import {MeshoptDecoder} from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import {mergeGeometries,toCreasedNormals} from 'three/examples/jsm/utils/BufferGeometryUtils.js';
export {mergeGeometries,toCreasedNormals};
export const bytes=k=>{if(window.AS&&AS[k])return AS[k].slice();const s=document.getElementById('as-'+k).textContent.trim(),b=atob(s),u=new Uint8Array(b.length);for(let i=0;i<b.length;i++)u[i]=b.charCodeAt(i);return u};
export const gz=async k=>JSON.parse(await new Response(new Blob([bytes(k)]).stream().pipeThrough(new DecompressionStream('gzip'))).text());
export const un=(s,C)=>{const b=atob(s),u=new Uint8Array(b.length);for(let i=0;i<b.length;i++)u[i]=b.charCodeAt(i);return new C(u.buffer)};
const TC={};export let ANISO=8;export const setAniso=v=>ANISO=v;
const imgOf=(u8,mime)=>new Promise(r=>{const im=new Image();const b=URL.createObjectURL(new Blob([u8],{type:mime}));im.onload=()=>r(im);im.onerror=()=>{const q=new Image();q.onload=q.onerror=()=>r(q);let s='';for(let i=0;i<u8.length;i+=8192)s+=String.fromCharCode(...u8.subarray(i,i+8192));q.src='data:'+mime+';base64,'+btoa(s)};im.src=b});
export const tex=(k,srgb=1)=>TC[k]||(TC[k]=(()=>{const t=new T.Texture();t.ready=imgOf(bytes(k),'image/webp').then(im=>{t.image=im;t.needsUpdate=true});if(srgb)t.colorSpace=T.SRGBColorSpace;t.wrapS=t.wrapT=T.RepeatWrapping;t.anisotropy=ANISO;return t})());
export const texReady=()=>Promise.all(Object.values(TC).map(t=>t.ready));
export const glb=async k=>{const l=new GLTFLoader();l.setMeshoptDecoder(MeshoptDecoder);l.register(p=>({name:'EXT_texture_webp',loadTexture:async i=>{const d=p.json.textures[i],e=d.extensions&&d.extensions.EXT_texture_webp,m=p.json.images[e?e.source:d.source];const b=await p.getDependency('bufferView',m.bufferView);const t=new T.Texture(await imgOf(new Uint8Array(b),m.mimeType||'image/webp'));t.flipY=false;const s=(p.json.samplers||[])[d.sampler]||{},w={33071:T.ClampToEdgeWrapping,33648:T.MirroredRepeatWrapping,10497:T.RepeatWrapping};t.wrapS=w[s.wrapS]||T.RepeatWrapping;t.wrapT=w[s.wrapT]||T.RepeatWrapping;t.anisotropy=4;t.needsUpdate=true;p.associations.set(t,{textures:i});return t}}));return (await l.parseAsync(bytes(k).buffer,'')).scene};
export const RNG=s=>()=>{s|=0;s=s+0x6D2B79F5|0;let t=Math.imul(s^s>>>15,1|s);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296};
export const clamp=(v,a,b)=>v<a?a:v>b?b:v,lerp=(a,b,t)=>a+(b-a)*t,TAU=Math.PI*2;
export const angd=(a,b)=>{let d=(b-a)%TAU;if(d>Math.PI)d-=TAU;if(d<-Math.PI)d+=TAU;return d};
export const NOISE=`float h21(vec2 p){p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);}
float vn(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h21(i),h21(i+vec2(1,0)),f.x),mix(h21(i+vec2(0,1)),h21(i+vec2(1,1)),f.x),f.y);}
float fbm(vec2 p){return vn(p)*.5+vn(p*2.1+7.)*.27+vn(p*4.3+3.)*.15+vn(p*9.1)*.08;}`;
// growable quad buffer
export class Buf{constructor(){this.p=[];this.n=[];this.u=[];this.c=[];this.i=[]}
 quad(a,b,c,d,n,u0,v0,u1,v1,col=[1,1,1],cb=col){const k=this.p.length/3;this.p.push(...a,...b,...c,...d);for(let i=0;i<4;i++)this.n.push(...n);this.u.push(u0,v0,u1,v0,u1,v1,u0,v1);this.c.push(...cb,...cb,...col,...col);this.i.push(k,k+1,k+2,k,k+2,k+3)}
 tri(P,U,n,idx,col=[1,1,1]){const k=this.p.length/3;for(const q of P){this.p.push(...q);this.n.push(...n);this.c.push(...col)}for(const q of U)this.u.push(...q);for(const i of idx)this.i.push(i+k)}
 geo(){const g=new T.BufferGeometry();g.setAttribute('position',new T.Float32BufferAttribute(this.p,3));g.setAttribute('normal',new T.Float32BufferAttribute(this.n,3));g.setAttribute('uv',new T.Float32BufferAttribute(this.u,2));g.setAttribute('color',new T.Float32BufferAttribute(this.c,3));g.setIndex(this.i);g.computeBoundingSphere();return g}}
export const inPoly=(P,x,z)=>{let c=false;for(let i=0,j=P.length-2;i<P.length;j=i,i+=2){if((P[i+1]>z)!=(P[j+1]>z)&&x<(P[j]-P[i])*(z-P[i+1])/(P[j+1]-P[i+1])+P[i])c=!c}return c};
