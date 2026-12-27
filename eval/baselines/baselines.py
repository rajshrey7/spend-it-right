"""Development-only comparisons. No trained estimator and no test loader."""
from collections import Counter,defaultdict
from datetime import date,timedelta
from pathlib import Path
from statistics import median,mean
from random import Random
import json,math
from src.ingest.rules import cfg
from src.ingest.acceptance import TOPIC,AVOID
from src.guard.prepare import partition,guard
from src.guard.archive import archive_path
from src.guard.usual import score
from src.ingest.storage import pq

params=json.loads(Path('config/stage3.json').read_text())
visibility=json.loads(Path('config/visibility.json').read_text())
dates=list(map(date.fromisoformat,cfg['tuning']))
folder=Path('reports/stage3')
window=timedelta(days=cfg['days'])

def read():
    dev,held=partition()
    people={r['ch']:(r['followers'],r['price']) for r in pq.read_table(archive_path('data/processed/creators.parquet')).to_pylist() if r['ch'] in dev}
    records=defaultdict(list)
    tags_by_day=defaultdict(Counter)
    training=Counter()
    for batch in pq.ParquetFile(archive_path('data/processed/posts.parquet')).iter_batches(columns=['id','ch','d','views','title','tags','cat'],batch_size=3000):
        for key,ch,d,views,title,tags,cat in zip(*(x.to_pylist() for x in batch.columns)):
            if ch in held:continue
            if ch not in dev or not cfg['start']<=d<cfg['cutoff'] or type(views)!=int or views<0:raise ValueError('Development guard')
            day=date.fromisoformat(d)
            raw=json.loads(tags or 'null') or []
            words={x.strip().lower() for x in (raw.split(',') if isinstance(raw,str) else raw) if isinstance(x,str) and x.strip()}
            if day<dates[0]:training.update(words)
            if dates[0]-2*window<=day:tags_by_day[day].update(words)
            text=title+' '+(tags or '')
            records[ch].append((day,key,views,bool(TOPIC.search(text)),bool(AVOID.search(text)),cat))
    guard(records,held)
    if set(records)!=dev:raise ValueError('Missing creator')
    for rows in records.values():rows.sort(key=lambda x:(x[0],x[1]))
    return people,records,held,training,tags_by_day

def topic_hits(vocab,counts,day):
    def block(first):
        return sum((counts.get(first+timedelta(days=i),Counter()) for i in range(cfg['days'])),Counter())
    prev,last,next_block=[block(day+window*i) for i in (-2,-1,0)]
    eligible=[t for t in vocab if prev[t]+last[t]>=10]
    if len(eligible)<50:raise ValueError('Topic pool below 50')
    def top(a,b,n):
        return sorted(eligible,key=lambda t:(-(b[t]+params['smoothing'])/(a[t]+params['smoothing']),t))[:n]
    picks=top(prev,last,params['top'])
    actual=top(last,next_block,round(len(eligible)*params['fast']))
    return dict(eligible=len(eligible),hits=len(set(picks)&set(actual)),predicted=picks,fastest=actual)

def fit_history(rows,day):
    previous=sorted((r for r in rows if r[0]<day),key=lambda r:(-r[0].toordinal(),r[1]))[:cfg['history']]
    if sum(x[0]>=day-window for x in previous)<cfg['activity']:return None
    if sum(r[3] for r in previous)<cfg['fit']*len(previous) or sum(r[4] for r in previous)>cfg['avoid']*len(previous):return None
    # Activity and brief fit use 30 posts. The median uses the latest ten
    # visible outcomes across the entire earlier history, even after bursts.
    if visibility['policy']!='snapshot':
        raise ValueError('Planner needs an approved source of observed histories')
    cutoff=day-timedelta(days=visibility['lag'])
    visible=sorted((r for r in rows if r[0]<=cutoff),key=lambda r:(-r[0].toordinal(),r[1]))
    return [r[2] for r in visible[:params['usual']]]

def allowed(plan,ch,people,budget):
    followers,cost=people[ch]
    return (plan[ch]<params['max_posts'] and (plan[ch]+1)*cost<=params['share']*budget and
            (plan[ch] or followers<params['large'] or sum(people[k][0]>=params['large'] for k in plan)<params['max_large']))

