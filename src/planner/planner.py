"""Planning boundary: no future outcomes or publication labels enter allocation."""
from collections import Counter
from datetime import date,timedelta
from statistics import median
import json,math,re
from pathlib import Path
from eval.baselines.baselines import params,visibility,window,risk_plan,popular,dates
from src.guard.prepare import partition
from src.ingest.rules import cfg
from src.ingest.storage import pq

briefs=json.loads(Path('config/briefs.json').read_text())['briefs']
interval=json.loads(Path('splits/v2/PROVISIONAL.json').read_text())['interval']

def pattern(words):
    if not words or any(not x.strip() for x in words):raise ValueError('Enter keywords for both lists.')
    return re.compile(r'\b('+'|'.join(map(re.escape,words))+r')\b',re.I)

def snapshot(rows,day):
    prior=sorted((x for x in rows if x[0]<day),key=lambda x:(-x[0].toordinal(),x[1]))
    recent=prior[:cfg['history']]
    if sum(x[0]>=day-window for x in recent)<cfg['activity']:return None
    if visibility['policy']!='snapshot':raise ValueError('Visibility unresolved')
    visible=[x[2] for x in prior if (day-x[0]).days>=visibility['lag']][:params['usual']]
    counts=Counter((day-x[0]).days//cfg['days'] for x in prior if day-4*window<=x[0])
    chance=[sum(counts[i]>=k for i in range(4))/4 for k in range(1,params['max_posts']+1)]
    return [' '.join((x[3],x[4] or '')) for x in recent],visible,chance

def load():
    dev,held=partition()
    people={r['ch']:(r['followers'],r['price']) for r in pq.read_table('data/processed/creators.parquet').to_pylist() if r['ch'] in dev}
    # Materialize the historical inputs once per date. Keep realized outcomes offline.
    snapshots={day:{} for day in dates}
    actual={day:{} for day in dates}
    def emit(ch,rows):
        rows.sort(key=lambda x:(x[0],x[1]))
        for day in dates:
            state=snapshot(rows,day)
            if state:
                snapshots[day][ch]=state
                actual[day][ch]=[x[2] for x in rows if day<=x[0]<day+window]
    last=None
    seen=set()
    rows=[]
    for batch in pq.ParquetFile('data/processed/posts.parquet').iter_batches(columns=['ch','d','id','views','title','tags'],batch_size=3000):
        for ch,d,key,v,title,tags in zip(*(x.to_pylist() for x in batch.columns)):
            if ch in held:continue
            if ch not in dev or not cfg['start']<=d<cfg['cutoff']:raise ValueError('Cohort or date mismatch')
            if ch!=last:
                if last is not None:emit(last,rows)
                if ch in seen:raise ValueError('Unsorted export')
                last=ch
                seen.add(ch)
                rows=[]
            rows.append((date.fromisoformat(d),key,v,title,tags))
    if last is not None:emit(last,rows)
    if seen!=dev or set(people)!=dev:raise ValueError('Creator mismatch')
    return people,snapshots,actual

def eligible(history,brief):
    match,block=map(pattern,(brief['topic'],brief['avoid']))
    pool={}
    for ch,(texts,visible,prob) in history.items():
        hits=sum(bool(match.search(t)) for t in texts)
        if hits<len(texts)*cfg['fit'] or sum(bool(block.search(t)) for t in texts)>len(texts)*cfg['avoid']:continue
        if len(visible)!=params['usual']:raise ValueError('Insufficient visible outcomes. Ten required. No fallback.')
        usual=median(visible)
        low,high=[max(0,(usual+1)*math.exp(q)-1) for q in interval]
        value=usual-params['risk']*(usual-low)
        weights=[sum(prob[:k]) for k in range(1,params['max_posts']+1)]
        pool[ch]=dict(hits=hits,history=len(texts),median=usual,prob=prob,scores=[value*p for p in weights],
                      estimates=[[lo*p for lo in (low,usual,high)] for p in weights])
    return pool

def verify(plan,people,budget):
    if len(plan)<4 or sum(people[ch][0]>=1000000 for ch in plan)>2:raise ValueError('Creator limit')
    if any(type(n)!=int or not 1<=n<=3 or n*people[ch][1]*100>35*budget for ch,n in plan.items()):raise ValueError('Post or share limit')
    cost=sum(n*people[ch][1] for ch,n in plan.items())
    if cost>budget:raise ValueError('Overspent')
    return cost

def allocate(pool,people,budget,exclude=(),method='usual',force=None):
    if type(budget)!=int or budget<=0:raise ValueError('Enter a positive whole rupee budget.')
    if method not in ('usual','followers'):raise ValueError('Unknown strategy')
    subset={ch:people[ch] for ch in pool if ch not in exclude}
    if len(subset)<4:raise ValueError(f'At least 4 creators required. Only {len(subset)} eligible after exclusions.')
    cheap=sorted(subset,key=lambda ch:(subset[ch][1],ch))
    minimum=sum(subset[ch][1] for ch in cheap[:4])
    if budget<minimum:raise ValueError(f'Budget too small for 4 creators. Cheapest four cost ₹{minimum:,} before other limits.')
    affordable={ch:v for ch,v in subset.items() if v[1]*100<=35*budget}
    if len(affordable)<4:raise ValueError(f'35% cap leaves only {len(affordable)} creators. At least 4 required.')
    if sum(f<1000000 for f,c in affordable.values())<2:raise ValueError('At most 2 million-plus creators allowed. Need 4 creators overall.')
    if force and force not in affordable:raise ValueError('Creator excluded, outside the brief or above the 35% cap.')
    if method=='followers':
        plan=popular(affordable,budget)
    else:
        scores={ch:pool[ch]['scores'] for ch in affordable}
        if force:
            # This bonus dominates any feasible objective. Remove it in reported values.
            bonus=sum(max(map(abs,v)) for v in scores.values())*2+1
            scores[force]=[v+bonus for v in scores[force]]
        plan=risk_plan(affordable,scores,budget)
    if force and force not in plan:raise ValueError('Forced creator cannot fit the budget and creator limits.')
    spent=verify(plan,affordable,budget)
    items=[]
    for ch,n in plan.items():
        r=pool[ch]
        low,expected,high=r['estimates'][n-1]
        reason=('Follower order' if method=='followers' else 'Risk-adjusted allocation')+f". {r['hits']}/{r['history']} relevant. Median {r['median']:,.0f} views. Published at least {n} posts in {round(4*r['prob'][n-1])}/4 earlier windows."
        items.append(dict(ch=ch,posts=n,rupees=people[ch][1]*n,expected=expected,low=low,high=high,reason=reason))
    return dict(items=items,spent=spent,left=budget-spent,expected=sum(i['expected'] for i in items),score=sum(pool[k]['scores'][n-1] for k,n in plan.items()))
