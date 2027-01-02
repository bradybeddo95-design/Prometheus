#!/usr/bin/env python3
"""Builds Prometheus' index.html from the pre-fire app's index.html.
Usage: build-index.py <app index.html> <out index.html>
Every patch must match exactly; if the app changed one of these spots the build stops and the old page stays live."""
import hashlib,os,re,sys
s=open(sys.argv[1]).read()
def rep(a,b,n=1):
    global s
    c=s.count(a)
    if c!=n: sys.exit(f'PATCH FAILED: expected {n}, found {c}: {a[:90]!r}')
    s=s.replace(a,b)
def sub(p,b,n=1):
    global s
    s,c=re.subn(p,lambda m:b,s,flags=re.S)
    if c!=n: sys.exit(f'PATCH FAILED: expected {n}, found {c}: {p[:90]!r}')
here=os.path.dirname(os.path.abspath(__file__))
ver=hashlib.sha256(open(os.path.join(here,'..','store.js'),'rb').read()).hexdigest()[:10]

# head, title, icons
rep('<head>\n','<head><meta name="robots" content="noindex,nofollow">\n<link rel="icon" type="image/png" sizes="32x32" href="favicon-32.png"><link rel="icon" type="image/svg+xml" href="icon.svg"><link rel="apple-touch-icon" sizes="180x180" href="apple-touch-icon.png"><link rel="manifest" href="manifest.webmanifest"><meta name="apple-mobile-web-app-title" content="Prometheus">\n')
sub(r'<title>.*?</title>','<title>Prometheus</title>')
rep('initial-scale=1">\n<title>','initial-scale=1, viewport-fit=cover"><meta name="theme-color" content="#46729e" media="(prefers-color-scheme: light)"><meta name="theme-color" content="#2c4a68" media="(prefers-color-scheme: dark)">\n<title>')
rep('<h1>District 6 <span class="nw">Pre-Fire Plans</span></h1><div class="hsub">The Promethean Gift</div>','<h1>District 6 <span class="nw">Pre-plans</span></h1><div class="hsub">The Promethean Gift</div>')
rep('<body>\n<header class="top">',f'<body>\n<script src="store.js?v={ver}"></script>\n<header class="top">')
CSS='''
.top{padding-top:calc(18px + env(safe-area-inset-top,0px))}.hbtns{white-space:nowrap}
.lseg .lt{min-width:0;overflow-wrap:anywhere}@media(max-width:640px){.lseg button{flex-direction:column;align-items:flex-start;justify-content:center;gap:4px;padding:8px 12px;min-height:64px}.lseg .lc{min-width:0}}
.mapctl #zme[aria-pressed=true]{background:#0a6fd8;border-color:#0a6fd8;color:#fff}
.msearch{position:relative;margin-bottom:10px;z-index:6}.msearch input{width:100%;box-sizing:border-box;min-height:48px;padding:0 14px;border:1px solid var(--line);border-radius:10px;background:var(--card);color:var(--ink);font:inherit;font-size:17px}
.msres{position:absolute;left:0;right:0;top:calc(100% + 4px);background:var(--card);border:1px solid var(--line);border-radius:10px;max-height:min(50vh,380px);overflow:auto;box-shadow:0 8px 24px #0004}.msres:empty{display:none}
.msres button{display:flex;justify-content:space-between;gap:10px;align-items:center;width:100%;min-height:48px;padding:8px 14px;border:0;border-bottom:1px solid var(--line);background:none;color:inherit;font:inherit;text-align:left;cursor:pointer}.msres button:last-child{border-bottom:0}.msres button:hover,.msres button:focus-visible{background:light-dark(#eef4fb,#26323f)}.msres .t{font-size:13px;white-space:nowrap;color:var(--mut)}.msres .t.has{color:light-dark(#0b57b0,#8cc0ff);font-weight:700}.msres p{margin:0;padding:14px;color:var(--mut)}
'''
rep("</style>\n<script>try{const t=localStorage.getItem('d6theme')",CSS+"</style>\n<script>try{const t=localStorage.getItem('d6theme')")

# only Library and Map
rep('<a href="#queue" data-v="queue">','<a href="#queue" data-v="queue" hidden style="display:none">')
rep('<a href="#standards" data-v="standards">','<a href="#standards" data-v="standards" hidden style="display:none">')
rep("return['library','map','queue','standards'].includes(h)","return['library','map'].includes(h)")
sub(r'(?<=aria-label="Search plans">\n  )<div class="dbox" role="group" aria-labelledby="dttl">.*?</span></div>\n','\n')
rep('<div class="lseg" role="group" aria-label="Show">${[[\'review\',\'Editing first draft\',p=>p.status===\'review\'],','<div class="lseg" role="group" aria-label="Show" style="grid-template-columns:repeat(3,minmax(0,1fr))">${[')
rep("['draft','Field checking',p=>","['draft','Field Checking',p=>")
rep("draft:'Field checking',fieldchecked:'Field checked',complete:'Complete'}","draft:'Field Checking',fieldchecked:'Field Checking',complete:'Complete'}")
rep('return `<a class="item" href="#plan-','return `<a class="item" data-st="${esc(p.status)}" href="#plan-')

