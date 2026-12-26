"""Use the sorted v2 export's development positions only. No final-data mount."""
from src.intel import *
from src.intel.features import histories,features,publication_counts,clean
from src.intel.fit import matrix,lgb,predict
from src.intel.spending import mature,smear,predict_slots
from statistics import median
from itertools import groupby
from collections import Counter
import random,hashlib
import pyarrow.dataset as ds

def development():
    # Sorted by channel in the frozen exporter. Only the development positions are projected.
    meta=json.loads(Path('splits/v2/manifest.json').read_text())
    assert (meta['development'],meta['held'],meta['seed'])==(1350,150,42)
    if Path('work/development/creators.parquet').is_file():
        table=ds.dataset('work/development/creators.parquet')
        selected=table.to_table(columns=['ch','followers','price']).to_pylist()
        ids=[r['ch'] for r in selected]
        if len(ids)!=1350 or ids!=sorted(set(ids)):raise ValueError('Projection mismatch')
        return {ch:f'C{i:04d}' for i,ch in enumerate(ids,1)},selected
    skip=set(random.Random(42).sample(range(1500),150))
    table=ds.dataset('data/processed/creators.parquet')
    selected=table.take([i for i in range(1500) if i not in skip],columns=['ch','followers','price']).to_pylist()
    ids=[r['ch'] for r in selected]
    assert ids==sorted(set(ids)) and len(ids)==1350
    return {ch:f'C{i:04d}' for i,ch in enumerate(ids,1)},selected

def stream(ids,columns):
    table=ds.dataset('work/development/posts.parquet' if Path('work/development/creators.parquet').is_file() else 'data/processed/posts.parquet')
    where=ds.field('ch').isin(sorted(ids)) & (ds.field('d')<cfg['cutoff']) & (ds.field('d')>=cfg['start'])
    for batch in table.to_batches(columns=columns,filter=where,use_threads=False,batch_size=4096):
        yield from zip(*(c.to_pylist() for c in batch.columns))

def state(history,d):
    days=np.array([r[0] for r in history])
    visible,prior=histories((days,history),d,10,True)
    if len(visible)<10 or sum(r[0]>=d-28 for r in prior[-30:])<3:return None
    x=features(visible,prior[-56:],d)
    x[9:12]=[sum(r[0]>=d-w for r in prior) for w in (7,28,56)]
    return dict(x=x,u=median(r[2] for r in visible),counts=publication_counts(days,d))

def build():
    aliases,_=development()
    previous=json.loads((tmp/'dates.json').read_text())
    assert all(set(group)<=aliases.keys() for group in previous.values())
    table=json.loads(Path('work/stage7_pool.json').read_text(encoding='utf8'))
    states={ds:{aliases[ch]:v for ch,v in group.items()} for ds,group in previous.items()}
    for ch,group in groupby(stream(aliases,['ch','d','id','views','title']),lambda r:r[0]):
        history=sorted(((day(d),k,v,clean(t)) for _,d,k,v,t in group),key=lambda r:r[1],reverse=True)
        history.sort(key=lambda r:r[0])
        for ds,h in states.items():
            key=aliases[ch]
            if key not in table[ds] or key in h:continue
            h[key]=state(history,day(ds))
    models=[lgb.Booster(model_file=str(tmp/f'plan_15_{q}.txt')) for q in settings['alphas']]
    rows=matrix()
    _,d,n,y=rows[:,:4].T
    val=np.flatnonzero((d>=start)&(d<=stop)&np.isin(n,[3,10]))
    errors=np.load(tmp/'oof-15.npy')
    raw=np.sort(np.load(tmp/'plan-15.npy'),axis=1)
    archive={}; baseline=np.quantile(y[(d<start)&(n==10)&mature(d,start,True)],[.1,.9])
    for ds,h in states.items():
        origin=day(ds)
        take=(n[val]==10)&(d[val]<=end)&mature(d[val],origin,True)
        recent=np.column_stack([d[val[take]],rows[val[take],9],y[val[take]]-raw[take,1]])
        scale=smear(errors[mature(errors[:,0],origin,True)],.99)
        assert scale['last_label']+lag<origin
        # The empirical distribution can use more recent matured tuning errors than the frozen mean.
        residuals=recent if len(recent) else errors
        assert max(residuals[:,0])+lag<origin
        group=np.searchsorted(scale['edges'],residuals[:,1])
        groups=[np.exp(residuals[group==k,2]).tolist() for k in range(3)]
        assert all(groups) and set(h)==set(table[ds])
        Q=np.column_stack([predict(m,[h[ch]['x'] for ch in sorted(h)]) for m in models])
        scored=predict_slots(h,Q,scale,.10)
        details={}
        for ch,q in zip(sorted(h),Q):
            r=h[ch]
            np.testing.assert_allclose(scored[ch]['scores'],table[ds][ch]['scores'],rtol=1e-10)
            probs=[sum(v>=k for v in r['counts'])/4 for k in range(1,4)]
            details[ch]=dict(prob=probs,location=float((1+r['u'])*np.exp(np.median(q))),bucket=int(np.searchsorted(scale['edges'],r['x'][4])),usual=r['u'])
        archive[ds]=dict(groups=groups,source='tuning' if len(recent) else 'earlier forward folds',last=str(np.datetime64('2019-01-01')+np.timedelta64(int(max(residuals[:,0])),'D')),details=details,scale=scale,baseline=baseline.tolist())
        print(ds,len(h),len(residuals),flush=True)
    Path('work/scenarios.json').write_text(json.dumps(archive))
if __name__=='__main__':build()
