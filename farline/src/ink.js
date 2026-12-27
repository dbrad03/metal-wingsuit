// The drawing style: flat ink-and-wash shading, brushed outlines, painted sky and ground, paper.
import * as T from 'three';
export const NOISE=`
float h1(vec3 p){p=fract(p*.3183099+.1);p*=17.;return fract(p.x*p.y*p.z*(p.x+p.y+p.z));}
float n3(vec3 x){vec3 i=floor(x),f=fract(x);f=f*f*(3.-2.*f);return mix(mix(mix(h1(i),h1(i+vec3(1,0,0)),f.x),mix(h1(i+vec3(0,1,0)),h1(i+vec3(1,1,0)),f.x),f.y),mix(mix(h1(i+vec3(0,0,1)),h1(i+vec3(1,0,1)),f.x),mix(h1(i+vec3(0,1,1)),h1(i+vec3(1,1,1)),f.x),f.y),f.z);}
float fbm(vec3 p){float a=.5,s=0.;for(int i=0;i<5;i++){s+=a*n3(p);p=p*2.03+7.1;a*=.5;}return s;}
`;
/** Shared by every material: light direction, time, the glow of the jets, mist. */
export const U={uL:{value:new T.Vector3(-.5,.75,.45).normalize()},uT:{value:0},uJp:{value:new T.Vector3(0,-99,0)},uJi:{value:0},uMist:{value:new T.Color(0xc9c5b8)},uMd:{value:.012},uAsp:{value:16/9},uDark:{value:0}};
export const FACE=`
float el(vec2 p,vec2 r){return length(p/r)-1.;}
float seg(vec2 p,vec2 a,vec2 b,float r0,float r1){vec2 q=p-a,d=b-a;float k=clamp(dot(q,d)/dot(d,d),0.,1.);return length(q-d*k)-mix(r0,r1,k);}
uniform float uOpen,uPup,uMO,uMW,uBrow,uBrowY,uBlush;uniform vec2 uLook;
vec3 face(vec3 base,vec3 shade,vec3 o,float lit){vec3 c=base;vec2 p=o.xy;if(o.z<0.)return c;float s=sign(p.x);vec2 q=vec2(abs(p.x),p.y);
  vec3 ink=vec3(.09,.08,.09);
  vec2 e=q-vec2(.395,-.13);float op=max(uOpen,.02);vec2 er=vec2(.195,.235*op);float d=el(e,er);
  if(d<0.){c=mix(vec3(.95,.93,.88),vec3(.72,.70,.70),smoothstep(.02,.16,e.y+.02*op));vec2 ip=p-vec2(s*.395,-.13)-uLook*vec2(.07,.08);float R=.15*uPup;float id=el(ip,vec2(R,R*1.32));
    if(id<0.)c=mix(vec3(.62,.36,.16),vec3(.20,.10,.07),smoothstep(-.12,.13,ip.y));if(id<0.&&id>-.16)c=ink;if(el(ip,vec2(R*.48,R*.66))<0.)c=ink;
    if(el(ip-vec2(-.055,.075),vec2(.045,.055))<0.||el(ip-vec2(.05,-.09),vec2(.022,.028))<0.)c=vec3(1.);}
  float up=max(0.,e.y/er.y);if(abs(d)<.10+.16*up&&e.y>-er.y*.25)c=ink; if(abs(d)<.05&&e.y<-er.y*.7)c=mix(c,ink,.75);
  if(seg(e,vec2(.17,er.y*.55),vec2(.27,er.y*.75+.03),.035,.006)<0.)c=ink;
  if(op<.12&&abs(e.y+.02-e.x*e.x*1.2)<.022&&abs(e.x)<.21)c=ink;
  float by=.30+uBrowY;if(seg(q,vec2(.20,by-uBrow*.10),vec2(.60,by+uBrow*.08-.03),.036,.012)<0.)c=ink;
  if(seg(p,vec2(.015,-.36),vec2(.045,-.40),.012,.02)<0.)c=shade*.8;
  vec2 m=p-vec2(0.,-.60);if(uMO>.06){vec2 r=vec2(.17*uMW,.17*uMO);float md=el(m,r);if(md<0.){c=vec3(.42,.12,.11);if(m.y<-r.y*.35)c=vec3(.80,.40,.34);if(m.y>r.y*.62)c=vec3(.95,.93,.88);}if(abs(md)<.10)c=ink;}
  else if(abs(m.y-m.x*m.x*(uMW-1.)*2.)<.014&&abs(m.x)<.13)c=ink;
  float bl=el(q-vec2(.55,-.40),vec2(.16,.08));if(bl<0.&&uBlush>0.){c=mix(c,vec3(.80,.36,.28),.35*uBlush);if(fract((p.x*1.2+p.y)*9.)<.22)c=mix(c,vec3(.70,.25,.2),.6*uBlush);}
  return c;}
`;
export const VISOR=`
uniform float uVH,uVC,uVW,uVG;
vec3 visor(vec3 c,vec3 o,out float g){g=0.;if(o.z<0.)return c;vec2 p=o.xy;float mask=length((p-vec2(0.,-.08))/vec2(.86,.44))-1.;if(mask<0.)c=vec3(.025,.03,.04);
  float y=p.y+.08-uVC*(.5*p.x*p.x-.05);float w=uVH*sqrt(max(0.,1.-pow(abs(p.x)/uVW,2.6)));if(abs(y)<w&&mask<-.02){c=mix(vec3(.45,.80,.98),vec3(1.),smoothstep(w,w*.3,abs(y)));g=uVG;}return c;}
`;
const VERT=`attribute vec2 aP;varying vec3 vN,vW,vO;varying vec2 vU;
void main(){vO=position;vU=aP;vec4 w=modelMatrix*vec4(position,1.);vW=w.xyz;vN=normalize(mat3(modelMatrix)*normal);gl_Position=projectionMatrix*viewMatrix*w;}`;
/** kind: 0 cloth or skin, 1 black metal, 2 blade, 3 face, 4 visor head. */
export function ink(col,shade,kind=0,o={}){const face=kind===3,vis=kind===4;
  const u={...U,uC:{value:new T.Color(col)},uS:{value:new T.Color(shade)},uSlot:{value:0},uDis:{value:0},uBand:{value:o.band||0},uBC:{value:new T.Color(o.bandCol||0xb5382a)}};
  if(face)Object.assign(u,{uOpen:{value:1},uPup:{value:1},uMO:{value:0},uMW:{value:1},uBrow:{value:0},uBrowY:{value:0},uBlush:{value:0},uLook:{value:new T.Vector2()}});
  if(vis)Object.assign(u,{uVH:{value:.05},uVC:{value:0},uVW:{value:.62},uVG:{value:1}});
  return new T.ShaderMaterial({side:o.puff?T.FrontSide:T.DoubleSide,transparent:!!o.puff,depthWrite:!o.puff,uniforms:u,vertexShader:VERT,fragmentShader:`varying vec3 vN,vW,vO;varying vec2 vU;uniform vec3 uL,uC,uS,uJp,uMist,uBC;uniform float uT,uJi,uMd,uSlot,uBand,uDark,uDis;${NOISE}${face?FACE:''}${vis?VISOR:''}
  void main(){vec3 N=normalize(vN),Vd=normalize(cameraPosition-vW);${o.puff?'float pn=n3(vW*3.2+uT*.4)*.6+n3(vW*11.)*.4,pa=smoothstep(.10,.75,abs(dot(N,Vd))-.55*(1.-pn)*(.6+uDis))*(1.-uDis)*.62;if(pa<.01)discard;':''}if(!gl_FrontFacing)N=-N;float br=n3(vO*${(o.k||16).toFixed(1)})-.5,brf=n3(vec3(vO.xy*60.,vO.z*14.))-.5;
    float d=dot(N,uL)+br*.22+brf*${face?'.03':'.10'};vec3 c=uC;float gl=0.;
    ${face?'c=face(uC,uS,vO,d);':''}${vis?'c=visor(uC,vO,gl);':''}
    if(uBand>0.&&abs(vU.y-uBand)<.035)c=uBC;
    vec3 sh=c*(uS/max(uC,vec3(.02)));c=mix(sh,c,smoothstep(.02,.07,d));c=mix(c,sh*.72,smoothstep(-.42,-.50,d));
    float rim=1.-max(0.,dot(N,Vd));
    ${kind===1||kind===2||vis?`vec3 R=reflect(-Vd,N);float sky=smoothstep(.30,.36,R.y+br*.35+brf*.18);c=mix(c,vec3(.20,.225,.25),sky*.75*(1.-gl));float hi=dot(normalize(uL+Vd),N)+br*${kind===2?'.015':'.05'};c=mix(c,vec3(.80,.82,.80),smoothstep(.962,.968,hi)*(1.-gl));c=mix(c,vec3(.44,.47,.49),smoothstep(.72,.78,rim+br*.12)*step(-.1,N.y)*.75*(1.-gl));`:`c=mix(c,c*1.12+.03,smoothstep(.80,.86,rim)*step(.0,d));`}
    ${kind===2?`float a=abs(vU.y-.30);float rb=fract(vU.x*11.+vU.y*1.4);c=mix(c,vec3(.03),smoothstep(.02,.008,a)*.8);c=mix(c,vec3(.03),step(rb,.05)*step(.30,vU.y)*.8);float sl=step(.10,vU.x)*step(vU.x,.80)*smoothstep(.05,.02,abs(vU.y-.90));c=mix(c,vec3(.05,.07,.09),sl);c=mix(c,mix(vec3(.45,.78,1.),vec3(1.),.6),sl*uSlot);gl=max(gl,sl*uSlot);`:''}
    // brushed hatching in the shadow side
    float ht=${o.puff?'-1.;//':''}sin((gl_FragCoord.x+gl_FragCoord.y)*.62+br*7.);
    c*=1.-.13*step(.55,ht)*step(d,.0)*(1.-gl);
    vec3 J=uJp-vW;float jl=length(J),ja=uJi/(1.+jl*jl*.35);float jd=dot(N,J/jl)+br*.3;c+=vec3(.20,.38,.55)*smoothstep(.05,.10,jd)*min(ja,.8)*(1.-gl)*(.35+.65*smoothstep(.5,.55,ja+br*.2));
    float dist=length(cameraPosition-vW);c=mix(c,uMist,(1.-exp(-dist*uMd))*(1.-gl*.7));${o.puff?'gl_FragColor=vec4(mix(uC,uS,.6*smoothstep(.1,-.5,N.y+br)),pa);':'gl_FragColor=vec4(c,1.);'}}`})}
