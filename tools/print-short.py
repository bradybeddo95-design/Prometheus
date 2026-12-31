import sys
# Brady 12-30 18:48 PT: shorter printed banner. Description wraps around the emblem (top right) and the QR (bottom right, beside the link);
# the "TEST PLAN" and "Field edits" notes share one line. Run after print-banner-thin-1230.py.
p=sys.argv[1];s=open(p).read()
if 'mubi' in s: print('short banner already in');sys.exit()
def rep(a,b):
    global s
    assert s.count(a)==1,(s.count(a),a[:90]);s=s.replace(a,b)
rep("const fe=h.querySelector('.fedit');if(fe)lc.append(fe);","const nt=doc.createElement('p');nt.className='munote';[h.querySelector('.test'),h.querySelector('.fedit')].forEach(e=>{if(e){if(nt.firstChild)nt.append(' ');const o=doc.createElement('span');o.className=e.className;o.append(...e.childNodes);e.remove();nt.append(o)}});if(nt.firstChild)lc.append(nt);")
rep("a.title='Scan for 3D';h.append(w);h.append(a);x.remove()}","a.title='Scan for 3D';h.append(w);\n    const bx=doc.createElement('div');bx.className='mub';const bi=doc.createElement('div');bi.className='mubi';const sd=doc.createElement('div');sd.className='muside';const lg=h.querySelector('.fd6logo');bi.append(sd,...[...h.childNodes].filter(e=>e!==lg));if(lg)sd.append(lg);sd.append(a);bx.append(bi);h.append(bx);x.remove()}")
i=s.index("st.textContent='header.top{position:relative;padding:8px 12px 8px 14px!important}");j=s.index(".mu1 svg:not(li svg)",i)
s=s[:i]+("st.textContent='header.top{position:relative;min-height:0!important;padding:6px 10px 6px 14px!important}.mub{display:flex}.mubi{flex:1;min-width:0;min-height:96px}"
".muside{float:right;height:100%;min-height:96px;width:68px;display:flex;flex-direction:column;justify-content:space-between;align-items:flex-end;shape-outside:polygon(24px 0,100% 0,100% 100%,0 100%,0 calc(100% - 62px),24px calc(100% - 62px))}"
"header.top .fd6logo{position:static!important;margin:0!important;width:34px!important;height:34px!important;flex:none}.muq{background:#fff;border-radius:4px;padding:2px;line-height:0;flex:none}.muq svg{width:54px;height:54px;display:block}"
"header.top h1{margin:0!important;line-height:1.1}header.top .mu-p{display:block!important;max-width:none!important;margin:2px 0 0!important;line-height:1.3}.munote{margin:3px 0 0!important;font-size:11px!important;line-height:1.45}header.top .munote .test,header.top .munote .fedit{display:inline!important;margin:0 6px 0 0!important;font-size:11px!important}header.top .munote .test{padding:1px 6px;-webkit-box-decoration-break:clone;box-decoration-break:clone}"
".mulink{margin:2px 0 0!important;font-size:12px!important;line-height:1.3;word-break:break-all}.mulink a{color:inherit;text-decoration:underline}@media print{header.top{padding:6px 10px 6px 14px!important}")+s[j:]
open(p,'w').write(s);print('short banner ok')
