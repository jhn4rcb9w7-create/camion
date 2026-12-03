// guida con più tappe: fermo in un cortile lontano dal punto, ripartenza da sola, "Sono arrivato", ripresa dopo Fine, niente ricalcolo vicino alla tappa
const {chromium}=require('playwright');const http=require('http'),fs=require('fs'),path=require('path');
const PORT=Number(process.env.PORT||8799);
const srv=http.createServer((q,r)=>{const f=path.join(__dirname,'app',decodeURIComponent(q.url.split('?')[0]));fs.readFile(f,(e,d)=>{if(e){r.writeHead(404);r.end()}else{const ct=f.endsWith('.html')?'text/html':f.endsWith('.json')?'application/json':f.endsWith('.js')?'text/javascript':'application/octet-stream';r.writeHead(200,{'content-type':ct});r.end(d)}})}).listen(PORT);
const STOPS=JSON.parse(process.argv[2]||'["Lodi, Corso Roma 50","Crema, Via Mazzini 20","Cremona, Via Dante 100","Piacenza"]');
let fails=0;const ok=(c,m)=>{console.log((c?'OK   ':'FAIL ')+m);if(!c)fails++};
(async()=>{const b=await chromium.launch({args:['--use-gl=swiftshader','--enable-webgl','--ignore-gpu-blocklist']});
const ctx=await b.newContext({viewport:{width:390,height:844},geolocation:{latitude:45.31,longitude:9.50},permissions:['geolocation']});
const pg=await ctx.newPage();pg.on('pageerror',e=>{console.log('PAGEERR',e.message);fails++});
await pg.goto('http://localhost:'+PORT+'/index.html');await pg.click('[data-tab=viaggio]');
await pg.evaluate(()=>{try{localStorage.removeItem('nav.prog')}catch(e){};window.speechSynthesis&&(speechSynthesis.speak=()=>{})});
await pg.waitForFunction(()=>GEO.state==="ready",null,{timeout:60000});
await pg.evaluate(()=>ensureCam());await pg.waitForFunction(()=>CAM.state==="ready",null,{timeout:120000});
const plan=await pg.evaluate(async(L)=>{const t=tripGet();t.stops=L.map(n=>({name:n,stop:30}));t.stops[0].stop=0;t.km=L.slice(1).map(()=>"");t.plan=null;tripSave();const p=await planTrip();t.plan=p;tripSave();MV.edit=false;render();
  return p.error||{km:Math.round(p.km),stops:p.stops.map(s=>s&&s.label+" ["+s.lvl+"]")}},STOPS);
console.log('giro',JSON.stringify(plan));
await pg.evaluate(()=>{window.NAV_STYLE_URL={version:8,sources:{},layers:[{id:'bg',type:'background',paint:{'background-color':'#e8ecef'}}]};NAV.said=[];const o=navSay;window.navSay=(t,f)=>{NAV.said.push(t);};});
// partenza vera dal punto di partenza (GPS del telefono finto)
const s0=await pg.evaluate(()=>{const p=tripPts(tripGet());return{x:p[0].x,y:p[0].y}});
await ctx.setGeolocation({latitude:s0.y,longitude:s0.x,accuracy:5});
await pg.click('[data-act=nav-go]');
await pg.waitForFunction(()=>NAV.r&&NAV.r.man,null,{timeout:60000});
ok(await pg.evaluate(()=>NAV.target)===1,'parto dalla partenza: vado alla tappa 1');
// guido lungo il percorso fino a 150 m dalla fine, poi entro in un cortile a 150 m dal punto e resto fermo 25 s
const r1=await pg.evaluate(async()=>{if(NAV.wid!=null){navigator.geolocation.clearWatch(NAV.wid);NAV.wid=null}
  const R=NAV.r;let t=Date.now();
  for(let s=0;s<R.len-150;s+=60){const p=navAt(R,s);t+=4000;navFix({x:p.x,y:p.y,acc:5,hd:p.b,v:15,t})}
  const reroutes=NAV.said.filter(x=>/Ricalcolo/.test(x)).length;
  const d=R.dest,k=Math.cos(d.y*Math.PI/180);const yard={x:d.x+150/(111320*k),y:d.y};// 150 m a est del punto
  NAV.stopMs=1500;for(let i=0;i<4;i++){t+=4000;navFix({x:yard.x,y:yard.y,acc:8,v:0,t})}
  await new Promise(r=>setTimeout(r,1700));navFix({x:yard.x,y:yard.y,acc:8,v:0,t:t+4000});
  return{arrived:NAV.arrived,target:NAV.target,reroutes,changedRoute:NAV.r!==R,bot:document.getElementById('nbot').innerText.replace(/\n/g,' | '),said:NAV.said.slice(-2)}});
console.log(JSON.stringify(r1));
ok(r1.arrived&&r1.target===1,'fermo nel cortile a 150 m: tappa 1 raggiunta');
ok(!r1.changedRoute,'vicino alla tappa non ricalcola');
await pg.screenshot({path:'navtmp/t3-arrivo1.png'});
// riparto: mi allontano di 400 m a 30 km/h, deve andare da solo alla tappa 2
const r2=await pg.evaluate(async()=>{const a=NAV.arrPos;const k=Math.cos(a.y*Math.PI/180);let t=Date.now()+60000;
  for(let i=1;i<=8;i++){t+=2000;navFix({x:a.x+i*60/(111320*k),y:a.y,acc:5,hd:90,v:8,t})}
  await new Promise(r=>setTimeout(r,300));
  for(let i=0;i<100&&(!NAV.r||NAV.arrived||NAV.target!==2);i++)await new Promise(r=>setTimeout(r,200));
  return{target:NAV.target,arrived:NAV.arrived,said:NAV.said.slice(-3),saved:localStorage.getItem('nav.prog')}});
console.log(JSON.stringify(r2));
ok(r2.target===2&&!r2.arrived,'ripartito da solo verso la tappa 2');
await pg.waitForFunction(()=>NAV.r&&NAV.r.dest&&NAV.target===2,null,{timeout:60000});
await pg.waitForTimeout(500);
// tasto "Sono arrivato" quando sono vicino: guido fino a 800 m dalla tappa 2 e lo tocco
await pg.evaluate(()=>{const R=NAV.r;let t=Date.now()+200000;for(let s=0;s<R.len-800;s+=80){const p=navAt(R,s);t+=4000;navFix({x:p.x,y:p.y,acc:5,hd:p.b,v:15,t})}});
const btn=await pg.evaluate(()=>{const b=document.querySelector('[data-act=nav-here]');return b?b.innerText:null});
ok(btn&&/Sono arrivato/.test(btn),'tasto grande vicino alla tappa: '+btn);
await pg.screenshot({path:'navtmp/t3-tasto.png'});
await pg.click('[data-act=nav-here]');
const r3=await pg.evaluate(()=>({arrived:NAV.arrived,target:NAV.target,ban:document.getElementById('nban').innerText.replace(/\n/g,' | '),bot:document.getElementById('nbot').innerText.replace(/\n/g,' | ')}));
console.log(JSON.stringify(r3));
ok(r3.arrived&&r3.target===2&&/Vai alla prossima/.test(r3.bot),'"Sono arrivato": tappa 2 fatta, tasto Vai alla prossima');
await pg.screenshot({path:'navtmp/t3-arrivo2.png'});
// chiudo la guida (Fine) e la riapro da qui: deve riprendere dalla tappa 3, non dalla partenza
const here=await pg.evaluate(()=>({x:NAV.pos.x,y:NAV.pos.y}));
await pg.click('[data-act=nav-end]');
await ctx.setGeolocation({latitude:here.y,longitude:here.x,accuracy:5});
await pg.click('[data-act=nav-go]');
await pg.waitForFunction(()=>NAV.r&&NAV.r.man,null,{timeout:60000});
const r4=await pg.evaluate(()=>({target:NAV.target,said:NAV.said.slice(-1)}));
console.log(JSON.stringify(r4));
ok(r4.target===3,'riaperta la guida: riprende dalla tappa 3');
// senza progressi salvati, vicino alla tappa 2: va alla 3 (non alla partenza)
await pg.click('[data-act=nav-end]');
await pg.evaluate(()=>localStorage.removeItem('nav.prog'));
const st2=await pg.evaluate(()=>{const p=tripPts(tripGet());return{x:p[2].x,y:p[2].y}});
await ctx.setGeolocation({latitude:st2.y+0.002,longitude:st2.x,accuracy:5});
await pg.waitForTimeout(4500);// il telefono può ridare la posizione di 4 s prima
await pg.click('[data-act=nav-go]');
await pg.waitForFunction(()=>NAV.r&&NAV.r.man,null,{timeout:60000});
const rN2=await pg.evaluate(()=>({target:NAV.target,pos:NAV.pos&&[NAV.pos.x,NAV.pos.y],stops:NAV.stops.map(q=>q&&[q.x,q.y]),d:NAV.stops.map(q=>q&&Math.round(dM([NAV.pos.x,NAV.pos.y],[q.x,q.y]))),saved:localStorage.getItem('nav.prog'),me:ME.pos}));console.log(JSON.stringify(rN2));
ok(rN2.target===3,'vicino alla tappa 2 senza ricordi: va alla tappa 3');
// in mezzo al tratto 2-3 senza ricordi: va alla tappa 3
await pg.click('[data-act=nav-end]');
const mid=await pg.evaluate(()=>{const p=tripPts(tripGet());return{x:(p[2].x+p[3].x)/2,y:(p[2].y+p[3].y)/2}});
await ctx.setGeolocation({latitude:mid.y,longitude:mid.x,accuracy:5});
await pg.waitForTimeout(4500);
await pg.click('[data-act=nav-go]');
await pg.waitForFunction(()=>NAV.r&&NAV.r.man,null,{timeout:60000});
ok(await pg.evaluate(()=>NAV.target)===3,'a metà del tratto verso la tappa 3: va alla tappa 3');
// uscita di strada lontano dalla tappa: ricalcola, senza inversione a U
const r5=await pg.evaluate(async()=>{const R0=NAV.r;let t=Date.now()+900000;
  const p=navAt(R0,Math.min(R0.len-3000,4000));navFix({x:p.x,y:p.y,acc:5,hd:p.b,v:15,t});
  const k=Math.cos(p.y*Math.PI/180),br=(p.b+90)*Math.PI/180;const q={x:p.x+Math.sin(br)*250/(111320*k),y:p.y+Math.cos(br)*250/110540};
  await new Promise(r=>setTimeout(r,5200));t+=3000;
  navFix({x:q.x,y:q.y,acc:8,hd:p.b,v:15,t});navFix({x:q.x+0.0001,y:q.y,acc:8,hd:p.b,v:15,t:t+1000});
  for(let i=0;i<100&&NAV.r===R0;i++)await new Promise(r=>setTimeout(r,200));
  const R=NAV.r;const b0=R.pts.length>3?brg(R.pts[0],R.pts[Math.min(5,R.pts.length-1)]):null;
  return{changed:R!==R0,said:NAV.said.slice(-2),firstBearingDiff:b0==null?null:Math.round(Math.abs(adiff(p.b,b0)))}});
console.log(JSON.stringify(r5));
ok(r5.changed,'fuori strada lontano dalla tappa: ricalcola');
await pg.click('[data-act=nav-end]');
console.log(fails?'FALLITE '+fails:'TUTTO OK');
await b.close();srv.close();process.exit(fails?1:0)})();
