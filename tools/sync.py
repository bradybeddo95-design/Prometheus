#!/usr/bin/env python3
"""Keeps Prometheus in step with the pre-fire app.

  sync.py init                                   make the passcode, data key and data/keys.json (once)
  sync.py run --plans F --field F [--changes F] --existing F [--push] [--allow-drop]
        F = the text files that db_list (as_file) saves: one JSON object per line {id, data, version}

run publishes every plan whose app status is Field checking or Complete, drops the others, merges quick edits made on
either side, rebuilds index.html, and lists what must be written back to the app in <work>/writes.json as
[{op, path, file_path, ifVersion}], the form db_write_files takes. It never writes to the app itself.
The merge base is the app's state as read on the last run, so a run that is cut short is safe to repeat."""
import argparse,base64,gzip,hashlib,hmac,json,os,re,secrets,shutil,subprocess,sys
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
REPO=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PF=os.environ.get('PROM_FILES','/mnt/project-files'); APP=PF+'/prefire-app'; KEYF=os.environ.get('PROM_KEYS',PF+'/.keys/prometheus.json')
ITER=600000; SHOW={'draft':'draft','fieldchecked':'draft','complete':'complete'}
STATIC=['basemap.json','parcels.txt','parcel-info.json','streets.json','h2c.js','jspdf.js','qr.js']
NAMES={'u_EmrmcNySoI9u03TSl6inDQ':'Brady','claude':'claude'}
b64=lambda b:base64.b64encode(b).decode()
# 142.0 (Python) and 142 (a browser) are the same number: without this a merge keeps both copies of an item
whole=lambda o:int(o) if isinstance(o,float) and o.is_integer() else {k:whole(v) for k,v in o.items()} if isinstance(o,dict) else [whole(v) for v in o] if isinstance(o,list) else o
J=lambda o:json.dumps(whole(o),sort_keys=True,ensure_ascii=False)
norm=lambda c:re.sub(r'[^a-z0-9]','',c.lower())
def extra_lots():
    """append the lots in tools/extra-lots.json that the app's parcel files lack"""
    f=REPO+'/tools/extra-lots.json'
    if not os.path.exists(f): return
    t=open(REPO+'/parcels.txt').read().rstrip('\n');info=json.load(open(REPO+'/parcel-info.json'));have={str(v[0]) for v in info.values() if v};n=len([l for l in t.split('\n')[1:] if l])
    for a,x in json.load(open(f)).items():
        if a in have: continue
        t+='\n'+x['line'];info[str(n)]=[a,'','','',0,0,0,0];n+=1
    open(REPO+'/parcels.txt','w').write(t);open(REPO+'/parcel-info.json','w').write(json.dumps(info,separators=(',',':'),ensure_ascii=False))
def seal(k,b): iv=secrets.token_bytes(12); return iv+AESGCM(k).encrypt(iv,b,None)
def unseal(k,b): return AESGCM(k).decrypt(b[:12],b[12:],None)
def rd(rel,k,default):
    p=f'{REPO}/{rel}'
    return json.loads(gzip.decompress(unseal(k,open(p,'rb').read()))) if os.path.exists(p) else default
def wr(rel,k,obj):
    """write only when the content changed, so quiet runs make no commit"""
    p=f'{REPO}/{rel}'
    if os.path.exists(p) and J(rd(rel,k,None))==J(obj): return False
    open(p,'wb').write(seal(k,gzip.compress(json.dumps(obj,ensure_ascii=False,separators=(',',':')).encode(),9))); return True

