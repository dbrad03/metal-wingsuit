const {WS}=require('../physics.js'),D=require('../../cad/out/sim.json');
const o=JSON.parse(process.argv[2]),i=+process.argv[3],s=new WS.Sim(D,{windDir:i*137.5,...o});s.seed=i*7919;let k=0,flew=0,n=0,out=[],lo=1e9;const f=x=>x.toFixed(1),g=x=>(x*57.3).toFixed(0);
while(s.t<130&&!s.crashed){if(s.t>1&&k<1)k=1,s.cmd.mode='hover';if(s.t>5&&k<2)k=2,s.cmd.mode='fly';if(s.phase==='fly')flew+=1/240;if(k<3&&flew>6&&s.t>18)k=3,s.cmd.mode='land';s.step(1/240);
 if(k===3&&(s.phase==='speedup'||s.phase==='pull')){lo=Math.min(lo,s.p[2]);if(s.t>=n){n=s.t+.25;const at=WS.sub(s.v,s.gust),ae=WS.sub(s.v,s.wE),b=WS.qrot(WS.qinv(s.q),at),be=WS.qrot(WS.qinv(s.q),ae);
 out.push([f(s.t),s.phase,'z'+f(s.p[2]),'vz'+f(s.v[2]),'Vtrue'+f(WS.norm(at)),'Vest'+f(WS.norm(ae)),'aoa'+g(Math.atan2(-b[2],-b[1])),'aoaEst'+g(Math.atan2(-be[2],-be[1])),'gam'+g(s.gam),'th'+g(s.th),'T'+s.T.toFixed(2),'load'+f(s.load),'stall'+(s.stall?f(+s.stall):0),'dr'+g(s.dr[0]),'gustz'+f(s.gust[2]),'wE '+s.wE.map(f)].join(' '))}}
 if(k===3&&s.phase==='ground')break}
console.log(process.argv[2],i,s.crashed?'CRASH '+s.crashed+' in '+s.phase:s.phase,'t',s.t.toFixed(0),'lowest in pull-up',f(lo),'around',s.goArounds||0);if(process.argv[4])console.log(out.slice(-process.argv[4]).join('\n'));
