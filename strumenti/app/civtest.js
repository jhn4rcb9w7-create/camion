// prova la ricerca indirizzi su campioni veri ANNCSU: distanza dal punto giusto
const {chromium}=require('playwright');const http=require('http'),fs=require('fs'),path=require('path');
const srv=http.createServer((q,r)=>{const f=path.join(__dirname,'app',decodeURIComponent(q.url.split('?')[0]));fs.readFile(f,(e,d)=>{if(e){r.writeHead(404);r.end()}else{r.writeHead(200,{'content-type':f.endsWith('.html')?'text/html':(f.endsWith('.json')?'application/json':'application/octet-stream')});r.end(d)}})}).listen(Number(process.env.PORT||8794));
(async()=>{const b=await chromium.launch();const pg=await b.newPage();
pg.on('pageerror',e=>console.log('PAGEERR',e.message));
await pg.goto('http://localhost:'+(process.env.PORT||8794)+'/index.html');await pg.click('[data-tab=viaggio]');await pg.waitForFunction(()=>GEO.state==="ready",null,{timeout:60000});
const T=JSON.parse(fs.readFileSync(process.argv[2]));const out=[];
for(const t of T){const g=await pg.evaluate(async q=>{try{const g=await geocode(q);return g&&{lvl:g.lvl,label:g.label,x:g.x,y:g.y,near:g.near}}catch(e){return {err:e.message}}},t.q);
  let d=null;if(g&&g.x!=null&&t.x!=null){const cx=Math.cos(t.y*Math.PI/180);d=Math.round(Math.hypot((g.x-t.x)*cx,g.y-t.y)*111200)}
  out.push(Object.assign({},t,{g,d}))}
fs.writeFileSync(process.argv[3],JSON.stringify(out,null,0));
const lv={};let ok30=0,ok100=0,ok500=0;for(const o of out){const l=o.g?o.g.lvl:'null';lv[l]=(lv[l]||0)+1;if(o.d!=null&&o.d<=30)ok30++;if(o.d!=null&&o.d<=100)ok100++;if(o.d!=null&&o.d<=500)ok500++}
console.log('n',out.length,'lvl',JSON.stringify(lv),'<=30m',ok30,'<=100m',ok100,'<=500m',ok500);
await b.close();srv.close()})();
