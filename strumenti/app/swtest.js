// prova del service worker: la pagina nuova arriva subito anche se il telefono ha una copia di 10 minuti; senza rete l'app si apre lo stesso
const {chromium}=require('playwright');const http=require('http'),fs=require('fs'),path=require('path');
const SW=fs.readFileSync(process.argv[2]||require('path').join(__dirname,'..','..','sw.js'),'utf8');let ver='A';const PORT=8811;
const page=()=>`<!doctype html><html><head><meta charset="utf-8"><title>t</title></head><body><div id="v">${ver}</div><script>if("serviceWorker"in navigator)navigator.serviceWorker.register("sw.js")</script></body></html>`;
const srv=http.createServer((q,r)=>{const p=q.url.split('?')[0];
  if(p==='/sw.js'){r.writeHead(200,{'content-type':'text/javascript','cache-control':'max-age=600'});return r.end(SW)}
  if(p==='/'||p==='/index.html'){r.writeHead(200,{'content-type':'text/html','cache-control':'max-age=600'});return r.end(page())}
  if(p==='/sub'){r.writeHead(301,{location:'/'});return r.end()}
  if(p==='/manifest.json'){r.writeHead(200,{'content-type':'application/json','cache-control':'max-age=600'});return r.end('{}')}
  if(p==='/icon-180.png'){r.writeHead(200,{'content-type':'image/png','cache-control':'max-age=600'});return r.end('x')}
  r.writeHead(404);r.end()}).listen(PORT);
let fails=0;const ok=(c,m)=>{console.log((c?'OK   ':'FAIL ')+m);if(!c)fails++};
(async()=>{const b=await chromium.launch();const ctx=await b.newContext();const pg=await ctx.newPage();
 await pg.goto(`http://localhost:${PORT}/`);await pg.evaluate(()=>navigator.serviceWorker.ready);await pg.reload();
 ok(await pg.evaluate(()=>!!navigator.serviceWorker.controller),'service worker attivo');
 ok(await pg.textContent('#v')==='A','versione A');
 ver='B';await pg.reload();
 ok(await pg.textContent('#v')==='B','nuova versione subito (era '+await pg.textContent('#v')+')');
 ver='C';await pg.goto(`http://localhost:${PORT}/index.html`);
 ok(await pg.textContent('#v')==='C','index.html nuova subito');
 await pg.goto(`http://localhost:${PORT}/sub`);
 ok(pg.url()===`http://localhost:${PORT}/`&&await pg.textContent('#v')==='C','indirizzo che rimanda alla pagina: '+pg.url());
 await ctx.setOffline(true);await pg.reload();
 ok(await pg.textContent('#v').catch(()=>null)==='C','senza rete si apre lo stesso');
 await pg.goto(`http://localhost:${PORT}/?q=1`).catch(()=>{});
 ok(await pg.textContent('#v').catch(()=>null)==='C','senza rete, altro indirizzo: pagina salvata');
 await ctx.setOffline(false);
 console.log(fails?'FALLITE '+fails:'TUTTO OK');await b.close();srv.close()})().catch(e=>{console.log('ERR',e.message);process.exit(1)});
