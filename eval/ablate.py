"""Lock matched allocations before the independent replay outcome join."""
from src.planner.plan import plan,pools,parse,Adapter,NOTE
from src.planner.snapshot import *
from src.planner.portfolio import snapshots,simulate
from src.audit.auditor import signals
from src.trend.data import tags,first,work
from src.trend.scout import history_activity
from src.planner.planner import pattern,briefs
from datetime import date,timedelta
from collections import Counter
from bisect import bisect_right
import csv

folder=Path('reports/stage8')
folder.mkdir(exist_ok=True,parents=True)
def eligible(row):
    texts=row['texts']
    yes,no=(pattern(briefs['headset'][k]) for k in ('topic','avoid'))
    return sum(bool(yes.search(t)) for t in texts)>=.4*len(texts) and sum(bool(no.search(t)) for t in texts)<=.1*len(texts)

def plant(histories,keys,seed):
    if seed not in range(100):raise ValueError('Development draws only')
    rng=random.Random(seed)
    sample=rng.sample(sorted(keys),round(len(keys)/5))
    labels={ch:Counter(r[5] for r in rows).most_common(1)[0][0] for ch,rows in histories.items()}
    alterations={}
    for i,ch in enumerate(sample):
        rows=histories[ch]; days=[r[0] for r in rows]
        a,b=days[0],days[-1]
        kind=('spike',)*3+('deletion',)*3+('swap',)*4
        issue=kind[i%10]
        if issue=='spike':
            starts=[d for d in range(a,b-12) if bisect_right(days,d+13)-bisect_right(days,d-1)>=2]
            # Only use a bounded span when it actually has two posts.
            if not starts:raise ValueError('No injectable window')
            t=rng.choice(starts)
            edited=[(d,k,v*5 if t<=d<t+14 else v,title,raw,cat) for d,k,v,title,raw,cat in rows]
        elif issue=='deletion':
            length=(b-a+1)//3
            t=rng.choice([d for d in range(a,b-length+2) if bisect_right(days,d+length-1)>bisect_right(days,d-1)])
            edited=[r for r in rows if not t<=r[0]<t+length]
        else:
            donor=rng.choice(sorted(k for k in labels if labels[k]!=labels[ch] and len(histories[k])>=5))
            edited=rows[:-5]+[(r[0],*z[1:]) for r,z in zip(rows[-5:],histories[donor][-5:])]
        assert edited!=rows
        alterations[ch]=(issue,edited)
    return alterations

def altered():
    ids,_=development()
    lo=date.fromisoformat(cfg['start'])
    early=date.fromisoformat(cfg['tuning'][-1])-timedelta(days=365)
    history={};ref=[]
    live=set().union(*(pool.keys() for pool in pools.values()))
    for key,group in groupby(stream(ids,['ch','d','id','views','title','tags','cat']),lambda r:r[0]):
        rows=sorted((day(d),k,v,t,raw,cat) for _,d,k,v,t,raw,cat in group if d<cfg['tuning'][-1])
        old=[(date.fromordinal(date(2019,1,1).toordinal()+r[0]),*r[1:]) for r in rows if r[0]<day(str(early))]
        if len(old)>=10:ref.append(signals(old,lo,early))
        if ids[key] in live:history[ids[key]]=rows
    reference=np.sort(ref,axis=0)
    models=[lgb.Booster(model_file=str(tmp/f'plan_15_{q}.txt')) for q in settings['alphas']]
    scout=lgb.Booster(model_file='reports/stage6/models/topic-lightgbm.txt')
    topic=json.loads(Path('splits/topics.json').read_text())['topics']
    meta=json.loads((work/'vintage.json').read_text())
    cols=[meta['universe'].index(t) for t in topic]
    activity=np.load(work/'activity.npz')
    for ix,(ds,pool) in enumerate(pools.items()):
        d=day(ds);asof=date.fromisoformat(ds)
        # Edits use strictly visible histories. More recent uploads retain public metadata only.
        visible={ch:[r for r in history[ch] if r[0]+lag<d] for ch in pool}
        valid=[ch for ch in pool if eligible(pool[ch])]
        edits=plant(visible,valid,42+ix)
        x,_,_=history_activity(activity['posts'],activity['active'],d-first)
        scout_scores=dict(zip(topic,scout.predict(x[cols],num_threads=2)))
        edited_pool=pool.copy(); changed={}; info={}
        for ch,(kind,rows) in edits.items():
            published=rows+[r for r in history[ch] if d-lag<=r[0]<d]
            earlier=sorted(published,key=lambda r:(-r[0],r[1]))[:30]
            s=state(sorted(((t,k,v,clean(title)) for t,k,v,title,_,_ in published),key=lambda r:(r[0],tuple(-ord(c) for c in r[1]))),d)
            del edited_pool[ch]
            if not s:continue
            texts=[r[3]+' '+(r[4] or '') for r in earlier]
            mix=[scout_scores[t] for r in earlier[:10] for t in sorted(tags(r[4])) if t in scout_scores]
            raw=signals([(date(2019,1,1)+timedelta(days=r[0]),*r[1:]) for r in rows],lo,asof-timedelta(days=7))
            pct=max(np.searchsorted(reference[:,i],v)/len(reference) for i,v in enumerate(raw))
            changed[ch]=s
            info[ch]=dict(texts=texts,trend=float(np.mean(mix)) if mix else 0.,distrust=pct)
        features=[changed[ch]['x'] for ch in sorted(changed)]
        scores=predict_slots(changed,np.column_stack([predict(m,features) for m in models]),snapshots()[ds]['scale'],.10)
        for ch,v in scores.items():
            edited_pool[ch]=dict(pool[ch],**info[ch],scores=v['scores'],expected=list(v['expected']),low=list(v['lower']),upper=list(v['upper']))
        yield ds,edited_pool,{k:v[0] for k,v in edits.items()},len(valid)

