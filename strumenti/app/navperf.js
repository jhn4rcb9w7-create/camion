const {chromium}=require('playwright');const http=require('http'),fs=require('fs'),path=require('path');
const PORT=8799;
const srv=http.createServer((q,r)=>{const f=path.join(__dirname,'app',decodeURIComponent(q.url.split('?')[0]));fs.readFile(f,(e,d)=>{if(e){r.writeHead(404);r.end()}else{r.writeHead(200);r.end(d)}})}).listen(PORT);
(async()=>{const b=await chromium.launch();const pg=await b.newPage();pg.on('pageerror',e=>console.log('PAGEERR',e.message));
await pg.goto('http://localhost:'+PORT+'/index.html');await pg.click('[data-tab=viaggio]');
await pg.waitForFunction(()=>GEO.state==="ready",null,{timeout:60000});await pg.evaluate(()=>ensureCam());await pg.waitForFunction(()=>CAM.state==="ready",null,{timeout:120000});
await pg.evaluate(()=>namesLoad());await pg.waitForFunction(()=>NAMES.ok,null,{timeout:60000});
for(const [a,bb] of [["Milano","Napoli"],["Cremona","Modena"],["Mantova","Verona"],["Torino","Bari"]]){
  const r=await pg.evaluate(async([a,bb])=>{const A=await geocode(a),B=await geocode(bb);let t0=performance.now();const R=camRoute(A,B,{H:4,W:18,sp:72});const t1=performance.now();navPrep(R,B);const t2=performance.now();
    const c={};for(const m of R.man)c[m.type]=(c[m.type]||0)+1;return{km:Math.round(R.km),route:Math.round(t1-t0),prep:Math.round(t2-t1),seq:R.seq.length,pts:R.pts.length,man:R.man.length,types:c,ring:[...RING.values()].filter(Boolean).length}},[a,bb]);
  console.log(a,'->',bb,JSON.stringify(r))}
await b.close();srv.close()})();
