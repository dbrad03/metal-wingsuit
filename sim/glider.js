// Would a foam copy with no fans and fixed blades glide by itself?  node sim/glider.js
'use strict';
const {WS}=require('./physics.js'),D=require('../cad/out/sim.json'),R=WS.RAD,{sub,mul,add,qrot,qinv,qmul,cross,mv}=WS;
function glider(mass,fwd){const A=WS.aircraft(D,{extraMass:mass-D.mass}),d=[0,-fwd/1e3,0];for(const b of A.blades)b.h=sub(b.h,d);for(const t of A.strips)t.p=sub(t.p,d);A.boots.p=sub(A.boots.p,d);A.cda*=.6;return A}
const off=r=>({u:new Array(20).fill(0),dm:[0,0],dr:[r*R,r*R],bt:0});
/** Glide at the angle where nothing twists it: returns speed, glide ratio, and whether a bump in angle rights itself. */
function glide(A,rear){const c=off(rear),f=al=>WS.forces(A,[0,-Math.cos(al)*10,-Math.sin(al)*10],[0,0,0],c);let p=null;
  for(let a=0;a<=12;a+=.25){const m=f(a*R).M[0];if(p&&p[1]*m<=0){const al=(p[0]+(a-p[0])*p[1]/(p[1]-m))*R,F=f(al).F,C=Math.cos(al),S=Math.sin(al),L=F[2]*C-F[1]*S,Dg=F[1]*C+F[2]*S,V=10*Math.sqrt(A.mass*WS.G/Math.hypot(L,Dg));return{al,V,LD:L/Dg,rights:f(al+R).M[0]>f(al-R).M[0]?'x':'x',slope:(f(al+.5*R).M[0]-f(al-.5*R).M[0])}}p=[a,m]}return null}
function fly(A,rear,g,bump){const c=off(rear),gam=Math.atan(1/g.LD);let h=[0,-1,0],q=WS.dirq(h,g.al-gam,bump*R),v=[0,-g.V*Math.cos(gam),-g.V*Math.sin(gam)],w=[0,0,0],t=0,turn=0;const dt=1/500;
  while(t<20){const r=WS.forces(A,qrot(qinv(q),v),w,c);v=add(v,mul(add(mul(qrot(q,r.F),1/A.mass),[0,0,-WS.G]),dt));w=add(w,mul(mv(A.Iinv,sub(r.M,cross(w,mv(A.I,w)))),dt));q=qmul(q,[1,w[0]*dt/2,w[1]*dt/2,w[2]*dt/2]);const n=Math.hypot(...q);q=q.map(x=>x/n);t+=dt;
    const nose=qrot(q,[0,-1,0]),up=qrot(q,[0,0,1]),bank=Math.acos(WS.clamp(up[2],-1,1))/R,slip=Math.asin(WS.clamp(qrot(qinv(q),v)[0]/WS.norm(v),-1,1))/R;if(bank>70||Math.abs(slip)>45||!isFinite(bank))return{t,why:Math.abs(slip)>45?'spins sideways':nose[2]<-.8?'dives':nose[2]>.8?'loops up':'rolls over'}}return{t,why:'ok'}}
for(const m of [.8])for(const fwd of [-10,0,10,20,30,40,50]){const A=glider(m,fwd);let line=`${m} kg, balance ${fwd} mm forward of the CAD:`;let best=null;for(let r=0;r<=20;r+=1){const g=glide(A,r);if(g&&g.V<16){const a=fly(A,r,g,0),b=fly(A,r,g,5);if(!best||a.t+b.t>best.s)best={s:a.t+b.t,r,g,a,b}}}
  console.log(line,best?`rear blades ${best.r}°, ${best.g.V.toFixed(1)} m/s, glides ${best.g.LD.toFixed(1)}:1, twist slope ${best.g.slope.toFixed(4)}; level start ${best.a.why} ${best.a.t.toFixed(1)} s; 5° bank start ${best.b.why} ${best.b.t.toFixed(1)} s`:'no balanced glide')}
