"""Campaign distributions and exact one-coordinate break-even tests."""
import sys
from pathlib import Path
if not sys.flags.isolated and Path('work/stage5/deps').is_dir():
    sys.path.insert(0,str(Path('work/stage5/deps').resolve()))
import numpy as np
from functools import lru_cache
from math import gcd
from functools import reduce

@lru_cache(maxsize=1)
def snapshots():
    from src.planner.integrity import load_snapshot
    return load_snapshot('scenarios.json')

def simulate(order,history,seed=42,draws=2000,target=None):
    totals=np.zeros(draws)
    for ch,k in sorted(order.items()):
        r=history['details'][ch]
        probabilities=np.array(r['prob'][:k])
        if len(probabilities)!=k or not (np.all(np.diff(probabilities)<=0) and np.all((probabilities>=0)&(probabilities<=1))):
            raise ValueError('Invalid nested probabilities')
        rng=np.random.default_rng([seed,int(ch[1:])])
        publishes=rng.random((draws,1))<probabilities
        errors=history['groups'][r['bucket']]
        views=np.maximum(0.,r['location']*rng.choice(errors,(draws,k))-1)
        totals+=(views*publishes).sum(axis=1)
    p10,p50,p90=np.quantile(totals,[.10,.50,.90])
    threshold=float(p10 if target is None else target)
    tail=np.sort(totals)[:max(1,draws//10)]
    return dict(target=threshold,downside=float(np.mean(totals<threshold)),es=float(tail.mean()),
                shortfall=float(np.maximum(threshold-tail,0).mean()),p10=round(p10),p50=round(p50),p90=round(p90),seed=seed,draws=draws,
                latest_label=history['last'],source=history['source'],group_sizes=list(map(len,history['groups'])),
                assumption='Nested slots per creator, independent creators and conditional residual draws. Empirical simulation. Five of ten full Stage 9A tuning plans were inside the range. No coverage guarantee.')

def alternatives(pool,budget,limits,forced,target,large):
    # Retain the exact optimal portfolio for every feasible forced slot count.
    unit=reduce(gcd,(r['person'][1] for r in pool.values()))
    minimum=limits['min_creators']; maximum=limits['max_large']
    shape=(minimum+1,maximum+1,budget//unit+1)
    states=np.full(shape,-np.inf);states[0,0,0]=0
    paths=[]
    for ch in sorted(set(pool)-{target}):
        r=pool[ch]; fans,price=r['person']; big=int(fans>=large)
        best=states.copy() if ch not in forced else np.full(shape,-np.inf)
        choice=np.zeros(shape,dtype=np.int8)
        for n,v in enumerate(r['scores'][:limits['max_posts']],1):
            cost=n*price//unit
            if cost>budget//unit or n*price*100>limits['share']*budget:break
            for old in range(minimum+1):
                dest=(min(old+1,minimum),slice(big,None),slice(cost,None))
                value=states[old,:maximum+1-big,:shape[2]-cost]+v
                take=value>best[dest]
                best[dest][take]=value[take]
                choice[dest][take]=n if old<minimum else -n
        if np.any(choice):paths.append((ch,choice,big,price//unit))
        states=best
    r=pool[target]; fans,price=r['person']
    for n,v in enumerate(r['scores'][:limits['max_posts']],1):
        if n*price>budget or n*price*100>limits['share']*budget:break
        block=states[minimum-1:,:maximum+1-int(fans>=large),:(budget-price*n)//unit+1]
        if not block.size or not np.isfinite(block.max()):continue
        count,big,spent=map(int,np.unravel_index(block.argmax(),block.shape))
        count+=minimum-1
        order={target:n}
        for ch,choice,is_large,cost in reversed(paths):
            k=int(choice[count,big,spent])
            if k:
                order[ch]=abs(k)
                count-=int(k>0);big-=is_large;spent-=cost*abs(k)
        yield float(block.max()+v),order

def flips(pool,order,budget,limits,forced,history,large,ledger,solve,risk=.10):
    def objective(allocation):
        return sum(pool[k]['scores'][n-1] for k,n in allocation.items())
    optimum=objective(order)
    records=[]
    for ch in sorted(set(pool)-set(order),key=lambda c:(-pool[c]['value'],c))[:3]:
        r=pool[ch];item=dict(creator=ch,rank=len(records)+1)
        records.append(item)
        choices=list(alternatives(pool,budget,limits,forced,ch,large))
        if not choices:
            item.update(reason='No feasible forced allocation under current campaign limits')
            continue
        best,allocation=max(choices,key=lambda pair:pair[0])
        assert abs(best-objective(allocation))<1e-5 and best<=optimum+1e-4
        item.update(posts=allocation[ch],loss=max(0.,optimum-best),displaced={k:v-allocation.get(k,0) for k,v in order.items() if allocation.get(k,0)<v},
                    spend_change={k:(allocation.get(k,0)-order.get(k,0))*pool[k]['person'][1] for k in sorted(set(allocation)|set(order)) if allocation.get(k,0)!=order.get(k,0)})
        p=history['details'][ch]['prob']
        candidates=[(max(0.,optimum-v)/(risk*sum(p[:a[ch]])),a[ch]) for v,a in choices if sum(p[:a[ch]])>0]
        item['lower_change']=None
        if candidates:
            delta,k=min(candidates)
            room=(r['expected'][0]-r['low'][0])/p[0]
            if delta<=room:
                def enters(change):
                    return max(v+risk*sum(p[:o[ch]])*change for v,o in choices)>optimum
                eps=max(.01,delta*1e-6)
                assert not enters(delta-eps) and enters(delta+eps)
                item.update(lower_change=delta,break_even_lower=r['low'][0]/p[0]+delta,threshold_posts=k)
        if item['lower_change'] is None:item['reason']='Lower estimate alone cannot win within the expected-view ceiling'
        if any(e['creator_id']==ch and e['action']=='cap_1' for e in ledger):
            relaxed=dict(pool); relaxed[ch]=dict(r,scores=r['uncapped'])
            item['remove_cap_selects']=ch in solve(relaxed,budget,limits,forced)
    return records