# Codes: anything readable without signing in goes through redact(). store.js has the same rules for edits made on the site.
HIDE='[code hidden]'; NUM=re.compile(r'[#*]?[0-9](?:[\s\-]?[0-9]){2,}[#*]?')
SENS=re.compile(r'\b(codes?|combo|combination|passcode|password|pin|key ?pad|lock ?box)\b|\bgates?\W{0,3}[0-9]{3}',re.I)
SKIP={'date','id','who','updatedAt','updatedBy','moves','walls','created','by','plan','status','scope'}
PAGE=re.compile(r'((?:gates?|lock ?box|access|door|entry|key ?pad|alarm|panel|elevator|knox)\b[^.<>]{0,30}\b(?:codes?|combo|combination|passcode|pin)\b(?:\W{0,4}is)?\W{0,6})([#*]?[0-9](?:[\s\-]?[0-9]){2,}[#*]?)',re.I)
notag=lambda t:re.sub(r'<[^>]*>','',t)
mask=lambda t:''.join(x if i%2 else NUM.sub(HIDE,x) for i,x in enumerate(re.split(r'(<[^>]*>)',t)))
def redact(o):
    if isinstance(o,str): return mask(o) if SENS.search(notag(o)) else o
    if isinstance(o,list): return [redact(x) for x in o]
    if not isinstance(o,dict): return o
    own=[k for k in o if k not in SKIP]
    hit=SENS.search(' '.join(notag(o[k]) if isinstance(o[k],str) else '' for k in own))
    return {k:v if k in SKIP else (mask(v) if hit else v) if isinstance(v,str) else redact(v) for k,v in o.items()}
def redact_live(l): return {**{k:v for k,v in l.items() if k!='done'},'field':{i:redact(f) for i,f in l['field'].items()},'changes':{i:redact(f) for i,f in l['changes'].items() if f.get('src')!='crew'}}
def redact_plan(p): return {**p,**{k:redact(p[k]) for k in ('name','occupancy','quick','rk') if k in p}}
def opened(k,s): return json.loads(gzip.decompress(unseal(k,base64.b64decode(s))))
def rd_live(dk):
    p=REPO+'/data/live.json'
    if os.path.exists(p): return opened(dk,json.load(open(p))['full'])
    return rd('data/live.bin',dk,{'field':{},'changes':{},'status':{}})
def wr_live(dk,ok,obj):
    p=REPO+'/data/live.json'; pub=redact_live(obj); z=lambda o:gzip.compress(json.dumps(o,ensure_ascii=False,separators=(',',':')).encode(),9)
    if os.path.exists(p):
        c=json.load(open(p))
        if J(opened(dk,c['full']))==J(obj) and J(opened(ok,c['pub']))==J(pub): return
    json.dump({'v':1,'full':b64(seal(dk,z(obj))),'pub':b64(seal(ok,z(pub)))},open(p,'w'))
def open_key():
    """the key every visitor gets, published in data/keys.json"""
    k=json.load(open(KEYF))
    if 'open' not in k: k['open']=b64(secrets.token_bytes(32)); json.dump(k,open(KEYF,'w'))
    p=REPO+'/data/keys.json'; j=json.load(open(p))
    if j.get('open')!=k['open']: j['open']=k['open']; json.dump(j,open(p,'w'),indent=1)
    return base64.b64decode(k['open'])

MISSING=object()
def keyed(a):
    m,n={},{}
    for x in a:
        k='i'+str(x['id']) if isinstance(x,dict) and x.get('id') is not None else 'k'+'|'.join(str(x.get(q,'')) for q in 'kmw') if isinstance(x,dict) and x.get('k') is not None else J(x)
        n[k]=n.get(k,0)+1; m[k if n[k]==1 else f'{k}#{n[k]}']=x
    return m
def merge3(b,a,s):
    """b = common base, a and s = the two sides; s wins a true conflict (same rules as store.js)"""
    eq=lambda x,y:(x is y) if MISSING in (x,y) or x is MISSING or y is MISSING else J(x)==J(y)
    if eq(a,s) or eq(b,s): return a
    if eq(b,a): return s
    if isinstance(a,dict) and isinstance(s,dict):
        B=b if isinstance(b,dict) else {}; o={}
        for k in list(a)+[k for k in s if k not in a]:
            v=merge3(B.get(k,MISSING),a.get(k,MISSING),s.get(k,MISSING))
            if v is not MISSING: o[k]=v
        return o
    if isinstance(a,list) and isinstance(s,list):
        B,A,S=keyed(b if isinstance(b,list) else []),keyed(a),keyed(s); o=[]
        for k in list(S)+[k for k in A if k not in S]:
            v=merge3(B.get(k,MISSING),A.get(k,MISSING),S.get(k,MISSING))
            if v is not MISSING: o.append(v)
        return o
    return s

