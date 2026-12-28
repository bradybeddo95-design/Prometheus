/* Saves every plan on the device while there is a signal, and says so on the Library page. sw.js serves the saved copies. */
(function(){
'use strict';
const $=id=>document.getElementById(id),PLANS='prom-plans-1',SHELL='prom-shell-1';
let st={},want=[],busy=false,text='';
const when=t=>{const d=new Date(+t),same=d.toDateString()===new Date().toDateString();return (same?'today, ':d.toLocaleDateString([],{month:'short',day:'numeric'})+', ')+d.toLocaleTimeString([],{hour:'numeric',minute:'2-digit'})};
function draw(){let b=$('offs');if(!b){const m=$('main');if(!m)return;b=document.createElement('div');b.id='offs';b.setAttribute('role','status');m.before(b)}
  const plan=/^#(plan-|td-|map)/.test(location.hash);
  b.className=st.offline?'off':'';b.textContent=st.offline?'No signal. Showing plans saved '+when(st.saved)+'.':plan?'':text;b.hidden=!b.textContent}
addEventListener('hashchange',draw);
const ready=(async()=>{if(!('serviceWorker'in navigator)||!window.caches)return false;
  try{await navigator.serviceWorker.register('sw.js',{updateViaCache:'none'});await navigator.serviceWorker.ready;
    if(!navigator.serviceWorker.controller)await new Promise(r=>{navigator.serviceWorker.addEventListener('controllerchange',r,{once:true});setTimeout(r,5000)});
    return !!navigator.serviceWorker.controller}catch(e){console.warn(e);return false}})();
async function fill(){if(busy||st.offline||!want.length)return;busy=true;
  try{if(!await ready)return;
    try{navigator.storage&&navigator.storage.persist&&navigator.storage.persist()}catch{}
    const list=want.slice(),urls=list.map(f=>new URL(f,location.href).href),c=await caches.open(PLANS),have=new Set((await c.keys()).map(k=>k.url));
    const todo=urls.filter(u=>!have.has(u));let n=urls.length-todo.length,bad=0;
    const say=()=>{text=`Saving plans for use without a signal: ${n} of ${urls.length}`;draw()};if(todo.length)say();
    const run=async()=>{for(let u;(u=todo.shift());){try{const r=await fetch(u);if(!r.ok)throw 0;await r.arrayBuffer();n++;if(n%5===0)say()}catch{if(++bad>8)return}}};
    await Promise.all([run(),run(),run(),run()]);
    await new Promise(r=>setTimeout(r,400));   // the last copies are still being written
    const now=new Set((await c.keys()).map(k=>k.url)),miss=urls.filter(u=>!now.has(u)).length;
    if(!miss){const keep=new Set(urls);for(const k of await c.keys())if(!keep.has(k.url))await c.delete(k);text=`All ${urls.length} plans are saved on this device`}
    else text=`${urls.length-miss} of ${urls.length} plans are saved on this device`;
    draw()}
  finally{busy=false}}
window.promOffline=s=>{st=s;want=s.files||[];draw();fill().catch(e=>console.warn(e))};
})();
