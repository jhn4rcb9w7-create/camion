import sys
s=open('ore-guida.html',encoding='utf-8').read()
head='''<!doctype html><html lang="it"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="apple-mobile-web-app-capable" content="yes"><meta name="mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-status-bar-style" content="default">
<meta name="apple-mobile-web-app-title" content="Camion">
<link rel="manifest" href="manifest.json"><link rel="apple-touch-icon" href="icon-180.png">
<meta name="theme-color" content="#f5f5f7">
'''
s=head+s
a='''  if(!dl){toast("Il download non è disponibile qui");return}
  const t=tripGet();'''
assert a in s
s=s.replace(a,'''  const t=tripGet();
  if(!dl){const fn=("viaggio-"+norm(t.stops[0].name).split(" ")[0]+"-"+norm(t.stops[t.stops.length-1].name).split(" ").slice(-1)[0]+".gpx").replace(/[^a-z0-9.-]/g,"");const f=new File([g],fn,{type:"application/gpx+xml"});try{if(navigator.canShare&&navigator.canShare({files:[f]})){await navigator.share({files:[f]});return}}catch(e){if(e&&e.name==="AbortError")return}const a=document.createElement("a");a.href=URL.createObjectURL(f);a.download=fn;document.body.appendChild(a);a.click();a.remove();toast("File GPX salvato");return}''')
s+='<script>if("serviceWorker"in navigator)navigator.serviceWorker.register("sw.js").catch(()=>{})</script>'
open('app/index.html','w',encoding='utf-8').write(s)