# plan page: the status label always shows; editing tools only for editors
rep("${FLOW.includes(p.status)?'':`<div style=\"margin-top:6px\"><span class=\"pill","${`<div style=\"margin-top:6px\"><span class=\"pill")
sub(r"function steps\(p\)\{.*?Step back</button>':''\}</div>`\}","function steps(p){return S.admin===true&&(p.status==='draft'||p.status==='fieldchecked')?'<div class=\"steps\"><button class=\"btn sm ok\" id=\"st2\" type=\"button\">Field check done: mark Complete</button></div>':''}")
rep('Reopen as draft</button>','Reopen for field checking</button>')
rep("on('#reo',()=>save(id,{status:'fieldchecked'}));","on('#reo',()=>save(id,{status:'draft'}).then(ok=>ok&&toast('Back to field checking')));")
rep('${html?`<button class="btn ${S.qe?\'pri\':\'\'}" id="qeb">','${html&&S.admin===true?`<button class="btn ${S.qe?\'pri\':\'\'}" id="qeb">')
rep("${d[k]&&S.admin!==true?'disabled title=\"Only the plan manager can uncheck this\"':''}","${S.admin!==true?'disabled':''}")
rep("const sig=JSON.stringify([sp,S.qe,","const sig=JSON.stringify([sp,S.admin,S.qe,")
rep("'Added to the work queue');return true}","'Change request sent to the plan manager');return true}")
rep("${S.admin===true?'<label style=\"font-weight:400\"><input type=\"radio\" name=\"sc\" value=\"all\">","${false?'<label style=\"font-weight:400\"><input type=\"radio\" name=\"sc\" value=\"all\">")
rep("waiting for Claude:</b>","waiting:</b>")
rep('placeholder="What should Claude use this for? (optional)"','placeholder="Note (optional)"')
rep("'Could not read the picture.'","'Type what the picture shows, then save.'")
rep("const r=await fetch(p.file);if(!r.ok)throw 0;S.planHtml[p.file]=await r.text()","S.planHtml[p.file]=await PROM.plan(p.file)")
rep("}catch{S.planHtml[p.file]=''}}\n  return","}catch{toast('The plan could not be loaded. Check your connection.');return null}}\n  return")
rep("const APP_URL='https://claude.ai/artifact/HMegCtPj1qck4mgMq4KACb';","const APP_URL=location.origin+location.pathname.replace(/index\\.html$/,'');")

# map: one mark for lots that have a plan, and a search bar (Brady 12-21)
rep("const PLAN_ONLY=false;","const PLAN_ONLY=true;")
rep("st[id]==='complete'?'20,140,60':(st[id]==='fieldchecked'||st[id]==='draft'||st[id]==='review')?'245,140,0':'122,135,148'","'20,105,215'")
rep("st[id]==='complete'?'40,200,90':(st[id]==='fieldchecked'||st[id]==='draft'||st[id]==='review')?'255,150,30':'200,205,210'","'60,150,255'")
rep("fill=\"${col[p.status]||'#7a8794'}\"",'fill="#1469d7"')
rep("on.filter(p=>!pp.has(p.id)).map(p=>{const [x,y]=P(p.lon,p.lat);const r=(S.sel===p.id?11:8)*s;",
    "on.filter(p=>{if(!pp.has(p.id))return true;const b=PAR.bb[pp.get(p.id)];return Math.max(b[2]-b[0],b[3]-b[1])<14*s}).map(p=>{let [x,y]=P(p.lon,p.lat);if(pp.has(p.id)){const b=PAR.bb[pp.get(p.id)];x=(b[0]+b[2])/2;y=(b[1]+b[3])/2}const r=(S.sel===p.id?9:pp.has(p.id)?5:7)*s;")
