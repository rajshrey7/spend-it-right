import urllib.request,json,time
url='http://127.0.0.1:8765'
assert b'PROVISIONAL' in urllib.request.urlopen(url).read()
opts=json.load(urllib.request.urlopen(url+'/settings'))
def check(key,budget,exclude='',force=''):
    payload=dict(date=opts['dates'][0],budget=budget,exclude=exclude,force=force,**{k:', '.join(v) for k,v in opts['briefs'][key].items()})
    req=urllib.request.Request(url+'/plan',data=json.dumps(payload).encode(),headers={'Content-Type':'application/json'})
    st=time.perf_counter()
    plan=json.load(urllib.request.urlopen(req))
    print(key,budget,plan.get('error') or plan['usual']['spent'],round(time.perf_counter()-st,3),flush=True)
    return plan
one=check('headset',1000000)
two=check('headset',600000)
ch=one['usual']['items'][0]['ch']
edit=check('headset',1000000,ch)
assert all(ch not in {r['ch'] for r in edit[k]['items']} for k in ['usual','followers'])
assert all(r['reason'] and r['expected']>=0 for r in two['usual']['items'])
print(check('headset',1000000,force=one['alternatives'][0])['why'])
assert '4' in check('sunscreen',600000)['error']
assert '4' in check('headset',1000)['error']
print('UI checks passed')
