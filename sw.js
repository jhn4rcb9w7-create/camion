const C="camion-v1";
// la pagina si chiede sempre al sito (senza la copia di 10 minuti del telefono): così un aggiornamento arriva subito
const fresh=x=>new Request(x,{cache:"no-cache",credentials:"same-origin"});
self.addEventListener("install",e=>{e.waitUntil(caches.open(C).then(c=>c.addAll(["./","index.html","manifest.json","icon-180.png"].map(fresh))));self.skipWaiting()});
self.addEventListener("activate",e=>{e.waitUntil(caches.keys().then(k=>Promise.all(k.filter(x=>x!==C).map(x=>caches.delete(x)))).then(()=>self.clients.claim()))});
// salva nella cache; se è una versione nuova di un file (?v=...), togli quella vecchia
function put(req,res){const u=new URL(req.url);return caches.open(C).then(async c=>{
  if(u.search){try{const ks=await c.keys();for(const k of ks){const ku=new URL(k.url);if(ku.pathname===u.pathname&&ku.search!==u.search)await c.delete(k)}}catch(e){}}
  return c.put(req,res)})}
self.addEventListener("fetch",e=>{const u=new URL(e.request.url);if(e.request.method!=="GET"||u.origin!==location.origin)return;
 const page=e.request.mode==="navigate"||u.pathname.endsWith("/")||u.pathname.endsWith(".html");
 if(page){e.respondWith(fetch(fresh(u.href)).then(r=>{if(r.redirected)return Response.redirect(r.url,302);if(r.ok){const cl=r.clone();caches.open(C).then(c=>c.put(e.request,cl))}return r}).catch(()=>caches.match(e.request).then(r=>r||caches.match("index.html"))));return}
 e.respondWith(caches.match(e.request).then(r=>r||fetch(e.request).then(r=>{if(r.ok){const cl=r.clone();put(e.request,cl)}return r})))});
