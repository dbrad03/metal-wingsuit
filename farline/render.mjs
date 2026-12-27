import {chromium} from 'playwright';import {execSync} from 'child_process';import {mkdirSync,rmSync,readFileSync,writeFileSync} from 'fs';
const dir=import.meta.dirname,es=(i,o)=>execSync(`NODE_PATH=${dir}/../viewer/node_modules ${dir}/../viewer/node_modules/.bin/esbuild ${dir}/src/${i} --bundle --format=iife --outfile=${o} --log-level=error`);es('main.js','film.js');es('export.js','export.js');
mkdirSync(dir+'/out',{recursive:true});rmSync('fr',{recursive:true,force:true});mkdirSync('fr');
const b=await chromium.launch({args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']});let bad=0;
const pg=async()=>{const p=await b.newPage({viewport:{width:1280,height:720}});p.on('pageerror',e=>{bad++;console.log('ERR',e.message)});p.on('console',m=>m.type()==='error'&&(bad++,console.log('CON',m.text().slice(0,300))));return p};
{const p=await pg();await p.setContent('<body>');await p.addScriptTag({path:'export.js'});for(const n of['iri','seven','seven_open']){const[s,k]=await p.evaluate(n=>glb(n),n);writeFileSync(`${dir}/out/${n}.glb`,Buffer.from(s,'base64'));console.log(n,k,'parts')}await p.close()}
const FPS=24,N=Math.floor(34.5*FPS),K=4,t0=Date.now();
await Promise.all([...Array(K)].map(async(_,k)=>{const p=await pg();await p.setContent(`<style>body{margin:0}${readFileSync(dir+'/player.css')}</style><div class=stage><canvas id=c></canvas><div class=ttl id=l>FARLINE</div><div class=sub id=s></div></div>`);await p.addScriptTag({path:'film.js'});
 await p.evaluate(()=>{window.F=Film.make(c,{w:1280,h:720});window.go=t=>{F.frame(t);const u=Film.SUBS.find(x=>t>=x[0]&&t<x[1]);s.textContent=u?u[2]:'';l.style.opacity=Math.max(0,Math.min(1,(t-Film.TITLE[0])/.35,(34.3-t)/.3))}});
 for(let i=k;i<N;i+=K){await p.evaluate(t=>go(t),i/FPS);await p.screenshot({path:`fr/${String(i).padStart(4,'0')}.jpg`,type:'jpeg',quality:94})}}));
await b.close();console.log(N,'frames',((Date.now()-t0)/1000).toFixed(0)+'s','errors',bad);
execSync(`node ${dir}/sound.mjs snd.wav`,{stdio:'inherit'});
execSync(`ffmpeg -y -loglevel error -framerate 24 -i fr/%04d.jpg -i snd.wav -c:v libx264 -crf 18 -preset slow -pix_fmt yuv420p -c:a aac -b:a 192k -movflags +faststart -shortest ${dir}/out/farline_catch.mp4`,{stdio:'inherit'});
execSync(`ffmpeg -y -loglevel error -i ${dir}/out/farline_catch.mp4 -vf "fps=1,scale=426:-1,tile=6x6" -frames:v 1 grid.jpg && ffprobe -v error -show_entries stream=codec_name,duration -of csv ${dir}/out/farline_catch.mp4; ls -la ${dir}/out`,{stdio:'inherit'});
