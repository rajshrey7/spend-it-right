from src.planner.snapshot import *
from src.planner.plan import pools,plan,parse,Adapter,solve,LIMITS
from src.planner.portfolio import simulate,snapshots
from src.planner.planner import snapshot,eligible,briefs,popular
from datetime import date
from copy import deepcopy
from collections import defaultdict
from statistics import median
ids,_=development()
archive=snapshots()
info={ds:{} for ds in pools}

for ch,g in groupby(stream(ids,['ch','d','id','views','title','tags']),lambda r:r[0]):
 rows=[(date.fromisoformat(d),k,v,t,tags) for _,d,k,v,t,tags in g]
 for ds in pools:
  key=ids[ch]
  if key not in pools[ds]:continue
  origin=date.fromisoformat(ds)
  ages=np.array([(origin-r[0]).days for r in rows if r[0]<origin])
  age=ages[ages<=112]
  # Age 28 is in bin zero and age 112 is in bin three.
  counts=np.bincount((age-1)//28,minlength=4)
  assert len(counts)==4 and counts.sum()==len(age)
  prob=np.array([(counts>=i).mean() for i in (1,2,3)])
  z=np.log1p([r[2] for r in sorted(rows,key=lambda r:(-r[0].toordinal(),r[1])) if (origin-r[0]).days>lag][:30])
  info[ds][key]=(prob,z.var(),len(z),snapshot(rows,origin))
from eval.ablate import MatchedReview,baseline_history
orders={};rates={}
for ds,context in pools.items():
 hh=archive[ds]
 prev=hh['details']
 usual=eligible({k:v[3] for k,v in info[ds].items()},briefs['headset'])
 def candidate(k,strength):
  p,var,n,_=info[ds][k];a=prev[k];r=context[k]
  usual9=a['usual']; expected=r['expected'][0]/a['prob'][0]
  w=1/(1+strength*precision*var/n)
  e=usual9+w*(expected-usual9)
  low=r['low'][0]/a['prob'][0]
  return dict(r,scores=list(np.cumsum(p)*(.9*e+.1*min(low,e)))),w
 # Prior precision from the cross-section of pre-date multiplier forecasts.
 ratios=[np.log((r['expected'][0]/prev[k]['prob'][0]+1)/(prev[k]['usual']+1)) for k,r in context.items()]
 precision=1/max(.01,np.var(ratios))
 for budget in (600000,1000000):
  brief=parse('Acme gaming headset '+str(budget//100000)+' lakh',Adapter(offline=True))
  old=plan(ds,brief,MatchedReview(offline=True),enabled=True,diagnostics=False)
  usual={k:v for k,v in eligible({k:v[3] for k,v in info[ds].items()},briefs['headset']).items() if context[k]['person'][1]*100<=35*budget}
  pick={i[0]:i[1] for i in old['items']}
  assert len(usual)==old['eligible'],(len(usual),old['eligible'])
  people={k:context[k]['person'] for k in usual}
  orders[ds,budget,'old']=pick
  orders[ds,budget,'popular']=popular(people,budget)
  def choose(source):
   result=plan(ds,brief,MatchedReview(offline=True),source=source,diagnostics=False)
   return {i[0]:i[1] for i in result['items']}
  orders[ds,budget,'usual']=choose({k:dict(context[k],scores=r['scores']) for k,r in usual.items()})
  for strength in (0,.5,2):
   pool={k:candidate(k,strength)[0] for k in usual}
   orders[ds,budget,strength]=choose(pool)
   rates[ds,strength]={k:candidate(k,strength)[1] for k in usual}
print('orders locked')
labels={}
rev={v:k for k,v in ids.items()}
def actual(ds,b,m):
 return sum(sum(labels[ds][rev[k]][:n]) for k,n in orders[ds,b,m].items())
dates9=list(pools)
early9=dates9[0]
prior_labels=defaultdict(list)
for ch,d,k,v in stream(ids,['ch','d','id','views']):
 if early9<=d<'2019-06-17':prior_labels[ids[ch]].append((d,k,v))
def proxy(s):
 return sum(sum(v for d,k,v in sorted(prior_labels[ch])[:n]) for b in (600000,1000000) for ch,n in orders[early9,b,s].items())
print('proxy',proxy(.5),proxy(2))
# Only the first week's mature labels can inform later campaigns.
for ds in dates9:
 strength=max((.5,2),key=proxy) if day(ds)>day('2019-06-16')+lag else .5
 labels=json.loads((tmp/'labels.json').read_text())
 for b in (600000,1000000):
  row=[]
  for m in ('old',0,strength,'usual','popular'):
   val=actual(ds,b,m)
   h=deepcopy(archive[ds])
   order=orders[ds,b,m]
   if m in ('usual','popular'):h=baseline_history(ds,h)
   for k in order:
    a=h['details'][k]
    if m in (0,.5,2):
     a['prob']=info[ds][k][0]
     w=rates[ds,m][k]
     a['location']=w*a['location']+(1-w)*(1+a['usual'])
   mc=simulate(order,h)
   row.append((val,int(mc['p10']<=val<=mc['p90'])))
  print(ds,b,strength,row)
