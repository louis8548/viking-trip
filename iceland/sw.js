/* Offline copy of the iceland trip page (same code as ../sw.js). Only the files listed here are handled; photos and videos need a connection. */
const CACHE='iceland-trip-offline-1';
const ROOT=new URL('./',self.location).href;
const DATA=['stories.json','drama.json','drama-extras.json','drive-photos.json','videos/videos.json'].map(f=>ROOT+f);
const LIBS=['firebase-app-compat.js','firebase-database-compat.js'].map(f=>'https://www.gstatic.com/firebasejs/10.12.2/'+f);
const PAGE_WAIT=4000; // weak signal: show the saved page after this many ms

self.addEventListener('install',ev=>ev.waitUntil((async()=>{
  const c=await caches.open(CACHE);
  await c.add(new Request(ROOT,{cache:'no-cache'}));
  await Promise.allSettled([DATA[0],...LIBS].map(u=>c.add(u)));
  await self.skipWaiting();
})()));

self.addEventListener('activate',ev=>ev.waitUntil((async()=>{
  for(const k of await caches.keys())if(k.startsWith('iceland-trip-offline-')&&k!==CACHE)await caches.delete(k);
  await self.clients.claim();
})()));

/* Network first, saved copy when there is no answer. `key` never holds ?trip= or ?view=, so share ids are not stored here. */
async function fresh(ev,key,wait){
  const c=await caches.open(CACHE);
  const net=fetch(ev.request).then(r=>{if(r.ok)ev.waitUntil(c.put(key,r.clone()));return r});
  ev.waitUntil(net.catch(()=>{}));
  const old=await c.match(key);
  if(!old)return net;
  const saved=()=>old;
  return Promise.race([net.then(r=>r.ok?r:old,saved),...(wait?[new Promise(ok=>setTimeout(ok,wait)).then(saved)]:[])]);
}
/* Versioned files that never change: saved copy first. */
async function fixed(ev){
  const c=await caches.open(CACHE),old=await c.match(ev.request.url);if(old)return old;
  const r=await fetch(ev.request.url);if(r.ok)ev.waitUntil(c.put(ev.request.url,r.clone()));return r;
}

self.addEventListener('fetch',ev=>{
  const q=ev.request;if(q.method!=='GET')return;
  const u=new URL(q.url),bare=u.origin+u.pathname;
  if(q.mode==='navigate'){if(bare===ROOT||bare===ROOT+'index.html')ev.respondWith(fresh(ev,ROOT,PAGE_WAIT));return}
  if(DATA.includes(bare)){ev.respondWith(fresh(ev,bare));return}
  if(LIBS.includes(bare)||u.hostname==='fonts.gstatic.com'){ev.respondWith(fixed(ev));return}
  if(u.hostname==='fonts.googleapis.com')ev.respondWith(fresh(ev,q.url,PAGE_WAIT));
});
