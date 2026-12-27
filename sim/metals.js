// Fly every blade metal and thickness with the wings bending.  node sim/metals.js   writes sim/metals.json
'use strict';
const fs=require('fs'),path=require('path'),cp=require('child_process'),{WS}=require('./physics.js'),D=require('../cad/out/sim.json'),dir=path.join(__dirname,'../fem/out/web');
const tags=fs.readdirSync(dir).filter(f=>f.endsWith('.bin')).map(f=>f.slice(0,-4)),N=4;
function flight(tag,i){const b=fs.readFileSync(path.join(dir,tag+'.bin')),F=JSON.parse(b.subarray(4,4+b.readUInt32LE(0))),s=new WS.Sim(D,{gust:1,wind:3,windDir:i*137.5,sheet:{total:F.total,at:F.at}});s.flex=new WS.Flex(F);s.seed=i*7919;let k=0,flew=0,tip=0;
  while(s.t<130&&!s.crashed){if(s.t>1&&k<1)k=1,s.cmd.mode='hover';if(s.t>5&&k<2)k=2,s.cmd.mode='fly';if(s.phase==='fly')flew+=1/240;if(k<3&&flew>6&&s.t>18)k=3,s.cmd.mode='land';s.cmd.turn=k<3&&flew>.5&&flew<4.5?20:0;s.step(1/240);tip=Math.max(tip,...s.flex.tip.map(Math.abs));if(k===3&&s.phase==='ground')break}
  return{end:s.crashed||(!flew?'never flew':s.phase==='ground'?(WS.qrot(s.q,[0,-1,0])[2]>.7?'ok':'tipped'):'still '+s.phase),tip:Math.round(tip*1e3),t:Math.round(s.t)}}
if(process.argv[2])process.stdout.write(JSON.stringify(flight(process.argv[2],+process.argv[3])));
else{const q=[],R={};for(const t of tags){R[t]=[];for(let i=1;i<=N;i++)q.push([t,i])}let live=0;const go=()=>{const j=q.shift();if(!j)return;live++;cp.execFile(process.execPath,[__filename,...j],(e,o)=>{live--;R[j[0]].push(e?{end:'error'}:JSON.parse(o));go();
  if(!live&&!q.length){fs.writeFileSync(path.join(__dirname,'metals.json'),JSON.stringify(Object.fromEntries(tags.map(t=>[t,[R[t].filter(x=>x.end==='ok').length,N,Math.max(...R[t].map(x=>x.tip||0))]]))));for(const t of tags)console.log(t.padEnd(12),R[t].map(x=>`${x.end} (${x.tip} mm, ${x.t} s)`).join(', '))}})};for(let i=0;i<(+process.env.JOBS||Math.max(2,require('os').cpus().length-2));i++)go()}
