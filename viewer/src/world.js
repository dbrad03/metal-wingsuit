// Sky, ground, grass, trees and mountains. World axes: z up, metres.
import * as THREE from 'three';
export const NOISE=`
float h21(vec2 p){vec3 a=fract(p.xyx*.1031);a+=dot(a,a.yzx+33.33);return fract((a.x+a.y)*a.z);}
float vn(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h21(i),h21(i+vec2(1,0)),f.x),mix(h21(i+vec2(0,1)),h21(i+vec2(1,1)),f.x),f.y);}
float fbm(vec2 p){float a=.5,s=0.;for(int i=0;i<5;i++){s+=a*vn(p);p=mat2(1.6,1.2,-1.2,1.6)*p;a*=.5;}return s;}
float river(vec2 p){return abs(vn(p*.0031+7.3)-.5)+.03*(1.-smoothstep(45.,110.,length(p)));}
vec3 meadow(vec2 p,float d){float a=fbm(p*.011),b=fbm(p*.07+9.),c=vn(p*.9),e=vn(p*5.3),k=1./(1.+d*.02);
 vec3 g=mix(vec3(.075,.125,.028),vec3(.17,.215,.055),smoothstep(.3,.72,b));g=mix(g,vec3(.29,.265,.095),smoothstep(.52,.74,a)*.75);g=mix(g,vec3(.045,.09,.028),smoothstep(.5,.3,a)*.6);
 g*=.82+.36*mix(.5,c,k)*1.+(.3*e-.15)*k*k;return g;}`;
const fr=x=>x-Math.floor(x),h21=(x,y)=>{let a=fr(x*.1031),b=fr(y*.1031),c=fr(x*.1031);const d=a*(b+33.33)+b*(c+33.33)+c*(a+33.33);a+=d;b+=d;c+=d;return fr((a+b)*c)};
export const vn=(x,y)=>{const i=Math.floor(x),j=Math.floor(y);let f=x-i,g=y-j;f=f*f*(3-2*f);g=g*g*(3-2*g);const m=(a,b,t)=>a+(b-a)*t;return m(m(h21(i,j),h21(i+1,j),f),m(h21(i,j+1),h21(i+1,j+1),f),g)};
export const river=(x,y)=>{let s=(Math.hypot(x,y)-45)/65;s=Math.max(0,Math.min(1,s));s=s*s*(3-2*s);return Math.abs(vn(x*.0031+7.3,y*.0031+7.3)-.5)+.03*(1-s)};
export const THEME={day:{sun:[.52,-.62,.60],zen:0x1f62b4,hor:0xa9cbe6,glow:0xffe9c4,light:0xfff0d8,power:3.3,amb:.55,haze:0xb9d0e0,cloud:0xffffff,shade:0x93a7ba,exp:.92},
 dusk:{sun:[.80,-.55,.17],zen:0x1c2f5e,hor:0xe9a06c,glow:0xffa45c,light:0xffb27a,power:2.5,amb:.5,haze:0xb98a78,cloud:0xffc9a2,shade:0x5d5672,exp:.95}};