/** Brush line round a shape: the shape again, inside out, pushed out by an uneven width. */
export const LINE=(w=1,col=0x141214)=>new T.ShaderMaterial({side:T.BackSide,uniforms:{...U,uW:{value:.0034*w},uC:{value:new T.Color(col)}},vertexShader:`attribute vec3 aO;varying vec3 vW;uniform float uW,uAsp;${NOISE}
  void main(){vec4 w=modelMatrix*vec4(position,1.);vW=w.xyz;vec4 c=projectionMatrix*viewMatrix*w;vec3 n=mat3(projectionMatrix[0].xyz,projectionMatrix[1].xyz,projectionMatrix[2].xyz)*(mat3(viewMatrix)*(mat3(modelMatrix)*aO));vec2 d=n.xy*vec2(uAsp,1.);d/=length(d)+1e-4;float t=.35+1.35*n3(position*9.);c.xy+=d*vec2(1./uAsp,1.)*uW*2.*t*c.w*min(1.,sqrt(5./max(c.w,.5)))*min(length(aO),1.);c.z+=.0004*c.w;gl_Position=c;}`,
  fragmentShader:`varying vec3 vW;uniform vec3 uC,uMist;uniform float uMd;void main(){float d=length(cameraPosition-vW);gl_FragColor=vec4(mix(uC,uMist,1.-exp(-d*uMd)),1.);}`});
