// per ogni tratta: gli archi usati (classe, metri, limite, tortuosità, solo-destinazione) per tarare i tempi
const fs=require('fs');const M=require('./cam2.js');
const B={};for(const k of ["nx","ny","ea","eb","el","et","ef","eh","ew","go","gx","gy"]){const b=fs.readFileSync('out/cam-'+k+'.bin');B[k]=b.buffer.slice(b.byteOffset,b.byteOffset+b.length)}
M.camBuild(B);const C=M.CAM;C.J=4;C.DI=8;C.CM=[1,1,1.05,1.2,1.4,1.8];
const VB=[80,72,55,45,38,28];
const T=JSON.parse(fs.readFileSync(process.argv[2]));const out=[];
function sinu(e){const a=C.ea[e],b=C.eb[e];const p=[C.nx[a],C.ny[a]];for(let i=C.go[e];i<C.go[e+1];i++)p.push(C.gx[i],C.gy[i]);p.push(C.nx[b],C.ny[b]);
  const cx=Math.cos(C.ny[a]/1e5*Math.PI/180);let L=0;for(let k=2;k<p.length;k+=2)L+=Math.hypot((p[k]-p[k-2])*cx,p[k+1]-p[k-1]);const D=Math.hypot((p[p.length-2]-p[0])*cx,p[p.length-1]-p[1]);return D>0?L/D:1}
for(const r of T){const [a,b,km,s,ax,ay,bx,by]=r;
  const R=M.camRoute({x:ax,y:ay},{x:bx,y:by},{H:4,W:18,sp:72});if(!R){out.push(null);continue}
  const E=[];for(const q of R.seq){const f=Math.abs(q.f1-q.f0);if(f<=0)continue;const e=q.e,c=C.ef[e]>>3,dest=(C.ef[e]&3)===2?1:0;
    const et=C.et[e]-(dest?600:0),v=C.el[e]/Math.max(et,0.01)*3.6;const cap=v<VB[c]-0.5?v/0.95:0;// limite di velocità del cartello
    E.push([e,c,+(C.el[e]*f).toFixed(1),+cap.toFixed(1),+sinu(e).toFixed(3),dest,+f.toFixed(3)])}
  out.push({a,b,ttkm:km,tts:s,km:R.km,snap:R.snapA+R.snapB,E})}
fs.writeFileSync(process.argv[3],JSON.stringify(out));console.log('done',out.length);