export function sky(){
  const u={sun:{value:new THREE.Vector3()},zen:{value:new THREE.Color()},hor:{value:new THREE.Color()},glow:{value:new THREE.Color()},cloud:{value:new THREE.Color()},shade:{value:new THREE.Color()},haze:{value:new THREE.Color()},t:{value:0},disc:{value:1}};
  const m=new THREE.ShaderMaterial({uniforms:u,side:THREE.BackSide,depthWrite:false,fog:false,vertexShader:`varying vec3 d;void main(){d=position;vec4 p=projectionMatrix*mat4(mat3(modelViewMatrix))*vec4(position,1.);gl_Position=p.xyww;}`,
    fragmentShader:NOISE+`varying vec3 d;uniform vec3 sun,zen,hor,glow,cloud,shade,haze;uniform float t,disc;
    float dens(vec2 u){return fbm(u)+.32*fbm(u*3.1+4.)-.16;}
    void main(){vec3 n=normalize(d);float h=max(n.z,0.),s=max(dot(n,sun),0.);vec3 c=mix(hor,zen,pow(smoothstep(0.,.95,h),.62));c+=glow*(.30*pow(s,6.)+.55*pow(s,64.));
     if(h>.015){vec2 u=n.xy/(h+.16)*.95+vec2(t*.004,t*.0015);float a=dens(u),b=dens(u+sun.xy*.10),k=smoothstep(.56,.80,a)*smoothstep(.015,.2,h);float l=clamp(.62+(a-b)*2.6,0.,1.);vec3 cc=mix(shade,cloud,l);cc+=glow*pow(s,10.)*.7*(1.-smoothstep(.6,.95,a));c=mix(c,cc,k*.93);}
     c+=glow*disc*26.*smoothstep(.99965,.99985,s);c=mix(c,haze,smoothstep(.02,-.05,n.z));gl_FragColor=vec4(c,1.);
     #include <tonemapping_fragment>
     #include <colorspace_fragment>
    }`});
  const o=new THREE.Mesh(new THREE.IcosahedronGeometry(1,5),m);o.frustumCulled=false;o.renderOrder=-10;
  o.set=T=>{u.sun.value.set(...T.sun).normalize();for(const k of['zen','hor','glow','cloud','shade','haze'])u[k].value.set(T[k])};o.u=u;return o}
export function ground(){
  const m=new THREE.MeshStandardMaterial({roughness:1,metalness:0});m.onBeforeCompile=s=>{s.uniforms.uT=m.userData.t;
    s.vertexShader=s.vertexShader.replace('#include <common>','#include <common>\nvarying vec3 vW;').replace('#include <begin_vertex>','#include <begin_vertex>\nvW=(modelMatrix*vec4(position,1.)).xyz;');
    s.fragmentShader=s.fragmentShader.replace('#include <common>','#include <common>\nvarying vec3 vW;uniform float uT;float wet;'+NOISE)
     .replace('#include <color_fragment>',`float dst=distance(vW,cameraPosition);float rv=river(vW.xy);float fr=min(fwidth(rv),.02);wet=(1.-smoothstep(.0125-fr,.0145+fr,rv))*(1.-smoothstep(450.,1000.,dst));float bank=(1.-smoothstep(.014,.021,rv))*(1.-wet);vec3 gc=meadow(vW.xy,dst);gc=mix(gc,vec3(.24,.19,.12)*(.8+.4*vn(vW.xy*1.3)),bank*.8);gc=mix(gc,vec3(.018,.045,.05),wet);diffuseColor.rgb=gc;`)
     .replace('#include <roughnessmap_fragment>','float roughnessFactor=mix(1.,.06,wet);')
     .replace('#include <normal_fragment_begin>',`#include <normal_fragment_begin>
      {vec2 q=vW.xy;float k=1./(1.+dst*.05);vec2 g=vec2(vn(q*2.7+.13)-vn(q*2.7-.13),vn(q*2.7+vec2(5.1,3.3))-vn(q*2.7+vec2(4.9,3.1)))*.9*k*(1.-wet);
       vec2 r=vec2(vn(q*1.9+uT*.9)-.5,vn(q*1.9+vec2(9.,uT*.8))-.5)*.10*wet/(1.+dst*.006);normal=normalize(normal+(viewMatrix*vec4(g+r,0.,0.)).xyz);}`)};
  m.userData.t={value:0};const o=new THREE.Mesh(new THREE.PlaneGeometry(9000,9000),m);o.receiveShadow=true;return o}
