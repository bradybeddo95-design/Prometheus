/* 3D view on phones (Brady 12-22). The plan page draws the 3D itself; this opens it cleanly from the site:
   - the 3D code is hosted here and fetched while the plan is being read, so a tap doesn't wait on another website
   - an opened ("Open map") or pinch-zoomed page is put away first, and the opened map comes back on exit
   - the camera is framed for a narrow screen, and two fingers slide along the ground */
(function(){
'use strict';
const BASE=location.origin+location.pathname.replace(/[^/]*$/,''),VV=window.visualViewport;
const wait=ms=>new Promise(r=>setTimeout(r,ms)),paint=()=>new Promise(r=>{requestAnimationFrame(()=>requestAnimationFrame(r));setTimeout(r,250)});
const script=(d,src)=>new Promise((ok,no)=>{const s=d.createElement('script');s.src=src;s.onload=ok;s.onerror=()=>{s.remove();no(new Error(src))};d.head.append(s)});

/* full-screen frame while the page is pinch-zoomed: ask the browser to zoom out, and fit the frame to what is visible until it does */
let meta=null,metaWas='',box=null;
function fitBox(){if(!box||!VV)return;const s=VV.scale,st=box.style,set=(k,v)=>v===null?st.removeProperty(k):st.setProperty(k,v,'important');
  if(s>1.01&&box.classList.contains('full')){if(!box._h)box._h0=box.style.height;box._h=1;set('left',VV.offsetLeft+'px');set('top',VV.offsetTop+'px');set('width',VV.width*s+'px');set('height',VV.height*s+'px');set('right','auto');set('bottom','auto');set('transform-origin','0 0');set('transform','scale('+1/s+')')}
  else if(box._h){for(const k of ['left','top','width','right','bottom','transform-origin','transform'])set(k,null);st.height=box._h0||'';box._h=0}}
if(VV){VV.addEventListener('resize',fitBox);VV.addEventListener('scroll',fitBox)}
window.fullZoom=(fr,on)=>{meta=meta||document.querySelector('meta[name=viewport]');
  if(on){if(!box&&meta){metaWas=meta.content;meta.content=metaWas+', maximum-scale=1'}box=fr;fitBox()}
  else if(box){fitBox();box=null;if(meta&&metaWas)meta.content=metaWas}};

function libs(w){if(w._v3libs)return w._v3libs;const d=w.document;
  return w._v3libs=(async()=>{if(!w.THREE)await script(d,BASE+'three.min.js');if(!w.THREE.OrbitControls)await script(d,BASE+'OrbitControls.js');lazyDraw(w)})().catch(e=>{w._v3libs=null;throw e})}
/* draw only while something moves or was just touched, so the phone stays cool and quick */
function lazyDraw(w){const T=w.THREE;if(T._lazy)return;T._lazy=1;const Make=T.WebGLRenderer;
  T.WebGLRenderer=function(o){const r=new Make({...o,powerPreference:'high-performance'}),draw=r.render,size=r.setSize;let until=0,last='';
    const wake=()=>{until=performance.now()+1500};wake();
    for(const e of ['pointerdown','pointermove','pointerup','click','keydown','wheel','resize','touchmove'])w.addEventListener(e,wake,{capture:true,passive:true});
    document.addEventListener('visibilitychange',wake);
    r.setSize=function(){wake();return size.apply(r,arguments)};
    r.render=function(sc,cam){cam.updateMatrixWorld();const k=cam.matrixWorld.elements.map(v=>v.toFixed(3)).join()+cam.projectionMatrix.elements[0];if(k!==last){last=k;wake()}
      if(performance.now()<until)draw.call(r,sc,cam)};
    return r}}
function tune(w){const v=w.__v3;if(!v||v._tuned)return;v._tuned=1;const {cam,ctl}=v;
  ctl.screenSpacePanning=false;ctl.dampingFactor=.14;
  const a=w.innerWidth/Math.max(1,w.innerHeight),f=w.__v3f=Math.min(2.4,Math.max(1,1.05/a));
  ctl.maxDistance*=f;cam.far*=f;cam.updateProjectionMatrix();cam.position.sub(ctl.target).multiplyScalar(f).add(ctl.target);ctl.update()}

window.arm3d=(fr,id,{S,qzOpen,placeable,view,render})=>{let d;try{d=fr.contentDocument}catch{return}const w=d&&d.defaultView;if(!w||w._v3arm||!d.querySelector('.b3d')||!d.getElementById('v3d'))return;w._v3arm=1;
  let go=false,busy=false,back=null;
  const host=d.getElementById('v3d'),msg=d.getElementById('v3load');host.style.zIndex='3000';
  const start=async btn=>{if(busy)return;busy=true;
    const q=d.querySelector('svg.qzon')&&S.qz?{...S.qz}:null;
    if(q){d._qzClose(true);S.qz=null}
    back=q;d.documentElement.style.zoom='';frFull(fr,true);
    host.hidden=false;const first=!w.__v3;if(first){msg.textContent='Loading 3D…';msg.hidden=false}
    try{await libs(w)}catch{}   // offline here: the page's own loader tries next and shows its message
    await paint();if(first)await wait(30);
    if(!d.defaultView||host.hidden){busy=false;return}
    go=true;btn.dispatchEvent(new w.MouseEvent('click',{bubbles:true}));go=false;
    for(let i=0;i<200&&!w.__v3;i++)await wait(50);
    tune(w);busy=false};
  const on=e=>{const b=e.target.closest&&e.target.closest('.b3d');if(!b||go)return;
    if(e.type==='keydown'&&e.key!=='Enter'&&e.key!==' ')return;
    if(d._qzT&&Date.now()-d._qzT<450)return;   // end of a map drag, not a tap
    e.preventDefault();e.stopImmediatePropagation();start(b)};
  w.addEventListener('click',on,true);w.addEventListener('keydown',on,true);
  fr._v3exit=()=>{const q=back;back=null;if(view()!=='plan')return;if(fr._v3later){fr._v3later=0;S.qz=q;render();return}if(!q||S.qz)return;const sv=placeable(d)[q.i];if(sv)qzOpen(fr,id,sv,q)};
  fr._v3on=()=>!host.hidden;
  (w.requestIdleCallback||(f=>setTimeout(f,1200)))(()=>libs(w).catch(()=>{}),{timeout:4000})};
})();
