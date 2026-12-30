"""Matched planner experiment. No July calibration enters tuning allocations."""
from copy import deepcopy
import json
from eval import planner17 as e
from eval.planner17_inputs import fold_map,corrupt,state,clean,eligible
from eval.plan18b import documents,past,design,ROOT,sample,development,day,np
from eval.ensemble17 import lgb
from eval.audit17f import independent_limits


def inputs(data):
    people={f'C{i+1:04d}':p for i,p in documents(development()[0],day(e.DATES[-1])-1)}
    folds=fold_map(people)
    names=[]
    matrix=[]
    for ix,ds in enumerate(e.DATES):
        d=day(ds)
        history={k:[r for r in people[k] if r[0]+7<d] for k in e.pools[ds]}
        keys=[k for k,p in e.pools[ds].items() if eligible(p)]
        altered=corrupt(history,keys,folds,42+ix)
        if {k:v[0] for k,v in altered.items()}!=data[ds]['altered']:
            raise ValueError('Different stress sample')
        for key,item in data[ds]['inputs'].items():
            k=key.lstrip('*')
            h=altered[k][1] if key.startswith('*') else history[k]
            posts=h+[r for r in people[k] if d-7<=r[0]<d]
            ordered=sorted(posts,key=lambda r:(r[0],tuple(-ord(c) for c in r[1])))
            s=state([(t,u,v,clean(title)) for t,u,v,title,_,_ in ordered],d)
            if s['u']!=item['u']:
                raise ValueError('Usual mismatch')
            # Only use mature posts for additional view and text signals.
            extra=past([r for r in ordered if r[0]<d-7][-61:],
                       np.array([d]),planning=True)[0]
            matrix.append(np.r_[s['x'],extra])
            names.append((ds,key))
        print(ds,len(names),flush=True)
    return names,np.array(matrix,dtype='f4')


def crossfit(names,test,control=False):
    _,_,held=sample()
    rows,x=design()
    if control:
        x,test=x[:,:27],test[:,:27]
    creator=np.array([int(k.lstrip('*C'))-1 for ds,k in names])
    fold=np.random.default_rng(1802).permutation(1350)%3
    pred=np.zeros((len(test),2))
    train=(rows[:,1]<=day('2019-06-02')) & ~np.isin(rows[:,0],list(held))
    for f in range(3):
        tr=train & (fold[rows[:,0].astype(int)]!=f)
        q=fold[creator]==f
        if np.intersect1d(rows[tr,0],creator[q]).size:
            raise ValueError('Overlapping creators')
        ds=lgb.Dataset(x[tr],label=rows[tr,3])
        for j,a in enumerate((.1,.5)):
            params=dict(objective='quantile',alpha=a,num_leaves=28,min_data_in_leaf=80,
                        learning_rate=.055,num_threads=3,verbosity=-1,seed=42,
                        deterministic=True,force_col_wise=True)
            pred[q,j]=lgb.train(params,ds,120).predict(test[q],num_threads=3)
        print('Planner fold',f,flush=True)
    return np.sort(pred,axis=1)


def run(control=False):
    e.check()
    data=json.loads(e.OUT.read_bytes())
    old=json.loads((e.WORK/'planner17_refined.json').read_bytes())
    assert (old['cut'],old['alpha'],old['risk'],old['weekly'])==(.81,1.,.1,True)
    names,x=inputs(data)
    pred=crossfit(names,x,control)
    new=deepcopy(data)
    for (ds,k),(lo,mid) in zip(names,pred):
        new[ds]['inputs'][k].update(low=lo,q=mid)
    orders={}
    for ds in e.DATES:
        for b in e.BUDGETS:
            group=e.controls(ds,b)
            for label,d in [('17E',data),('18B',new)]:
                for stress,cut,suffix in [(False,.81,''),(True,.81,'_stress'),(True,None,'_off')]:
                    group[label+suffix]=e.allocate(ds,b,e.pool_for(d[ds],stress),cut,1.,.1,True)
            for order in group.values():
                independent_limits(order,{k:v['person'] for k,v in e.pools[ds].items()},b)
            orders[ds,b]=group
    labels=e.outcomes()
    out={}
    for b in e.BUDGETS:
        out[b]={n:[e.realized(orders[d,b][n],labels[d],data[d]['altered'] if n.endswith(('_stress','_off')) else ())
                   for d in e.DATES] for n in group}
        for n,ref,field in [('original','original','clean'),('followers','followers','clean'),
             ('agent_free','agent_free','clean'),('17E','full','clean'),('17E_stress','full','stress_dates'),
             ('17E_off','minus_auditor','stress_dates')]:
            assert out[b][n]==old['results'][ref][str(b)][field],n
        diff=np.subtract(out[b]['18B'],out[b]['17E'])
        print('9A control' if control else '18B',b,{n:sum(v) for n,v in out[b].items()},'LODO',diff.sum()-diff)
    if control:
        out={b:{s.replace('18B','9A_oof'):v for s,v in r.items()} for b,r in out.items()}
    (ROOT/('control.json' if control else 'replay.json')).write_text(json.dumps(out,indent=2))


if __name__=='__main__':
    import sys
    run('--control' in sys.argv)