export function grass(count){
  const g=new THREE.InstancedBufferGeometry(),P=[],I=[],K=[];let sd=5;const rn=()=>(sd=sd*16807%2147483647)/2147483647;
  for(let b=0;b<6;b++){const a=rn()*6.283,r=.05+.1*rn(),x=Math.cos(a)*r,y=Math.sin(a)*r,h=.55+.45*rn(),w=.0045+.003*rn(),f=rn()*6.283,cx=Math.cos(f)*w,cy=Math.sin(f)*w,l=.25+.5*rn(),lx=Math.cos(a)*l,ly=Math.sin(a)*l,i=P.length/3;
    for(let k=0;k<4;k++){const t=k/3,q=1-t*t*.96;P.push(x-cx*q+lx*t*t*.1,y-cy*q+ly*t*t*.1,h*t,x+cx*q+lx*t*t*.1,y+cy*q+ly*t*t*.1,h*t);K.push(t,t)}for(let k=0;k<3;k++){const j=i+k*2;I.push(j,j+1,j+3,j,j+3,j+2)}}
  g.setAttribute('position',new THREE.Float32BufferAttribute(P,3));g.setAttribute('normal',new THREE.Float32BufferAttribute(P.map((_,i)=>i%3===2?1:0),3));g.setAttribute('aT',new THREE.Float32BufferAttribute(K,1));g.setIndex(I);const O=new Float32Array(count*3);for(let i=0;i<count*3;i++)O[i]=rn();g.setAttribute('aO',new THREE.InstancedBufferAttribute(O,3));g.instanceCount=count;
  const U={uC:{value:new THREE.Vector2()},uT:{value:0},uJ:{value:new THREE.Vector4()},uW:{value:new THREE.Vector2(.3,.2)}},m=new THREE.MeshStandardMaterial({roughness:.9,side:THREE.DoubleSide});
  m.onBeforeCompile=s=>{Object.assign(s.uniforms,U);s.vertexShader=s.vertexShader.replace('#include <common>','#include <common>\nattribute vec3 aO;attribute float aT;uniform vec2 uC,uW;uniform float uT;uniform vec4 uJ;varying vec3 vG;const float L=26.;'+NOISE)
    .replace('#include <begin_vertex>',`vec2 o=(aO.xy-.5)*L;o+=floor((uC-o)/L+.5)*L;float dd=distance(o,uC),ln=length(o);float k=(1.-smoothstep(8.,12.6,dd))*smoothstep(1.28,1.5,ln)*step(.021,river(o))*(.55+.9*vn(o*.6));
     float a=aO.z*6.283,ca=cos(a),sa=sin(a);vec3 p=vec3(mat2(ca,sa,-sa,ca)*position.xy,position.z*(.09+.10*aO.z))*vec3(k>.01?1.:0.,k>.01?1.:0.,k);
     vec2 wv=uW*(.35+.65*vn(o*.35-uT*vec2(1.1,.8)))+.03*sin(uT*3.+a+o.x);vec2 away=o+p.xy-uJ.xy;float r=length(away)+.05,pr=uJ.w*exp(-r*r*.35)*(.75+.35*sin(uT*31.+a*3.+r*9.));wv+=away/r*pr*2.2;
     float b=aT*aT*p.z;p.xy+=wv*b*1.6;p.z*=1.-.45*min(1.,dot(wv,wv))*aT;vec3 transformed=vec3(o+p.xy,p.z);vG=meadow(o,0.)*mix(.55,1.75,aT)*(.85+.3*aO.z);`);
   s.fragmentShader=s.fragmentShader.replace('#include <common>','#include <common>\nvarying vec3 vG;').replace('#include <color_fragment>','diffuseColor.rgb=vG;').replace('#include <normal_fragment_begin>','#include <normal_fragment_begin>\nnormal=normalize((viewMatrix*vec4(0.,0.,1.,0.)).xyz);')};
  const o=new THREE.Mesh(g,m);o.frustumCulled=false;o.receiveShadow=true;o.U=U;return o}