rep('r="${r+10*s}" fill="transparent"','r="${r+6*s}" fill="transparent"')
rep('stroke-width="${2.5*s}"/></g>`}).join','stroke-width="${1.5*s}"/></g>`}).join')
sub(r'<div class="maplegend">.*?Station</span></div>\n','<div class="maplegend"><span><i class="sw" style="background:rgba(20,105,215,.55);border-color:#1469d7"></i>Has a pre-fire plan (tap to open)</span><span><i class="sw" style="background:#ececec;border-color:#dedede"></i>No plan</span><span><i style="display:inline-block;width:12px;height:12px;background:light-dark(#222,#ddd);margin-right:6px;vertical-align:-1px"></i>Station</span></div>\n')
sub(r"function mfLegend\(\)\{const lg=document\.querySelector\('\.maplegend'\);if\(!lg\)return;","function mfLegend(){return;const lg=null;")
rep('  m.innerHTML=`<div class="mapwrap" id="mw">','  m.innerHTML=`<div class="msearch" role="search"><input type="search" id="mq" placeholder="Search address, name or street" aria-label="Search the map" autocomplete="off" enterkeyhint="search"><div class="msres" id="msr"></div></div><div class="mapwrap" id="mw">')
rep("  drawPins();loadParcels();mfLegend();\n}","  drawPins();loadParcels();mapSearch();\n}\n"+r'''let STR=null;
function mapGo(b,min){const r=svg.getBoundingClientRect(),ar=(r.height||500)/(r.width||800);let w=Math.max((b[2]-b[0])*3,(b[3]-b[1])*3/ar,min||55);VB={x:(b[0]+b[2])/2-w/2,y:(b[1]+b[3])/2-w*ar/2,w,h:w*ar};setVB();drawPop()}
function mapSearch(){
  const q=$('#mq'),box=$('#msr');let hits=[];
  const lots=()=>{const o=[];if(PAR&&PAR.n)for(const i in PAR.info){const r=PAR.info[i];if(r[1])o.push([+i,r])}return o};
  // exact words first, then word beginnings; loose or misspelled matches only when nothing better exists
  const rank=(hay,t)=>{const H=srchWords(hay),Q=srchWords(t);return Q.every(w=>H.includes(w))?0:Q.every(w=>H.some(h=>h.startsWith(w)))?1:srchHit(hay,t)?2:9};
  const best=(l,n)=>{l=l.filter(h=>h.s<9);const lo=Math.min(...l.map(h=>h.s));return l.filter(h=>h.s<=Math.max(lo,1)).sort((a,b)=>a.s-b.s||houseNo(a.a)-houseNo(b.a)||String(a.a).localeCompare(b.a)).slice(0,n)};
  const find=t=>{const acct=/\d{6}/.test(t);
    const pl=best(S.plans.map(p=>({k:'plan',p,a:p.address,n:p.name,s:rank([p.address,p.city,p.name,p.occupancy,...(acct?[p.parcel,...(p.parcels||[])]:[])].join(' '),t)})),12);
    const has=new Set();try{for(const [,i] of planLots())has.add(i)}catch{}
    const lo=best(lots().filter(([i])=>!has.has(i)).map(([i,r])=>({k:'lot',i,a:tcAddr(String(r[1])),n:r[3]?tcUse(String(r[3])):'',s:rank(r[1]+' '+(r[2]||'')+(acct?' '+r[0]:''),t)})),6);
    const st=STR&&!/^\s*\d+\s*$/.test(t)?best([...new Set(STR.map(r=>r.n))].map(n=>({k:'st',a:n,s:rank(n,t)})),4):[];
    const all=[...pl,...lo,...st],m=Math.min(...all.map(h=>h.s));return all.filter(h=>h.s<=Math.max(m,1)).sort((a,b)=>a.s-b.s)};
  const go=h=>{box.innerHTML='';hits=[];q.blur();
    if(h.k==='plan'){q.value=h.a;S.sel=h.p.id;S.selP=null;const i=planParcels().get(h.p.id);if(i!=null)mapGo(PAR.bb[i]);else if(typeof h.p.lat==='number'){const [x,y]=P(h.p.lon,h.p.lat);mapGo([x,y,x,y])}else location.hash='#plan-'+h.p.id}
    else if(h.k==='lot'){q.value=h.a;S.sel=null;S.selP=h.i;mapGo(PAR.bb[h.i])}
    else{q.value=h.a;S.sel=S.selP=null;const b=[1e9,1e9,-1e9,-1e9];for(const r of STR)if(r.n===h.a)for(const l of r.p)for(const v of l){const [x,y]=P(v[0],v[1]);b[0]=Math.min(b[0],x);b[1]=Math.min(b[1],y);b[2]=Math.max(b[2],x);b[3]=Math.max(b[3],y)}const w=b[2]-b[0],hh=b[3]-b[1];mapGo([b[0]+w/3,b[1]+hh/3,b[2]-w/3,b[3]-hh/3],160)}};
  const show=()=>{const t=q.value.trim();if(t.length<2){box.innerHTML='';hits=[];return}hits=find(t);
    box.innerHTML=hits.length?hits.map((h,i)=>`<button type="button" data-h="${i}"><span><b>${esc(h.a)}</b>${h.n&&h.n!==h.a?`<br><span class="small mut">${esc(h.n)}</span>`:''}</span><span class="t${h.k==='plan'?' has':''}">${h.k==='plan'?'Has a plan':h.k==='lot'?'No plan':'Street'}</span></button>`).join(''):'<p>No match in District 6 plans, commercial lots or streets.</p>';
    box.querySelectorAll('[data-h]').forEach(b=>b.onclick=()=>go(hits[+b.dataset.h]))};
  q.oninput=()=>{if(!q.value){S.sel=S.selP=null;drawParcels();drawPins()}show()};q.onfocus=show;
  q.onkeydown=e=>{if(e.key==='Enter'){e.preventDefault();if(hits[0])go(hits[0])}else if(e.key==='Escape')box.innerHTML='';else if(e.key==='ArrowDown'){const b=box.querySelector('button');if(b){e.preventDefault();b.focus()}}};
  box.onkeydown=e=>{const b=document.activeElement;if(e.key==='ArrowDown'&&b.nextElementSibling){e.preventDefault();b.nextElementSibling.focus()}else if(e.key==='ArrowUp'){e.preventDefault();(b.previousElementSibling||q).focus()}else if(e.key==='Escape'){box.innerHTML='';q.focus()}};
  $('#mw').addEventListener('pointerdown',()=>{box.innerHTML=''},true);
  if(!STR)fetch('streets.json').then(r=>r.json()).then(j=>{STR=j.streets||[]}).catch(()=>{});
}''')
# lot popup: no request, combine or remove tools here
sub(r"`<a class=\"btn pri sm\" style=\"display:inline-flex;align-items:center;text-decoration:none\" href=\"#plan-\$\{esc\(pl\.id\)\}\">Open plan</a>`:gone\?.*?Remove as target hazard</button>`","`<a class=\"btn pri sm\" style=\"display:inline-flex;align-items:center;text-decoration:none\" href=\"#plan-${esc(pl.id)}\">Open plan</a>`:'<b>No pre-fire plan</b>'")
rep("const gone=!pl&&S.rm&&S.rm[String(pid)];","const gone=false;")
if '${!pl&&!gone&&S.ex&&S.ex[String(pid)]?' in s: rep('${!pl&&!gone&&S.ex&&S.ex[String(pid)]?',"${false?")  # the app dropped this line 12-28
rep('<button class="btn sm" id="addl">Add or remove lots</button>','')
# my location (Brady 12-21): the position stays on the device
rep('<g id="gPin"></g></svg>','<g id="gPin"></g><g id="gMe" pointer-events="none"></g></svg>')
rep('line-height:1.05">Sat</button></div>','line-height:1.05">Sat</button><button id="zme" type="button" aria-label="My location" title="My location" aria-pressed="false"><svg viewBox="0 0 24 24" width="22" height="22" aria-hidden="true" style="position:static;display:block;margin:auto;width:22px;height:22px;cursor:inherit;pointer-events:none" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="12" cy="12" r="6"/><circle cx="12" cy="12" r="2" fill="currentColor"/><path d="M12 2v4M12 18v4M2 12h4M18 12h4"/></svg></button></div>')
rep("function full(){drawParcels();drawLabels();drawPins()}",r"""function full(){drawParcels();drawLabels();drawPins();drawMe()}
let ME=null,meW=null,meGo=false;
function drawMe(){const g=$('#gMe'),b=$('#zme');if(b)b.setAttribute('aria-pressed',String(meW!=null));if(!g)return;if(!ME){g.innerHTML='';return}
  const [x,y]=P(ME.lon,ME.lat),s=px(),r=ME.acc/111320*K;
  g.innerHTML=`<circle cx="${x}" cy="${y}" r="${r}" fill="#0a84ff" fill-opacity=".14" stroke="#0a84ff" stroke-opacity=".5" stroke-width="${s}"/><circle cx="${x}" cy="${y}" r="${9*s}" fill="#fff"/><circle cx="${x}" cy="${y}" r="${6.5*s}" fill="#0a84ff"/>`}
function meStop(){if(meW!=null)navigator.geolocation.clearWatch(meW);meW=null;ME=null;meGo=false}
function meCenter(){const [x,y]=P(ME.lon,ME.lat),o=S.base&&S.base.d6||[];
  const lo=o.map(p=>p[0]),la=o.map(p=>p[1]);if(o.length&&(ME.lon<Math.min(...lo)-.03||ME.lon>Math.max(...lo)+.03||ME.lat<Math.min(...la)-.03||ME.lat>Math.max(...la)+.03)){meStop();drawMe();toast('You are outside the District 6 map');return}
  const r=ME.acc/111320*K;mapGo([x-r/2,y-r/2,x+r/2,y+r/2],70)}
function meTap(){
  if(!navigator.geolocation){toast('This device can\u2019t share its location');return}
  if(ME){meCenter();return}
  if(meW!=null)return;meGo=true;toast('Finding your location\u2026');
  meW=navigator.geolocation.watchPosition(p=>{if(view()!=='map'){meStop();return}
    ME={lon:p.coords.longitude,lat:p.coords.latitude,acc:p.coords.accuracy||0};if(meGo){meGo=false;meCenter()}drawMe()},
    e=>{if(ME&&e.code!==1)return;meStop();drawMe();toast(e.code===1?'Location is blocked. Allow it for this site in your browser settings.':'Your location could not be found. Try again outside.')},
    {enableHighAccuracy:true,maximumAge:5000,timeout:20000});drawMe()}""")