/** Hot gas: brush-stroke streaks, white at the slot and blue as it thins. */
export const GAS=()=>new T.ShaderMaterial({transparent:true,depthWrite:false,side:T.DoubleSide,uniforms:{...U,uP:{value:1},uK:{value:Math.random()*9}},vertexShader:`attribute vec2 aP;varying vec2 q;void main(){q=aP;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}`,
  fragmentShader:`varying vec2 q;uniform float uT,uP,uK;${NOISE}void main(){float k=1.-q.y;float s=n3(vec3(q.x*13.+uK,q.y*1.6-uT*9.,uK)),f=n3(vec3(q.x*46.,q.y*3.-uT*15.,uK+3.));float e=smoothstep(0.,.05,q.x)*smoothstep(1.,.95,q.x);float a=k*1.25-.62*s-.25*f+.12;a*=e;float m=smoothstep(.10,.16,a);vec3 c=mix(vec3(.16,.44,.78),vec3(.55,.82,.98),smoothstep(.22,.28,a));c=mix(c,vec3(1.),smoothstep(.46,.52,a));gl_FragColor=vec4(c,m*uP*(.45+.55*smoothstep(.1,.4,a)));}`});
/** Sky with layered ink mountains fading into mist, all in one dome. */
export function dome(){const m=new T.Mesh(new T.SphereGeometry(400,48,32),new T.ShaderMaterial({side:T.BackSide,depthWrite:false,uniforms:{...U,uWind:{value:0}},vertexShader:'varying vec3 d;void main(){d=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',fragmentShader:`varying vec3 d;uniform float uT,uDark;uniform vec3 uMist;${NOISE}
  void main(){vec3 r=normalize(d);float y=r.y;vec2 a=normalize(r.xz);vec3 paper=vec3(.86,.835,.765);float cl=fbm(vec3(r.xz/(abs(y)+.22)*1.5+uT*.03,1.)),c2=fbm(vec3(r.xz/(abs(y)+.22)*5.+uT*.05,4.));
    vec3 c=mix(uMist,paper,smoothstep(.0,.5,y));float w=smoothstep(.40,.72,cl*.8+c2*.3)*smoothstep(.02,.35,y);c=mix(c,vec3(.36,.37,.39),w*.72);c=mix(c,vec3(.22,.225,.25),smoothstep(.62,.80,cl*.75+c2*.35)*smoothstep(.1,.5,y)*.7);
    for(int i=0;i<4;i++){float f=float(i);float h=.30-.062*f+(fbm(vec3(a*(2.2+f*1.5),f*9.))-.5)*(.52-.09*f)+(fbm(vec3(a*(16.+f*9.),f*3.))-.5)*.05;float t=h-y;float dry=n3(vec3(a*90.,y*260.));
      float inkd=smoothstep(.0,.004,t)*exp(-max(t,0.)*(13.-f*1.2));inkd*=.75+.5*fbm(vec3(a*40.,y*30.));inkd*=1.-.35*step(.72,dry)*smoothstep(.0,.05,t);c=mix(c,mix(vec3(.52,.55,.57),vec3(.15,.16,.18),f/3.),clamp(inkd,0.,1.)*(.62+.10*f));c=mix(c,uMist,smoothstep(.0,.004,t)*smoothstep(.05,.24,t)*.55);}
    c=mix(c,uMist,smoothstep(.035,-.01,y));gl_FragColor=vec4(c*(1.-uDark*.55),1.);}`}));m.renderOrder=-9;m.frustumCulled=false;return m}
