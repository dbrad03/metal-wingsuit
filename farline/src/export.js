// Plain-material copies of the characters, for Blender and anything else that opens .glb files.
// Faces are drawn by a shader in the film, so here they are baked to a picture on the head.
import * as T from 'three';import {GLTFExporter} from 'three/examples/jsm/exporters/GLTFExporter.js';import {Reacher,Iri,V} from './rig.js';import {FACE,VISOR} from './ink.js';
const E=1.2,raw=h=>new T.Vector3(h>>16&255,h>>8&255,h&255).divideScalar(255);
function bake(iri){const S=1024,cv=document.createElement('canvas'),R=new T.WebGLRenderer({canvas:cv,preserveDrawingBuffer:true,antialias:false});R.setSize(S,S,false);
  const u=iri?{uOpen:1,uPup:1,uMO:0,uMW:1.25,uBrow:0,uBrowY:0,uBlush:.6,uLook:new T.Vector2(),b:raw(0xe8bd9c),s:raw(0xb57d64)}:{uVH:.05,uVC:0,uVW:.62,uVG:1,b:raw(0x23262b),s:raw(0x0d0e11)};for(const k in u)u[k]={value:u[k]};
  const m=new T.ShaderMaterial({uniforms:u,vertexShader:'varying vec2 q;void main(){q=uv*2.-1.;gl_Position=vec4(position.xy,0.,1.);}',fragmentShader:`varying vec2 q;uniform vec3 b,s;${iri?FACE:VISOR}void main(){vec3 o=vec3(q*${E.toFixed(1)},1.);${iri?'vec3 c=face(b,s,o,1.);':'float g;vec3 c=visor(b,o,g);'}gl_FragColor=vec4(c,1.);}`});
  const sc=new T.Scene(),q=new T.Mesh(new T.PlaneGeometry(2,2),m);q.frustumCulled=false;sc.add(q);R.render(sc,new T.Camera());const t=new T.CanvasTexture(cv);t.colorSpace=T.SRGBColorSpace;return t}
window.glb=async name=>{const iri=name==='iri',c=iri?new Iri():new Reacher({red:true}),o=name==='seven_open';c.pose(o?{t:0,pos:V(),open:1,jet:0,hand:[V(.55,1.0,.1),V(-.55,1.0,.1)]}:{t:0,pos:V(),gust:.3});const out=new T.Group();out.name=name;
  c.root.updateMatrixWorld(true);let n=0;c.root.traverse(m=>{if(!m.isMesh||m.userData.line||!m.visible||m.material.uniforms.uK)return;const g=new T.BufferGeometry(),P=m.geometry.attributes.position,U=m.material.uniforms,head=U.uOpen||U.uVH,core=m===c.core;for(const k of['position','normal'])g.setAttribute(k,m.geometry.attributes[k].clone());g.setIndex(m.geometry.index.clone());
    if(head){const a=new Float32Array(P.count*2);for(let i=0;i<P.count;i++){let x=P.getX(i),y=P.getY(i);if(P.getZ(i)<0){const r=Math.hypot(x,y)||1;x*=1.17/r;y*=1.17/r}a[i*2]=x/E/2+.5;a[i*2+1]=.5-y/E/2}g.setAttribute('uv',new T.BufferAttribute(a,2))}
    g.applyMatrix4(m.matrixWorld);const mt=core?new T.MeshStandardMaterial({color:0,emissive:0x9fd8ff}):new T.MeshStandardMaterial({color:head?0xffffff:U.uC.value.clone(),roughness:iri?.9:.35,metalness:iri?0:.6,side:T.DoubleSide});if(head){mt.map=bake(iri);mt.map.flipY=false}
    const k=new T.Mesh(g,mt);k.name=`${name}_${head?'head':core?'core':'part_'+n}`;n++;out.add(k)});
  const b=await new GLTFExporter().parseAsync(out,{binary:true});let s='';new Uint8Array(b).forEach(x=>s+=String.fromCharCode(x));return[btoa(s),n]};