function leafTex(needle){const c=document.createElement('canvas');c.width=c.height=512;const g=c.getContext('2d');g.scale(2,2);let sd=needle?77:31;const rn=()=>(sd=sd*16807%2147483647)/2147483647;
  if(needle){g.translate(128,10);for(let i=0;i<150;i++){const t=rn(),y=t*225,w=(1-t*.72)*100;g.strokeStyle=`hsl(${96+rn()*30},${26+rn()*14}%,${22+rn()*20}%)`;g.lineWidth=3+rn()*3;const s=rn()<.5?-1:1;g.beginPath();g.moveTo(0,y);g.lineTo(s*w*(.5+.5*rn()),y+18+rn()*26);g.stroke()}g.strokeStyle='#3a2c1e';g.lineWidth=4;g.beginPath();g.moveTo(0,0);g.lineTo(0,225);g.stroke()}
  else for(let i=0;i<300;i++){const a=rn()*6.283,r=Math.pow(rn(),.62)*112;g.save();g.translate(128+Math.cos(a)*r,128+Math.sin(a)*r);g.rotate(rn()*6.283);g.fillStyle=`hsl(${74+rn()*30},${36+rn()*18}%,${26+rn()*24*(1-r/200)}%)`;g.beginPath();g.ellipse(0,0,8+rn()*5,4+rn()*2.4,0,0,6.283);g.fill();g.restore()}
  const t=new THREE.CanvasTexture(c);t.colorSpace=THREE.SRGBColorSpace;t.anisotropy=4;return t}