def baseline_history(ds,h):
    data=matrix()
    d,n,y=data[:,1:4].T
    active=(n==10)&(d<=end)&mature(d,day(ds),True)
    if h['source']=='tuning':active &= d>=start
    else:active &= (d>=day(settings['oof'][0])) & (d<start)
    assert max(d[active])+lag<day(ds)
    return dict(h,groups=[np.exp(y[active])],details={k:dict(r,location=r['usual']+1,bucket=0) for k,r in h['details'].items()})

class MatchedReview(Adapter):
    # Same reviewed Stage 7 fixture policy in all arms. No access to hidden keys or outcomes.
    def ask(self,task,payload,instruction,validate,fallback,retries=0):
        assert task=='resolver'
        high='f2' in payload and float(payload['f2'][:-1])>=90
        avoid=float(payload['f4'][:-1])>=7
        cited=[k for k in ('f1','f2','f3','f4') if k in payload]
        return validate(dict(creator_id=payload['f1'],action='cap_1' if high or avoid else 'keep',
            cited_fact_ids=cited,reason='Reviewed '+' '.join('{{'+k+'}}' for k in cited)))

def run():
    if os.getenv('LIVE_LLM')=='1':raise RuntimeError('Development ablation must stay offline')
    rows=[]; plants={}
    history=snapshots()

    def lock(ds,b,mode,source,corruption=None,simulation=None):
        brief=parse('Acme gaming headset '+('6 lakh' if b==600000 else '10 lakh'),Adapter(offline=True))
        result=plan(ds,brief,MatchedReview(offline=True),source=source,diagnostics=False,trend_enabled=mode!='minus_trend',audit_enabled=mode!='minus_auditor')
        order={r[0]:r[1] for r in result['items']}
        bad=corruption or {}
        stats=dict(date=ds,budget=b,mode=mode,stress=bool(bad),spent=result['spent'],eligible=result['eligible'],slots=sum(order.values()),order=order,
                   altered_spend=sum(source[ch]['person'][1]*n for ch,n in order.items() if ch in bad),
                   clean_flags=sum(e['creator_id'] not in bad and e['action']!='keep' for e in result['ledger']),
                   interventions=len(result['ledger']),expected=result['expected'])
        if not bad:stats.update(simulate(order,simulation or history[ds]))
        rows.append(stats)
        print(ds,b,mode,bool(bad),flush=True)
    for ds,pool in pools.items():
        h=history[ds];usual={}; low=h['baseline'][0]
        for ch,r in pool.items():
            item=h['details'][ch]
            u=item['usual'];l=max(0,(u+1)*np.exp(low)-1)
            w=np.cumsum(item['prob'])
            usual[ch]=dict(r,scores=list(w*(.9*u+.1*l)),low=list(w*l),expected=list(w*u),upper=list(w*max(0,(u+1)*np.exp(h['baseline'][1])-1)))
        naive=baseline_history(ds,h)
        for b in (600000,1000000):
            for variant in ('full','minus_trend','minus_intel','minus_auditor'):
                lock(ds,b,variant,usual if variant=='minus_intel' else pool,simulation=naive if variant=='minus_intel' else h)

    for ds,pool,issues,n in altered():
        plants[ds]=dict(seed=42+cfg['tuning'].index(ds),clean_eligible=n,planted=issues,still_eligible=sum(ch in pool and eligible(pool[ch]) for ch in issues))
        for b in (600000,1000000):
            for variant in ('full','minus_auditor'):lock(ds,b,variant,pool,issues)
    assert len(rows)==60
    # Every allocation is now fixed. Development replay labels only.
    ids,_=development()
    labels={ds:{ids[k]:v for k,v in g.items()} for ds,g in json.loads((tmp/'labels.json').read_text()).items()}
    original=json.loads(Path('reports/stage7/replay.json').read_text())['results']
    for row in rows:
        ds=row['date'];bad=plants[ds]['planted'] if row['stress'] else {}
        actual=labels[ds]
        row['views']=sum(sum(actual[ch][:n]) for ch,n in row['order'].items() if ch not in bad)
        row['missing']=sum(max(n-len(actual[ch]),0) for ch,n in row['order'].items())
        if not bad:
            row['covered']=row['p10']<=row['views']<=row['p90']
            row['width']=row['p90']-row['p10']
            if row['mode']=='full':assert row['views']==next(r['on'] for r in original if r['date']==ds and r['budget']==row['budget'])
    Path('reports/stage8').mkdir(exist_ok=True,parents=True)
    Path('reports/stage8/ablation.json').write_text(json.dumps(dict(note=NOTE,plants=plants,rows=rows),indent=2,default=lambda x:x.item()))
if __name__=='__main__':run()
