const CACHE='wheelspinner-v2';
self.addEventListener('install',e=>{self.skipWaiting()});
self.addEventListener('activate',e=>{e.waitUntil(caches.keys().then(ks=>Promise.all(ks.filter(k=>k!==CACHE).map(k=>caches.delete(k)))).then(()=>self.clients.claim()))});
self.addEventListener('fetch',e=>{
  const url=new URL(e.request.url);
  if(e.request.method!=='GET'||url.origin!==location.origin)return;
  if(url.pathname.startsWith('/lang/')){
    e.respondWith(caches.open(CACHE).then(async c=>{
      const hit=await c.match(e.request);
      const net=fetch(e.request).then(r=>{if(r.ok)c.put(e.request,r.clone());return r}).catch(()=>hit);
      return hit||net;
    }));
    return;
  }
  if(e.request.mode==='navigate'){
    e.respondWith(caches.open(CACHE).then(async c=>{
      const hit=await c.match('/');
      const net=fetch(e.request).then(r=>{if(r.ok)c.put('/',r.clone());return r}).catch(()=>hit);
      return hit||net;
    }));
  }
});