def docs(f):
    if not f: return {}      # an empty collection saves no file
    out={}
    for l in open(f):
        l=l.strip()
        if l.startswith('{'):
            d=json.loads(l)
            if 'id' in d and 'data' in d: out[d['id']]=(d['data'],d.get('version'))
            elif d.get('tooLarge'): sys.exit(f"STOP: {d['id']} was too large to list")
    return out
def git(*a,check=True): return subprocess.run(['git','-C',REPO,*a],check=check,capture_output=True,text=True)

def init():
    if os.path.exists(KEYF): sys.exit('keys already exist')
    words=[w.strip().split()[-1] for w in open(sys.argv[2]) if w.strip()]; words=[w for w in words if re.fullmatch('[a-z]{4,7}',w)]
    code=' '.join(secrets.choice(words) for _ in range(5)); salt=secrets.token_bytes(16); dk=secrets.token_bytes(32)
    kek=hashlib.pbkdf2_hmac('sha256',norm(code).encode(),salt,ITER)
    os.makedirs(os.path.dirname(KEYF),exist_ok=True); json.dump({'passcode':code,'salt':b64(salt),'dk':b64(dk)},open(KEYF,'w'))
    json.dump({'v':1,'salt':b64(salt),'crew':b64(seal(kek,json.dumps({'dk':b64(dk)}).encode()))},open(REPO+'/data/keys.json','w'),indent=1)
    json.dump({'editors':[]},open(REPO+'/data/editors.json','w'),indent=1); print('words',len(words),'keys written')

# A plan page may link to another plan's Claude page, which crews can't open: point it at that plan here, or keep only its words.
SITE='https://bradybeddo95-design.github.io/Prometheus/'
PLINK=re.compile(r'<a [^>]*href="https://claude\.ai/[^"]*?/([^/"]+)/?"[^>]*>(.*?)</a>',re.S)
def site_link(m,P):
    i=next((i for i,(p,_) in P.items() if str(p.get('link','')).rstrip('/').endswith('/'+m[1]) and p.get('status') in SHOW),None)
    return f'<a href="{SITE}#plan-{i}" target="_top">{m[2]}</a>' if i else m[2]

