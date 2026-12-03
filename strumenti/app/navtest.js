// prova il navigatore in simulazione: istruzioni, voce, mappa
const {chromium}=require('playwright');const http=require('http'),fs=require('fs'),path=require('path');
const PORT=Number(process.env.PORT||8797);
const srv=http.createServer((q,r)=>{const f=path.join(__dirname,'app',decodeURIComponent(q.url.split('?')[0]));fs.readFile(f,(e,d)=>{if(e){r.writeHead(404);r.end()}else{const ct=f.endsWith('.html')?'text/html':f.endsWith('.json')?'application/json':f.endsWith('.js')?'text/javascript':f.endsWith('.css')?'text/css':'application/octet-stream';r.writeHead(200,{'content-type':ct});r.end(d)}})}).listen(PORT);
const A=process.argv[2]||"Cremona",B=process.argv[3]||"Modena",OUT=process.argv[4]||"navshot";
(async()=>{const b=await chromium.launch({args:['--use-gl=swiftshader','--enable-webgl','--ignore-gpu-blocklist']});
const ctx=await b.newContext({viewport:{width:390,height:844},deviceScaleFactor:1,geolocation:{latitude:45.1,longitude:10.4},permissions:['geolocation']});
const pg=await ctx.newPage();pg.on('pageerror',e=>console.log('PAGEERR',e.message));pg.on('console',m=>{if(m.type()==='error')console.log('CONSOLE',m.text().slice(0,200))});
await pg.goto('http://localhost:'+PORT+'/index.html');await pg.click('[data-tab=viaggio]');
await pg.waitForFunction(()=>GEO.state==="ready",null,{timeout:60000});
await pg.evaluate(()=>ensureCam());await pg.waitForFunction(()=>CAM.state==="ready",null,{timeout:120000});
const plan=await pg.evaluate(async([a,b])=>{const t=tripGet();t.stops=[{name:a,stop:0},{name:b,stop:0}];t.km=[""];t.plan=null;tripSave();const p=await planTrip();t.plan=p;tripSave();MV.edit=false;render();return p.error||{km:p.km,drive:p.totalDrive/60000}},[A,B]);
console.log('plan',JSON.stringify(plan));
await pg.screenshot({path:OUT+'-0route.png'});
await pg.evaluate(()=>{window.NAV_STYLE_URL={version:8,sources:{},layers:[{id:'bg',type:'background',paint:{'background-color':'#e8ecef'}}]}});
await pg.click('[data-act=nav-sim]');
await pg.waitForFunction(()=>NAV.r&&NAV.r.man,null,{timeout:60000});
await pg.waitForFunction(()=>NAMES.ok,null,{timeout:60000});await pg.waitForTimeout(500);
const man=await pg.evaluate(()=>NAV.r.man.map(m=>[Math.round(m.s),m.type,m.dir,Math.round(m.a||0),m.ex||"",nmShow(m.name),manSay(m)]));
console.log('maneuvers',man.length);for(const m of man)console.log(JSON.stringify(m));
console.log('map',await pg.evaluate(()=>({map:!!NAV.map,ready:NAV.mapReady,cv:!!NAV.cv})));
await pg.waitForTimeout(1500);await pg.screenshot({path:OUT+'-1start.png'});
await pg.evaluate(()=>{NAV.simX=25});
for(let k=2;k<6;k++){await pg.waitForTimeout(6000);await pg.screenshot({path:OUT+'-'+k+'.png'});
  console.log('t',k,await pg.evaluate(()=>({s:Math.round(NAV.s),len:Math.round(NAV.r.len),mi:NAV.mi,on:NAV.onroute,ban:document.getElementById('nban').innerText.replace(/\n/g,' | ')})))}
console.log('said',JSON.stringify(await pg.evaluate(()=>NAV.said)));
await b.close();srv.close()})();
