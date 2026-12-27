// All sound is synthesised here: wind, rain, jets, drums, plucked strings. Writes a stereo wav.
import {writeFileSync} from 'fs';
const SR=44100,D=34.5,N=Math.floor(SR*D),L=new Float32Array(N),R=new Float32Array(N);let sd=7;const rnd=()=>{sd=(sd*1664525+1013904223)>>>0;return sd/2147483648-1};
const cl=(x,a=0,b=1)=>Math.min(b,Math.max(a,x));
/** Value at time t from [time, value] points. */
const env=(P,t)=>{if(t<=P[0][0])return P[0][1];for(let i=1;i<P.length;i++)if(t<P[i][0]){const k=(t-P[i-1][0])/(P[i][0]-P[i-1][0]);return P[i-1][1]+(P[i][1]-P[i-1][1])*k}return P.at(-1)[1]};
/** Noise through a moving band filter. */
const wash=(amp,freq,q,pan=()=>0)=>{let l=0,b=0,l2=0,b2=0;for(let i=0;i<N;i++){const t=i/SR,a=env(amp,t);if(a<=0){l=b=l2=b2=0;continue}const f=2*Math.sin(Math.PI*cl(freq(t),30,7000)/SR),go=(x,lo,ba)=>{lo+=f*ba;const h=x-lo-q*ba;ba+=f*h;return[lo,ba]};[l,b]=go(rnd(),l,b);[l2,b2]=go(rnd(),l2,b2);const p=pan(t);L[i]+=b*a*(1-p*.6);R[i]+=b2*a*(1+p*.6)}};
const add=(t0,d,f,p=0)=>{const s=Math.floor(t0*SR);for(let i=0;i<d*SR&&s+i<N;i++){const v=f(i/SR);L[s+i]+=v*(1-p*.6);R[s+i]+=v*(1+p*.6)}};
const drum=(t,a=1,f=58)=>{let ph=0;add(t,1.2,u=>{ph+=2*Math.PI*f*(1+2.2*Math.exp(-u*32))/SR;return a*(Math.sin(ph)*Math.exp(-u*4.6)*.75+rnd()*Math.exp(-u*70)*.25)})};
const click=(t,a=.25,f=1900,p=0)=>add(t,.12,u=>a*(Math.sin(2*Math.PI*f*u)+.6*Math.sin(2*Math.PI*f*2.76*u)+rnd()*.5)*Math.exp(-u*48),p);
const pluck=(t,f,a=.28,p=0)=>{const n=Math.round(SR/f),b=Array.from({length:n},rnd);let k=0,pv=0;add(t,3.2,u=>{const v=b[k],w=(v+pv)*.4982;pv=v;b[k]=w;k=(k+1)%n;return v*a*Math.min(1,u*400)},p)};
const tone=(t,d,f,a,at=.02)=>{let ph=0;add(t,d,u=>{ph+=2*Math.PI*(typeof f==='function'?f(u):f)/SR;return a*Math.sin(ph)*Math.min(1,u/at)*Math.min(1,(d-u)/(d*.5))})};
const W=t=>420+170*Math.sin(t*.9)+110*Math.sin(t*2.3+1);
wash([[0,0],[.8,.10],[5.5,.12],[6.1,.42],[7.6,.24],[8,.17],[10.8,.17],[12.6,.17],[12.7,.08],[15.2,.09],[21.4,.12],[21.45,0],[21.9,0],[23,.08],[25,.10],[31,.12],[34.4,0]],W,.32,t=>Math.sin(t*.7)*.7);
wash([[0,0],[1,.035],[18,.045],[21.4,.045],[21.45,0],[22,.03],[25,.018],[34,0]],()=>5200,1.1);
wash([[0,.05],[5,.05],[5.05,.20],[6.2,.24],[7.9,.13],[8,.04],[10.7,.02],[10.8,0]],t=>240+(t>6?180*Math.sin(t*47):0),.7);
wash([[10.8,0],[10.85,.18],[12.5,.42],[12.6,0]],t=>700+900*(t-10.8),.12);
wash([[16.28,0],[16.6,.16],[16.68,.95],[17.4,.45],[18,.38],[21.4,.52],[21.42,0],[21.8,.10],[22.1,.60],[23.6,.42],[24.4,.05],[24.6,0]],t=>t<16.68?200+900*(t-16.28):t<21.4?330+60*Math.sin(t*19):270,.8);
wash([[16.28,0],[16.67,.10],[16.7,.30],[17.3,.05],[18,.07],[21.4,.12],[21.42,0],[22,.10],[24,.02],[24.4,0]],t=>2600+500*Math.sin(t*8),.5);
add(8.45,.5,u=>.28*Math.sin(2*Math.PI*(880+500*u)*u)*Math.exp(-u*9));drum(8.45,.45,90);
for(const t of[12.95,13.3])drum(t,.35,44);tone(12.95,2.2,u=>55+55*cl(u),.10,.6);
[220,330,495,660].forEach((f,i)=>tone(13.6+i*.02,1.5,f,.075));click(13.6,.3,2400);click(14.15,.18,1500);
for(let i=0;i<5;i++){const t=15.62+i*.105;click(t,.32,1500+i*170,-.6);click(t+.03,.32,1580+i*170,.6);tone(t,.16,u=>240+900*u,.08)}
drum(15.22,.6);drum(16.68,1.15,40);drum(16.70,.7,72);
for(let b=0;b<14;b++){const t=17.75+b*.25;if(t<21.2)drum(t,[.62,.22,.38,.5][b%4],[56,80,72,56][b%4])}
[[18,110],[18.75,130.8],[19.5,146.8],[20.25,164.8],[20.8,196]].forEach(([t,f],i)=>{for(const m of[1,1.5,2])tone(t,i<3?.95:.75,f*m,.055,.05)});
drum(21.42,1.3,36);drum(21.43,.8,60);click(21.42,.5,700);
tone(21.95,2.4,u=>150-34*u,.12,.2);drum(23.95,.5,46);
for(let i=0;i<5;i++)click(24.95+(4-i)*.13,.15,1250-i*90,i%2?.5:-.5);
for(let i=0;i<5;i++)add(24.72+i*.24,.1,u=>rnd()*.12*Math.exp(-u*45),-.5);
tone(26.95,.16,u=>620+1500*u,.10);tone(27.13,.24,u=>880+900*u,.09);
[[24.9,220],[25.8,261.6],[26.4,329.6],[27.6,293.7],[28.4,392],[29.0,440],[29.45,392],[29.9,329.6],[30.5,293.7],[31.2,220],[31.22,329.6],[31.24,440],[32,523.3],[32.6,440],[33,659.3]].forEach(([t,f],i)=>pluck(t,f,.30,(i%3-1)*.5));
drum(31.2,1,42);[110,164.8,220,277.2].forEach(f=>tone(31.2,3.2,f,.06,.5));
// short room echo, soft clip
for(const c of[L,R]){const o=Float32Array.from(c);for(const[d,g]of[[.083,.18],[.131,.13],[.211,.09]]){const k=Math.floor(d*SR);for(let i=k;i<N;i++)c[i]+=o[i-k]*g}}
const o=Buffer.alloc(44+N*4);o.write('RIFF',0);o.writeUInt32LE(36+N*4,4);o.write('WAVEfmt ',8);o.writeUInt32LE(16,16);o.writeUInt16LE(1,20);o.writeUInt16LE(2,22);o.writeUInt32LE(SR,24);o.writeUInt32LE(SR*4,28);o.writeUInt16LE(4,32);o.writeUInt16LE(16,34);o.write('data',36);o.writeUInt32LE(N*4,40);
let pk=0;for(let i=0;i<N;i++){const f=cl((D-i/SR)/.5);const a=Math.tanh(L[i]*1.1)*f,b=Math.tanh(R[i]*1.1)*f;pk=Math.max(pk,Math.abs(a),Math.abs(b));if(!(a===a&&b===b))throw Error('NaN at '+i/SR);o.writeInt16LE(a*30000|0,44+i*4);o.writeInt16LE(b*30000|0,46+i*4)}writeFileSync(process.argv[2],o);console.log('peak',pk.toFixed(2));
