/* Prometheus without a signal: keeps the page, the map and every plan on the device.
   Page, scripts and data: newest from the network, or the saved copy when there is no answer in a few seconds.
   Plan files (p/, their address changes with their content) and satellite pictures: saved copy first.
   offline.js asks for every plan once, so they are all here before they are needed. */
const SHELL='prom-shell-1',PLANS='prom-plans-1',SAT='prom-sat-1',KEEP=[SHELL,PLANS,SAT];
const ROOT=new URL('./',self.location).href;
const CORE=['./','store.js','view3d.js','offline.js','three.min.js','OrbitControls.js','qr.js','h2c.js','jspdf.js','basemap.json','parcels.txt','parcel-info.json','streets.json','manifest.webmanifest','icon.svg','favicon-32.png','data/keys.json','data/pub.bin','data/plans.bin','data/live.json','data/inbox.json'];
const FONT=/^https:\/\/fonts\.(googleapis|gstatic)\.com\//;
const wait=ms=>new Promise(r=>setTimeout(r,ms));
/* saved copies carry the time they were saved, so the page can say how old they are */
async function stamp(r,extra){const h=new Headers(r.headers);h.set('x-saved',h.get('x-saved')||String(Date.now()));if(extra)h.set(extra,'1');h.delete('content-encoding');return new Response(await r.arrayBuffer(),{status:200,headers:h})}
async function save(cache,key,r){const c=await caches.open(cache);await c.put(key,await stamp(r));
  const u=new URL(key);if(cache!==SAT&&u.search)for(const k of await c.keys())if(k.url!==key&&k.url.split('?')[0]===key.split('?')[0])await c.delete(k)}
const find=async(cache,key)=>{const c=await caches.open(cache);return await c.match(key)||await c.match(key,{ignoreSearch:true})};

self.addEventListener('install',e=>{self.skipWaiting();e.waitUntil((async()=>{
  await Promise.all(CORE.map(async f=>{const u=new URL(f,ROOT).href;for(let i=0;i<3;i++){try{const r=await fetch(u,{cache:'no-cache'});if(r.ok){await save(SHELL,u,r);return}if(r.status===404)return}catch{}await wait(800*(i+1))}throw new Error('not saved: '+f)}))})())});
self.addEventListener('activate',e=>e.waitUntil((async()=>{for(const k of await caches.keys())if(k.startsWith('prom-')&&!KEEP.includes(k))await caches.delete(k);await self.clients.claim()})()));

let slow=0;   // after one request gets no answer in time, the next half minute uses the saved copies at once
async function netFirst(e,req,key,ms){
  const net=fetch(req).then(async r=>{if(r.ok){const c=r.clone();e.waitUntil(save(SHELL,key,c).catch(()=>{}))}return r});
  net.then(()=>{slow=0},()=>{});let late=false;
  const first=await Promise.race([net.catch(()=>null),wait(Date.now()<slow?0:ms).then(()=>{late=true;return null})]);
  if(first&&(first.ok||first.status===404))return first;
  const old=await find(SHELL,key);if(late&&old&&Date.now()>=slow)slow=Date.now()+30000;if(old)return stamp(old,'x-offline');
  return first||net}
async function cacheFirst(e,req,key,cache){
  const c=await caches.open(cache),hit=await c.match(key);if(hit)return hit;
  try{const r=await fetch(req);if(r.ok){const k=r.clone();e.waitUntil(save(cache,key,k).catch(()=>{}))}return r}
  catch(x){const old=await c.match(key,{ignoreSearch:true});if(old)return old;throw x}}
/* the lettering must never hold up a page: 3 seconds, then the phone's own font */
async function font(e,url){const c=await caches.open(SHELL),hit=await c.match(url);if(hit)return hit;
  const net=fetch(url,{mode:'cors',credentials:'omit'}).then(r=>{if(r.ok){const k=r.clone();e.waitUntil(save(SHELL,url,k).catch(()=>{}))}return r}).catch(()=>null);
  return await Promise.race([net,wait(3000).then(()=>null)])||new Response('',{status:200,headers:{'content-type':/googleapis/.test(url)?'text/css':'font/woff2'}})}

self.addEventListener('fetch',e=>{const q=e.request;if(q.method!=='GET')return;
  if(FONT.test(q.url)){e.respondWith(font(e,q.url));return}
  if(!q.url.startsWith(ROOT))return;
  const u=new URL(q.url),path=u.href.split(/[?#]/)[0].slice(ROOT.length);
  if(path==='sw.js')return;
  if(path.startsWith('p/')){e.respondWith(cacheFirst(e,q,u.href,PLANS));return}
  if(path.startsWith('sat/')){e.respondWith(cacheFirst(e,q,ROOT+path,SAT));return}
  if(q.mode==='navigate'){if(path===''||path==='index.html')e.respondWith(netFirst(e,new Request(ROOT,{cache:'no-cache'}),ROOT,4000));return}
  const v=u.searchParams.get('v');e.respondWith(netFirst(e,q,ROOT+path+(v?'?v='+v:''),path.startsWith('data/')?6000:4000))});
