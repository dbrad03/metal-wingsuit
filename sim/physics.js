// Wingsuit flight physics. Plain JS, used by the page and by sim/test.js.
// Body axes, metres, about the centre of mass: x to the figure's left, y aft (toward the feet), z up (its back).
// World axes: X, Y, Z up, so an unrotated body flies level toward -Y.
(function (root) {
'use strict';
const RAD = Math.PI/180, G = 9.81, RHO = 1.225;
const add=(a,b)=>[a[0]+b[0],a[1]+b[1],a[2]+b[2]], sub=(a,b)=>[a[0]-b[0],a[1]-b[1],a[2]-b[2]], mul=(a,k)=>[a[0]*k,a[1]*k,a[2]*k];
const dot=(a,b)=>a[0]*b[0]+a[1]*b[1]+a[2]*b[2], cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
const clamp=(x,a,b)=>x<a?a:x>b?b:x, norm=a=>Math.hypot(a[0],a[1],a[2]);
const rot=(v,k,a)=>{const c=Math.cos(a),s=Math.sin(a),d=dot(k,v)*(1-c),x=cross(k,v);return[v[0]*c+x[0]*s+k[0]*d,v[1]*c+x[1]*s+k[1]*d,v[2]*c+x[2]*s+k[2]*d]};
const qmul=(a,b)=>[a[0]*b[0]-a[1]*b[1]-a[2]*b[2]-a[3]*b[3],a[0]*b[1]+a[1]*b[0]+a[2]*b[3]-a[3]*b[2],a[0]*b[2]-a[1]*b[3]+a[2]*b[0]+a[3]*b[1],a[0]*b[3]+a[1]*b[2]-a[2]*b[1]+a[3]*b[0]];
const qrot=(q,v)=>{const u=[q[1],q[2],q[3]],t=mul(cross(u,v),2);return add(add(v,mul(t,q[0])),cross(u,t))}, qinv=q=>[q[0],-q[1],-q[2],-q[3]];
const qaxis=(k,a)=>{const s=Math.sin(a/2);return[Math.cos(a/2),k[0]*s,k[1]*s,k[2]*s]};
function inv3(m){const[a,b,c]=m[0],[d,e,f]=m[1],[g,h,i]=m[2],D=a*(e*i-f*h)-b*(d*i-f*g)+c*(d*h-e*g);return[[(e*i-f*h)/D,(c*h-b*i)/D,(b*f-c*e)/D],[(f*g-d*i)/D,(a*i-c*g)/D,(c*d-a*f)/D],[(d*h-e*g)/D,(b*g-a*h)/D,(a*e-b*d)/D]]}
const mv=(m,v)=>[dot(m[0],v),dot(m[1],v),dot(m[2],v)];

/** Build an aircraft from cad/out/sim.json. opt: fanScale, solar, extraMass (kg). Fans 8 and 18 are the swivelling nozzles at the feet. */
/** Engine choices being compared, as changes from the CAD, which has twenty 50 mm fans. Weights and thrusts are estimates, not catalogue parts.
 *  small: the earlier 40 mm fans at the same jet speed, so 0.64 times the thrust. jets: 40 mm fans plus two 70 mm ducted fans hidden in the back pack, for take-off and landing,
 *  with 15% lost in their ducts and nozzles aimed through the centre of mass. Weight is assumed to be rebalanced. */
/*  fan80, fan90: one bigger fan in place of each pair on blades 1-4, the outer blade and feet keep 50 mm. Same total thrust from a larger outlet, so slower air: less power and less noise.
 *  Each bigger fan is modelled as its two slots moved to their midpoint, each with half its outlet. Unit weights are guesses for a fan with a motor sized for 1.25 kgf, drag from frontal area.
 *  They do not fit the CAD as drawn: the spars and the next blade are in the way.
 *  hybrid: the 50 mm fans as built, plus a small engine and alternator that make 1.2 kW from fuel, enough for cruise, so the batteries are kept for take-off, hover and landing
 *  and are topped up in cruise. Assumed: 1.5 kg for engine, alternator, muffler and tank, 15% of the fuel's energy made into electricity, 0.5 kg of fuel; one of the four batteries out,
 *  and a 0.2 kg hollow body shell in place of the 0.9 kg figure. Weight assumed rebalanced. Drag: its cooling air and exhaust. Fuel burnt off is not taken off the weight.
 *  slots: imagined, not a known device. A thin flat slot jet under each blade (drawn in the CAD, cad/wingsuit.py slot()) and the two foot nozzles, all fed with hot gas
 *  from a fuel-burning gas generator in the pack. Each blade's slot segments act as its two fan channels, with the thrust of a 50 mm fan each, from the slot's own exit area.
 *  Assumed: gas leaves at about 1000 K (density 0.35 kg/m3), 25% of the fuel's energy becomes jet power (small model turbines manage about 10%), 0.35 kg of fuel at 43 MJ/kg.
 *  Weight, in slotParts(): 18 wing fans, the foot fans' motors, 4 speed controller boards, 3 of 4 batteries and some wiring out; slot ducts in titanium from the CAD,
 *  a 0.45 kg gas generator, the fuel and valves in, all high in the back pack with the last battery, which keeps the slots' higher thrust line near the centre of mass.
 *  The fuel burnt off is not taken off the weight. Drag: the hanging fans are gone. */
const ENGINES={big:{name:'20 fans, 50 mm'},fan80:{name:'8 fans of 80 mm + 4 of 50 mm',mass:.32,cda:.0018,big:80},fan90:{name:'8 fans of 90 mm + 4 of 50 mm',mass:.8,cda:.0039,big:90},small:{name:'20 fans, 40 mm',mass:-.76,scale:.64,cda:-.0026},jets:{name:'40 mm fans + 2 hidden lift jets',mass:-.11,scale:.64,cda:-.0026,lift:{T:2*1.36*9.81,Ae:2*.0032}},
  hybrid:{name:'Hybrid: 50 mm fans + fuel generator, light body',mass:1.5+.5-.3-.7,cda:.002,packs:3,gen:{W:1200,eff:.15,fuel:.5}},
  slots:{name:'Imagined: hot slot jets under the blades',cda:-.0058,slot:true,rhoJ:.35,eta:.25,fuel:.35}};
/** Parts taken out and put in for the slot jets: [kg, from, to] in CAD mm, from or to null. Returns the change in mass and the new centre of mass (mm). */
function slotParts(D){const P=[];D.blades.forEach((b,r)=>b.fans.forEach((p,j)=>{if(r<4||j)P.push([.15,p,null])}));   // both wings' fans
  const bat=(y)=>[0,-55+y,-118],q=D.slots,c=q.blades.flatMap((b,r)=>r===4?[b[1]]:b),w=c.reduce((a,x)=>a+x.ae,0),at=[0,1,2].map(i=>c.reduce((a,x)=>a+x.ae*x.p[i],0)/w);
  P.push([.09,D.boots.p,null],[.6,bat(38),null],[.3,bat(129),null],[.3,bat(129),[0,60,-30]],[.36,[0,80,-69.5],null],[.1,[0,100,-20],null],[q.g/1e3,null,at],[.9,null,[0,56,-10]]);
  let M=D.mass,c0=D.cg.map(v=>v*D.mass);for(const[g,a,b]of P){if(a){M-=g;c0=c0.map((v,i)=>v-g*a[i])}if(b){M+=g;c0=c0.map((v,i)=>v+g*b[i])}}return{dm:M-D.mass,cg:c0.map(v=>v/M)}}
function aircraft(D, opt={}) {
  const E=ENGINES[opt.engine]||ENGINES.big;if(E.slot){const b=slotParts(D);if(opt.sheet)opt={...opt,sheet:{...opt.sheet,total:opt.sheet.total+b.dm}};D={...D,mass:D.mass+b.dm,cg:b.cg}}   // a sheet total is for the fan aircraft
  if(E.mass)opt={...opt,extraMass:(opt.extraMass||0)+E.mass};
  const solarArea = opt.solar ? .75*D.area : 0, solarMass = solarArea*.5;         // thin laminated cells, 0.5 kg/m2
  const sh=opt.sheet,dS=sh?sh.total-D.mass:0,mass = D.mass+solarMass+(opt.extraMass||0)+dS, k = mass/D.mass, cg = D.cg.map((v,i)=>v/1e3+(sh&&i?dS*(sh.at[i]-v/1e3)/(D.mass+dS):0)), m3 = p=>sub(p.slice(0,3).map(v=>v/1e3), cg);
  const I = D.inertia.map(r=>r.map(v=>v*k)), blades=[], strips=[];
  for (const s of [1,-1]) {
    D.blades.forEach((b,r)=>{const f=v=>[v[0]*s,v[1],v[2]];
      blades.push({side:s, r, h:f(m3(b.hinge)), a:[b.axis[0],b.axis[1]*s,b.axis[2]*s], fans:b.fans.map((p,j)=>({p:sub(f(m3(p)),f(m3(b.hinge))), gap:b.gaps[j]/1e3}))})});
    const L=D.strips, n=5, step=L.length/n;                                         // five spanwise strips a side
    for (let i=0;i<n;i++) {const g=L.slice(Math.round(i*step),Math.round((i+1)*step)); let S=0,P=[0,0,0],c=0;
      for (const q of g){S+=q[4];c+=q[3]*q[4];P=add(P,mul([q[0],q[1]+q[3]/4,q[2]],q[4]))} c/=S;P=mul(P,1/S);
      const a=g[0].length>5?g.reduce((v,q)=>v+q[5],0):0;if(a)P[1]=g.reduce((v,q)=>v+q[5]*q[6],0)/a;   // from the vortex lattice: where the lift sits, and how strong
      strips.push({side:s,S,a,c:c/1e3,p:(v=>[v[0]*s,v[1],v[2]])(m3(P))});}
  }
  if(E.slot)for(const b of blades)b.fans.forEach((f,j)=>{if(b.r===4&&j===0)return;const c=D.slots.blades[b.r][j],m=v=>[v[0]*b.side,v[1],v[2]];Object.assign(f,{p:sub(m(m3(c.p)),m(m3(D.blades[b.r].hinge))),gap:c.gap/1e3,ae:c.ae,jet:c.jet})});
  if(E.big)for(const b of blades)if(b.r<4){const m=mul(add(b.fans[0].p,b.fans[1].p),.5),g=(b.fans[0].gap+b.fans[1].gap)/2;for(const f of b.fans){f.p=m;f.gap=g}}
  const sw=Math.atan2(strips[4].p[1]-strips[0].p[1],strips[4].p[0]-strips[0].p[0]), AR=D.span**2/D.area, dr=D.droop*RAD;
  const slope=2*Math.PI*AR/(2+Math.sqrt(AR*AR*(1+Math.tan(sw)**2)+4));              // finite swept wing lift slope
  for (const t of strips){t.K=t.a?t.a/t.S/Math.cos(sw):slope/Math.cos(sw)**2;t.n=[Math.sin(dr)*t.side,0,Math.cos(dr)];const e=[Math.cos(sw)*Math.cos(dr)*t.side,Math.sin(sw),-Math.sin(dr)*Math.cos(sw)];
    t.f=cross(e,t.n);if(t.f[1]>0)t.f=mul(t.f,-1);}                                  // chordwise unit vector, forward
  return {D,mass,I,Iinv:inv3(I),blades,strips,liftK:1,k:1/(Math.PI*AR*.75)/Math.cos(sw)**2,AR,sweep:sw,
    boots:{p:m3(D.boots.p),max:D.boots.max*RAD,wake:D.boots.wake}, boost:0, dead:new Array(20).fill(false), chute:D.chute&&{p:m3(D.chute.p),cds:D.chute.cds},
    pace:Math.sqrt(mass/D.area/12.34), Tmax:D.thrust*(opt.fanScale||1)*(E.scale||1), Ae:D.duct_area*(E.scale||1), eta:E.eta||.42, cda:D.cda+(E.cda||0), lift:E.lift&&{T:E.lift.T*(opt.fanScale||1),Ae:E.lift.Ae}, big:E.big||0, slot:!!E.slot, rhoJ:E.rhoJ, area:D.area, battery:E.fuel?E.fuel*43e6:D.battery_wh*3600*(E.packs||4)/4, gen:E.gen&&{W:E.gen.W,J:E.gen.fuel*43e6*E.gen.eff}, solarArea, solarW:solarArea*1000*.22*.77, jetLoss:.12, jet:D.jet||[.0255,.0195]};
}

/** The aircraft as built, where it differs from the one the autopilot was tuned for. e: fan, lift, drag (1 = as designed), mass (extra kg), cg (shift in m, [x,y,z]). */
function builtWrong(D,opt,e){const B=aircraft(D,{...opt,fanScale:(opt.fanScale||1)*(e.fan||1),extraMass:(opt.extraMass||0)+(e.mass||0)}),d=e.cg||[0,0,0],mv=v=>sub(v,d);
  for(const b of B.blades)b.h=mv(b.h);for(const t of B.strips)t.p=mv(t.p);B.boots.p=mv(B.boots.p);B.liftK=e.lift||1;B.cda*=e.drag||1;return B}

/** Half of one bigger fan: the same thrust as a 50 mm fan from half the bigger outlet, its jet deeper and wider. */
function bigSlot(A){const k=A.big/50;return A._big&&A._big.T===A.Tmax?A._big:(A._big={Tmax:A.Tmax,T:A.Tmax,Ae:A.Ae*k*k/2,eta:A.eta,jet:[A.jet[0]*k,A.jet[1]*k]})}

/** One channel of a slot jet: the fan's thrust from the slot's own exit, hot gas. */
function slotS(A,f){return f._s&&f._s.Tmax===A.Tmax?f._s:(f._s={Tmax:A.Tmax,Ae:f.ae,eta:A.eta,rhoJ:A.rhoJ,jet:f.jet})}

/** One fan: command u 0..1, air speed along its axis. Returns thrust N and power W (electrical, or fuel for the slot jets). */
function fan(A,u,V){const r=A.rhoJ||RHO,Ve0=Math.sqrt(A.Tmax/(r*A.Ae))*u, v=Math.max(V,0), Ve=Ve0+.35*v; if(Ve<=v) return [0,0];
  const m=r*A.Ae*Ve; return [m*(Ve-V), .5*m*(Ve*Ve-v*v)/A.eta];}

/** Total body-frame force, moment and power. c: fans u[20], main blade angle per side dm[2], rear blade angle dr[2] (rad). */
function forces(A,vb,w,c,out) {
  let F=[0,0,0],M=[0,0,0],P=0; const fT=out&&out.fanT;
  for (let bi=0;bi<10;bi++){const b=A.blades[bi],sd=bi<5?0:1,d=b.r===4?c.dr[sd]:c.dm[sd];
    const dir=rot([0,-1,0],b.a,d);
    for (let j=0;j<2;j++){const f=b.fans[j],p=add(b.h,rot(f.p,b.a,d)),va=add(vb,cross(w,p));
      if(b.r===4&&j===0){const pb=[A.boots.p[0]*b.side,A.boots.p[1],A.boots.p[2]],a=(Array.isArray(c.bt)?c.bt[b.side>0?0:1]:c.bt)||0,db=[0,-Math.cos(a),-Math.sin(a)],[T0,W]=fan(A,A.dead[bi*2]?0:c.u[bi*2],dot(add(vb,cross(w,pb)),db)),T=T0*A.boots.wake,q=mul(db,T);   // the legs sit in front of the inlets
        F=add(F,q);M=add(M,cross(pb,q));P+=W;if(fT)fT[bi*2]=T;continue}
      const S=A.slot?slotS(A,f):A.big&&b.r<4?bigSlot(A):A;let [T,W]=fan(S,A.dead[bi*2+j]?0:c.u[bi*2+j],dot(va,dir));
      if(b.r<4){const z=(-f.gap*Math.sin(d)+S.jet[0])/S.jet[1];if(Math.abs(z)<1&&d>.02)T*=1-A.jetLoss*Math.sqrt(1-z*z)}   // next blade's nose sits in the jet
      const q=mul(dir,T);F=add(F,q);M=add(M,cross(p,q));P+=W;if(fT)fT[bi*2+j]=T;}}
  if(A.lift){let u=0;for(let i=0;i<20;i++)u+=c.u[i]/20;u*=1-smooth(norm(vb),12,17);const[T,W]=fan({Tmax:A.lift.T,Ae:A.lift.Ae,eta:A.eta},u,-vb[1]);F[1]-=T;P+=W;if(out)out.liftT=T}   // off once the wings carry it
  let aMax=0;const N=[0,0];
  for (const t of A.strips){const sd=t.side>0?0:1,va=add(vb,cross(w,t.p)),u=dot(va,t.f),wn=-dot(va,t.n),Vn2=u*u+wn*wn;if(Vn2<1e-4)continue;
    const dm=c.dm[sd]-(c.tw?c.tw[sd]:0),df=c.dm[sd]-c.dr[sd];                                               // df > 0: rear blade acts as a lowered flap
    const al=Math.atan2(wn,u),ar=al-dm,st=(14-.25*df/RAD)*RAD,q=.5*RHO*Vn2*t.S;
    const s=1/(1+Math.exp(-(Math.abs(ar)-st)/(1.7*RAD)));                            // 0 attached, 1 stalled
    const eff=.55*(Math.abs(df)>.3?.3+.4*(Math.abs(df)-.3):Math.abs(df))*Math.sign(df);
    const CL=t.K*A.liftK*(ar+eff)*(1-s),CDi=A.k*CL*CL,CNm=1.85*Math.sin(ar)*s,CNf=.2*1.85*(Math.sin(ar+df)-Math.sin(ar))*s;
    const Vn=Math.sqrt(Vn2),dv=mul(add(mul(t.f,-u),mul(t.n,wn)),1/Vn),lv=add(mul(t.f,wn/Vn),mul(t.n,u/Vn));       // drag and lift directions
    const nb=add(mul(t.n,Math.cos(dm)),mul(t.f,Math.sin(dm)));                  // normal of the tilted blades
    let f=add(mul(lv,q*CL),mul(dv,q*(CDi+.02*Math.abs(df)+(dm>.02?.012:0))));       // open gaps and flap cost a little drag
    f=add(f,mul(nb,q*(CNm+CNf)));
    const cp=[t.p[0],t.p[1]+t.c*s*(.25-.175*(1-2*Math.min(Math.abs(ar),Math.PI/2)/Math.PI)),t.p[2]];   // stalled plate: centre of pressure moves back, to mid-chord when square on
    N[sd]+=dot(f,t.n);F=add(F,f);M=add(M,cross(cp,f));M[0]+=q*t.c*.64*eff/.55*(1-s);                    // flap pitching moment, nose down
    aMax=Math.max(aMax,s);}
  const V=norm(vb);if(V>.01){                                                        // drag of everything else
    const e=mul(vb,-.5*RHO*V),k=[.055,A.cda,.05],f=[e[0]*k[0],e[1]*k[1],e[2]*k[2]];F=add(F,f);
    M=add(M,cross([0,.07,-.01],[f[0],0,f[2]]));}
  M=add(M,[-w[0]*.02,-w[1]*.02,-w[2]*.02]);
  if(out){out.stall=aMax;out.N=N} return {F,M,P};
}

/** Fan commands from one average setting and a fore-aft bias (-1..1, + means more thrust toward the feet). */
function fanMix(A,u,b,o){o=o||new Array(20);if(!A.fy){const y=[];for(const B of A.blades)for(const f of B.fans)y.push(B.h[1]+f.p[1]);const m=y.reduce((a,c)=>a+c)/20,k=Math.max(...y.map(v=>Math.abs(v-m)));A.fy=y.map(v=>(v-m)/k)}
  for(let i=0;i<20;i++)o[i]=clamp(u*(1+b*A.fy[i]),0,1);o[8]=o[18]=Math.max(u,A.boost);return o}

/** The bending wing: a set of natural shapes from fem/wing.py, each a small spring and weight, shaken by air, fans and manoeuvres. One set a side. */
class Flex{
  constructor(F){this.F=F;this.m=F.om.length;this.reset()}
  reset(){this.q=[0,1].map(()=>new Float64Array(this.m));this.d=[0,1].map(()=>new Float64Array(this.m));this.tw=[0,0];this.tip=[0,0];this.rest=[0,0];this.wild=0}
  step(dt,A,vb,r,N,T){const F=this.F,m=this.m,n=8,h=dt/n,V=norm(vb),u=-vb[1],q=u>2?.5*RHO*u*u:0,nz=r.F[2]/A.mass/G,ny=-r.F[1]/A.mass/G,L=F.lift0/2;
    for(let s=0;s<2;s++){const x=this.q[s],d=this.d[s],f=new Float64Array(m),Na=(N[s]-q*L*this.tw[s])/L;
      for(let i=0;i<m;i++){f[i]=F.a0[i]*Na+F.gz[i]*nz+F.gy[i]*ny;for(let b=0;b<5;b++)f[i]+=F.th[b][i]*(b<4?(T[s*10+b*2]+T[s*10+b*2+1])/2:T[s*10+9])/3.924}
      for(let k=0;k<n;k++){const g=new Float64Array(m);if(q)for(let i=0;i<m;i++){let v=0;for(let j=0;j<m;j++)v+=F.Aq[i][j]*x[j]*q+F.Ad[i][j]*d[j]*q/u;g[i]=v}
        for(let i=0;i<m;i++){const w=F.om[i],z=.015*w,wd=w*Math.sqrt(1-.015*.015),e=(f[i]+g[i])/(w*w),a=x[i]-e,b=(d[i]+z*a)/wd,E=Math.exp(-z*h),c=Math.cos(wd*h),S=Math.sin(wd*h);x[i]=e+E*(a*c+b*S);d[i]=E*((b*wd-z*a)*c-(a*wd+z*b)*S)}}
      let t=0,tip=0;for(let i=0;i<m;i++){t+=F.liftq[i]*x[i];tip+=F.probe[i]*x[i]}this.tw[s]=clamp(t/F.lift0,-.3,.3);this.tip[s]=tip;this.rest[s]+=(tip-this.rest[s])*dt/.4;
      const w=Math.abs(tip-this.rest[s]);this.wild=Math.max(this.wild*(1-dt/.5),w)}}
}

/** Steady level flight at speed V with given blade angles and fan bias. th = nose-up pitch (0 flat, 90 deg upright). */
function trim(A,V,dm,dr,b=0,g=[10,.4]) {
  let th=g[0]*RAD,u=g[1]; const W=A.mass*G, c={u:new Array(20).fill(0),dm:[dm,dm],dr:[dr,dr]};
  const e=(th,u)=>{fanMix(A,u,b,c.u);const C=Math.cos(th),S=Math.sin(th),r=forces(A,[0,-V*C,-V*S],[0,0,0],c);
    return [(-r.F[1]*C-r.F[2]*S)/W,(r.F[2]*C-r.F[1]*S)/W-1,r]};                    // forward and upward force balance
  for(let i=0;i<30;i++){const a=e(th,u);if(Math.abs(a[0])+Math.abs(a[1])<1e-4)return{ok:u*(1+Math.abs(b))<=1.02,th,u,P:a[2].P,M:a[2].M[0]};
    const p=e(th+1e-4,u),q=e(th,u+1e-4),J=[(p[0]-a[0])/1e-4,(q[0]-a[0])/1e-4,(p[1]-a[1])/1e-4,(q[1]-a[1])/1e-4],D=J[0]*J[3]-J[1]*J[2];if(Math.abs(D)<1e-9)break;
    th+=clamp(-(J[3]*a[0]-J[1]*a[1])/D,-.15,.15);u=clamp(u-clamp((-J[2]*a[0]+J[0]*a[1])/D,-.15,.15),.02,1.3);if(th<-.5||th>2.4)break}
  return{ok:false};
}
/** Cheapest balanced level flight at V. o: flap=false keeps the rear blade level with the rest or higher. Angles in degrees. */
function best(A,V,o={}) {
  const st=o.step||2.5,mr=o.maxRear||30;let B=null,low=1e9;
  for(let m=o.main??0;m<=(o.main??30);m+=st)for(const g of [[8,.4],[45,.7],[85,.8]]){let a=null;
    for(let r=o.flap===false?m:0;r<=mr;r+=st){const t=trim(A,V,m*RAD,r*RAD,0,g);if(!t.ok){a=null;continue}t.r=r;low=Math.min(low,t.M);
      if(a&&a.M*t.M<=0&&Math.abs(a.th-t.th)<.2){const k=a.M/(a.M-t.M),P=a.P+(t.P-a.P)*k;if(!B||P<B.P)B={V,P,th:(a.th+(t.th-a.th)*k)/RAD,u:a.u+(t.u-a.u)*k,main:m,rear:a.r+st*k}}
      a=t}}
  return B||{V,fail:true,low};
}
const smooth=(x,a,b)=>{x=clamp((x-a)/(b-a),0,1);return x*x*(3-2*x)};
const dirq=(h,th,lam)=>{                                                            // attitude: heading h, nose up th, then lean lam about h
  const Z=[0,0,1],n=add(mul(h,Math.cos(th)),mul(Z,Math.sin(th))),z=sub(mul(Z,Math.cos(th)),mul(h,Math.sin(th))),y=mul(n,-1),x=cross(y,z);
  const m=[[x[0],y[0],z[0]],[x[1],y[1],z[1]],[x[2],y[2],z[2]]],t=m[0][0]+m[1][1]+m[2][2];let q;
  if(t>0){const s=2*Math.sqrt(t+1);q=[s/4,(m[2][1]-m[1][2])/s,(m[0][2]-m[2][0])/s,(m[1][0]-m[0][1])/s]}
  else if(m[0][0]>m[1][1]&&m[0][0]>m[2][2]){const s=2*Math.sqrt(1+m[0][0]-m[1][1]-m[2][2]);q=[(m[2][1]-m[1][2])/s,s/4,(m[0][1]+m[1][0])/s,(m[0][2]+m[2][0])/s]}
  else if(m[1][1]>m[2][2]){const s=2*Math.sqrt(1+m[1][1]-m[0][0]-m[2][2]);q=[(m[0][2]-m[2][0])/s,(m[0][1]+m[1][0])/s,s/4,(m[1][2]+m[2][1])/s]}
  else{const s=2*Math.sqrt(1+m[2][2]-m[0][0]-m[1][1]);q=[(m[1][0]-m[0][1])/s,(m[0][2]+m[2][0])/s,(m[1][2]+m[2][1])/s,s/4]}
  return qmul(qaxis(h,lam),q)};

/** Time simulation with autopilot. cmd: mode 'ground'|'hover'|'fly'|'land', climb m/s, turn deg/s, speed m/s. */
class Sim {
  constructor(D,opt={}){this.A=aircraft(D,opt);if(opt.real){this.B=builtWrong(D,opt,opt.real);this.B.dead=this.A.dead}this.opt=opt;this.cmd={mode:'ground',climb:0,turn:0,speed:19};this.reset()}
  reset(){const A=this.A;if(this.flex)this.flex.reset();A.dead.fill(false);Object.assign(this,{t:0,p:[0,0,.45],v:[0,0,0],w:[0,0,0],h:[0,-1,0],E:A.battery,fuel:A.gen?A.gen.J:0,genP:0,used:0,solarIn:0,P:0,phase:'ground',crashed:'',stall:0,dist:0,
    u:new Array(20).fill(0),uc:new Array(20).fill(0),dm:[15*RAD,15*RAD],dr:[15*RAD,15*RAD],dmc:[15*RAD,15*RAD],drc:[15*RAD,15*RAD],gam:90*RAD,th:105*RAD,T:.6,gust:[0,0,0],hold:null,fanT:new Array(20).fill(0),qp:null,wff:[0,0,0],mid:null,lam:0,dT:0,bi:0,alt:null,seed:7,bt:0,btc:0,btJam:[null,null],btTold:false,turb:[0,0,0],chute:null,off:0,beat:0,saved:0,wE:[0,0,0],dM:[0,0,0],dF:[0,0,0],rM:null,rF:null,iv:[0,0,0],past:null});
    this.q=dirq(this.h,this.th,0);this.n=0;this.cmd.mode='ground'}
  /** Stop one fan for good. Its motor controller reports zero speed, so the autopilot plans around it. */
  failFan(i){this.A.dead[i]=true}
  rnd(){this.seed=(this.seed*16807)%2147483647;return this.seed/2147483647*2-1}
  plan(dt){                                                                         // flight phases -> wanted acceleration
    const c=this.cmd,A=this.A,W=[this.wE[0],this.wE[1],0],v=sub(this.v,W),V=norm(v),vh=Math.hypot(v[0],v[1]),path=Math.atan2(v[2],dot(v,this.h));let ph=this.phase;
    if(c.mode==='fly'&&(ph==='hover'||ph==='land'))ph='zoom';
    if(c.mode!=='fly'&&ph==='fly')ph='descend';if(c.mode==='fly'&&(ph==='descend'||ph==='speedup'))ph='fly',this.alt=this.p[2];
    // barrel roll: pull up a little, roll all the way round, carry on level
    if(c.trick){if(ph==='fly'&&this.p[2]>35&&V>17.5*A.pace){ph='rollup';this.gam=Math.max(0,path);c.turn=0}else if(ph!=='rollup'&&ph!=='roll')c.trick=null}
    if(ph==='rollup'&&path>17*RAD){ph='roll';this.phi=0;this.th0=this.th;this.pr=0}
    if(ph==='roll'){this.pr=Math.min(this.pr+16*dt,this.phi>5.2?Math.max(1.2,(6.35-this.phi)*4.5):5);this.phi+=this.pr*dt;if(this.phi>=2*Math.PI){ph='fly';c.trick=null;this.lam=0;this.alt=this.p[2];this.rolls=(this.rolls||0)+1}}
    if(ph==='descend'){this.alt=Math.max(15,Math.min(this.alt,this.p[2]+3)-3.5*dt);if(this.p[2]<17)ph='speedup',this.alt=15}
    if(ph==='zoom'&&c.mode!=='fly'&&V<9)ph='hover',this.hold=[...this.p];
    if(ph==='ground'&&(c.mode==='hover'||c.mode==='fly')){ph='hover';
      const ww=this.opt.wind||0,wd=(this.opt.windDir||0)*RAD,w=[Math.sin(wd),Math.cos(wd),0],l=this.h[0]*w[1]-this.h[1]*w[0];   // rule for whoever sets it down: a wingtip points into the wind
      if(ww>1&&Math.abs(dot(this.h,w))>.2){this.h=mul([w[1],-w[0],0],l<0?-1:1);this.q=dirq(this.h,this.th,0);this.qp=null}
      this.hold=[this.p[0],this.p[1],3]}
    if(ph==='zoom'){this.zt=(this.zt||0)+dt;this.vf=(this.vf||0)+(V-(this.vf||0))*dt/(1+dt)}else this.zt=this.vf=0;   // weak or heavy: no longer gaining speed, so tip over with height in hand
    if(ph==='zoom'&&this.v[2]>0&&(V>(this.opt.zoomV||12)||V>3&&this.p[2]>(V>6?40:60)&&this.zt>6&&V-this.vf<.35))ph='push',this.gam=90*RAD;
    if(ph==='push'&&this.gam<=.5*RAD)ph='fly',this.alt=this.p[2];
    if(ph==='speedup'&&V>20.5*A.pace)ph='pull',this.up=0,this.gam=Math.atan2(this.v[2],vh);
    if(ph==='pull'&&(this.gam>=85*RAD&&this.v[2]<3||this.gam>40*RAD&&V<8))ph='hover',this.hold=[this.p[0]+this.v[0],this.p[1]+this.v[1],this.p[2]+1];
    if(ph==='pull'&&this.gam>60*RAD&&path<30*RAD&&V>10){ph='descend';this.alt=this.p[2];this.goArounds=(this.goArounds||0)+1}   // pull-up fizzled out: go around
    if(ph==='hover'&&c.mode==='land')ph='land'; if(ph==='land'&&c.mode==='hover')ph='hover',this.hold=[...this.p];
    // upset in the hover: nose fallen well away from upright and moving -> fly out of it, then try again
    const nose=Math.asin(clamp(qrot(this.q,[0,-1,0])[2],-1,1));
    if((ph==='hover'||ph==='land')&&nose<40*RAD&&this.p[2]>8){this.after=c.mode;ph='recover';this.upsets=(this.upsets||0)+1;this.t0=this.t;
      const f=qrot(this.q,[0,-1,0]),fh=Math.hypot(f[0],f[1]);if(fh>.2)this.h=[f[0]/fh,f[1]/fh,0]}
    if(ph==='recover'){this.alt=Math.max(this.p[2]-1,16);if(V>17&&nose>-12*RAD&&this.v[2]>-2)ph=c.mode==='fly'?'fly':'descend'}
    this.phase=ph;let a=[0,0,0];
    const track=(Vd,g,gd,k)=>{const d=add(mul(this.h,Math.cos(g)),[0,0,Math.sin(g)]),nn=add(mul(this.h,-Math.sin(g)),[0,0,Math.cos(g)]);
      return add(mul(sub(mul(d,Vd),v),k),mul(nn,Vd*gd))};
    if(ph==='hover'||ph==='land'){if(!this.hold)this.hold=[...this.p];
      // come down fast only while there is control to spare: easy builds up over a few seconds and is lost at once when nozzles or blades near their limits
      const tight=Math.abs(this.btc)>.6*A.boots.max||(this.Merr||0)>.6||nose<62*RAD;this.easy=ph==='land'?clamp((this.easy||0)+(tight?-3:.35)*dt,0,1):0;const smax=this.opt.smax||2+3*this.easy;
      if(ph==='hover')this.hold[2]+=clamp(c.climb,-3,3)*dt;else this.hold[2]-=(this.hold[2]>5?clamp(this.hold[2]*.15*smax/5,this.opt.sink||2,smax):.8)*dt;
      const e=sub(this.hold,this.p),vd=[clamp(e[0]*.5,-2,2),clamp(e[1]*.5,-2,2),clamp(e[2]*1.2,-(ph==='land'?this.opt.smax||2+3*this.easy:3.5)-.5,3)];
      const ev=sub(vd,this.v);this.iv=this.iv.map((x,i)=>clamp(x+.5*ev[i]*dt,-1.5,i===2?4:1.5));a=add(mul(ev,1.6),[this.iv[0],this.iv[1],0]);a=[clamp(a[0],-1.8,1.8),clamp(a[1],-1.8,1.8),clamp(a[2],-3,3.5)+this.iv[2]];
      if(c.turn){const k=-c.turn*RAD*dt;this.h=rot(this.h,[0,0,1],k)}
      const wh=Math.hypot(W[0],W[1]);if(wh>.7&&!c.turn&&this.opt.edge!==false){let s=dot(this.h,W)/wh,l=(this.h[0]*W[1]-this.h[1]*W[0])/wh;   // turn a wingtip into the wind, so the wings are not a sail
        const er=Math.atan2(s,Math.abs(l))*Math.sign(l||1);this.h=rot(this.h,[0,0,1],-clamp(er*1.5,-.8,.8)*dt)}
      if(ph==='land'&&this.p[2]<.5&&norm(this.v)<3){this.phase='ground';this.cmd.mode='ground'}}
    else if(ph==='zoom'){this.iv=[0,0,0];a=[-v[0]*1.2,-v[1]*1.2,8]}
    else{const pc=A.pace,Vd=ph==='speedup'?21.5*pc:ph==='pull'?(path>(this.opt.cutAt||60)*RAD||this.up>0?Math.max(3,12-3*(this.up=(this.up||0)+dt)):21*pc):ph==='push'?18.5*pc:ph==='rollup'||ph==='roll'?23*pc:(c.speed*pc+(ph==='fly'?clamp((this.alt-this.p[2]-1)*.6,0,(this.opt.push??3)):0))*(ph==='fly'&&c.turn?(1+(c.speed*pc*c.turn*RAD/G)**2)**.25*1.03:1);let gd=0;
      if(ph==='push'){gd=-Math.min(38*RAD,(4+G*Math.cos(this.gam)*1.05)/Math.max(V,8));this.gam=Math.max(0,this.gam+gd*dt)}
      else if(ph==='rollup'){gd=Math.min(30*RAD,(28*RAD-this.gam)*4);this.gam+=gd*dt}else if(ph==='roll')this.gam=path;
      else if(ph==='pull'){gd=this.gam<89.5*RAD&&(this.up>0||this.gam-Math.atan2(this.v[2],dot(v,this.h))<12*RAD)?26*RAD:0;this.gam=Math.min(90*RAD,this.gam+gd*dt)}
      else{if(c.climb&&ph==='fly'){this.alt+=c.climb*dt}if(this.alt==null)this.alt=this.p[2];
        const vz=clamp((this.alt-this.p[2])*.7+(ph==='fly'?c.climb:ph==='descend'?-3:0),-4.5,4);gd=0;this.gam=Math.asin(clamp(vz/Math.max(V,8),-.3,.3))}
      a=track(Vd,this.gam,gd,1.5);const L=norm(a);if(L>14)a=mul(a,14/L);
      if(ph==='pull'&&this.gam>=85*RAD&&vh<4)a=[-v[0],-v[1],-6.5];
      if(ph==='fly'&&c.turn){const k=-c.turn*RAD;this.h=rot(this.h,[0,0,1],k*dt);const lat=cross([0,0,1],this.h);a=add(a,mul(lat,V*k))}}
    return a}
  control(dt){this.beat=this.t;if(this.btTold)this.btJam.forEach((j,i)=>{if(j!=null&&Math.abs(j)>15*RAD&&!this.A.dead[i?18:8])this.failFan(i?18:8)});   // a foot nozzle known to be stuck well off straight: switch its fan off, the other nozzle steers alone
  const A=this.A,a=this.plan(dt),ph=this.phase;if(ph==='ground'){this.uc.fill(0);return}
    const m=A.mass,h=this.h,lat=cross(h,[0,0,1]),know=this.opt.knowWind,va=sub(this.v,know?this.gust:this.wE),V=norm(va),still=1-smooth(V,6,12),path=Math.atan2(va[2],dot(va,h));
    this.sense(dt,va);A.boost=.95*(1-smooth(V,10,16));                 // foot nozzles stay near full power at low speed, ready to push
    const dF=mul(this.dF,Math.max(still,.5)),Fh=m*dot(a,h)-dot(dF,h),Fl=m*dot(a,lat)-dot(dF,lat),Fz=m*(a[2]+G)-dF[2],Fv=Math.hypot(Fz,Fl)*Math.sign(Fz||1),lam=clamp(Math.atan2(Fl,Math.max(Fz,.35*m*G)),-1,1);
    // blades open for the hover, closing as the airflow takes over the balancing job
    const flapOn=(this.opt.flap||0)*(ph==='push'||ph==='pull'||ph==='fly'||ph==='speedup'?1-smooth(V,15,19):0),dm0=Math.max((this.opt.hoverOpen||15)*(1-smooth(V,7,14)),flapOn)*RAD,vf=dot(va,h),vz=va[2],c={u:new Array(20),dm:[...this.dmc],dr:[...this.drc]};
    const f0=dt/(.35+dt);this.mid=this.mid?[this.mid[0]+((c.dm[0]+c.dm[1])/2-this.mid[0])*f0,this.mid[1]+((c.dr[0]+c.dr[1])/2-this.mid[1])*f0]:[(c.dm[0]+c.dm[1])/2,(c.dr[0]+c.dr[1])/2];const mid=[...this.mid];{const k=smooth(V,4,9);mid[0]=mid[0]*k+17*RAD*(1-k);mid[1]=mid[1]*k+17*RAD*(1-k)}let th=this.th,T=this.T;const cc={u:c.u,dm:[mid[0],mid[0]],dr:[mid[1],mid[1]]};
    const e=(th,T)=>{fanMix(A,T,0,cc.u);const C=Math.cos(th),S=Math.sin(th),r=forces(A,[0,-(vf*C+vz*S),-vf*S+vz*C],[0,0,0],cc);return[-r.F[1]*C-r.F[2]*S-Fh,r.F[2]*C-r.F[1]*S-Fv]};
    for(let i=0;i<4;i++){const x=e(th,T),p=e(th+1e-3,T),q=e(th,T+1e-3),J=[(p[0]-x[0])/1e-3,(q[0]-x[0])/1e-3,(p[1]-x[1])/1e-3,(q[1]-x[1])/1e-3],l=V<8?20:60,
      M11=J[0]*J[0]+J[2]*J[2]+l,M12=J[0]*J[1]+J[2]*J[3],M22=J[1]*J[1]+J[3]*J[3]+l,g1=J[0]*x[0]+J[2]*x[1],g2=J[1]*x[0]+J[3]*x[1],Dt=M11*M22-M12*M12;
      th+=clamp(-(M22*g1-M12*g2)/Dt,-.06,.06);T=clamp(T-clamp((-M12*g1+M11*g2)/Dt,-.1,.1),.05,.97)}
    const fl=Math.atan2(vz,vf);let lim=false;const flying=ph!=='hover'&&ph!=='land'&&!(ph==='zoom'&&this.v[2]<6);   // wind blowing past is not flying: stay in hover control until it really climbs
    if(V>7&&flying){const a0=th-mid[0]-fl,al=clamp(a0,-10*RAD,11.5*RAD);lim=Math.abs(al-a0)>1e-3;th=fl+mid[0]+al}                    // never ask for a stalled wing
    if(lim||(V>7&&ph==='pull'))for(let i=0;i<3;i++){const x=e(th,T),p=e(th,T+1e-3),j0=(p[0]-x[0])/1e-3,j1=(p[1]-x[1])/1e-3,cg=Math.cos(fl),sg=Math.sin(fl),jj=j0*cg+j1*sg;T=clamp(T-clamp((x[0]*cg+x[1]*sg)/Math.max(jj,8),-.2,.2),.05,.97)}   // thrust that fits the limited angle
    if(lim&&ph!=='push'&&ph!=='zoom'&&V<24)T=Math.max(T,.65);                          // at the edge of a stall, add power
    if(ph==='pull'&&!this.up&&path<35*RAD&&V<27*A.pace)T=Math.max(T,.75);                // sinking air must not make it ease off near the ground: strong push until it is really climbing
    if(flying&&V>12)T=Math.max(T,A.slot?.36*Math.sqrt(m*G/(20*A.Tmax))/.7195:.36);   // the slot aircraft: the same push in newtons, from its lighter weight                                                   // no tail: uneven thrust is what holds the nose straight
    if(!flying){const t0=th,lo=A.slot?Math.min(.55,.765*Math.sqrt(m*G/(20*A.Tmax))):.55;th=clamp(th,70*RAD,128*RAD);T=clamp(T,lo,.97);   // hovering: stay near upright, never cut the fans. the light slot-jet aircraft hovers at lower power, so its floor is lower
      if(th!==t0){const x=e(th,T),p=e(th,T+1e-3);T=clamp(T-clamp(x[1]*1e-3/((p[1]-x[1])||1),-.15,.15),lo,.97)}}
    th=clamp(th,-40*RAD,150*RAD);th=clamp(th,this.th-3*dt,this.th+3*dt);this.th=th;this.T=T;
    if(ph==='roll'){this.th=th=this.th0-12*RAD*this.phi/6.28;this.T=T=.8;this.lam=this.phi}else   // hold the nose on line while it goes round
    this.lam=(this.lam||0)+clamp(lam-(this.lam||0),-2.5*dt,2.5*dt);
    const qd=dirq(h,th,this.lam);
    if(this.qp){const d=qmul(qinv(this.qp),qd),s=d[0]<0?-2:2;this.wff=add(mul(this.wff,.8),mul([d[1],d[2],d[3]],.2*s/dt)).map(v=>clamp(v,ph==='roll'?-7:-1.6,ph==='roll'?7:1.6))}this.qp=qd;
    let er=qmul(qinv(this.q),qd);const sg=er[0]<0?-2:2;er=[er[1]*sg,er[2]*sg,er[3]*sg].map(v=>clamp(v,-.6,.6));
    const we=sub(this.wff,this.w),sl=1-.45*(1-smooth(V,6,12)),kp=[60*sl,45*sl,24*sl],kd=[13*sl**.5,11*sl**.5,8*sl**.5],al=[0,1,2].map(i=>kp[i]*er[i]+kd[i]*we[i]),Md=add(mv(A.I,al),cross(this.w,mv(A.I,this.w)));
    // share the wanted moment between left-right thrust, blades, fan rows and foot nozzles; anything at its limit hands over to the rest
    const vb=qrot(qinv(this.q),va),up3=3*RAD*smooth(V,8,14),x0=[this.dT||0,this.dmc[0],this.dmc[1],this.drc[0],this.drc[1],this.bi||0,this.btc],ref=[0,dm0,dm0,dm0+up3,dm0+up3,0,0],R=[.05,.12,.12,.04,.04,.06,.03];
    const top=(ph==='roll'?16:Math.max(30-23*smooth(V,9,15)*(flying?1:0),flapOn+5))*RAD,mx=[.45,top,top,30*RAD,30*RAD,.5,A.boots.max],mn=[-.45,0,0,0,0,-.5,-A.boots.max];
    const put=x=>{fanMix(A,T,x[5],c.u);for(let i=0;i<20;i++)c.u[i]=clamp(c.u[i]*(1+(i<10?1:-1)*x[0]),0,1);c.dm=[x[1],x[2]];c.dr=[x[3],x[4]];c.bt=this.btTold?this.boots(x[6]):x[6];return forces(A,vb,this.w,c).M};
    const M0=put(x0),J=x0.map((v,i)=>{const x=[...x0],d=v>.3?-.01:.01;x[i]+=d;return mul(sub(put(x),M0),1/d)}),N=x0.length,want=sub(sub(Md,this.dM),M0),dx=new Array(N).fill(0),fixed=new Array(N).fill(false);
    for(let pass=0;pass<3;pass++){let res=want;for(let i=0;i<N;i++)if(fixed[i])res=sub(res,mul(J[i],dx[i]));const id=x0.map((_,i)=>i).filter(i=>!fixed[i]),n=id.length,H=[],g=[];
      for(const i of id){H.push(id.map(j=>dot(J[i],J[j])+(i===j?R[i]:0)));g.push(dot(J[i],res)+R[i]*(ref[i]-x0[i]))}
      for(let i=0;i<n;i++)for(let k=i+1;k<n;k++){const f=H[k][i]/H[i][i];for(let j=i;j<n;j++)H[k][j]-=f*H[i][j];g[k]-=f*g[i]}
      for(let i=n-1;i>=0;i--){let q=g[i];for(let j=i+1;j<n;j++)q-=H[i][j]*dx[id[j]];dx[id[i]]=q/H[i][i]}
      let hit=false;for(const i of id){const lo=Math.max(mn[i]-x0[i],-.12),hi=Math.min(mx[i]-x0[i],.12);if(dx[i]<lo||dx[i]>hi){dx[i]=clamp(dx[i],Math.min(lo,hi),hi);fixed[i]=hit=true}}if(!hit)break}
    const x=x0.map((v,i)=>v+dx[i]);this.Merr=norm(sub(add(put(x),this.dM),Md));
    this.dT=x[0];this.dmc=[x[1],x[2]];this.drc=[x[3],x[4]];this.bi=x[5];this.btc=x[6];this.uc=[...c.u];}
  /** Angle of each foot nozzle, left then right: the commanded one unless it is jammed (btJam, radians). */
  boots(b=this.bt){const j=this.btJam;return[j[0]??b,j[1]??b]}
  /** What the flight computer can know: a slow wind estimate, plus the push and twist its motion sensors feel beyond what it expected. */
  sense(dt,va){if(this.opt.knowWind){this.dM=[0,0,0];this.dF=[0,0,0];this.wE=[...this.gust];return}
    const kw=dt/(1.5+dt);this.wE=this.wE.map((v,i)=>v+(this.gust[i]+.6*this.rnd()-v)*kw);if(!this.rM)return;
    const e=forces(this.A,qrot(qinv(this.q),va),this.w,{u:this.u,dm:this.dm,dr:this.dr,bt:this.btTold?this.boots():this.bt}),km=dt/(.04+dt),kf=dt/(.25+dt),dF=qrot(this.q,sub(this.rF,e.F));
    this.dM=this.dM.map((v,i)=>v+(this.rM[i]-e.M[i]+.15*this.rnd()-v)*km);this.dF=this.dF.map((v,i)=>v+(dF[i]-v)*kf)}
  /** Run the autopilot. opt.delay: how old its sensor readings are, s. opt.tilt: error in its sense of level, degrees nose-up. */
  fly(dt){const o=this.opt;if(!o.delay&&!o.tilt)return this.control(dt);const now=[this.p,this.v,this.w,this.q],H=this.past=this.past||[];H.push(now);const k=Math.round((o.delay||0)/dt);while(H.length>k+1)H.shift();
    [this.p,this.v,this.w,this.q]=H[0];if(o.tilt)this.q=qmul(this.q,qaxis([1,0,0],-o.tilt*RAD));this.control(dt);[this.p,this.v,this.w,this.q]=now}
  step(dt){const A=this.A,B=this.B||A;if(this.crashed)return;if(this.n++%2===0&&!this.chute)this.fly(2*dt);
    const g=this.opt.gust||0;for(let i=0;i<3;i++)this.turb[i]+=(-this.turb[i]/1.2)*dt+g*Math.sqrt(2*dt/1.2)*this.rnd()*1.73;
    const wd0=(this.opt.windDir||0)*RAD,ww=this.opt.wind||0;this.gust=[this.turb[0]+ww*Math.sin(wd0),this.turb[1]+ww*Math.cos(wd0),this.turb[2]];
    // the parachute has its own battery and watches three things: all power gone, tipped over or falling fast near the ground, no sign of life from the flight computers
    const K=A.chute;if(K&&this.opt.chute!==false&&!this.chute&&this.phase!=='ground'){this.off=A.dead.every(d=>d)||this.E<=0?this.off+dt:0;const why=this.off>.3?'power lost':this.p[2]<45&&(this.v[2]<-10||this.phase==='recover'&&qrot(this.q,[0,-1,0])[2]<-.1)?'falling':this.t-this.beat>1.5?'computers stopped':null;if(why)this.chute={why,t:0,peak:0}}
    if(this.chute){this.chute.t+=dt;this.phase='chute';this.uc.fill(0);this.dmc=[0,0];this.drc=[0,0];this.btc=0}
    const kf=1-Math.exp(-dt/.09),lim=140*RAD*dt,ks=1-Math.exp(-dt/.03),dead=this.E<=0;
    for(let i=0;i<20;i++)this.u[i]+=((dead?0:this.uc[i])-this.u[i])*kf;
    for(let i=0;i<2;i++){this.dm[i]+=clamp((this.dmc[i]-this.dm[i])*ks,-lim,lim);this.dr[i]+=clamp((this.drc[i]-this.dr[i])*ks,-lim,lim)}
    this.bt+=clamp((this.btc-this.bt)*ks,-lim*2,lim*2);
    const vb=qrot(qinv(this.q),sub(this.v,this.gust)),o={fanT:this.fanT,liftT:0},r=forces(B,vb,this.w,{u:this.u,dm:this.dm,dr:this.dr,bt:this.boots(),tw:this.flex&&this.flex.tw},o);this.liftT=o.liftT;if(this.flex){this.flex.step(dt,B,vb,this.phase==='ground'?{F:[0,-B.mass*G*Math.sin(1.31),B.mass*G*Math.cos(1.31)]}:r,o.N,this.fanT);if(this.flex.wild>.09&&!this.crashed)this.crashed='The blades shook themselves apart (flutter)'}this.stall=o.stall;
    if(this.chute){const a=K.p,va=add(vb,cross(this.w,a)),f=mul(va,-.5*RHO*K.cds*smooth(this.chute.t,.4,1.7)*norm(va));this.chute.peak=Math.max(this.chute.peak,norm(f)/(B.mass*G));r.F=add(r.F,f);r.M=add(r.M,cross(a,f))}
    if(B===A){this.rM=r.M;this.rF=r.F}else{this.rF=mul(r.F,A.mass/B.mass);this.rM=mv(A.I,mv(B.Iinv,r.M))}   // motion sensors feel acceleration, so an unexpected weight looks like a missing force
    const sun=A.solarArea?A.solarW*clamp(qrot(this.q,[0,0,1])[2],0,1):0;this.P=r.P+(this.phase==='ground'?0:12);this.sun=sun;
    const gP=A.gen&&this.fuel>0&&this.phase!=='ground'?(this.E<A.battery-1?A.gen.W:Math.min(A.gen.W,Math.max(0,this.P-sun))):0;this.fuel=Math.max(0,this.fuel-gP*dt);this.genP=gP;   // the generator covers what it can and tops the batteries up
    this.E=Math.min(A.battery,this.E-(this.P-sun-gP)*dt);this.used+=this.P*dt;this.solarIn+=sun*dt;
    if(this.phase==='ground'){this.v=[0,0,0];this.w=[0,0,0];this.t+=dt;return}
    const F=qrot(this.q,r.F),ac=add(mul(F,1/B.mass),[0,0,-G]),wd=mv(B.Iinv,sub(r.M,cross(this.w,mv(B.I,this.w))));
    if(this.p[2]<=.451&&ac[2]<=0&&this.phase==='hover'){this.v=[0,0,0];this.w=[0,0,0];this.qp=null;this.t+=dt;return}   // still held by the launch stand
    this.load=dot(r.F,[0,0,1])/(B.mass*G);this.v=add(this.v,mul(ac,dt));const dp=mul(this.v,dt);this.p=add(this.p,dp);this.dist+=norm(dp);
    this.w=add(this.w,mul(wd,dt)).map(v=>clamp(v,-25,25));const q=qmul(this.q,[1,this.w[0]*dt/2,this.w[1]*dt/2,this.w[2]*dt/2]),n=Math.hypot(...q);this.q=q.map(v=>v/n);this.t+=dt;
    if(this.p[2]<.3&&this.chute){const n=norm(this.v);if(this.chute.t>1.7&&n<9){this.saved=n;this.crashed='Came down under the parachute at '+n.toFixed(0)+' m/s'}}
    if(this.p[2]<.3&&!this.crashed){if(norm(this.v)<3&&this.phase!=='fly'){this.phase='ground';this.cmd.mode='ground';this.p[2]=.45}else this.crashed='Hit the ground at '+norm(this.v).toFixed(0)+' m/s'}}
}
root.WS={RAD,G,RHO,add,sub,mul,dot,cross,clamp,norm,rot,qmul,qrot,qinv,qaxis,mv,aircraft,fan,fanMix,forces,trim,best,Sim,dirq,smooth,Flex,ENGINES};
})(typeof module!=='undefined'?module.exports:self);