rep("$('#zf').onclick=()=>{fit();setVB()};","$('#zf').onclick=()=>{fit();setVB()};$('#zme').onclick=meTap;drawMe();")
if "el=$('#pzr');if(el)" not in s: rep("const z=pz();$('#pzr').textContent=","const z=pz(),e=$('#pzr');if(e)e.textContent=")
# Request a change for view-only crews (Brady 12-22): nothing can be saved without an editor code, so they send it from their own phone
rep("on('#chb',()=>openChange(p));","on('#chb',()=>S.admin===true?openChange(p):askChange(p));")
rep("function openChange(p){",r"""function askChange(p){
  const d=$('#dlg'),a=[p.address,p.city].filter(Boolean).join(', '),box=PROM.canAsk(),phone=!!navigator.share;let nm='';try{nm=localStorage.getItem('d6reqname')||''}catch{}
  const F='style="width:100%;min-height:44px;padding:0 12px;border:1px solid var(--line);border-radius:8px;box-sizing:border-box"';
  d.innerHTML=`<div class="dlg" role="dialog" aria-modal="true" aria-labelledby="ct"><div class="card"><h2 id="ct">Request a change</h2><p class="small">${esc(a)}</p><form id="cf"><label for="cx">What should change?</label><textarea id="cx" required maxlength="2000"></textarea><label for="cn" style="display:block;margin-top:10px">Your name</label><input id="cn" required maxlength="80" autocomplete="name" ${F}>
  <p class="small mut" style="margin-top:10px">${box?'This goes to the plan manager.':phone?'Next, pick Messages or Mail and send it to the plan manager.':'This copies the request. Paste it into a text or email to the plan manager.'}</p><p class="acts" style="margin-top:12px"><button class="btn pri">${box||phone?'Send request':'Copy request'}</button><button type="button" class="btn" id="ccx">Cancel</button></p></form></div></div>`;
  $('#cn').value=nm;$('#cx').focus();const close=()=>{d.innerHTML=''};$('#ccx').onclick=close;
  $('#cf').onsubmit=async e=>{e.preventDefault();const n=$('#cn').value.trim(),t='Change request: '+a+'\n'+$('#cx').value.trim()+'\nFrom: '+n+'\n'+APP_URL+'#plan-'+p.id;try{localStorage.setItem('d6reqname',n)}catch{}
    if(box){const b=d.querySelector('.btn.pri');b.disabled=true;b.textContent='Sending\u2026';try{await PROM.ask({plan:p.id,text:$('#cx').value.trim(),name:n});close();toast('Sent to the plan manager')}catch{b.disabled=false;b.textContent='Send request';toast('Not sent. Check your connection and try again.')}return}
    if(phone){try{await navigator.share({text:t});close()}catch(x){if(x.name!=='AbortError')toast('Could not open sharing. Try again.')}return}
    try{await navigator.clipboard.writeText(t);close();toast('Copied. Paste it into a text or email to the plan manager.')}catch{toast('Could not copy. Select the text and copy it yourself.')}}}
function openChange(p){""")
# 3D on phones (Brady 12-22): view3d.js opens it cleanly from an opened or zoomed map
v3=hashlib.sha256(open(os.path.join(here,'..','view3d.js'),'rb').read()).hexdigest()[:10]
vo=hashlib.sha256(open(os.path.join(here,'..','offline.js'),'rb').read()).hexdigest()[:10]
rep(f'<script src="store.js?v={ver}"></script>',f'<script src="offline.js?v={vo}"></script><script src="store.js?v={ver}"></script><script src="view3d.js?v={v3}"></script>')
rep('</style>\n<script>try{const t=localStorage','#offs{font-size:14px;color:var(--mut);padding:8px 16px 0;max-width:1100px;margin:0 auto}#offs.off{color:#111;background:#ffd24d;font-weight:700;padding:8px 16px;max-width:none}\n</style>\n<script>try{const t=localStorage')
rep("jumpBar(fr);armPinch(fr);","jumpBar(fr);armPinch(fr);arm3d(fr,id,{S,qzOpen,placeable,view,render:renderPlan});")
rep("  shown=sig;\n","  {const f0=$('#fr');if(f0&&f0._v3on&&f0._v3on()&&shown0===id){f0._v3later=1;return}}   // someone else's edit arrived: redraw after 3D closes\n  shown=sig;shown0=id;\n")
rep("let shown='';","let shown='',shown0='';")
rep("f.classList.toggle('full',on);","f.classList.toggle('full',on);fullZoom(f,on);")
rep("return;frFull(f,e.data.prefire3d)});","return;frFull(f,e.data.prefire3d);if(!e.data.prefire3d&&f._v3exit)f._v3exit()});")
rep("S.planHtml[p.file]=await PROM.plan(p.file)}","S.planHtml[p.file]=(await PROM.plan(p.file)).replace('goTo(0,0,0,R*1.3)','goTo(0,0,0,R*1.3*(window.__v3f||1))')}")
# District map: street names run straight when the street is within 6 degrees of N-S or E-W, like the plan maps (Brady 12-22)
for v in ('a','A'):
    w={'a':'b','A':'B'}[v]
    o=f"let ang=Math.atan2({w}[1]-{v}[1],{w}[0]-{v}[0])*180/Math.PI;if(ang>90)ang-=180;if(ang<-90)ang+=180;"
    if o+"ang=snapAng" not in s: rep(o,o+"ang=snapAng(ang)??ang;")