def run(o):
    dk=base64.b64decode(json.load(open(KEYF))['dk']); rep={}
    if o.push:
        git('fetch','-q','origin','main'); git('checkout','-q','-B','main','origin/main'); git('reset','-q','--hard','origin/main')
    ok=open_key()
    P,F,C,E=(docs(f) for f in (o.plans,o.field,o.changes,o.existing))
    old=rd('data/plans.bin',dk,{'plans':{},'files':{}}); live=rd_live(dk); base=rd('data/base.bin',dk,{'field':{},'changes':{},'status':{}})
    # ---- approved plans are locked before anything else can redraw them; risk and unknown facts drive the field-check list
    TOOL=PF+'/prefire-plans/src/'
    r=subprocess.run([sys.executable,'-I',TOOL+'lock-approved.py',o.plans],capture_output=True,text=True); rep['locks']=(r.stdout or r.stderr).strip()[-300:]
    rf=o.work.rstrip('/')+'-risk.json'; r=subprocess.run([sys.executable,'-I',TOOL+'risk-rank.py',o.plans,o.field,'--out',rf],capture_output=True,text=True)
    RISK=json.load(open(rf))['plans'] if r.returncode==0 and os.path.exists(rf) else {}
    if not RISK: rep['no_risk']=(r.stderr or r.stdout).strip()[-300:]
    # ---- plans
    plans,files,miss,codes={}, {}, [], []; exist={}
    for i,(p,_) in sorted(P.items()):
        if p.get('status') not in SHOW: continue
        src=f"{APP}/{p.get('file') or ''}"
        if not p.get('file') or not os.path.isfile(src): miss.append(i); continue
        html,nc=PAGE.subn(lambda m:m[1]+HIDE,open(src,encoding='utf-8').read()); html=PLINK.sub(lambda m:site_link(m,P),html).encode()
        if nc: codes.append(i)
        sha=hashlib.sha256(html).hexdigest(); rel='p/'+hmac.new(dk,i.encode(),'sha256').hexdigest()[:20]+'.bin'
        files[rel]=sha
        if old.get('v')!=2 or old['files'].get(rel)!=sha or not os.path.exists(f'{REPO}/{rel}'):
            os.makedirs(REPO+'/p',exist_ok=True); open(f'{REPO}/{rel}','wb').write(seal(ok,gzip.compress(html,9)))
        q={k:p[k] for k in ('address','city','name','occupancy','parcel','parcels','lat','lon','completedAt','fieldCheckedAt','fieldCheckedByName','draftAt','updatedAt','quick','dissem') if p.get(k) is not None}
        q.update(status=SHOW[p['status']],file=f'{rel}?v={sha[:10]}')
        if i in RISK: q['rk']={**{k:RISK[i][k] for k in ('s','l','w')},'f':[PAGE.sub(lambda m:m[1]+HIDE,t) for t in RISK[i].get('f',[])]}
        if p.get('updatedBy') in NAMES: q['updatedBy']=NAMES[p['updatedBy']]
        plans[i]=q
        for l in {str(x) for x in [p.get('parcel'),*(p.get('parcels') or [])] if x}:
            if l in E: exist[l]={'old':True}
    n0=len(old['plans'])
    if n0-len(plans)>max(10,n0*.2) and not o.allow_drop: sys.exit(f'STOP: only {len(plans)} plans to publish, was {n0}. Check the app data, then use --allow-drop if this is right.')
    if os.path.isdir(REPO+'/p'):
        for f in os.listdir(REPO+'/p'):
            if 'p/'+f not in files: os.remove(f'{REPO}/p/{f}')
    # ---- quick edits, change requests, status
    writes=[]; core=lambda d:{k:d[k] for k in ('quick','dissem') if d.get(k) is not None}
    nf,nb={}, {'field':{},'changes':{},'status':{}}
    for i in sorted(P):
        a,ver=F.get(i,({},None)); s=live['field'].get(i)
        if i in plans and i in F: nb['field'][i]=core(a)
        if s is None and i not in F: continue
        A=core(a) if i in F else MISSING; S_=core(s) if s is not None else MISSING; B=base['field'].get(i,MISSING)
        if s is None: m=A
        elif i not in F: m=S_
        else: m=merge3(B,A,S_) if str(s.get('updatedAt',''))>=str(a.get('updatedAt','')) else merge3(B,S_,A)
        at=max(str(a.get('updatedAt') or ''),str((s or {}).get('updatedAt') or '')); newer=s if s is not None and str(s.get('updatedAt') or '')==at else a
        if s is not None and (i not in F or J(m)!=J(core(a))):
            d={**a,'quick':m.get('quick'),'dissem':m.get('dissem'),'updatedAt':at}; d.pop('updatedBy',None); writes.append(('set',f'field/{i}',d,ver))
        if i in plans:
            who=newer.get('updatedBy'); nf[i]={**m,'updatedAt':at}
            who=NAMES.get(who,who if newer is s else None)
            if who: nf[i]['updatedBy']=who
    ns={}
    for i,s in live['status'].items():
        if i not in P or P[i][0].get('status') not in SHOW: continue
        app=SHOW[P[i][0]['status']]; was=base['status'].get(i,app)
        if app==s['status'] or app!=was: continue        # already in the app, or Brady changed it there since
        ns[i]=s; writes.append(('update',f'plans/{i}',{k:v for k,v in s.items() if k!='updatedBy'},P[i][1]))
    nb['status']={i:q['status'] for i,q in plans.items()}
    nc={}
    for i,(c,ver) in C.items():
        s=live['changes'].get(i) or {}
        if s.get('status')=='done' and c.get('status')!='done':      # the manager marked it done on the site
            writes.append(('update',f'changes/{i}',{'status':'done','doneAt':s.get('doneAt'),'doneNote':'Marked done in Prometheus'},ver)); nb['changes'][i]=1; nc[i]=s; continue
        if c.get('plan') in plans and c.get('status')!='done': nc[i]={k:c[k] for k in ('plan','text','scope','status','created') if k in c}; nc[i].update({k:s[k] for k in ('src','by') if k in s}); nb['changes'][i]=1
    for i,c in live['changes'].items():
        if i in C or i in base['changes'] or c.get('plan') not in P or c.get('status')=='done': continue
        if c.get('status')=='new': nc[i]=c; continue      # sent in without a code: stays on the site until the manager approves it
        d={'plan':c['plan'],'text':str(c.get('text',''))[:4000],'scope':'plan','status':'open','created':c.get('created'),'from':'Prometheus: '+str(c.get('by',''))}
        writes.append(('set',f'changes/{i}',d,None))
        if c['plan'] in plans: nc[i]=c
    wr('data/plans.bin',dk,{'v':2,'plans':plans,'files':files,'existing':exist}); wr('data/pub.bin',ok,{'plans':{i:redact_plan(p) for i,p in plans.items()},'existing':exist})
    if os.path.exists(REPO+'/data/live.bin'):
        if os.path.exists(REPO+'/data/live.json'): rep['stray_live_bin']='an old copy of the page saved edits to data/live.bin: merge them by hand, then delete it'
        else: os.remove(REPO+'/data/live.bin')
    fin={i:x for i,x in (live.get('done') or {}).items() if i in plans}      # editors' finished field checks, for the manager to acknowledge
    wr_live(dk,ok,{'field':nf,'changes':nc,'status':ns,'done':fin}); wr('data/base.bin',dk,nb)
    # ---- app shell
    for f in STATIC:
        if os.path.exists(f'{APP}/{f}'): shutil.copyfile(f'{APP}/{f}',f'{REPO}/{f}')
    extra_lots()
    tmp=REPO+'/.index.tmp'; r=subprocess.run([sys.executable,'-I',REPO+'/tools/build-index.py',APP+'/index.html',tmp],capture_output=True,text=True)
    if r.returncode==0: os.replace(tmp,REPO+'/index.html')
    else: rep['page_not_updated']=(r.stderr or r.stdout).strip()[:400]
    # ---- what to write back to the app
    W=o.work; shutil.rmtree(W,ignore_errors=True); os.makedirs(W); wl=[]
    for n,(op,path,d,ver) in enumerate(writes):
        fp=f'{W}/{n}.json'; json.dump(d,open(fp,'w'),ensure_ascii=False); wl.append({'op':op,'path':path,'file_path':fp,**({'ifVersion':ver} if ver else {})})
    json.dump(wl,open(W+'/writes.json','w'))
    git('add','-A'); ch=git('diff','--cached','--name-only').stdout.split()
    rep.update(plans=len(plans),added=sorted(set(plans)-set(old['plans'])),removed=sorted(set(old['plans'])-set(plans)),missing_page=miss,codes_masked_in_pages=codes,files_changed=len(ch),app_writes=len(wl))
    if o.push and ch:
        git('-c','user.name=Claude','-c','user.email=noreply@anthropic.com','commit','-q','-m','Sync plans')
        p=git('push','-q','origin','HEAD:main',check=False)
        rep['pushed']=p.returncode==0
        if p.returncode: rep['push_error']=p.stderr.strip()[-300:]
    print(json.dumps(rep,indent=1))
    if wl: print('Write back to the app with db_write_files, up to 50 at a time:'); print(json.dumps(wl))

if __name__=='__main__':
    if sys.argv[1:2]==['init']: init()
    else:
        a=argparse.ArgumentParser(); a.add_argument('cmd',choices=['run'])
        for k in ('plans','field','changes','existing'): a.add_argument('--'+k,default=None,required=k in ('plans','field','existing'))
        a.add_argument('--work',default='/tmp/prometheus-writes'); a.add_argument('--push',action='store_true'); a.add_argument('--allow-drop',action='store_true'); run(a.parse_args())
