"""Offline development-only plan snapshots; no outcome export."""
from stage6.data import *
from stage6.scout import history_activity,lgb
from stage6.auditor import signals,timedelta,date
from stage5.spending import tmp,settings,predict,predict_slots,smear,mature
from stage4.planner import pattern,briefs
from collections import defaultdict

def build():
    dev,held=partition()
    people={ch:(followers,price) for ch,followers,price in posts_creators(dev)}
    aliases={ch:f'C{i:04d}' for i,ch in enumerate(sorted(dev),1)}
    states=json.loads((tmp/'dates.json').read_text())
    assert list(states)==cfg['tuning'] and all(set(h)<=dev for h in states.values())
    from stage5.features import features,histories,publication_counts,clean
    from statistics import median
    from itertools import groupby
    for ch,group in groupby(posts(['ch','d','id','views','title']),lambda r:r[0]):
        history=sorted(((day(d),k,v,clean(t)) for _,d,k,v,t in group),key=lambda r:r[1],reverse=True)
        history.sort(key=lambda r:r[0])
        days=np.array([r[0] for r in history])
        for ds,h in states.items():
            if ch in h:continue
            d=day(ds)
            vis,prior=histories((days,history),d,10,True)
            if len(vis)<10 or sum(p[0]>=d-28 for p in prior[-30:])<3:continue
            vector=features(vis,prior[-56:],d)
            vector[9:12]=[sum(r[0]>=d-w for r in prior) for w in (7,28,56)]
            h[ch]=dict(x=vector,u=median(r[2] for r in vis),counts=publication_counts(days,d))
    models=[lgb.Booster(model_file=str(tmp/f'plan_15_{q}.txt')) for q in settings['alphas']]
    errors=np.load(tmp/'oof-15.npy')
    scout=lgb.Booster(model_file='reports/stage6/models/topic-lightgbm.txt')
    topic=json.loads(Path('splits/topics.json').read_text())['topics']
    meta=json.loads((work/'vintage.json').read_text())
    cols=[meta['universe'].index(t) for t in topic]
    activity=np.load(work/'activity.npz')
    table={}; training=[]; pending=defaultdict(list)
    for ds,h in states.items():
        d=day(ds)
        scale=smear(errors[mature(errors[:,0],d,True)],.99)
        assert scale['last_label']+lag<d
        x=[h[ch]['x'] for ch in sorted(h)]
        estimates=predict_slots(h,np.column_stack([predict(m,x) for m in models]),scale,.10)
        features,_,_=history_activity(activity['posts'],activity['active'],d-first)
        forecast=dict(zip(topic,scout.predict(features[cols],num_threads=2)))
        table[ds]={}
        for ch,item in estimates.items():
            pending[ch].append((ds,forecast,item))
    lo=date.fromisoformat(cfg['start'])
    early=date.fromisoformat(cfg['tuning'][-1])-timedelta(days=365)
    from itertools import groupby
    for ch,group in groupby(posts(['ch','d','id','views','title','tags']),lambda r:r[0]):
        rows=sorted((date.fromisoformat(d),k,v,t,raw) for _,d,k,v,t,raw in group)
        old=[r for r in rows if r[0]<early]
        if len(old)>=10:training.append(signals(old,lo,early))
        for ds,forecast,item in pending[ch]:
            origin=date.fromisoformat(ds)
            prior=[r for r in rows if r[0]<origin]
            visible=[r for r in prior if (origin-r[0]).days>lag]
            recent=sorted(prior,key=lambda r:(-r[0].toordinal(),r[1]))[:30]
            texts=[r[3]+' '+(r[4] or '') for r in recent]
            shares=[forecast[t] for r in recent[:10] for t in sorted(tags(r[4])) if t in forecast]
            table[ds][aliases[ch]]=dict(person=people[ch],scores=item['scores'],expected=item['expected'].tolist(),low=item['lower'].tolist(),trend=float(np.mean(shares)) if shares else 0.,raw=signals(visible,lo,origin-timedelta(days=7)),texts=texts)
    reference=np.sort(training,axis=0)
    for ds,pool in table.items():
        assert len(pool)==len(states[ds])
        for row in pool.values():
            row['distrust']=max(np.searchsorted(reference[:,i],v)/len(reference) for i,v in enumerate(row.pop('raw')))
    write(Path('work/stage7_pool.json'),table)
    print({ds:len(pool) for ds,pool in table.items()})

def posts_creators(dev):
    from stage6.data import ds
    table=ds.dataset('data/processed/creators.parquet')
    for batch in table.to_batches(columns=['ch','followers','price'],filter=ds.field('ch').isin(sorted(dev))):
        yield from zip(*(c.to_pylist() for c in batch.columns))
if __name__=='__main__':build()