# Plan addresses on the map sit in the middle of the plan's own lot(s), not at its map point, which can land on the road (12-22)
PA='const [x,y0]=P(p.lon,p.lat);const y=y0+13*s;'
if 'function plblAt(' not in s:
    rep('if(z>=PLBL_Z)for(const p of S.plans){','const lots=z>=PLBL_Z?planLots():[];if(z>=PLBL_Z)for(const p of S.plans){')
    rep(PA,'const [x,y]=plblAt(p,s,lots);')
    rep('function drawLabels(){',"""// where a plan's address goes: the middle of its lots; plans that share a lot, and lots too small to read, use the point below their mark
function plblAt(p,s,all){const [px0,py0]=P(p.lon,p.lat),below=[px0,py0+13*s];if(!PAR||!PAR.n)return below;const mine=all.filter(([id])=>id===p.id).map(([,i])=>i);
  if(!mine.length||all.some(([id,i])=>id!==p.id&&mine.includes(i)))return below;
  const mid=l=>{const b=[1e9,1e9,-1e9,-1e9];for(const i of l){const q=PAR.bb[i];b[0]=Math.min(b[0],q[0]);b[1]=Math.min(b[1],q[1]);b[2]=Math.max(b[2],q[2]);b[3]=Math.max(b[3],q[3])}return[(b[0]+b[2])/2,(b[1]+b[3])/2,Math.max(b[2]-b[0],b[3]-b[1])]};
  const on=c=>mine.some(i=>inParcel(i,c[0],c[1]));
  for(const c of [mid(mine),...mine.map(i=>mid([i]))])if(on(c))return c[2]<14*s?[c[0],c[1]+13*s]:[c[0],c[1]];
  return on([px0,py0])?[px0,py0]:below}
function drawLabels(){""")
# Map marks: blue lots only, no dots (Brady 12-22). Small lots keep an unseen tap area, and a lot with several plans opens the one nearest the tap.
rep("""<circle cx="${x}" cy="${y}" r="${r}" fill="#1469d7" stroke="#fff" stroke-width="${1.5*s}"/></g>`""","</g>`")
rep("if(hit!=null)for(const [id,i] of planLots())if(i===hit){pl=id;break}","if(hit!=null){let bd=1e18;for(const [id,i] of planLots())if(i===hit){const q=S.plans.find(z=>z.id===id),[qx,qy]=P(q.lon,q.lat),dd=(qx-X)**2+(qy-Y)**2;if(pl===null||dd<bd){pl=id;bd=dd}}}")
rep("return c[2]<14*s?[c[0],c[1]+13*s]:[c[0],c[1]];","return[c[0],c[1]];")
# Grabbing the nearest icon: the grab area shrinks on small drawings, or a phone-size floor layout would have no empty spot left to add one (12-22)
NR="const R=e.pointerType==='touch'?30:20,X=e.clientX"
if NR in s: rep(NR,"const _r=sv.getBoundingClientRect(),R=Math.min(e.pointerType==='touch'?30:20,Math.max(7,Math.min(_r.width,_r.height)*.1)),X=e.clientX")
# Disseminated check boxes: only the manager sees them (Brady 12-22)
rep("function dissem(p){if(p.status!=='complete')return '';","function dissem(p){if(p.status!=='complete'||!(window.PROM&&PROM.isManager&&PROM.isManager()))return '';")
# Phone banner (Brady 12-27, logo big enough to see its detail): the logo and title get the whole row, and Edit/Manager and Day move down beside the tabs. Goes after the app's own phone sizes.
i=s.index('</style>');s=s[:i]+'@media (max-width:600px){header.top{position:relative}header.top .brand{gap:14px}header.top .fd6l{width:92px;height:92px;margin:0 0 4px}header.top .brand h1{font-size:27px!important;line-height:1.05}header.top .hsub{font-size:14px!important;white-space:nowrap}header.top .hbtns{position:absolute;right:16px;bottom:3px;gap:6px}header.top .hbtns button{min-height:40px!important;padding:4px 11px!important;font-size:14px!important}}\n'+s[i:]
# "Tap to draw lines / Done" bar: the plan's frame is as tall as the whole plan, so a bar fixed inside it lands off screen; it belongs to the page (12-28)
LB="d.querySelectorAll('.qdonebar').forEach(b=>b.remove());const bar=d.createElement('div');"
if LB in s:
    rep(LB,"document.querySelectorAll('.qdonebar').forEach(b=>b.remove());const bar=document.createElement('div');")
    rep("</span><button type=\"button\">Done</button>';d.body.append(bar);","</span><button type=\"button\">Done</button>';document.getElementById('main').append(bar);")
    i=s.index('</style>');s=s[:i]+".qdonebar{position:fixed;left:50%;transform:translateX(-50%);bottom:calc(18px + env(safe-area-inset-bottom,0px));z-index:2700;display:flex;gap:10px;align-items:center;white-space:nowrap;background:#fff;color:#111;border:2px solid #0a7d32;border-radius:10px;padding:8px 10px;box-shadow:0 4px 16px rgba(0,0,0,.25);font:600 15px system-ui,sans-serif}.qdonebar button{font:700 15px system-ui,sans-serif;min-height:44px;padding:8px 16px;border-radius:8px;border:1px solid #0a7d32;background:#0a7d32;color:#fff}\n"+s[i:]
