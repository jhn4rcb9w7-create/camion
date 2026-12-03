const CAM={state:"idle",J:0,DI:8,CM:[1,1,1.05,1.2,1.4,1.8],DP:600};
const CAM_V={et:"2"};// versione dei file che cambiano (il telefono li riscarica)
const CAM_FILES=["nx","ny","ea","eb","el","et","ef","eh","ew","go","gx","gy"];
async function ensureCam(){
  if(CAM.state!=="idle")return CAM.ready;
  CAM.state="loading";
  CAM.ready=(async()=>{
    try{
      const bufs=await Promise.all(CAM_FILES.map(k=>camFetch("cam-"+k+".wasm"+(CAM_V[k]?"?v="+CAM_V[k]:""))));
      const B={};CAM_FILES.forEach((k,i)=>B[k]=bufs[i]);
      camBuild(B);CAM.state="ready";
    }catch(e){CAM.state="error";CAM.err=String(e&&e.message||e)}
    return CAM.state==="ready";
  })();
  return CAM.ready;
}
const CAM_TOT=46e6;CAM.got=0;
function camProg(){const b=document.querySelector('[data-act=trip-plan]');const pc=Math.min(99,Math.round(CAM.got/CAM_TOT*100));if(b&&b.disabled)b.textContent="Scarico le strade camion "+pc+"%…";const n=document.getElementById("camprog");if(n)n.textContent=pc+"%"}
async function camFetch(f){
  for(let tent=0;tent<3;tent++){
    try{
      const ctl=typeof AbortController!=="undefined"?new AbortController():null;const to=setTimeout(()=>ctl&&ctl.abort(),180000);
      const r=await fetch(f,ctl?{signal:ctl.signal}:{});if(!r.ok)throw new Error("file "+f+" ("+r.status+")");
      let buf;
      if(r.body&&r.body.getReader){const rd=r.body.getReader();const parts=[];let len=0;
        for(;;){const {done,value}=await rd.read();if(done)break;parts.push(value);len+=value.length;CAM.got+=value.length;camProg()}
        const u=new Uint8Array(len);let o=0;for(const p of parts){u.set(p,o);o+=p.length}buf=u.buffer}
      else{buf=await r.arrayBuffer();CAM.got+=buf.byteLength;camProg()}
      clearTimeout(to);return buf;
    }catch(e){if(tent===2)throw e;await new Promise(r=>setTimeout(r,1500))}
  }
}
function camBuild(B){
  const nx=new Int32Array(B.nx),ny=new Int32Array(B.ny),ea=new Uint32Array(B.ea),eb=new Uint32Array(B.eb);
  const el=new Float32Array(B.el),et=new Float32Array(B.et),ef=new Uint8Array(B.ef),eh=new Uint8Array(B.eh),ew=new Uint8Array(B.ew);
  const go=new Uint32Array(B.go),gx=new Int32Array(B.gx),gy=new Int32Array(B.gy);
  const n=nx.length,m=ea.length;
  // adiacenza: per ogni nodo gli archi uscenti (id arco, bit alto = percorso al contrario)
  const deg=new Uint32Array(n+1);
  for(let e=0;e<m;e++){deg[ea[e]+1]++;if(!((ef[e]>>2)&1))deg[eb[e]+1]++}
  for(let i=0;i<n;i++)deg[i+1]+=deg[i];
  const pos=deg.slice(0,n),adj=new Int32Array(deg[n]);
  for(let e=0;e<m;e++){adj[pos[ea[e]]++]=e;if(!((ef[e]>>2)&1))adj[pos[eb[e]]++]=~e}
  // griglia per agganciare un punto alla strada più vicina (celle 0,02°)
  const G=2000,cell=(x,y)=>Math.floor(x/G)*100000+Math.floor(y/G);
  // griglia compatta (poca memoria, anche su iPhone): due passate, conteggio e riempimento
  const idx=new Map();let nk=0;const cnt=[];
  const each=(e,f)=>{let last=-1;const v=(x,y)=>{const k=cell(x,y);if(k!==last){last=k;f(k)}};v(nx[ea[e]],ny[ea[e]]);for(let i=go[e];i<go[e+1];i++)v(gx[i],gy[i]);v(nx[eb[e]],ny[eb[e]])};
  for(let e=0;e<m;e++)each(e,k=>{let j=idx.get(k);if(j===undefined){j=nk++;idx.set(k,j);cnt.push(0)}cnt[j]++});
  const st=new Uint32Array(nk+1);for(let j=0;j<nk;j++)st[j+1]=st[j]+cnt[j];
  const fill=st.slice(0,nk),ge=new Int32Array(st[nk]);
  for(let e=0;e<m;e++)each(e,k=>{ge[fill[idx.get(k)]++]=e});
  const grid={get:k=>{const j=idx.get(k);return j===undefined?undefined:ge.subarray(st[j],st[j+1])}};
  Object.assign(CAM,{n,m,nx,ny,ea,eb,el,et,ef,eh,ew,go,gx,gy,off:deg,adj,grid,cell,G});
}
// punti della geometria di un arco, da a verso b, in coordinate intere (1e-5 gradi)
function camEdgePts(e,C){
  C=C||CAM;const a=C.ea[e],b=C.eb[e],s=C.go[e],t=C.go[e+1];
  const out=new Array(4+2*(t-s));let k=0;out[k++]=C.nx[a];out[k++]=C.ny[a];
  for(let i=s;i<t;i++){out[k++]=C.gx[i];out[k++]=C.gy[i]}
  out[k++]=C.nx[b];out[k++]=C.ny[b];return out;
}
function camAllowed(e,H,W){
  const h=CAM.eh[e],w=CAM.ew[e];
  return !((h>0&&h<Math.round(H*10))||(w>0&&w/2<W));
}
// aggancia (lon,lat) all'arco più vicino: {e, frac, d (m)}
function camSnap(lon,lat){
  const x=Math.round(lon*1e5),y=Math.round(lat*1e5),cx=Math.cos(lat*Math.PI/180),K=1.11195;// metri per unità
  let best=null;
  for(let r=0;r<=6&&(!best||best.d>r*CAM.G*K*0.7);r++){
    for(let i=-r;i<=r;i++)for(let j=-r;j<=r;j++){
      if(Math.max(Math.abs(i),Math.abs(j))!==r)continue;
      const l=CAM.grid.get(CAM.cell(x+i*CAM.G,y+j*CAM.G));if(!l)continue;
      for(const e of l){
        if(CAM.ef[e]&2)continue;// solo destinazione: non agganciare lì se c'è altro
        const p=camEdgePts(e);let acc=0,tot=0;const seg=[];
        for(let k=2;k<p.length;k+=2){const dx=(p[k]-p[k-2])*cx,dy=p[k+1]-p[k-1];const L=Math.hypot(dx,dy);seg.push(L);tot+=L}
        for(let k=2,s=0;k<p.length;k+=2,s++){
          const ax=p[k-2]*cx,ay=p[k-1],bx=p[k]*cx,by=p[k+1],px=x*cx,py=y;
          const dx=bx-ax,dy=by-ay,L2=dx*dx+dy*dy;let t=L2?((px-ax)*dx+(py-ay)*dy)/L2:0;t=Math.max(0,Math.min(1,t));
          const d=Math.hypot(px-ax-t*dx,py-ay-t*dy)*K;
          if(!best||d<best.d)best={e,frac:tot?(acc+t*seg[s])/tot:0,d,x:(ax+t*dx)/cx,y:ay+t*dy};
          acc+=seg[s];
        }
      }
    }
  }
  return best;
}
// percorso camion tra due punti {x:lon,y:lat}; opt {H,W,sp}
function camRoute(A,B,opt){
  const H=opt.H||4,W=opt.W||18,SPF=72/(opt.sp||72);
  const sa=camSnap(A.x,A.y),sb=camSnap(B.x,B.y);if(!sa||!sb)return null;
  const n=CAM.n,dist=new Float64Array(n).fill(Infinity),prevE=new Int32Array(n).fill(0),done=new Uint8Array(n);
  const PEN=7200;// tratto vietato al tuo camion: penalità 2 ore (usato solo se non c'è altra strada)
  const JN=CAM.J??0,DI=(CAM.DI??0)/1000;const CM=CAM.CM||[1,1,1,1,1,1];const DP=CAM.DP??600;// strade "solo destinazione": 10 minuti in più nel costo, per non passarci se non serve
  const cost=e=>CAM.et[e]*SPF*CM[CAM.ef[e]>>3]+CAM.el[e]*DI+((CAM.ef[e]>>3)>=2?JN:0)+((CAM.ef[e]&3)===2?DP:0)+(camAllowed(e,H,W)?0:PEN);
  const ACC=30/3.6;// avvicinamento dal punto alla strada
  // heap binario
  let hk=new Float64Array(1<<16),hv=new Int32Array(1<<16),hn=0;
  const push=(k,v)=>{if(hn===hk.length){const k2=new Float64Array(hn*2);k2.set(hk);hk=k2;const v2=new Int32Array(hn*2);v2.set(hv);hv=v2}let i=hn++;while(i>0){const p=(i-1)>>1;if(hk[p]<=k)break;hk[i]=hk[p];hv[i]=hv[p];i=p}hk[i]=k;hv[i]=v};
  const pop=()=>{const v=hv[0];const k=hk[--hn],vv=hv[hn];let i=0;for(;;){let c=2*i+1;if(c>=hn)break;if(c+1<hn&&hk[c+1]<hk[c])c++;if(hk[c]>=k)break;hk[i]=hk[c];hv[i]=hv[c];i=c}hk[i]=k;hv[i]=vv;return v};
  const bx=Math.round(B.x*1e5),by=Math.round(B.y*1e5),cx=Math.cos(B.y*Math.PI/180);
  const hz=i=>Math.hypot((CAM.nx[i]-bx)*cx,CAM.ny[i]-by)*1.11195/(110/3.6);
  const g=new Float64Array(n).fill(Infinity);
  const seed=(node,t,e)=>{if(t<g[node]){g[node]=t;prevE[node]=e;push(t+hz(node),node)}};
  // partenza: dal punto agganciato verso i due estremi dell'arco
  const e0=sa.e,ow0=(CAM.ef[e0]>>2)&1,t0=sa.d/ACC;
  seed(CAM.eb[e0],t0+cost(e0)*(1-sa.frac),-1);
  if(!ow0)seed(CAM.ea[e0],t0+cost(e0)*sa.frac,-2);
  // arrivo: dai due estremi dell'arco di destinazione
  const e1=sb.e,ow1=(CAM.ef[e1]>>2)&1,t1=sb.d/ACC;
  const goal=new Map();goal.set(CAM.ea[e1],t1+cost(e1)*sb.frac);if(!ow1)goal.set(CAM.eb[e1],Math.min(goal.get(CAM.eb[e1])??Infinity,t1+cost(e1)*(1-sb.frac)));
  let best=Infinity,bestNode=-1;
  // stesso arco: percorso diretto lungo l'arco
  let direct=null;if(e0===e1&&(sb.frac>=sa.frac||!ow0))direct=t0+t1+cost(e0)*Math.abs(sb.frac-sa.frac);
  while(hn){
    const u=pop();if(done[u])continue;done[u]=1;
    const gu=g[u];if(gu+hz(u)>=Math.min(best,direct??Infinity))break;
    const gl=goal.get(u);if(gl!==undefined&&gu+gl<best){best=gu+gl;bestNode=u}
    for(let k=CAM.off[u];k<CAM.off[u+1];k++){
      let e=CAM.adj[k],rev=e<0;if(rev)e=~e;
      const v=rev?CAM.ea[e]:CAM.eb[e];if(done[v])continue;
      const nt=gu+cost(e);if(nt<g[v]){g[v]=nt;prevE[v]=rev?~e:e;push(nt+hz(v),v)}
    }
  }
  if(direct!=null&&direct<=best)return camLeg([{e:e0,f0:sa.frac,f1:sb.frac}],sa,sb,SPF,H,W);
  if(bestNode<0)return null;
  // ricostruisci la sequenza di archi
  const seq=[];let u=bestNode;
  while(true){const pe=prevE[u];if(pe===-1||pe===-2)break;const rev=pe<0,e=rev?~pe:pe;seq.push({e,f0:rev?1:0,f1:rev?0:1});u=rev?CAM.eb[e]:CAM.ea[e]}
  seq.reverse();
  seq.unshift(prevE[u]===-1?{e:e0,f0:sa.frac,f1:1}:{e:e0,f0:sa.frac,f1:0});
  seq.push(bestNode===CAM.ea[e1]?{e:e1,f0:0,f1:sb.frac}:{e:e1,f0:1,f1:sb.frac});
  return camLeg(seq,sa,sb,SPF,H,W);
}
// costruisce km, ore, polilinea e avvisi da una sequenza di pezzi d'arco
function camLeg(seq,sa,sb,SPF,H,W){
  const pts=[],cumH=[];let km=sa.d*1.3/1000,h=sa.d*1.3/1000/30,warn=[];
  pts.push([sa.x/1e5,sa.y/1e5]);cumH.push(h);
  for(const s of seq){
    const f=Math.abs(s.f1-s.f0);if(f<=0)continue;
    const e=s.e;km+=CAM.el[e]*f/1000;
    const dt=(CAM.et[e]*SPF*f+((CAM.ef[e]>>3)>=2?(CAM.J??0)*f:0))/3600;
    if(!camAllowed(e,H,W)){const p=camEdgePts(e);warn.push({x:p[0]/1e5,y:p[1]/1e5,h:CAM.eh[e]/10,w:CAM.ew[e]/2})}
    // punti dell'arco tra f0 e f1
    const p=camEdgePts(e);const L=[0];for(let k=2;k<p.length;k+=2)L.push(L[L.length-1]+Math.hypot(p[k]-p[k-2],p[k+1]-p[k-1]));
    const tot=L[L.length-1]||1;const at=fr=>{const d=fr*tot;let k=1;while(k<L.length-1&&L[k]<d)k++;const t=(d-L[k-1])/((L[k]-L[k-1])||1);return[(p[2*k-2]+(p[2*k]-p[2*k-2])*t)/1e5,(p[2*k-1]+(p[2*k+1]-p[2*k-1])*t)/1e5]};
    const lo=Math.min(s.f0,s.f1),hi=Math.max(s.f0,s.f1);const inner=[];
    for(let k=1;k<L.length-1;k++){const fr=L[k]/tot;if(fr>lo&&fr<hi)inner.push([p[2*k]/1e5,p[2*k+1]/1e5])}
    if(s.f1<s.f0)inner.reverse();
    const h0=h;inner.concat([at(s.f1)]).forEach((q,i,arr)=>{pts.push(q);cumH.push(h0+dt*(i+1)/arr.length)});
    h+=dt;
  }
  const tail=sb.d*1.3/1000;km+=tail;h+=tail/30;pts.push([sb.x/1e5,sb.y/1e5]);cumH.push(h);
  return{km,h,pts,cumH,warn,snapA:sa.d,snapB:sb.d,seq};
}
if(typeof module!=="undefined")module.exports={CAM,camBuild,camRoute,camSnap,camEdgePts,camAllowed};
module.exports.camLeg=camLeg;
