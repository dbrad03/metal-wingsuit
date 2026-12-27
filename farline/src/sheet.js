import {make} from './film.js';import {V} from './rig.js';
window.sheet=(cv,name)=>{const F=window.F||(window.F=make(cv,{}));const{cam,seven,other,iri}=F;other.root.visible=F.rain.visible=false;F.U.uMd.value=.008;
  const S=(p)=>seven.pose({t:1.3,...p}),I=p=>iri.pose({t:1.3,...p});seven.root.visible=iri.root.visible=true;F.U.uJi.value=0;
  const look=(a,b,f=38)=>{cam.position.copy(a);cam.fov=f;cam.updateProjectionMatrix();cam.lookAt(b);cam.updateMatrixWorld()};
  if(name==='line'){I({pos:V(-.75,0,0),gust:.5});S({pos:V(.55,0,-.1),yaw:-.35});look(V(0,1.25,4.6),V(0,.98,0),32)}
  if(name==='back'){iri.root.visible=false;S({pos:V(-.6,0,0),yaw:Math.PI-.35});look(V(0,1.3,4.6),V(-.3,1.0,0),32)}
  if(name==='open'){iri.root.visible=false;S({pos:V(0,1.2,0),open:1,jet:1,jetF:1,hand:[V(.5,1.0,.1),V(-.5,1.0,.1)],foot:[V(.12,.05,-.1),V(-.12,.12,-.15)],toe:[V(0,-1,.1),V(0,-1,.1)]});F.U.uJp.value.set(0,1.6,-.3);F.U.uJi.value=1;look(V(1.2,1.6,7.2),V(0,2.2,0),40)}
  if(name==='face'){seven.root.visible=false;I({pos:V(),gust:1,face:{open:1.15,pup:.9,mo:.5,mw:.8,brow:-.6,by:.05,look:[.2,.3]}});look(V(.18,1.36,1.15),V(0,1.33,0),32)}
  if(name==='seven'){iri.root.visible=false;S({pos:V(),head:[.35,.1,.12],visor:{h:.10,c:.8,w:.55}});look(V(.35,1.62,1.35),V(0,1.55,0),34)}
  F.draw()};
