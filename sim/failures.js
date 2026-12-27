// Break one thing in flight and see whether it still lands.  node sim/failures.js   writes sim/failures.json
// Each fault strikes at four moments: hovering at 3 m, climbing away, cruising, and hovering down to land. The order after a fault is always "land".
'use strict';
const fs=require('fs'),path=require('path'),cp=require('child_process'),{WS}=require('./physics.js'),D=require('../cad/out/sim.json'),N=4,R=Math.PI/180;
if(process.env.LIGHT){D.mass-=.4;D.battery_wh*=2/3}   // LIGHT=1: 0.8 kg of batteries instead of 1.2
const WHEN=['hover','climb','cruise','landing'];
const fans=f=>s=>f.forEach(i=>s.failFan(i));
// jam: share of the front blades on the left wing that stick at `at` degrees. told: the flight computer sees the real angle
const jam=(share,at,told)=>s=>{const f=s.fly;let cmd=s.dmc[0];s.fly=function(dt){if(!told)this.dmc=[cmd,this.dmc[1]];f.call(this,dt);cmd=this.dmc[0];this.dmc=[cmd*(1-share)+share*at*R,this.dmc[1]]}};
// foot: the left nozzle (both: both) sticks at `at` degrees, or where it is when at is null. told: the flight computer knows, from a position sensor
const foot=(at,both,told)=>s=>{const a=at==null?s.bt:at*R;s.btJam=[a,both?a:null];s.btTold=!!told};
const freeze=T=>s=>{const f=s.fly,t0=s.t;s.fly=function(dt){if(this.t-t0>T)f.call(this,dt)}};
const C={
 'One of 2 batteries, one per wing':fans([0,1,2,3,4,5,6,7,8,9]),
 'One of 2 batteries, shared between wings':fans([0,3,4,7,9,10,13,14,17,18]),
 'One of 4 batteries, shared between wings':fans([0,7,10,17,8]),
 'One of 4 batteries, both on one wing':fans([0,1,2,3,8]),
 'One wing\'s front blades jam shut':jam(1,0,false),
 'One wing\'s front blades jam shut, computer told':jam(1,0,true),
 'One wing\'s front blades jam open':jam(1,30,false),
 'One wing\'s front blades jam open, computer told':jam(1,30,true),
 'One blade jams shut':jam(.25,0,false),
 'One blade jams open':jam(.25,30,false),
 'One blade jams where it is':s=>jam(.25,s.dmc[0]/R,false)(s),
 'One wing\'s front blades jam where they are, computer told':s=>jam(1,s.dmc[0]/R,true)(s),
 'One blade jams open, computer told':jam(.25,30,true),
 'One blade servo runs away, then is switched off':s=>{const f=s.fly,t0=s.t;let cmd=s.dmc[0];s.fly=function(dt){const on=this.t-t0<.15;this.dmc=[cmd,this.dmc[1]];f.call(this,dt);cmd=this.dmc[0];this.dmc=[cmd*.75+.25*(on?30*R:0),this.dmc[1]]}},
 'One foot servo runs away, then is switched off':s=>{const f=s.fly,t0=s.t;let a=s.bt;s.fly=function(dt){f.call(this,dt);a=this.t-t0<.15?Math.min(a+280*R*dt,30*R):a*Math.exp(-dt/.1);this.btJam=[a,null]}},   // drives toward full swing for 0.15 s, then the spring centres it
 'One foot nozzle jams straight':foot(0),
 'One foot nozzle jams at 30 degrees':foot(30),
 'One foot nozzle jams at 30 degrees, computer told':foot(30,false,true),   // the computer then switches its fan off
 'One foot nozzle jams at 20 degrees, computer told':foot(20,false,true),
 'One foot nozzle jams where it is':foot(null),
 'One foot nozzle jams at 30 degrees, its fan switched off':s=>{foot(30)(s);s.failFan(8)},
 'Both foot nozzles jam straight':foot(0,true),
 'Both foot nozzles jam straight, computer told':foot(0,true,true),
 'Both foot nozzles jam at 30 degrees':foot(30,true),
 'Flight computer stops for 0.1 s':freeze(.1),
 'Flight computer stops for 0.3 s':freeze(.3),
 'Flight computer stops for 1 s':freeze(1),
 'Flight computer stops for 2 s':freeze(2),
 'Flight computer stops for good':freeze(1e9),
 'All fans stop, computer still on':fans([...Array(20).keys()])};
function flight(name,when,i){const s=new WS.Sim(D,{gust:.75,wind:4,windDir:i*137.5,...JSON.parse(process.env.OPT||'{}')});s.seed=i*7919;let k=0,flew=0,tF=0,low=0;
  const hit=()=>{C[name](s);tF=s.t};
  while(s.t<130&&!s.crashed){if(s.t>1&&k<1)k=1,s.cmd.mode='hover';
    if(k===1&&s.t>5){if(when==='hover'){hit();k=4;s.cmd.mode='land'}else k=2,s.cmd.mode='fly'}
    if(s.phase==='fly')flew+=1/240;
    if(k===2&&!tF&&(when==='climb'&&s.phase==='push'||when==='cruise'&&flew>3))hit();
    if(k===2&&flew>(when==='cruise'?9:6))k=4,s.cmd.mode='land';
    if(k===4&&!tF&&s.phase==='land'&&++low>720)hit();
    s.step(1/240);if(k===4&&s.phase==='ground')break}
  const up=WS.qrot(s.q,[0,-1,0])[2]>.7;return{end:s.saved?'parachute':s.crashed?'crash':s.phase==='ground'?(up?'ok':'tipped'):'still '+s.phase,hit:s.crashed?+WS.norm(s.v).toFixed(1):0,after:+(s.t-tF).toFixed(1)}}
if(process.argv[2])process.stdout.write(JSON.stringify(flight(process.argv[2],process.argv[3],+process.argv[4])));
else{const out=path.join(__dirname,'failures.json'),only=process.env.ONLY&&new RegExp(process.env.ONLY),q=[],O={},old=only?JSON.parse(fs.readFileSync(out)):{};for(const n in C){if(only&&!only.test(n))continue;O[n]={};for(const w of WHEN){O[n][w]=[];for(let i=1;i<=N;i++)q.push([n,w,i])}}let live=0;
  const go=()=>{const j=q.shift();if(!j)return;live++;cp.execFile(process.execPath,[__filename,...j.map(String)],(e,o)=>{live--;O[j[0]][j[1]][j[2]-1]=e?{end:'error'}:JSON.parse(o);go();
    if(!live&&!q.length){if(!process.env.LIGHT&&!process.env.OPT)fs.writeFileSync(out,JSON.stringify(Object.fromEntries(Object.keys(C).map(n=>[n,O[n]||old[n]]).filter(x=>x[1]))));console.log(''.padEnd(50),WHEN.map(w=>w.padEnd(9)).join(''));for(const n in O)console.log(n.padEnd(50),WHEN.map(w=>(O[n][w].filter(x=>x.end==='ok').length+'/'+N).padEnd(9)).join(''),WHEN.flatMap(w=>O[n][w]).filter(x=>x.end==='parachute').length+' by parachute',[...new Set(WHEN.flatMap(w=>O[n][w].filter(x=>x.end!=='ok'&&x.end!=='parachute').map(x=>x.end+(x.hit?' '+x.hit.toFixed(0):''))))].slice(0,5).join(', '))}})};for(let i=0;i<(+process.env.JOBS||Math.max(2,require('os').cpus().length-2));i++)go()}
