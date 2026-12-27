// Quick physics and autopilot checks.  node sim/test.js
'use strict';
const assert=require('assert'),{WS}=require('./physics.js'),D=require('../cad/out/sim.json'),R=WS.RAD,A=WS.aircraft(D);
const c=(u,m,r,m2=m,r2=r)=>({u:new Array(20).fill(u),dm:[m*R,m2*R],dr:[r*R,r2*R]}),W=A.mass*WS.G,fwd=[0,-18,0];
const T={
 'full thrust matches the CAD report':()=>{const f=WS.forces(A,[0,0,0],[0,0,0],c(1,0,0));assert(Math.abs(f.F[1]+D.thrust*(18+2*D.boots.wake))<.01&&Math.abs(f.F[0])<1e-9)},
 'the aircraft file includes the airflow results':()=>assert(D.strips.every(t=>t.length===7),'run fem/vlm.py export'),
 'straight flight is symmetric':()=>{const f=WS.forces(A,[0,-18,-2],[0,0,0],c(.4,0,0));assert(Math.abs(f.F[0])+Math.abs(f.M[1])+Math.abs(f.M[2])<1e-9)},
 'raising the rear blades lifts the nose':()=>assert(WS.forces(A,fwd,[0,0,0],c(.4,0,5)).M[0]<WS.forces(A,fwd,[0,0,0],c(.4,0,0)).M[0]),
 'opening the blades in a hover lowers the push on the nose':()=>{const m=a=>WS.forces(A,[0,0,0],[0,0,0],c(.8,a,a)).M[0];assert(m(0)*m(30)<0)},
 'wings carry the weight a little below cruise speed':()=>{const b=WS.best(A,18*A.pace,{main:0});assert(!b.fail&&b.P>250&&b.P<1000,JSON.stringify(b))},
 'foot nozzles push the nose both ways, at least 1 Nm':()=>{const m=b=>WS.forces(A,[0,0,0],[0,0,0],{...c(1,0,0),bt:b*R}).M[0];assert(m(-30)-m(0)>1&&m(0)-m(30)>1,[m(-30),m(0),m(30)].join())},
 'energy: hover power is above the ideal minimum':()=>{const ideal=Math.sqrt(W**3/(4*WS.RHO*A.Ae*20));const f=WS.forces(A,[0,0,0],[0,0,0],c(Math.sqrt(W/(D.thrust*20)),0,0));assert(f.P>ideal,f.P+' '+ideal)},
 'flight in calm air takes off, cruises and lands upright':()=>fly(0,7),
 'takes off, cruises and lands in 8 m/s wind with 1.5 m/s gusts':()=>fly(1.5,7919,8),
 'pull-up before landing survives sinking air in 8 m/s wind':()=>{const s=new WS.Sim(D,{gust:1.5,wind:8,windDir:275});s.seed=15838;let k=0,flew=0,low=99;while(s.t<130&&!s.crashed){if(s.t>1&&k<1)k=1,s.cmd.mode='hover';if(s.t>5&&k<2)k=2,s.cmd.mode='fly';if(s.phase==='fly')flew+=1/240;if(k<3&&flew>6&&s.t>18)k=3,s.cmd.mode='land';s.step(1/240);if(s.phase==='pull')low=Math.min(low,s.p[2]);if(k===3&&s.phase==='ground')break}assert(!s.crashed&&s.phase==='ground'&&low>10,s.crashed+' '+low)},
 'flight in 3 m/s wind with 1 m/s gusts takes off, cruises and lands upright':()=>fly(1,21,3),
 'losing a wing fan or a foot nozzle in flight still ends in an upright landing':()=>{fly(.75,7,4,1);fly(.75,7,4,8)},
};
const fs=require('fs'),flexFile=t=>{const f=__dirname+'/../fem/out/web/'+t+'.bin';if(!fs.existsSync(f))return null;const b=fs.readFileSync(f),n=b.readUInt32LE(0);return JSON.parse(b.subarray(4,4+n))};
if(flexFile('al6061_040')){
 T['bending wings settle where the bending model says, in steady flight']=()=>{const F=flexFile('al6061_040'),A2=WS.aircraft(D),x=new WS.Flex(F),L=F.lift0/2,V=19,q=.5*WS.RHO*V*V;for(let i=0;i<2400;i++)x.step(1/240,A2,[0,-V,0],{F:[0,0,W]},x.tw.map(t=>q*L*(.15+t)),new Array(20).fill(0));
  const m=F.om.length,K=F.om.map((w,i)=>F.om.map((_,j)=>(i===j?w*w:0)-q*F.Aq[i][j])),b=F.om.map((_,i)=>q*F.a0[i]*.15+F.gz[i]);for(let i=0;i<m;i++)for(let k=i+1;k<m;k++){const f=K[k][i]/K[i][i];for(let j=i;j<m;j++)K[k][j]-=f*K[i][j];b[k]-=f*b[i]}for(let i=m-1;i>=0;i--){for(let j=i+1;j<m;j++)b[i]-=K[i][j]*b[j];b[i]/=K[i][i]}
  const want=b.reduce((a,v,i)=>a+v*F.probe[i],0);assert(Math.abs(x.tip[0]-want)<1e-4+.005*Math.abs(want),x.tip[0]+' '+want)};
 T['a barrel roll goes all the way round and ends level']=()=>{const F=flexFile('al6061_040'),s=new WS.Sim(D,{gust:1,wind:5,windDir:70,sheet:{total:F.total,at:F.at}});s.flex=new WS.Flex(F);let k=0,t0=0,over=false;while(s.t<60&&!s.crashed){if(s.t>1&&k<1)k=1,s.cmd.mode='hover';if(s.t>5&&k<2)k=2,s.cmd.mode='fly';if(k===2&&s.phase==='fly'&&!t0)t0=s.t;if(t0&&k===2&&s.t>t0+3)k=3,s.cmd.trick='roll';s.step(1/240);if(WS.qrot(s.q,[0,0,1])[2]<-.8)over=true;if(k===3&&s.t>t0+12)break}
  assert(!s.crashed&&over&&s.rolls===1&&WS.qrot(s.q,[0,0,1])[2]>.85&&s.p[2]>30,s.crashed+' '+s.rolls+' '+s.p[2])};
 T['a flight with bending 0.4 mm aluminium wings lands upright']=()=>fly(.75,7,3,-1,'al6061_040');
 T['0.25 mm aluminium flutters at high speed, 0.4 mm does not']=()=>{const go=t=>{const F=flexFile(t),x=new WS.Flex(F),A2=WS.aircraft(D),L=F.lift0/2,V=28,q=.5*WS.RHO*V*V;let hi=0;for(let i=0;i<960;i++){const k=i<12?.25:.12;x.step(1/240,A2,[0,-V,0],{F:[0,0,W]},[q*L*k,q*L*k],new Array(20).fill(0));if(i>720)hi=Math.max(hi,x.wild)}return hi};const a=go('al6061_025'),b=go('al6061_040');assert(a>.05&&b<.005,a+' '+b)};
}
function fly(gust,seed,wind=0,dead=-1,sheet=null){const F=sheet&&flexFile(sheet),s=new WS.Sim(D,{gust,wind,windDir:70,...(F?{sheet:{total:F.total,at:F.at}}:{})});if(F)s.flex=new WS.Flex(F);s.seed=seed;let cruised=false;const plan=[[1,'hover'],[5,'fly'],[20,'land']];let k=0;
 while(s.t<120&&!s.crashed){if(plan[k]&&s.t>plan[k][0])s.cmd.mode=plan[k++][1];if(dead>=0&&s.t>19)s.failFan(dead);s.step(1/240);cruised=cruised||(s.t>18&&s.phase==='fly'&&Math.abs(WS.norm(WS.sub(s.v,s.gust))-19)<2.5);if(s.t>25&&s.phase==='ground')break}
 assert(!s.crashed&&cruised&&s.phase==='ground'&&WS.qrot(s.q,[0,-1,0])[2]>.7,JSON.stringify([s.t,s.phase,s.crashed,cruised]));assert(Math.abs(s.E+s.used-A.battery)<1)}
const L=Object.entries(T);
if(process.argv[2]){const[n,f]=L[+process.argv[2]];try{f();console.log('ok   '+n)}catch(e){console.log('FAIL '+n+'  '+e.message);process.exit(1)}}
else{let i=0,bad=0,live=0;const cp=require('child_process'),go=()=>{if(i>=L.length)return;const k=i++;live++;cp.execFile(process.execPath,[__filename,''+k],(e,o)=>{process.stdout.write(o||('FAIL '+L[k][0]+'  '+e.message+'\n'));if(e)bad++;live--;go();if(!live&&i>=L.length)process.exit(bad?1:0)})};for(let j=0;j<8;j++)go()}
