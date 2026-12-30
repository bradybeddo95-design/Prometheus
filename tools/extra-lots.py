#!/usr/bin/env python3
"""extra-lots.py ACCOUNT ...   Adds county lots that parcels.txt lacks to tools/extra-lots.json; sync.py appends them to parcels.txt and
parcel-info.json on every run, so a plan on such a lot is shaded on the map. Get the accounts from tests/lots.js ("no lot")."""
import json,os,sys,urllib.parse,urllib.request
F=os.path.join(os.path.dirname(os.path.abspath(__file__)),'extra-lots.json');X0,Y0,SC=-12275000,4565000,100000
def enc(v):
    o=''
    for n in v:
        n=~(n<<1) if n<0 else n<<1
        while n>=32: o+=chr((32|(n&31))+63);n>>=5
        o+=chr(n+63)
    return o
D=json.load(open(F)) if os.path.exists(F) else {}
for a in sys.argv[1:]:
    q=urllib.parse.urlencode({'where':f'Prop_id={int(a)}','outFields':'*','outSR':4326,'f':'json'})
    fs=json.load(urllib.request.urlopen('https://gis.clark.wa.gov/arcgisfed/rest/services/ClarkView_Public/TaxlotsPublic/MapServer/0/query?'+q,timeout=60)).get('features',[])
    if not fs: print(a,'not found');continue
    out=[]
    for f in fs:
        for r in f['geometry']['rings']:
            p=[(round(x*SC),round(y*SC)) for x,y in r];v=[];x,y=X0,Y0
            for X,Y in p:
                if v and (X,Y)==(x,y): continue
                v+=[X-x,Y-y];x,y=X,Y
            out.append(enc(v))
    D[a]={'line':'c'+' '.join(out)};print(a,len(out),'rings',{k:fs[0]['attributes'].get(k) for k in('GISAc','Pt1Desc','BldgSqft')})
json.dump(D,open(F,'w'),indent=1)