export function ground(){const g=new T.CircleGeometry(380,64).rotateX(-Math.PI/2);return new T.Mesh(g,new T.ShaderMaterial({uniforms:{...U},vertexShader:'varying vec3 w;void main(){vec4 q=modelMatrix*vec4(position,1.);w=q.xyz;gl_Position=projectionMatrix*viewMatrix*q;}',fragmentShader:`varying vec3 w;uniform vec3 uMist,uJp;uniform float uMd,uT,uJi,uDark;${NOISE}
  void main(){float d=length(cameraPosition-w);vec3 c=vec3(.70,.675,.60);float b=fbm(vec3(w.xz*.16,2.)),s=fbm(vec3(w.x*.5,w.z*3.2,5.)),q=n3(vec3(w.xz*vec2(3.,15.),1.));c=mix(c,vec3(.33,.33,.31),smoothstep(.46,.62,b)*.62);c=mix(c,vec3(.24,.24,.24),smoothstep(.56,.66,s*.8+q*.2)*.5*exp(-d*.03));
    float r=length(w.xz-vec2(0.,-9.)),an=atan(w.z+9.,w.x);float wd=.42+.26*sin(an*.5+.8)+.2*(n3(vec3(an*3.,1.,1.))-.5);float dry=n3(vec3(an*7.,r*26.,2.));float en=smoothstep(wd,wd-.06,abs(r-6.4))*step(.25+.35*smoothstep(1.6,3.1,an),dry+.2)*step(-3.02,an);c=mix(c,vec3(.13,.125,.13),en*.88);
    float jl=length(uJp-w);c+=vec3(.25,.48,.66)*uJi/(1.+jl*jl*.5)*step(.35,n3(vec3(w.xz*4.,uT*6.))+.3);
    gl_FragColor=vec4(mix(c*(1.-uDark*.45),uMist*(1.-uDark*.55),1.-exp(-d*uMd*1.5)),1.);}`}))}
