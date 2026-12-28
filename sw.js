const C='horoofy-v9';
const CORE=['./','index.html','manifest.webmanifest','icon-192.png','icon-512.png','apple-touch-icon.png','favicon.png','baloo.woff2'];
self.addEventListener('install',e=>{e.waitUntil(caches.open(C).then(c=>Promise.all(CORE.map(u=>c.add(u).catch(()=>{})))));self.skipWaiting()});
self.addEventListener('activate',e=>{e.waitUntil(caches.keys().then(k=>Promise.all(k.filter(x=>x!==C).map(x=>caches.delete(x)))).then(()=>self.clients.claim()))});
self.addEventListener('fetch',e=>{const r=e.request;if(r.method!=='GET')return;
 if(r.mode==='navigate'){e.respondWith(fetch(r).then(x=>{const y=x.clone();caches.open(C).then(c=>c.put(r,y));return x}).catch(()=>caches.match(r).then(m=>m||caches.match('index.html'))));return}
 /* v8: الأصوات: تشتغل من الكاش فوراً، وتتحدّث من النت في الخلفية لو اتولّدت من جديد */
 if(/\/audio\/[^/]+\.mp3$/.test(new URL(r.url).pathname)){e.respondWith(caches.open(C).then(c=>c.match(r).then(m=>{const net=fetch(r).then(x=>{if(x.ok)c.put(r,x.clone());return x}).catch(()=>m);return m||net})));return}
 e.respondWith(caches.match(r).then(m=>m||fetch(r).then(x=>{if(x.ok&&(r.url.startsWith(self.location.origin)||/fonts\.(googleapis|gstatic)\.com/.test(r.url))){const y=x.clone();caches.open(C).then(c=>c.put(r,y))}return x})))});
