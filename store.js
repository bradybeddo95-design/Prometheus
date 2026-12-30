/* Prometheus: public viewing, editor sign-in and shared saving for the static crew site.
   Anyone can view: data/keys.json holds the public key "open", which reads data/pub.bin, p/*.bin and the "pub" half of
   data/live.json. Gate and lockbox codes are masked in all of those. The full copies (data/plans.bin and the "full" half
   of data/live.json) need the private data key, which comes from an editor code or the crew passcode:
   data/editors.json has one wrapped box per editor {data key, GitHub key, name, role}.
   The sync publishes plans; editors write data/live.json. */
(function(){
'use strict';
const host=location.hostname,seg=location.pathname.split('/').filter(Boolean)[0]||'';
const GH=window.PROM_REPO||{owner:host.split('.')[0],repo:seg&&!/\.html?$/.test(seg)?seg:host,branch:'main'};
const API='https://api.github.com/repos/'+GH.owner+'/'+GH.repo;
const SES='prom_session',PEND='prom_pending',ITER=600000;
const enc=new TextEncoder(),dec=new TextDecoder(),SC=crypto.subtle;
const err=(code,message)=>{const e=new Error(message||code);e.code=code;return e};
const clone=o=>o==null?o:JSON.parse(JSON.stringify(o));
const get=k=>{try{return JSON.parse(localStorage.getItem(k)||'null')}catch{return null}};
const put=(k,v)=>{try{v==null?localStorage.removeItem(k):localStorage.setItem(k,JSON.stringify(v))}catch{}};
const b64=b=>{b=new Uint8Array(b);let r='';for(let i=0;i<b.length;i+=0x8000)r+=String.fromCharCode.apply(null,b.subarray(i,i+0x8000));return btoa(r)};
const unb64=s=>Uint8Array.from(atob(String(s).replace(/\s/g,'')),c=>c.charCodeAt(0));
const rnd=n=>crypto.getRandomValues(new Uint8Array(n));

/* ---------- crypto: file = 12-byte iv + AES-GCM(gzip(text)) ---------- */
const aes=raw=>SC.importKey('raw',raw,'AES-GCM',false,['encrypt','decrypt']);
async function pipe(bytes,stream){return new Uint8Array(await new Response(new Blob([bytes]).stream().pipeThrough(stream)).arrayBuffer())}
async function seal(key,bytes){const iv=rnd(12),c=new Uint8Array(await SC.encrypt({name:'AES-GCM',iv},key,bytes));const o=new Uint8Array(12+c.length);o.set(iv);o.set(c,12);return o}
async function open(key,buf){buf=new Uint8Array(buf);return new Uint8Array(await SC.decrypt({name:'AES-GCM',iv:buf.subarray(0,12)},key,buf.subarray(12)))}
const openText=async(key,buf)=>dec.decode(await pipe(await open(key,buf),new DecompressionStream('gzip')));
const sealText=async(key,t)=>seal(key,await pipe(enc.encode(t),new CompressionStream('gzip')));
const norm=c=>String(c).toLowerCase().replace(/[^a-z0-9]/g,'');
async function kek(code,salt){const k=await SC.importKey('raw',enc.encode(norm(code)),'PBKDF2',false,['deriveBits']);return new Uint8Array(await SC.deriveBits({name:'PBKDF2',hash:'SHA-256',salt:unb64(salt),iterations:ITER},k,256))}
const openBox=async(raw,box)=>JSON.parse(dec.decode(await open(await aes(raw),unb64(box))));
const sealBox=async(raw,o)=>b64(await seal(await aes(raw),enc.encode(JSON.stringify(o))));

/* ---------- state ---------- */
let ses=get(SES),K=null,O=null,plansDoc=null,live={field:{},changes:{},status:{}},loaded=false,offline=false;
let pending=get(PEND)||[];
const listeners=[];
const isEd=()=>!!(ses&&ses.token),isMgr=()=>isEd()&&ses.role==='manager';
/* GitHub's website now and then fails one request: try up to 3 times */
async function get3(url,opt){let r,e;for(let i=0;i<3;i++){if(i)await new Promise(f=>setTimeout(f,600*i));try{r=await fetch(url,opt);e=null;if(r.ok)return r}catch(x){e=x}}if(e)throw e;return r}
let savedAt=0;   // set when sw.js answered from the saved copy because there was no signal
async function file(path,type){const r=await get3(path+'?t='+Date.now(),{cache:'no-store'});if(path!=='data/keys.json')savedAt=r.headers.get('x-offline')?+r.headers.get('x-saved')||1:0;if(!r.ok)throw err('read-failed',path+' answered '+r.status);return type==='json'?r.json():r.arrayBuffer()}
async function api(path,opt={}){return fetch(API+path,{...opt,cache:'no-store',headers:{Accept:'application/vnd.github+json',Authorization:'Bearer '+ses.token,...(opt.body?{'Content-Type':'application/json'}:{})}})}
async function apiFile(path){const r=await api('/contents/'+path+'?ref='+GH.branch+'&t='+Date.now());if(r.status===404)return{sha:undefined,bytes:null};if(!r.ok)throw err(r.status===401?'bad-key':'read-failed','GitHub answered '+r.status);
  const j=await r.json();if(j.encoding==='base64'&&j.content)return{sha:j.sha,bytes:unb64(j.content)};
  const b=await (await api('/git/blobs/'+j.sha)).json();return{sha:j.sha,bytes:unb64(b.content)}}
async function apiPut(path,bytes,sha,message){return api('/contents/'+path,{method:'PUT',body:JSON.stringify({message,content:b64(bytes),branch:GH.branch,...(sha?{sha}:{})})})}

/* three-way merge, so two people editing the same plan both keep their edits (tools/sync.py has the same rules) */
const isO=o=>o&&typeof o==='object'&&!Array.isArray(o),J=o=>{const so=v=>Array.isArray(v)?v.map(so):isO(v)?Object.fromEntries(Object.keys(v).sort().map(k=>[k,so(v[k])])):v;return JSON.stringify(so(o))};
function keyed(a){const m=new Map(),n={};for(const x of a||[]){let k=isO(x)&&x.id!=null?'i'+x.id:isO(x)&&x.k!=null?'k'+[x.k,x.m,x.w].join('|'):J(x);n[k]=(n[k]||0)+1;m.set(n[k]>1?k+'#'+n[k]:k,x)}return m}
function merge3(b,a,s){   // b = common base, a = theirs, s = mine; mine wins a true conflict
  if(J(a)===J(s)||J(b)===J(s))return a;if(J(b)===J(a))return s;
  if(isO(a)&&isO(s)){const B=isO(b)?b:{},o={};for(const k of new Set([...Object.keys(a),...Object.keys(s)])){const v=merge3(B[k],a[k],s[k]);if(v!==undefined)o[k]=v}return o}
  if(Array.isArray(a)&&Array.isArray(s)){const B=keyed(Array.isArray(b)?b:[]),A=keyed(a),S=keyed(s),o=[];for(const k of new Set([...S.keys(),...A.keys()])){const v=merge3(B.get(k),A.get(k),S.get(k));if(v!==undefined)o.push(v)}return o}
  return s}
/* codes: a field that talks about a code, keypad or lock box loses its numbers in the public copy (tools/sync.py has the same rules) */
const HIDE='[code hidden]',SENS=/\b(codes?|combo|combination|passcode|password|pin|key ?pad|lock ?box)\b|\bgates?\W{0,3}\d{3}/i,NUM=/[#*]?\d(?:[\s\-]?\d){2,}[#*]?/g;
const SKIP=new Set(['date','id','who','updatedAt','updatedBy','moves','walls','created','by','plan','status','scope']);
const mask=t=>t.split(/(<[^>]*>)/).map((x,i)=>i%2?x:x.replace(NUM,HIDE)).join('');
function redact(o){
  if(typeof o==='string')return SENS.test(o.replace(/<[^>]*>/g,''))?mask(o):o;
  if(Array.isArray(o))return o.map(redact);
  if(!isO(o))return o;
  const own=Object.keys(o).filter(k=>!SKIP.has(k)),hit=SENS.test(own.map(k=>typeof o[k]==='string'||typeof o[k]==='number'&&k==='t'?String(o[k]).replace(/<[^>]*>/g,''):'').join(' ')),r={...o};
  for(const k of own)r[k]=typeof o[k]==='string'?(hit?mask(o[k]):o[k]):redact(o[k]);
  return r}
const redactLive=({done,...l})=>({...l,field:Object.fromEntries(Object.entries(l.field||{}).map(([i,f])=>[i,redact(f)])),changes:Object.fromEntries(Object.entries(l.changes||{}).filter(([,f])=>f.src!=='crew').map(([i,f])=>[i,redact(f)]))});
const LIVE='data/live.json';
async function readLive(bytes){const c=JSON.parse(dec.decode(bytes));return JSON.parse(await openText(K||O,unb64(K?c.full:c.pub)))}
async function packLive(l){return enc.encode(JSON.stringify({v:1,full:b64(await sealText(K,JSON.stringify(l))),pub:b64(await sealText(O,JSON.stringify(redactLive(l))))}))}
function apply(l,ops){for(const o of ops){const c=l[o.c]||(l[o.c]={});if(o.op==='delete')delete c[o.id];else if(o.op==='merge')c[o.id]=merge3(o.b,c[o.id],clone(o.d));else if(o.op==='set')c[o.id]=clone(o.d);else c[o.id]={...(c[o.id]||{}),...clone(o.d)}}return l}
function cols(){const l=apply(clone(live),pending),out={plans:{},field:l.field||{},changes:l.changes||{},existing:(plansDoc||{}).existing||{}};
  for(const [id,p] of Object.entries((plansDoc||{}).plans||{})){const s=(l.status||{})[id];out.plans[id]=s?{...p,...s}:p}
  return out}
function snap(name){const c=cols()[name]||{};const docs=Object.keys(c).map(id=>({id,exists:true,data:()=>clone(c[id])}));return{docs,empty:!docs.length,size:docs.length,metadata:{fromCache:!loaded},forEach:f=>docs.forEach(f)}}
let last={};
function notify(){for(const l of listeners){try{const s=snap(l.name),j=JSON.stringify(s.docs.map(d=>[d.id,d.data()]));if(l.j===j)continue;l.j=j;l.cb(s)}catch(e){console.warn(e)}}badge()}
let saves=0;   // a refresh that began before a save finished holds the older copy: showing it would snap a moved icon back (Brady 12-30)
async function load(){const s0=saves;
  plansDoc=JSON.parse(await openText(K||O,await file(K?'data/plans.bin':'data/pub.bin')));
  let lb=null;if(isEd()){try{lb=(await apiFile(LIVE)).bytes}catch(e){if(e.code==='bad-key')note('Your editor access stopped working. Ask the plan manager for a new code.');}}
  if(!lb&&!(loaded&&isEd()))lb=await file(LIVE);   // the published file lags a minute or two behind an editor's own saves
  const got=lb&&await readLive(lb);if(got&&(saves===s0||!loaded))live=got;loaded=true;offline=!!savedAt;notify();
  if(window.promOffline)promOffline({offline,saved:savedAt,files:Object.values(plansDoc.plans||{}).map(p=>p.file).filter(Boolean)})}

/* change requests from people without a code (Brady 12-22): they go to a small mailbox script in the manager's Google account
   (tools/mailbox.gs). data/inbox.json holds its address and, sealed, the key that reads it. The manager's page picks them up,
   and nothing goes further until the manager approves it. Visitors never see them. */
let inbox=null;
async function loadInbox(){if(!inbox){try{const r=await fetch('data/inbox.json?t='+Date.now(),{cache:'no-store'});inbox=r.ok?await r.json():{}}catch{return{}}}return inbox}
async function mail(o){const r=await fetch(inbox.url,{method:'POST',body:JSON.stringify(o)});const j=await r.json();if(!j.ok)throw err('mailbox',j.error||'The mailbox didn’t answer');return j}   // plain text body: no preflight
async function ask(d){await loadInbox();const id='r'+Date.now().toString(36)+Array.from(rnd(5),v=>(v%36).toString(36)).join('');await mail({action:'add',id,plan:d.plan,text:d.text,name:d.name})}
async function collect(){if(!isMgr())return;const x=await loadInbox();if(!x.url||!x.key)return;
  const key=await openText(K,unb64(x.key)),list=(await mail({action:'list',key})).requests||[];if(!list.length)return;
  const have=cols().changes,ids=[];
  for(const q of list){if(!/^r[a-z0-9]{8,24}$/.test(q.id))continue;ids.push(q.id);if(have[q.id])continue;
    pending.push({c:'changes',id:q.id,op:'set',d:{plan:String(q.plan).slice(0,80),text:String(q.text).slice(0,2000),by:String(q.name).slice(0,80),created:String(q.at).slice(0,30),src:'crew',status:'new',scope:'plan'}})}
  put(PEND,pending.length?pending:null);notify();await flush();if(ids.length)await mail({action:'taken',key,ids})}
const openAsks=()=>Object.entries(cols().changes).filter(([,c])=>c.status!=='done').sort((a,b)=>String(a[1].created).localeCompare(String(b[1].created)));
/* field checks finished by an editor (Brady 12-26): live.done keeps one note per plan until the manager acknowledges it. It is
   separate from live.status, which the sync empties once the Claude app has the new status. */
const newDone=()=>{const l=apply(clone(live),pending),P=cols().plans;return Object.entries(l.done||{}).filter(([id,x])=>!x.ack&&P[id]&&P[id].status==='complete').sort((a,b)=>String(b[1].at).localeCompare(String(a[1].at)))};
function badge(){const b=$('pacc');if(!b||!isMgr())return;const q=openAsks().filter(([,c])=>c.status==='new').length,f=newDone().length,n=q+f;b.textContent='Manager'+(n?' ('+n+')':'');
  b.setAttribute('aria-label',['Manager',f&&f+' completed plan'+(f>1?'s':'')+' to acknowledge',q&&q+' new change request'+(q>1?'s':'')].filter(Boolean).join(', '))}

/* saving: read the newest shared file, replay this device's edits on it, write it back; retry if someone else saved first */
let chain=Promise.resolve();
const flush=()=>chain=chain.then(doFlush,doFlush);
async function doFlush(){if(!pending.length||!isEd())return;let st=0;
  for(let i=0;i<6;i++){const g=await apiFile(LIVE);const cur=g.bytes?await readLive(g.bytes):{field:{},changes:{},status:{}};
    const ops=pending.slice(),next=apply(cur,ops);const r=await apiPut(LIVE,await packLive(next),g.sha,'Field edits');
    if(r.ok){saves++;live=next;pending=pending.slice(ops.length);put(PEND,pending.length?pending:null);notify();return}
    st=r.status;if(st!==409&&st!==422)break;await new Promise(f=>setTimeout(f,300*(i+1)+Math.random()*400))}
  throw err(st===401?'bad-key':st===403||st===404?'no-permission':'not-saved','GitHub answered '+st)}
async function write(c,id,op,d){
  if(!isEd())throw err('permission-denied','View only');
  if(c==='plans'){if(op!=='update')throw err('permission-denied');const s={};for(const k of ['status','completedAt','fieldCheckedAt','fieldCheckedByName','updatedAt','updatedBy'])if(d[k]!==undefined)s[k]=d[k];
    if(!s.status)throw err('permission-denied');if(s.status!=='complete')s.status='draft';c='status';op='set';d=s;
    pending.push(s.status==='complete'&&!isMgr()?{c:'done',id,op:'set',d:{by:ses.name,at:s.completedAt||new Date().toISOString()}}:{c:'done',id,op:'delete'})}
  else if(c!=='field'&&c!=='changes'&&!(c==='done'&&isMgr()))throw err('permission-denied');
  let b;if(c==='field'){const cur=(cols().field||{})[id];if(op==='update')d={...cur,...d};if(op!=='delete'){op='merge';b=clone(cur)}}
  pending.push({c,id,op,b,d:d===undefined?undefined:clone(d)});put(PEND,pending);notify();
  try{await flush()}catch(e){
    if(!e.code&&e instanceof TypeError){note('No signal. Your edits are kept on this device and will be sent when the connection is back.');return}   // fetch itself failed: the edit counts as saved here
    note('Not shared yet: '+(e.message||e.code)+'. Your edit is kept on this device and will be sent when the connection is back.');throw e}note('')}
function collection(name){return{
  onSnapshot(cb,onErr){if(name==='requests'){ready.then(()=>isEd()?cb({docs:[],metadata:{fromCache:false}}):onErr&&onErr(err('permission-denied')));return()=>{}}
    const l={name,cb};listeners.push(l);if(loaded)setTimeout(notify,0);return()=>{const i=listeners.indexOf(l);if(i>=0)listeners.splice(i,1)}},
  async get(){await ready;await load().catch(()=>{});return snap(name)},
  async add(d){const id=Date.now().toString(36)+b64(rnd(5)).replace(/\W/g,'').toLowerCase();await write(name,id,'set',{...d,by:ses.name});return{id}},
  doc(id){id=String(id);return{id,async get(){const d=cols()[name]&&cols()[name][id];return{id,exists:!!d,data:()=>clone(d)}},
    set:d=>write(name,id,'set',d),update:d=>write(name,id,'update',d),delete:()=>write(name,id,'delete')}}}}

/* ---------- sign in ---------- */
let unlocked;const ready=new Promise(r=>unlocked=r);
const $=id=>document.getElementById(id);
function note(t){const b=$('banner');if(b){b.hidden=!t;b.textContent=t||''}}
async function signIn(code){
  const keys=await file('data/keys.json','json');const raw=await kek(code,keys.salt);
  try{const o=await openBox(raw,keys.crew);return{dk:o.dk,role:'viewer'}}catch{}
  const eds=await file('data/editors.json','json').catch(()=>({editors:[]}));
  for(const e of eds.editors||[]){try{const o=await openBox(raw,e.box);return{...o,id:e.id,...(o.role==='manager'?{kek:b64(raw)}:{})}}catch{}}
  return null}
function signOut(){put(SES,null);put(PEND,null);location.reload()}
(async()=>{
  if(document.readyState==='loading')await new Promise(r=>addEventListener('DOMContentLoaded',r));
  for(;;){
    try{if(!O)O=await aes(unb64((await file('data/keys.json','json')).open));K=ses&&ses.dk?await aes(unb64(ses.dk)):null;await load();break}catch(e){
      if(e.name==='OperationError'&&K){put(SES,null);ses=null;continue}   // data key was replaced
      note('Plans can’t be loaded. Check your connection.');await new Promise(r=>setTimeout(r,5000))}}
  if(isEd()){try{const l=(await editorsFile()).j;const me=(l.editors||[]).find(e=>e.id===ses.id);if(!me){put(PEND,null);put(SES,null);location.reload();return}
      if(ses.kek){const o=await openBox(unb64(ses.kek),me.box);ses={...ses,...o};put(SES,ses)}}catch{}
    if(ses&&ses.name)try{localStorage.setItem('d6fullname',ses.name)}catch{}
    if(pending.length)flush().catch(()=>{})}
  document.documentElement.classList.toggle('editor',isEd());
  unlocked();note('');button();badge();loadInbox();collect().catch(()=>{});
  setInterval(()=>{if(document.visibilityState==='visible'&&pending.length&&isEd()){flush().then(()=>note(''),()=>{});return}
    if(document.visibilityState==='visible'&&!pending.length)load().then(collect).catch(()=>{})},isEd()?60000:120000);
  addEventListener('online',()=>{(pending.length&&isEd()?flush().then(()=>note('')):Promise.resolve()).then(load).catch(()=>{})})
})();

/* ---------- account dialog: sign out, editors (manager) ---------- */
const esc=v=>String(v==null?'':v).replace(/[&<>"']/g,c=>'&#'+c.charCodeAt(0)+';');
function button(){const h=document.querySelector('.hbtns');if(!h||$('pacc'))return;const b=document.createElement('button');b.id='pacc';b.type='button';b.className='thm';b.style.marginRight='8px';b.textContent=isMgr()?'Manager':isEd()?'Editor':ses?'View only':'Edit';b.onclick=account;h.prepend(b)}
function dlg(html){const d=$('dlg');d.innerHTML='<div class="dlg" role="dialog" aria-modal="true" aria-labelledby="pdt"><div class="card">'+html+'</div></div>';d.querySelectorAll('[data-x]').forEach(b=>b.onclick=()=>d.innerHTML='');return d}
const X='<button type="button" class="btn" data-x>Close</button>';
const newCode=()=>{const A='abcdefghjkmnpqrstuvwxyz23456789';let s='';while(s.length<16){const v=rnd(1)[0];if(v<248)s+=A[v%31]}return s.match(/.{4}/g).join('-')};
async function editorsFile(){const g=await apiFile('data/editors.json');return{sha:g.sha,j:g.bytes?JSON.parse(dec.decode(g.bytes)):{editors:[]}}}
async function saveEditors(j,sha){const r=await apiPut('data/editors.json',enc.encode(JSON.stringify(j,null,1)),sha,'Update editor access');if(!r.ok)throw err('not-saved','GitHub answered '+r.status)}
async function goodToken(t){const r=await fetch(API,{cache:'no-store',headers:{Accept:'application/vnd.github+json',Authorization:'Bearer '+t}});if(!r.ok)return r.status===401?'GitHub didn’t accept that key.':'That key can’t open this repository.';const p=(await r.json()).permissions||{};return p.push||p.admin?'':'That key can’t save here. Give it Contents: Read and write for this repository.'}
const FLD='style="width:100%;min-height:44px;padding:0 12px;border:1px solid var(--line);border-radius:8px;box-sizing:border-box"';
function askCode(){
  const d=dlg('<h2 id="pdt">Become an editor</h2><form id="pcf"><label for="pgc">Editor code from the plan manager</label><input id="pgc" autocomplete="off" autocapitalize="none" autocorrect="off" spellcheck="false" required '+FLD+'><p class="small" id="pgm" role="alert"></p><p class="acts"><button class="btn pri">Start editing</button>'+X+'</p></form>');
  $('pgc').focus();$('pcf').onsubmit=async e=>{e.preventDefault();const b=d.querySelector('.btn.pri'),m=$('pgm');b.disabled=true;m.textContent='Checking…';
    try{const s=await signIn($('pgc').value);if(s){put(SES,s);location.reload();return}m.textContent='That code didn’t work. Check it and try again. A new code can take a minute or two to start working.'}
    catch{m.textContent='Couldn’t reach the site. Check your connection and try again.'}b.disabled=false}}
function account(){
  if(isMgr())return people();if(!ses)return askCode();
  const d=dlg('<h2 id="pdt">'+(isEd()?'Signed in as '+esc(ses.name):'View only')+'</h2><p>'+(isEd()?'Your quick edits save for everyone.':'This device also shows gate and lockbox codes. To make edits, sign out, then tap Edit and enter an editor code.')+'</p><p class="acts"><button class="btn" id="pso" type="button">Sign out</button>'+X+'</p>'+(isEd()?'':'<details style="margin-top:12px"><summary>Plan manager setup</summary><form id="psf"><label for="psn">Your first and last name</label><input id="psn" required autocomplete="name" '+FLD+'><label for="pst" style="display:block;margin-top:10px">GitHub key</label><input id="pst" type="password" required autocomplete="off" placeholder="github_pat_…" '+FLD+'><p class="small" id="psm" role="alert"></p><p class="acts"><button class="btn pri">Set up editing</button></p></form></details>'));
  $('pso').onclick=signOut;const f=$('psf');if(f)f.onsubmit=async e=>{e.preventDefault();const m=$('psm'),t=$('pst').value.trim(),name=$('psn').value.trim();m.textContent='Checking…';
    try{const bad=await goodToken(t);if(bad){m.textContent=bad;return}
      const keep=ses;ses={dk:keep.dk,token:t,name,role:'manager'};
      try{const E=await editorsFile();const code=newCode(),raw=await kek(code,(await file('data/keys.json','json')).salt),id=b64(rnd(9));
        const mine={dk:ses.dk,token:t,name,role:'manager'};E.j.editors.push({id,box:await sealBox(raw,mine)});await saveEditors(E.j,E.sha);
        ses={...mine,id,kek:b64(raw)};put(SES,ses);showCode(name,code,'This is your manager code. Use it to sign in on your other devices. It can’t be shown again.',()=>location.reload())}catch(x){ses=keep;throw x}}
    catch(x){m.textContent='Not saved: '+(x.message||x.code)}}}
function showCode(name,code,text,done){const d=dlg('<h2 id="pdt">Code for '+esc(name)+'</h2><p style="font:700 24px/1.4 ui-monospace,monospace;user-select:all;overflow-wrap:anywhere" id="pcv">'+esc(code)+'</p><p>'+esc(text)+'</p><p class="acts"><button class="btn pri" type="button" id="pcc">Copy</button><button class="btn" type="button" id="pcd">Done</button></p>');
  $('pcc').onclick=async()=>{try{await navigator.clipboard.writeText(code);$('pcc').textContent='Copied'}catch{$('pcc').textContent='Select and copy it'}};$('pcd').onclick=done}
async function people(){
  dlg('<h2 id="pdt">Editors</h2><p>Loading…</p>');let E,rows=[];
  try{E=await editorsFile();const mk=unb64(ses.kek);for(const e of E.j.editors){let o={};try{o=e.id===ses.id?{name:ses.name+' (you)',role:'manager'}:JSON.parse(dec.decode(await open(await aes(mk),unb64(e.meta))))}catch{o={name:'Another manager'}}rows.push({e,o})}}
  catch(x){dlg('<h2 id="pdt">Editors</h2><p>Couldn’t load the list: '+esc(x.message)+'</p><p class="acts">'+X+'</p>');return}
  const asks=openAsks(),day=t=>{const x=new Date(t);return isNaN(x)?'':x.toLocaleDateString([],{month:'short',day:'numeric'})};
  const reqs='<h2 style="margin-top:20px">Change requests</h2>'+(asks.length?asks.map(([id,c])=>{const p=((plansDoc||{}).plans||{})[c.plan]||{},nw=c.status==='new';
    return '<div class="chg" style="margin-bottom:10px"><p style="margin:0"><a href="#plan-'+esc(c.plan)+'" data-go><b>'+esc(p.address||c.plan)+'</b></a></p><p style="margin:4px 0;white-space:pre-wrap;overflow-wrap:anywhere">'+esc(c.text)+'</p><p class="small mut" style="margin:0">'+esc([c.by,day(c.created)].filter(Boolean).join(' · '))+(nw?'':' · goes to the Claude app at the next update')+'</p><p class="acts" style="margin:8px 0 0">'+(nw?'<button type="button" class="btn sm pri" data-ok="'+esc(id)+'">Approve</button><button type="button" class="btn sm" data-no="'+esc(id)+'">Dismiss</button>':'<button type="button" class="btn sm" data-no="'+esc(id)+'">Mark done</button>')+'</p></div>'}).join(''):'<p>No open requests.</p>')+(inbox&&inbox.url?'':'<p class="small mut">Requests from people without a code will show here once the mailbox is set up.</p>');
  const fin=newDone(),done='<h2 id="pdt">Completed by editors</h2>'+(fin.length?fin.map(([id,x])=>{const p=((plansDoc||{}).plans||{})[id]||{};
    return '<div class="chg" style="margin-bottom:10px"><p style="margin:0"><a href="#plan-'+esc(id)+'" data-go><b>'+esc(p.address||id)+'</b></a>'+(p.name&&p.name!==p.address?' '+esc(p.name):'')+'</p><p class="small mut" style="margin:4px 0 0">Marked complete by '+esc([x.by,day(x.at)].filter(Boolean).join(' · '))+'</p><p class="acts" style="margin:8px 0 0"><button type="button" class="btn sm pri" data-ack="'+esc(id)+'">Acknowledge</button></p></div>'}).join(''):'<p>Nothing new to acknowledge.</p>');
  const d=dlg(done+reqs+'<h2 style="margin-top:20px">Editors</h2><p>Editors can save quick edits and finish field checks. Everyone else can only view. Gate and lockbox codes show only to people who are signed in.</p>'+
    rows.map((r,i)=>'<div class="chg" style="display:flex;justify-content:space-between;align-items:center;gap:8px"><b>'+esc(r.o.name)+'</b>'+(r.e.id===ses.id||!r.e.meta?'':'<button type="button" class="btn sm" data-rm="'+i+'">Remove</button>')+'</div>').join('')+
    '<form id="paf" style="margin-top:12px"><label for="pan">Add an editor (first and last name)</label><input id="pan" required autocomplete="off" '+FLD+'><p class="acts" style="margin-top:8px"><button class="btn pri">Create code</button></p></form>'+
    '<details style="margin-top:12px"><summary>Replace the GitHub key</summary><p class="small">Do this when the key expires, or after removing someone who should lose access for good. Editor codes stay the same.</p><form id="prf"><input type="password" id="prt" aria-label="New GitHub key" required autocomplete="off" placeholder="github_pat_…" '+FLD+'><p class="acts" style="margin-top:8px"><button class="btn">Replace key</button></p></form></details>'+
    '<p class="small" id="pem" role="alert"></p><p class="acts"><button class="btn" id="pso" type="button">Sign out</button>'+X+'</p>');
  const m=$('pem'),run=async f=>{m.textContent='Saving…';try{await f()}catch(x){m.textContent='Not saved: '+(x.message||x.code)}};
  $('pso').onclick=signOut;
  d.querySelectorAll('[data-go]').forEach(a=>a.addEventListener('click',()=>{d.innerHTML=''}));
  const setAsk=(id,status)=>run(async()=>{const c=cols().changes[id];await write('changes',id,'set',{...c,status,...(status==='done'?{doneAt:new Date().toISOString()}:{})});people()});
  d.querySelectorAll('[data-ack]').forEach(b=>b.onclick=()=>{b.disabled=true;run(async()=>{const id=b.dataset.ack,x=(live.done||{})[id]||{};await write('done',id,'set',{...x,ack:new Date().toISOString(),ackBy:ses.name});people()}).then(()=>b.disabled=false)});
  d.querySelectorAll('[data-ok]').forEach(b=>b.onclick=()=>setAsk(b.dataset.ok,'open'));d.querySelectorAll('[data-no]').forEach(b=>b.onclick=()=>setAsk(b.dataset.no,'done'));
  $('paf').onsubmit=e=>{e.preventDefault();run(async()=>{const name=$('pan').value.trim(),code=newCode(),raw=await kek(code,(await file('data/keys.json','json')).salt);
    E.j.editors.push({id:b64(rnd(9)),box:await sealBox(raw,{dk:ses.dk,token:ses.token,name,role:'editor'}),meta:await sealBox(unb64(ses.kek),{name,kek:b64(raw)})});
    await saveEditors(E.j,E.sha);showCode(name,code,'On '+name+'’s phone or computer, open Prometheus, tap Edit and enter this code. Each device needs it once. It can’t be shown again, and it starts working in a minute or two.',people)})};
  d.querySelectorAll('[data-rm]').forEach(b=>b.onclick=()=>{if(b.dataset.sure){run(async()=>{const id=rows[+b.dataset.rm].e.id;E.j.editors=E.j.editors.filter(x=>x.id!==id);await saveEditors(E.j,E.sha);people()})}else{b.dataset.sure=1;b.textContent='Tap again to remove'}});
  $('prf').onsubmit=e=>{e.preventDefault();run(async()=>{const t=$('prt').value.trim(),bad=await goodToken(t);if(bad){m.textContent=bad;return}
    const list=[];for(const r of rows){if(r.e.id===ses.id)list.push({...r.e,box:await sealBox(unb64(ses.kek),{dk:ses.dk,token:t,name:ses.name,role:'manager'})});else if(r.o.kek)list.push({...r.e,box:await sealBox(unb64(r.o.kek),{dk:ses.dk,token:t,name:r.o.name,role:'editor'})});else list.push(r.e)}
    ses.token=t;await saveEditors({editors:list},E.sha);put(SES,ses);people();})}}

/* ---------- what the app expects from its host ---------- */
const db={collection};
const user={id:async()=>{await ready;return ses.name||''},profiles:async ids=>{const o={};(ids||[]).forEach(i=>o[i]={name:i});return o}};
const downloads={save:async({filename,data})=>{const blob=data instanceof Blob?data:new Blob([data],{type:'application/pdf'});const a=document.createElement('a');a.href=URL.createObjectURL(blob);a.download=filename||'plan.pdf';document.body.append(a);a.click();setTimeout(()=>{URL.revokeObjectURL(a.href);a.remove()},4000);return{status:'saved'}}};
const sample=async()=>{throw err('unavailable')};
window.claude={use:async n=>n==='db'?(await ready,db):n==='user'?user:n==='downloads'?downloads:n==='sample'?sample:null};
window.PROM={plan:async f=>openText(O,await (await (async()=>{const r=await get3(f);if(!r.ok)throw err('read-failed');return r})()).arrayBuffer()),isEditor:isEd,isManager:isMgr,canAsk:()=>!!(inbox&&inbox.url),ask};
})();
