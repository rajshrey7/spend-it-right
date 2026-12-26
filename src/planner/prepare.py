"""Offline development-only plan snapshots; no outcome export."""
from src.trend.data import *
from src.planner.snapshot import development
from src.trend.scout import history_activity,lgb
from src.audit.auditor import signals,timedelta,date
from src.intel.spending import tmp,settings,predict,predict_slots,smear,mature
from src.planner.planner import pattern,briefs
from collections import defaultdict

def build(delay=lag, diagnostic=False):
    roster,info=development()
    dev=set(roster)
    people={r['ch']:(r['followers'],r['price']) for r in info}
    aliases={ch:f'C{i:04d}' for i,ch in enumerate(sorted(dev),1)}
    from src.planner.snapshot import state
    from src.intel import boost
    from src.intel.features import clean
    from itertools import groupby
    states={ds:{} for ds in cfg['tuning']}
    for ch,group in groupby(posts(['ch','d','id','views','title']),lambda r:r[0]):
        history=sorted(((day(d),k,v,clean(t)) for _,d,k,v,t in group),key=lambda r:r[1],reverse=True)
        history.sort(key=lambda r:r[0])
        for ds,h in states.items():
            candidate=state(history,day(ds),delay=delay)
            if candidate is not None:
                h[ch]=candidate
    models=[lgb.Booster(model_file=str(boost.folder/f'plan_{q}.txt')) for q in settings['alphas']]
    errors=np.load(boost.folder/'oof.npy')
    scout=lgb.Booster(model_file='reports/stage6/models/topic-lightgbm.txt')
    topic=json.loads(Path('splits/topics.json').read_text())['topics']
    meta=json.loads((work/'vintage.json').read_text())
    cols=[meta['universe'].index(t) for t in topic]
    activity=np.load(work/'activity.npz')
    table={}; training=[]; pending=defaultdict(list)
    for ds,h in states.items():
        d=day(ds)
        scale=smear(errors[errors[:,0]+delay<d],.99)
        assert scale['last_label']+delay<d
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
        # The reference distribution stays fixed across inference delays.
        if len(old)>=10:training.append(signals(old,lo,early))
        for ds,forecast,item in pending[ch]:
            origin=date.fromisoformat(ds)
            prior=[r for r in rows if r[0]<origin]
            visible=[r for r in prior if (origin-r[0]).days>delay]
            recent=sorted(prior,key=lambda r:(-r[0].toordinal(),r[1]))[:30]
            texts=[r[3]+' '+(r[4] or '') for r in recent]
            shares=[forecast[t] for r in recent[:10] for t in sorted(tags(r[4])) if t in forecast]
            table[ds][aliases[ch]]=dict(person=people[ch],scores=item['scores'],expected=item['expected'].tolist(),low=item['lower'].tolist(),upper=item['upper'].tolist(),trend=float(np.mean(shares)) if shares else 0.,raw=signals(visible,lo,origin-timedelta(days=delay)),texts=texts)
    reference=np.sort(training,axis=0)
    for ds,pool in table.items():
        assert len(pool)==len(states[ds])
        for row in pool.values():
            levels=[np.searchsorted(reference[:,i],v)/len(reference) for i,v in enumerate(row.pop('raw'))]
            row['distrust']=max(levels)
            if diagnostic:
                row['signal']=['view burst','publication gap','title shift'][np.argmax(levels)]
    if diagnostic:
        signals_by_date={ds:{ch:v['signal'] for ch,v in group.items()} for ds,group in table.items()}
        if delay==7:
            write(Path('work/agent_signals.json'),signals_by_date)
        return table,states,aliases
    write(Path('work/stage7_pool.json'),table)
    print({ds:len(pool) for ds,pool in table.items()})

if __name__=='__main__':build()
