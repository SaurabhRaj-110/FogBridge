"""Use only a fresh isolated demo room for the API smoke test."""
import json, sys, time
from urllib.request import Request, urlopen

base=sys.argv[1].rstrip('/')
def request(path, **args):
    data=json.dumps(args).encode() if args else None
    req=Request(base+path,data=data,headers={'content-type':'application/json'})
    with urlopen(req,timeout=15) as r:
        return json.load(r) if args else r.read()
for path in ['/','/app.js','/style.css','/night.svg']:
    assert len(request(path))>200
r=request('/api',action='new')
assert r['plan']['best']['d']==17
key=dict(room=r['room'],token=r['token'])
r=request('/api',**key,action='edit',rev=1,capacity=24,limit=20,ready1=9,ready2=30,count1=4,count2=8)
assert r['plan']['best']['d']==11
r=request('/api',**key,action='approve',rev=2)
assert r['state']['approved']==11
r=request('/api',room=r['room'],action='claim',rev=3,seat=0)
assert r['state']['seated']==[0]
r=request('/api',room=r['room'],action='read')
assert r['rev']==4 and not r['coordinator']
if base.startswith('https://'):
    assert r['runtime']=='AWS Lambda + DynamoDB'
print(r['runtime'], 'PASS | 22:17 -> fog -> 22:11 -> approved -> one seat persisted')