# No "Replaces old D6 plan" mark on a plan's page either (Brady 12-28); the records stay
RP="${repOld(p)?'<div style=\"margin-top:4px\">'+REPCK+'</div>':''}"
if RP in s: rep(RP,'')
# Map icons on floor layouts (Brady 12-30 9:47 PT): building equipment placed up to 25 ft outside the wall also counts, when that building is clearly
# the nearest one; the copy stays fully inside the drawing and is skipped where the same icon was already placed by hand. Skips itself once the app has it.
if 'mirNear' not in s:
    rep("if(!D.svg||!D.bl)return out;","if(!D.svg||!D.bl)return out;out.all=D.bl.filter(b=>b.b).map(b=>b.b);")
    rep("function mirrorSvgs(d){","""const MIRK=new Set(['knox','lock','fdc','riser','facp','gas','elec','water','stand','piv','elev','stair','roof','rtu','dext','other']);
function mirNear(M,u,b){const D=q=>Math.hypot(Math.max(q[0]-u.x,0,u.x-q[1]),Math.max(q[2]-u.y,0,u.y-q[3])),k=Math.min(b[1]-b[0],b[3]-b[2]),me=D(b);if(me<=Math.max(3,.08*k))return true;
  if(!MIRK.has(u.i)||me>Math.min(25,.25*k))return false;return (M.all||[]).every(q=>q.join()===b.join()||D(q)>=me*1.5)}
function mirrorSvgs(d){""")
    rep("if(u.m==null)mirrorSvgs(d).forEach(o=>{const [x0,x1,z0,z1]=o.b;const pd=Math.max(3,.08*Math.min(x1-x0,z1-z0));if(!(u.x>=x0-pd&&u.x<=x1+pd&&u.y>=z0-pd&&u.y<=z1+pd)||x1<=x0||z1<=z0)return;",
        "if(u.m==null)mirrorSvgs(d).forEach(o=>{const [x0,x1,z0,z1]=o.b;if(x1<=x0||z1<=z0||!mirNear(mirrorSvgs(d),u,o.b))return;const f2=fsOf(o.sv),hw=f2*.62*(u.z||1);")
    rep("cl=(v,a,w)=>w?Math.min(a+w,Math.max(a,v)):v;","cl=(v,a,w,e)=>w>2*hw+(e||0)?Math.min(a+w-hw-(e||0),Math.max(a+hw,v)):v;")
    rep("vbL.x,vbL.width)","vbL.x,vbL.width,u.i==='fdc'?f2*2.8*(u.z||1):0)")  # the word FDC sits to the right of its icon
    rep("tg2=turnG(o.sv);let g2=","tg2=turnG(o.sv);if(units.some(w=>w.i===u.i&&w.m!=null&&placeable(d)[w.m]===o.sv&&Math.hypot(w.x-lx,w.y-ly)<f2*2.5))return;let g2=")