export const GLOW={value:.5};
export function trees(n,tile){
  const kinds=[0,1].map(k=>{let sd=k?991:17;const rn=()=>(sd=sd*16807%2147483647)/2147483647,P=[],N=[],UV=[],C=[],I=[],card=(c,u,v,nn,sh)=>{const i=P.length/3;[[-1,1,0,1],[1,1,1,1],[1,-1,1,0],[-1,-1,0,0]].forEach(([a,b,x,y])=>{P.push(c[0]+u[0]*a+v[0]*b,c[1]+u[1]*a+v[1]*b,c[2]+u[2]*a+v[2]*b);N.push(...nn);UV.push(x,y);C.push(sh,sh,sh)});I.push(i,i+1,i+2,i,i+2,i+3)};
    if(k)for(let j=0;j<120;j++){const t=Math.pow(j/120,.85),z=1.1+t*7.2,R=(1-t)*2.1+.12,a=j*2.4,ca=Math.cos(a),sa=Math.sin(a),s=.55+R*.42,dn=.45;card([ca*R*.55,sa*R*.55,z-R*.18],[-sa*s*.62,ca*s*.62,0],[-ca*s*.9,-sa*s*.9,s*dn],[ca*.75,sa*.75,.6],.55+.45*t+.2*rn())}
    else for(let j=0;j<300;j++){const a=j*2.39996,h=1-2*(j+.5)/300,q=Math.sqrt(1-h*h),lob=.86+.13*Math.sin(a*3+h*4)*q+.1*Math.sin(a*5-h*7),R=(.5+.5*Math.sqrt(rn()))*lob,d=[Math.cos(a)*q,Math.sin(a)*q,h],c=[d[0]*R*2.5,d[1]*R*2.5,4.3+d[2]*R*(h<0?1.55:2.2)],s=.55+.3*rn(),r=[rn()-.5,rn()-.5,rn()-.5],u=new THREE.Vector3(...r).cross(new THREE.Vector3(...d)).normalize(),v=new THREE.Vector3(...d).multiplyScalar(.45).add(new THREE.Vector3(rn()-.5,rn()-.5,rn()-.5)).cross(u).normalize();card(c,u.multiplyScalar(s).toArray(),v.multiplyScalar(s).toArray(),d,(.42+.62*R)*(.8+.28*h))}
    const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.Float32BufferAttribute(P,3));g.setAttribute('normal',new THREE.Float32BufferAttribute(N,3));g.setAttribute('uv',new THREE.Float32BufferAttribute(UV,2));g.setAttribute('color',new THREE.Float32BufferAttribute(C,3));g.setIndex(I);
    const fade=s=>{s.vertexShader=s.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\n{vec3 ip=(modelMatrix*instanceMatrix*vec4(0.,0.,0.,1.)).xyz;transformed*=1.-smoothstep(420.,540.,distance(ip.xy,cameraPosition.xy));}')},tex=leafTex(k),m=new THREE.MeshStandardMaterial({map:tex,alphaTest:.4,alphaToCoverage:true,blending:THREE.CustomBlending,blendSrc:THREE.OneFactor,blendDst:THREE.ZeroFactor,blendSrcAlpha:THREE.ZeroFactor,blendDstAlpha:THREE.OneFactor,vertexColors:true,side:THREE.DoubleSide,roughness:.85});
    m.onBeforeCompile=s=>{fade(s);s.fragmentShader=s.fragmentShader.replace('#include <normal_fragment_begin>','vec3 normal=normalize(vNormal);vec3 nonPerturbedNormal=normal;').replace('#include <emissivemap_fragment>','totalEmissiveRadiance+=diffuseColor.rgb*glow;').replace('#include <common>','#include <common>\nuniform float glow;');s.uniforms.glow=GLOW};
    const w=new THREE.MeshStandardMaterial({color:k?0x3a2a1d:0x4b3b2c,roughness:1});w.onBeforeCompile=fade;const o=new THREE.InstancedMesh(g,m,n),t=new THREE.InstancedMesh(new THREE.CylinderGeometry(k?.05:.12,k?.17:.24,k?7:3.6,7).rotateX(Math.PI/2).translate(0,0,k?3.5:1.8),w,n);
    o.customDepthMaterial=new THREE.MeshDepthMaterial({depthPacking:THREE.RGBADepthPacking,map:tex,alphaTest:.42});for(const x of[o,t]){x.frustumCulled=false;x.castShadow=true}return[o,t]});
  const blot=new THREE.InstancedMesh(new THREE.CircleGeometry(2.6,20),new THREE.ShaderMaterial({transparent:true,depthWrite:false,polygonOffset:true,polygonOffsetFactor:-2,polygonOffsetUnits:-2,vertexShader:'varying vec2 q;void main(){q=position.xy/2.6;vec4 w=modelMatrix*instanceMatrix*vec4(position,1.);gl_Position=projectionMatrix*viewMatrix*w;}',fragmentShader:'varying vec2 q;void main(){float r=length(q);gl_FragColor=vec4(0.,.01,0.,.5*(1.-smoothstep(.1,1.,r)));}'}),n*2);blot.frustumCulled=false;
  let sd=11;const rn=()=>(sd=sd*16807%2147483647)/2147483647,T=[...Array(n)].map((_,i)=>[rn()*tile,rn()*tile,.75+rn()*.8,rn()*6.28,rn()]),group=new THREE.Group();kinds.flat().forEach(o=>group.add(o));group.add(blot);const mm=new THREE.Matrix4(),q=new THREE.Quaternion(),Z=new THREE.Vector3(0,0,1),p=new THREE.Vector3(),s=new THREE.Vector3(),col=new THREE.Color();let cx=1e9,cy=1e9,clr=null;
  group.place=(x,y,clear)=>{if(Math.hypot(x-cx,y-cy)<12&&clear===clr)return;cx=x;cy=y;clr=clear;const c=[0,0];let b=0;for(const t of T){const X=t[0]+Math.round((x-t[0])/tile)*tile,Y=t[1]+Math.round((y-t[1])/tile)*tile;if(Math.hypot(X,Y)<16||river(X,Y)<.024)continue;if(vn(X*.012+3,Y*.012+8)<.36+.3*t[4])continue;if(clear&&Math.hypot(X-x,Y-y)<13)continue;
      const k=vn(X*.006+40,Y*.006)+.25*(t[4]-.5)>.5?1:0,i=c[k]++;q.setFromAxisAngle(Z,t[3]);mm.compose(p.set(X,Y,-.05),q,s.setScalar(t[2]*(k?1.25:1)));kinds[k][0].setMatrixAt(i,mm);kinds[k][1].setMatrixAt(i,mm);kinds[k][0].setColorAt(i,col.setHSL(.24+.05*t[4],.25,.72+.2*rn2(t)));mm.compose(p.set(X,Y,.02),q,s.setScalar(t[2]*(k?.9:1.15)));blot.setMatrixAt(b++,mm)}
    kinds.forEach((K,k)=>K.forEach(o=>{o.count=c[k];o.instanceMatrix.needsUpdate=true;if(o.instanceColor)o.instanceColor.needsUpdate=true}));blot.count=b;blot.instanceMatrix.needsUpdate=true};const rn2=t=>fr(t[3]*7.3);return group}
