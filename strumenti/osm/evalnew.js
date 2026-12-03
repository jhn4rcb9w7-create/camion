// valuta i tempi nuovi: percorso + tempo come nell'app, contro TomTom camion
const fs=require('fs');const M=require('./camp.js');
const etf=process.argv[2]||'out/cam-et2.bin';
const B={};for(const k of ["nx","ny","ea","eb","el","et","ef","eh","ew","go","gx","gy"]){const b=fs.readFileSync(k==='et'?etf:'out/cam-'+k+'.bin');B[k]=b.buffer.slice(b.byteOffset,b.byteOffset+b.length)}
M.camBuild(B);
const q=(a,p)=>{a=a.slice().sort((x,y)=>x-y);return a[Math.min(a.length-1,Math.floor(p*a.length))]};
const T=JSON.parse(fs.readFileSync('truth1000.json'));const rr=[],rk=[],rall=[];
for(const r of T){const [a,b,km,s,ax,ay,bx,by]=r;const R=M.camRoute({x:ax,y:ay},{x:bx,y:by},{H:4,W:18,sp:72});if(!R)continue;
  const kr=R.km/km,tr=R.h*3600/s;rall.push(tr);if(Math.abs(kr-1)<0.03)rr.push(tr);rk.push(kr)}
console.log('naz all n',rall.length,'median %s p90|log| %s',q(rall,.5).toFixed(3),q(rall.map(x=>Math.abs(Math.log(x))),.9).toFixed(3));
console.log('naz km-match n',rr.length,'median %s p90|log| %s',q(rr,.5).toFixed(3),q(rr.map(x=>Math.abs(Math.log(x))),.9).toFixed(3),'km ratio median',q(rk,.5).toFixed(3));
const K=JSON.parse(fs.readFileSync('kleg.json'));const TT=JSON.parse(fs.readFileSync('ktt.json'));const KR=JSON.parse(fs.readFileSync('kroutes.json'));
const out=[];
K.forEach(([a,b,ax,ay,bx,by],i)=>{const R=M.camRoute({x:ax,y:ay},{x:bx,y:by},{H:4,W:18,sp:72});const t=TT[String(i)];
  out.push([a.slice(0,14),b.slice(0,14),R.km.toFixed(1),(KR[i].km).toFixed(1),t?(t[0]/1000).toFixed(1):'-',Math.round(R.h*60),t?Math.round(t[1]/60):'-',t?(R.h*3600/t[1]).toFixed(2):'-'].join(' '))});
console.log('reg: a b newkm oldkm ttkm newmin ttmin ratio');console.log(out.join('\n'));