# Plan addresses on the map: only when zoomed in farther, and only where the words fit inside the plan's own lot (Brady 12-30)
import re as _re
rep("const PLBL_Z=2.5;","const PLBL_Z=4,PLBL_NUM=5,PLBL_FULL=14;")
_i=s.index("// where a plan's address goes:");_j=s.index("function drawLabels(){",_i)
s=s[:_i]+"""// Where a plan's address goes: a spot where the words (one line, or number over street) sit fully inside the plan's own lots, nearest the middle.
// Plans sharing a lot stay near their own mark. When the address doesn't fit yet, just its house number (from PLBL_NUM), else nothing until zoomed in more;
// at PLBL_FULL it shows anyway, for lots too small to ever fit.
function plblFit(p,t,s,all,placed){const pt=P(p.lon,p.lat),m=t.match(/^(\\S+)\\s+(.+)$/),F=[[t]];if(m){F.push([m[1],m[2]]);const w=m[2].split(' ');if(w.length>2){let k=1,bd=1e9;for(let i=1;i<w.length;i++){const d=Math.max(w.slice(0,i).join(' ').length,w.slice(i).join(' ').length);if(d<bd){bd=d;k=i}}F.push([m[1],w.slice(0,k).join(' '),w.slice(k).join(' ')])}}
  const N=m&&1/s>=PLBL_NUM&&/^\\d/.test(m[1])?[[m[1]]]:[];
  const box=(c,L)=>{const hw=Math.max(...L.map(x=>x.length))*3.5*s+2*s,hh=(L.length*6.5+1)*s;return[c[0]-hw,c[1]-hh,c[0]+hw,c[1]+hh]};
  const free=b=>b[0]>=VB.x&&b[2]<=VB.x+VB.w&&b[1]>=VB.y&&b[3]<=VB.y+VB.h&&!placed.some(q=>!(b[2]<q[0]||b[0]>q[2]||b[3]<q[1]||b[1]>q[3]));
  const mine=PAR&&PAR.n?all.filter(([id])=>id===p.id).map(([,i])=>i):[];
  if(mine.length){const on=(x,y)=>mine.some(i=>inParcel(i,x,y)),shared=all.some(([id,i])=>id!==p.id&&mine.includes(i));
    const fits=b=>{for(let k=0;k<=8;k++){const x=b[0]+(b[2]-b[0])*k/8;if(!on(x,b[1])||!on(x,(b[1]+b[3])/2)||!on(x,b[3]))return false}return true};
    const B=[1e9,1e9,-1e9,-1e9];for(const i of mine){const q=PAR.bb[i];B[0]=Math.min(B[0],q[0]);B[1]=Math.min(B[1],q[1]);B[2]=Math.max(B[2],q[2]);B[3]=Math.max(B[3],q[3])}
    if(B[2]<VB.x||B[0]>VB.x+VB.w||B[3]<VB.y||B[1]>VB.y+VB.h)return null;
    const C=shared?pt:[(B[0]+B[2])/2,(B[1]+B[3])/2],V=[Math.max(B[0],VB.x),Math.max(B[1],VB.y),Math.min(B[2],VB.x+VB.w),Math.min(B[3],VB.y+VB.h)],c=[C,pt];
    for(let a=1;a<16;a++)for(let b=1;b<16;b++)c.push([V[0]+(V[2]-V[0])*a/16,V[1]+(V[3]-V[1])*b/16]);
    c.sort((a,b)=>(a[0]-C[0])**2+(a[1]-C[1])**2-(b[0]-C[0])**2-(b[1]-C[1])**2);
    for(const L of F.concat(N))for(const q of c){const b=box(q,L);if(free(b)&&fits(b))return{c:q,L,b}}
    if(1/s<PLBL_FULL)return null}
  else if(1/s<PLBL_FULL)return null;
  for(const q of [pt,[pt[0],pt[1]+16*s]])for(const L of N.concat(F.slice().reverse())){const b=box(q,L);if(free(b))return{c:q,L,b}}return null}
"""+s[_j:]
_i=s.index("const [x,y]=plblAt(p,s,lots);");_e='data-pl="${esc(p.id)}">${esc(t)}</text>`}';_j=s.index(_e,_i)+len(_e)
s=s[:_i]+"""const t=String(p.address||p.name||'').split(',')[0].trim();if(!t)continue;const f=plblFit(p,t,s,lots,placed);if(!f)continue;placed.push(f.b);const [x,y]=f.c;
    out+=`<text x="${x}" y="${y}" font-size="${12*s}" text-anchor="middle" dominant-baseline="middle" class="plbl" stroke-width="${3.5*s}" paint-order="stroke" font-weight="700" data-pl="${esc(p.id)}">${f.L.length>1?f.L.map((l,i)=>`<tspan x="${x}" y="${y+(i-(f.L.length-1)/2)*13*s}">${esc(l)}</tspan>`).join(''):esc(f.L[0])}</text>`}"""+s[_j:]
# No "not an official plan" warning on any plan (Brady 12-30): not in the page, not in the short phone banner
_o="h.append(el('p','mu-w',(done?'':'Not field-verified. ')+'Not an official Fire District 6 plan.'));"
if _o in s: rep(_o,"if(!done)h.append(el('p','mu-w','Not field-verified.'));")
rep("*(window.__v3f||1))')}","*(window.__v3f||1))').replace(/<span class=\"unoff\"[^>]*>[^<]*<\\/span>/g,'')}")
if 'ot an official' in s or "NOT_OFFICIAL='" in s: sys.exit('the "not official" warning is still in the page')
# Clear button in the map search too (Brady 1-1); the app adds it to the library box
if "addClr($('#mq'))" not in s: rep("drawPins();loadParcels();mapSearch();","drawPins();loadParcels();mapSearch();addClr($('#mq'));")
open(sys.argv[2],'w').write(s)
import subprocess,os;subprocess.run([sys.executable,os.path.join(os.path.dirname(os.path.abspath(__file__)),'print-short.py'),sys.argv[2]],check=True)   # shorter printed banner; skips itself once the app has it
print('index ok',len(s))
