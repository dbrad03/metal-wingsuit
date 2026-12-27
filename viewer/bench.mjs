// node viewer/bench.mjs : the fast normals match three.js, and how long each takes on one wing blade
import * as THREE from 'three';import {normals} from './dist/scene.mjs';
const g=new THREE.PlaneGeometry(1,1,60,60),p=g.attributes.position;for(let i=0;i<p.count;i++)p.setZ(i,Math.sin(p.getX(i)*9)*.1+p.getY(i)**2);
const h=g.clone();g.computeVertexNormals();normals(h);let e=0;for(let i=0;i<g.attributes.normal.array.length;i++)e=Math.max(e,Math.abs(g.attributes.normal.array[i]-h.attributes.normal.array[i]));
const time=f=>{for(let i=0;i<60;i++)f();const t=performance.now();for(let i=0;i<200;i++)f();return((performance.now()-t)/200).toFixed(3)};console.log('largest difference',e.toExponential(1),'three.js',time(()=>g.computeVertexNormals()),'ms, fast',time(()=>normals(h)),'ms for',g.index.count/3,'triangles');if(e>1e-5)process.exit(1);