/** Last pass: paper, wobbling edges, speed lines, ink-only impact frames. */
export const POST={uTex:{value:null},uT:{value:0},uImp:{value:0},uSpd:{value:0},uSC:{value:new T.Vector2(.5,.5)},uAsp:{value:16/9},uFade:{value:0},uWhite:{value:0}};
export const postMat=()=>new T.ShaderMaterial({depthTest:false,depthWrite:false,uniforms:POST,vertexShader:'varying vec2 u;void main(){u=uv;gl_Position=vec4(position.xy,0.,1.);}',fragmentShader:`varying vec2 u;uniform sampler2D uTex;uniform float uT,uImp,uSpd,uAsp,uFade,uWhite;uniform vec2 uSC;${NOISE}
  void main(){float st=floor(uT*8.);vec2 a=vec2(u.x*uAsp,u.y);vec2 w=vec2(n3(vec3(a*22.,st)),n3(vec3(a*22.,st+40.)))-.5;vec3 c=texture2D(uTex,u+w*.0016).rgb;
    float g=n3(vec3(a*520.,1.))*.5+n3(vec3(a*190.,4.))*.5,f=fbm(vec3(a*vec2(9.,3.),2.));c*=1.0+.09*g;c=mix(c,c*vec3(1.02,.99,.93),.8);c*=1.-.10*smoothstep(.45,.75,f);
    vec2 v=a-uSC*vec2(uAsp,1.);float an=atan(v.y,v.x),r=length(v),fr=floor(uT*16.);float l=n3(vec3(an*46.,fr,1.))*.6+n3(vec3(an*130.,fr,7.))*.4;float sl=smoothstep(.60,.66,l+(r-.62)*.22)*smoothstep(.26,.75,r);c=mix(c,vec3(.10,.10,.11),sl*uSpd*.85);
    if(uImp>0.){float lm=dot(c,vec3(.3,.6,.1))+(g-.5)*.12;vec3 k=uImp>1.5?mix(vec3(.93,.91,.85),vec3(.05),step(.40,lm)):mix(vec3(.05),vec3(.93,.91,.85),step(.40,lm));if(c.r>c.g*1.9&&c.r>.3)k=vec3(.75,.16,.10);c=k;}
    c*=1.-.24*pow(length((u-.5)*vec2(1.,.9)),2.4)*2.;c=mix(c,vec3(.90,.875,.81)*(.95+.07*g),uWhite);c=mix(c,vec3(.05,.048,.05),uFade);gl_FragColor=vec4(c,1.);}`});