def popular(people,budget):
    plan=Counter()
    left=budget
    for _ in range(params['max_posts']):
        for ch in sorted(people,key=lambda x:(-people[x][0],x)):
            if people[ch][1]<=left and allowed(plan,ch,people,budget):
                plan[ch]+=1
                left-=people[ch][1]
    if len(plan)<params['min_creators']:raise ValueError('Most-followed failed minimum')
    return plan

def risk_plan(people,values,budget):
    # Exact multiple-choice knapsack. Counts above the minimum are equivalent for feasibility.
    states={(0,0,0):(0,())}
    for ch in sorted(people):
        followers,cost=people[ch]
        best=dict(states)
        for (spent,n,big),(score_so_far,path) in states.items():
            for k,value in enumerate(values[ch],1):
                spend=spent+k*cost
                large=big+int(followers>=params['large'])
                if spend>budget or k*cost>params['share']*budget or large>params['max_large']:break
                key=(spend,min(n+1,params['min_creators']),large)
                if key not in best or best[key][0]<score_so_far+value:
                    best[key]=(score_so_far+value,path+((ch,k),))
        states=best
    return Counter(dict(max(value for (spent,n,b),value in states.items() if n>=params['min_creators'])[1]))

def plans(people,records,day,lo,hi,verify=None):
    incomplete=Counter()
    scores={}
    actual={}
    for ch,rows in records.items():
        recent=fit_history(rows,day)
        if recent is None:continue
        if len(recent)<params['usual']:
            incomplete[len(recent)]+=1
            actual[ch]=[r[2] for r in rows if day<=r[0]<day+window]
            continue
        usual=median(recent)
        low=max(0,(usual+1)*math.exp(lo)-1)
        value=usual-params['risk']*(usual-low)
        counts=Counter((day-r[0]).days//cfg['days'] for r in rows if day-4*window<=r[0]<day)
        totals=[sum(counts[i]>=k for i in range(4))/4 for k in range(1,params['max_posts']+1)]
        scores[ch]=[value*sum(totals[:k]) for k in range(1,len(totals)+1)]
        actual[ch]=[x[2] for x in rows if day<=x[0]<day+window]
    subset={k:people[k] for k in actual}
    if len(actual)<cfg['warning']:raise ValueError('Low eligibility')
    result={'eligible':len(actual),'short_history':dict(incomplete)}
    for budget in params['budgets']:
        result[budget]={}
        strategies=[('followers',popular(subset,budget))]
        if not incomplete:
            strategies.append(('usual',risk_plan(subset,scores,budget)))
        else:
            result[budget]['usual']={'status':'BLOCKED: insufficient visible history'}
        for name,plan in strategies:
            spend=sum(subset[k][1]*n for k,n in plan.items())
            if spend>budget or len(plan)<4 or sum(subset[k][0]>=params['large'] for k in plan)>2 or any(n>3 or n*subset[k][1]>.35*budget for k,n in plan.items()):raise ValueError('Constraint')
            if verify is not None:verify(day,budget,name,plan,subset)
            result[budget][name]=dict(spend=spend,creators=len(plan),posts=sum(plan.values()),missing=sum(max(0,n-len(actual[k])) for k,n in plan.items()),views=sum(sum(actual[k][:n]) for k,n in plan.items()))
    return result

def jump(rows):
    from src.guard.usual import rolling
    # Each member of a consecutive pair has its own as-of denominator.
    previous=None
    best=0.
    for row,usual in rolling(rows,visibility['lag']):
        ratio=row[2]/usual if usual else (math.inf if row[2] else 0.)
        if previous is not None:best=max(best,min(previous,ratio))
        previous=ratio
    return best

def audit(records, *, draws_count=None, evaluate=None, observe_spike=None):
    # Development seeds only. Preserve each row's timestamp for swaps.
    histories={k:[x for x in rows if x[0]<dates[-1]] for k,rows in records.items()}
    label={k:Counter(x[5] for x in rows).most_common(1)[0][0] for k,rows in histories.items()}
    draws=[]
    count=params['draws'] if draws_count is None else draws_count
    if type(count)!=int or not 1<=count<=100:raise ValueError('Development draws must be 1 through 100')
    for seed in range(count):
        result=_draw(histories,label,Random(seed),evaluate,
                     (lambda *args:observe_spike(seed,*args)) if observe_spike else None)
        draws.append(dict(seed=seed,**result))
    return draws

def _draw(histories,label,rng,evaluate=None,observe_spike=None,observe_flags=None):
    sample=rng.sample(sorted(histories),params['draw_size'])
    edited={k:list(histories[k]) for k in sample}
    types={}
    for kind in ('spike','deletion','swap'):
        for _ in range(params[kind]):
            candidates=[k for k in sample if k not in types]
            rng.shuffle(candidates)
            for ch in candidates:
                rows=edited[ch]
                first,last=rows[0][0],rows[-1][0]
                if kind=='spike':
                    from bisect import bisect_right
                    days=[x[0] for x in rows]
                    delta=timedelta(days=params['spike_days'])
                    starts=[first+timedelta(days=j) for j in range((last-first).days-delta.days+2)]
                    starts=[s for s in starts if bisect_right(days,s+delta-timedelta(days=1))-bisect_right(days,s-timedelta(days=1))>=2]
                    if not starts:continue
                    begin=rng.choice(starts)
                    changed=[(d,key,v*params['multiplier'] if begin<=d<begin+delta else v,t,a,c) for d,key,v,t,a,c in rows]
                    if observe_spike is not None:observe_spike(ch,begin,rows,changed)
                elif kind=='deletion':
                    length=((last-first).days+1)//3
                    begin=first+timedelta(days=rng.randrange((last-first).days-length+2))
                    changed=[x for x in rows if not begin<=x[0]<begin+timedelta(days=length)]
                    if len(changed)<2 or len(changed)==len(rows):continue
                else:
                    n=params['swap_posts']
                    donors=[k for k in sorted(histories) if label[k]!=label[ch] and len(histories[k])>=n]
                    if not donors:continue
                    donor=histories[rng.choice(donors)]
                    changed=rows[:-n]+[(r[0],*v[1:]) for r,v in zip(rows[-n:],donor[-n:])]
                edited[ch]=changed
                types[ch]=kind
                break
            else:raise ValueError('Unable to plant all issues')
    flags=sorted(sample,key=lambda k:(-jump(edited[k]),k))[:params['top']]
    if observe_flags:observe_flags(flags)
    found=Counter(types[ch] for ch in flags if ch in types)
    result=dict(total=sum(found.values()),**{k:found[k] for k in ('spike','deletion','swap')})
    if evaluate is not None:
        result['detectors']=evaluate(edited,types)
    return result

def run():
    people,records,held,training,counts=read()
    reference={k:[r[:3] for r in rows if r[0]<dates[-1]] for k,rows in records.items()}
    intel=score(reference,held,**visibility)
    frozen=json.loads(Path('splits/v2/PROVISIONAL.json').read_text())
    if any(intel[k]!=frozen[k] for k in ('mae','coverage','posts','creators','interval')):raise ValueError('Frozen baseline drift')
    vocab=sorted(training,key=lambda t:(-training[t],t))[:params['topics']]
    trends={}
    plans_by_date={}
    for day in dates:
        if day+window>date.fromisoformat(cfg['cutoff']):raise ValueError('Window outside development')
        trends[str(day)]=topic_hits(vocab,counts,day)
        plans_by_date[str(day)]=plans(people,records,day,*intel['interval'])
        print(day,trends[str(day)]['hits'],plans_by_date[str(day)],flush=True)
    draws=audit(records)
    summary=dict(status='PROVISIONAL',coverage_pct=frozen['coverage_pct'],limitations=frozen['limitations'],held_out=len(held),development=len(people),intel=intel,topic_vocabulary=vocab,trends=trends,plans=plans_by_date,draws=draws,mean_hits=mean(r['hits'] for r in trends.values()),auditor={k:mean(r[k] for r in draws) for k in ('total','spike','deletion','swap')},totals={b:{name:sum(r[b][name]['views'] for r in plans_by_date.values()) if all('views' in r[b][name] for r in plans_by_date.values()) else None for name in ('followers','usual')} for b in params['budgets']})
    print('PROVISIONAL',summary['intel'],summary['mean_hits'],summary['auditor'],summary['totals'])
    for root in [folder,Path('outputs/stage3')]:
        root.mkdir(parents=True,exist_ok=True)
        (root/'scores.json').write_text(json.dumps(summary,indent=2))
if __name__=='__main__':run()
