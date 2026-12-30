"""Build the versioned serving overlay without outcome joins or raw text export."""
import json
from itertools import groupby
from pathlib import Path
from eval import planner17_inputs as p
from eval.planner17_controls import check
from src.intel import np
from concurrent.futures import ThreadPoolExecutor


def build(*,models_only=False):
    check()
    ids,_=p.development()
    history={}
    for key,g in groupby(p.stream(ids,['ch','d','id','views','title','tags','cat']),lambda r:r[0]):
        history[ids[key]]=sorted((p.day(d),uid,v,t,a,c) for _,d,uid,v,t,a,c in g if p.day(d)<p.DATES[-1])
    folds=p.fold_map(history)
    pub=p.delivery(history)
    dest=Path('work/research18/agents')
    dest.mkdir(exist_ok=True,parents=True)
    for i,m in enumerate(pub):
        m.save_model(str(dest/f'pub{i}.txt'))
    with ThreadPoolExecutor(max_workers=2) as executor:
        auditors=list(executor.map(lambda i:p.audit_fit(history,folds,i,dest/f"audit{i}"),range(2)))
    ref=json.loads(p.OUT.read_bytes())
    from eval.reproduce import sha
    (dest/'manifest.json').write_text(json.dumps({p.name:sha(p) for p in sorted(dest.iterdir())
                                      if p.name!='manifest.json'},indent=2))
    if models_only:return
    out={}
    for ds,pool in p.pools.items():
        d=p.day(ds)
        keys=list(pool)
        x,weekly=[],[]
        for k in keys:
            rows=history[k]
            weekly.append(p.inputs(np.array([r[0] for r in rows]),d)[0])
            x.append(p.extract(p.visible(rows,d),p.LO,p.ZERO+p.timedelta(days=d-p.lag)))
        delivery=np.minimum.accumulate(np.column_stack([m.predict(weekly,num_threads=1) for m in pub]),axis=1)
        risk=np.zeros(len(keys))
        for f,fn in enumerate(auditors):
            mask=np.array([folds[k]==f for k in keys])
            risk[mask]=fn(np.asarray(x)[mask])
        out[ds]={k:[float(v),*prob.tolist()] for k,v,prob in zip(keys,risk,delivery)}
        for k,r in ref[ds]['inputs'].items():
            if not k.startswith('*'):
                np.testing.assert_allclose(out[ds][k],[r['audit'],*r['learned']],rtol=1e-9)
        print('Matched 17E',ds,len(keys),flush=True)
    dest=Path('work/active18.json')
    dest.write_text(json.dumps(out,allow_nan=False,separators=(',',':')),encoding='utf8')


if __name__=='__main__':
    build()
