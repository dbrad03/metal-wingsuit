// What if the real aircraft differs from the one the autopilot was tuned for?  node sim/robust.js   writes sim/robust.json
'use strict';
const fs=require('fs'),path=require('path'),cp=require('child_process'),os=require('os'),{WS}=require('./physics.js'),D=require('../cad/out/sim.json');
const C={'As designed':{},'Fans 10% weaker':{real:{fan:.9}},'Fans 25% weaker':{real:{fan:.75}},'Fans 35% weaker':{real:{fan:.65}},'Fans 45% weaker':{real:{fan:.55}},
 '0.5 kg heavier':{real:{mass:.5}},'1 kg heavier':{real:{mass:1}},'Balance 10 mm toward the head':{real:{cg:[0,-.01,0]}},'Balance 10 mm toward the feet':{real:{cg:[0,.01,0]}},'Balance 20 mm toward the head':{real:{cg:[0,-.02,0]}},'Balance 20 mm toward the feet':{real:{cg:[0,.02,0]}},'Balance 10 mm toward the back':{real:{cg:[0,0,.01]}},'Balance 10 mm toward the chest':{real:{cg:[0,0,-.01]}},'Balance 10 mm to one side':{real:{cg:[.01,0,0]}},
 'Wings lift 20% less':{real:{lift:.8}},'Wings lift 20% more':{real:{lift:1.2}},'Twice the body drag':{real:{drag:2}},'Sensors 10 ms late':{delay:.01},'Sensors 20 ms late':{delay:.02},'Sensors 30 ms late':{delay:.03},'Sensors 50 ms late':{delay:.05},'Sense of level off by 1°':{tilt:1},'Sense of level off by 2°':{tilt:2},'Sense of level off by 3°':{tilt:3},
 'Several at once':{delay:.01,tilt:1.5,real:{fan:.9,mass:.3,cg:[.004,.006,.004],lift:.9,drag:1.4}}};
const pick=process.env.CASES?process.env.CASES.split(';'):null,names=Object.keys(C).filter(n=>!pick||pick.includes(n)),N=8;
function flight(o,i){const s=new WS.Sim(D,{gust:1,wind:3,windDir:i*137.5,...o});s.seed=i*7919;let k=0,flew=0;   // land only after 6 s on the wings, so an aircraft that never gets there cannot count as a success
  while(s.t<130&&!s.crashed){if(s.t>1&&k<1)k=1,s.cmd.mode='hover';if(s.t>5&&k<2)k=2,s.cmd.mode='fly';if(s.phase==='fly')flew+=1/240;if(k<3&&flew>6&&s.t>18)k=3,s.cmd.mode='land';s.cmd.turn=k<3&&flew>.5&&flew<4.5?20:0;s.step(1/240);if(k===3&&s.phase==='ground')break}
  return s.saved?'parachute':s.crashed?'crash '+s.phase:!flew?'never flew':s.phase==='ground'?(WS.qrot(s.q,[0,-1,0])[2]>.7?'ok':'tipped'):'still '+s.phase}
if(process.argv[2]){const[c,i]=process.argv[2].split(',').map(Number);process.stdout.write([0,1].map(k=>flight(C[names[c]],i+k)).join('|'))}
else{const q=[],R={};names.forEach((n,c)=>{R[n]=[];for(let i=1;i<=N;i+=2)q.push([c,i])});let live=0;const go=()=>{const j=q.shift();if(!j)return;live++;
  cp.execFile(process.execPath,[__filename,j.join()],(e,so)=>{live--;R[names[j[0]]].push(...(e?['error']:so.split('|')));go();if(!live&&!q.length){const out=names.map(n=>[n,R[n].filter(x=>x==='ok').length,R[n].length]);if(!pick)fs.writeFileSync(path.join(__dirname,'robust.json'),JSON.stringify(out));
    for(const n of names)console.log(n.padEnd(34),R[n].filter(x=>x==='ok').length+'/'+N,R[n].filter(x=>x!=='ok').join(', '))}})};for(let i=0;i<(+process.env.JOBS||Math.max(2,os.cpus().length-2));i++)go()}
