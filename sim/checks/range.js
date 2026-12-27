const {WS}=require('../physics.js'),D=require('../../cad/out/sim.json');
const s=new WS.Sim(D,{});s.seed=7;let k=0,t0=0,eT=0,xT=0,eL=0,xL=0;
while(s.t<130&&!s.crashed){if(s.t>1&&k<1)k=1,s.cmd.mode='hover';if(s.t>5&&k<2)k=2,s.cmd.mode='fly';if(k===2&&s.phase==='fly'&&!t0){t0=s.t}if(t0&&k===2&&s.t>t0+10){k=3;eT=s.used;xT=Math.hypot(s.p[0],s.p[1]);s.cmd.mode='land'}s.step(1/240);if(k===3&&s.phase==='ground')break}
eL=s.used-eT;xL=Math.hypot(s.p[0],s.p[1])-xT;const A={...s.A,boost:0},left=A.battery-eT-eL;
console.log(s.crashed||s.phase,'takeoff+10s Wh',(eT/3600).toFixed(1),'landing Wh',(eL/3600).toFixed(1),'battery',(A.battery/3600).toFixed(0));
for(const V of[19,19.5,20,20.5,21,22]){const b=WS.best(A,V,{main:0});if(b.fail)continue;const t=left/(b.P+12);console.log(V,'m/s',b.P.toFixed(0)+'W','cruise',(t/60).toFixed(1)+'min','km',((V*t+xT+xL)/1e3).toFixed(1),'headwind5',(((V-5)*t+xT+xL)/1e3).toFixed(1),'with20%reserve',((V*(left-.2*A.battery)/(b.P+12)+xT+xL)/1e3).toFixed(1),'reserve+headwind5',(((V-5)*(left-.2*A.battery)/(b.P+12)+xT+xL)/1e3).toFixed(1))}