export function mountains(){
  const A=300,R=26,P=[],C=[],I=[],rid=(x,y)=>{let s=0,a=1,f=1;for(let i=0;i<6;i++){const n=1-Math.abs(2*vn(x*f+i*17,y*f+i*9)-1);s+=a*n*n;a*=.48;f*=2.07}return s/1.9};
  for(let r=0;r<=R;r++)for(let i=0;i<=A;i++){const t=r/R,a=i/A*Math.PI*2,d=2100+t*2700,x=Math.cos(a)*d,y=Math.sin(a)*d,e=Math.sin(Math.min(1,t*1.15)*Math.PI*.62),z=-14+e*(90+780*Math.pow(rid(x*.00062+20,y*.00062+20),2.1)*(.5+.75*vn(Math.cos(a)*1.7+5,Math.sin(a)*1.7+5)));P.push(x,y,z)}
  for(let r=0;r<R;r++)for(let i=0;i<A;i++){const a=r*(A+1)+i;I.push(a,a+A+1,a+1,a+1,a+A+1,a+A+2)}
  const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.Float32BufferAttribute(P,3));g.setIndex(I);g.computeVertexNormals();const u={sun:{value:new THREE.Vector3()},haze:{value:new THREE.Color()},light:{value:new THREE.Color()},zen:{value:new THREE.Color()}};
  const m=new THREE.ShaderMaterial({uniforms:u,fog:false,side:THREE.DoubleSide,vertexShader:'varying vec3 n,p;void main(){n=normal;p=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',fragmentShader:NOISE+`varying vec3 n,p;uniform vec3 sun,haze,light,zen;void main(){vec3 N=normalize(n+.35*vec3(fbm(p.xy*.012)-.5,fbm(p.yx*.012+7.)-.5,0.));if(N.z<0.)N=-N;float f=fbm(p.xy*.004),sl=N.z;vec3 rock=mix(vec3(.13,.12,.115),vec3(.24,.22,.2),f),wood=vec3(.045,.075,.035)*(.7+.7*fbm(p.xy*.03));vec3 c=mix(rock,wood,smoothstep(.62,.80,sl+(.45-f)*.35)*(1.-smoothstep(230.,360.,p.z+f*140.)));c=mix(c,vec3(.8,.84,.9),smoothstep(330.,440.,p.z+f*170.)*smoothstep(.42,.66,sl));
    c*=light*1.05*max(dot(N,sun),0.)+zen*.9+.08;float d=length(p.xy);float k=clamp(.44+(d-2100.)/2700.*.34-p.z*.00042,.15,.96);k=mix(k,1.,1.-smoothstep(-14.,70.,p.z));gl_FragColor=vec4(mix(c,haze,k),1.);
    #include <tonemapping_fragment>
    #include <colorspace_fragment>
    }`});const o=new THREE.Mesh(g,m);o.frustumCulled=false;o.set=T=>{u.sun.value.set(...T.sun).normalize();u.haze.value.set(T.haze);u.light.value.set(T.light).multiplyScalar(T.power*.55);u.zen.value.set(T.zen)};return o}
