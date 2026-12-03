const {chromium}=require('playwright');const http=require('http'),fs=require('fs'),path=require('path');
const PORT=Number(process.env.PORT||8796);
const srv=http.createServer((q,r)=>{const f=path.join(__dirname,'app',decodeURIComponent(q.url.split('?')[0]));fs.readFile(f,(e,d)=>{if(e){r.writeHead(404);r.end()}else{r.writeHead(200,{'content-type':f.endsWith('.html')?'text/html':(f.endsWith('.json')?'application/json':'application/octet-stream')});r.end(d)}})}).listen(PORT);
(async()=>{const b=await chromium.launch();const pg=await b.newPage();pg.on('pageerror',e=>console.log('PAGEERR',e.message));
await pg.goto('http://localhost:'+PORT+'/index.html');await pg.click('[data-tab=viaggio]');await pg.waitForFunction(()=>GEO.state==="ready",null,{timeout:60000});
for(const q of process.argv.slice(2)){const r=await pg.evaluate(async q=>{const p=findPlace(q);const g=await geocode(q);
  return {p:p&&{n:p.n,c:p.c,p:p.p,x:p.x,y:p.y,ist:p.ist,addr:p.addr,cands:(p.cands||[]).slice(0,4).map(c=>c.n+"/"+c.c+"/"+c.p)},g:g&&{lvl:g.lvl,label:g.label,x:g.x,y:g.y}}},q);
  console.log(q,'=>',JSON.stringify(r))}
await b.close();srv.close()})();
