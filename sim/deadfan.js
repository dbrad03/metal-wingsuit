// Fly with fans that stop in cruise, the autopilot being told which.  node sim/deadfan.js   writes sim/deadfan.json
'use strict';
const fs=require('fs'),path=require('path'),cp=require('child_process'),{WS}=require('./physics.js'),D=require('../cad/out/sim.json'),N=4;
function flight(dead,i){const s=new WS.Sim(D,{gust:.75,wind:4,windDir:i*137.5});s.seed=i*7919;let k=0,flew=0;
  while(s.t<130&&!s.crashed){if(s.t>1&&k<1)k=1,s.cmd.mode='hover';if(s.t>5&&k<2)k=2,s.cmd.mode='fly';if(s.phase==='fly')flew+=1/240;if(flew>1&&k<3){k=3;for(const d of dead)s.failFan(d)}if(k<4&&flew>7)k=4,s.cmd.mode='land';s.step(1/240);if(k===4&&s.phase==='ground')break}
  return s.saved?'parachute':s.crashed?'crash '+s.phase:!flew?'never flew':s.phase==='ground'?(WS.qrot(s.q,[0,-1,0])[2]>.7?'ok':'tipped'):'still '+s.phase}
if(process.argv[2])process.stdout.write([1,2,3,4].map(i=>flight(process.argv[2].split(',').map(Number),i)).join('|'));
else{const C=[...Array(20)].map((_,i)=>[i]).concat([[0,2,4],[0,2,4,6]]),q=C.map((c,i)=>i),R=[];let live=0;const go=()=>{const i=q.shift();if(i==null)return;live++;cp.execFile(process.execPath,[__filename,C[i].join()],(e,o)=>{live--;R[i]=e?['error']:o.split('|');go();
  if(!live&&!q.length){const ok=r=>r.filter(x=>x==='ok').length,one=R.slice(0,20);fs.writeFileSync(path.join(__dirname,'deadfan.json'),JSON.stringify({one:[one.reduce((a,r)=>a+ok(r),0),20*N],three:[ok(R[20]),N],four:[ok(R[21]),N]}));C.forEach((c,i)=>console.log(c.join().padEnd(10),ok(R[i])+'/'+N,R[i].filter(x=>x!=='ok').join(', ')))}})};for(let i=0;i<(+process.env.JOBS||Math.max(2,require('os').cpus().length-2));i++)go()}
