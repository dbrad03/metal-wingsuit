// Runs the design experiments and writes sim/results.json for the simulator page.  node sim/experiments.js [part]
'use strict';
const fs=require('fs'),path=require('path'),cp=require('child_process'),{WS}=require('./physics.js'),D=require('../cad/out/sim.json'),R=WS.RAD;
const parts={
  // level flight power against speed with the blades held open. null = no steady balance found at that speed
  flap0:()=>curve(0), flap8:()=>curve(8), flap15:()=>curve(15),
  takeoff:()=>[0,15].map(f=>takeoff(12,f)),
  solar:()=>[false,true].map(solar=>{const A=WS.aircraft(D,{solar});let b;for(let V=18;V<=22;V+=.5){const x=WS.best(A,V,{main:0});if(!x.fail&&(!b||x.P/V<b.P/b.V))b=x}
    const sun=solar?A.solarW:0;return{solar,mass:A.mass,V:b.V,P:b.P,sun,minutes:A.battery/(b.P-sun+12)/60}}),
};
for(const [w,g] of [[0,0],[0,1],[3,1],[5,1],[6,1],[5,1.5],[8,1.5],[10,2]])for(let k=0;k<5;k++)parts[`wind${w}+${g}_${k}`]=()=>[1,2].map(i=>flight(w,g,2*k+i));   // steady wind + gusts, m/s
function curve(m){const A=WS.aircraft(D),o=[];for(let V=17;V<=24;V++){const b=WS.best(A,V,{main:m,maxRear:45});o.push([V,b.fail?null:Math.round(b.P)])}return o}
function takeoff(zoomV,flap){const s=new WS.Sim(D,{zoomV,flap});let on=false;while(s.t<60&&!s.crashed&&s.phase!=='fly'){if(s.t>1)s.cmd.mode='hover';if(s.t>6){if(!on){on=true;s.used=0}s.cmd.mode='fly'}s.step(1/240)}
  return{flap,seconds:s.t-6,wh:s.used/3600,height:s.p[2],ok:s.phase==='fly'}}
function flight(wind,gust,i){const s=new WS.Sim(D,{gust,wind,windDir:i*137.5});s.seed=i*7919;let k=0,flew=0;   // land only after 6 s on the wings, so an aircraft that never gets there cannot count as a success
  while(s.t<130&&!s.crashed){if(s.t>1&&k<1)k=1,s.cmd.mode='hover';if(s.t>5&&k<2)k=2,s.cmd.mode='fly';if(s.phase==='fly')flew+=1/240;if(k<3&&flew>6&&s.t>18)k=3,s.cmd.mode='land';s.cmd.turn=k<3&&flew>.5&&flew<4.5?20:0;s.step(1/240);if(k===3&&s.phase==='ground')break}
  const up=WS.qrot(s.q,[0,-1,0])[2]>.7;return{end:s.saved?'parachute':s.crashed?'crash':s.phase==='ground'&&flew?(up?'landed':'tipped'):'still flying',phase:s.crashed?s.phase:'',wh:s.used/3600,upsets:s.upsets||0}}
if(process.argv[2]){process.stdout.write(JSON.stringify(parts[process.argv[2]]()))}
else{const names=Object.keys(parts),out={};let left=names.length;const q=[...names],go=()=>{const n=q.shift();if(!n)return;
  cp.execFile(process.execPath,[__filename,n],{maxBuffer:1e7},(e,so)=>{if(e)console.error(n,e.message);else out[n]=JSON.parse(so);if(--left===0){const r={};
    for(const k of names){const m=k.match(/^wind(.*)_/);if(m)(r.gusts=r.gusts||{})[m[1]]=[...((r.gusts||{})[m[1]]||[]),...(out[k]||[])];else r[k]=out[k]}
    fs.writeFileSync(path.join(__dirname,'results.json'),JSON.stringify(r));console.log(JSON.stringify(r,(k,v)=>k==='gusts'?Object.fromEntries(Object.entries(v).map(([g,l])=>[g,l.map(x=>x.end+' '+x.phase).join(', ')])):v,1))}go()})};for(let i=0;i<(+process.env.JOBS||Math.max(2,require('os').cpus().length-2));i++)go()}
