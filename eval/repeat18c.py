"""18C. One repeat-exposure policy, development tuning only."""
from collections import Counter
from contextlib import nullcontext
import json
from unittest.mock import patch

from eval import planner17 as e
from eval.audit17f import independent_limits
from eval.trace17f import diff

original = e.objective


def repeated(r, base_low, alpha, risk, learned, intel):
    # Each extra slot shares downside with every previous slot on this creator.
    # Original returns cumulative utility. Weight only the marginal penalty.
    neutral = e.np.asarray(original(r, base_low, alpha, 0., learned, intel))
    standard = e.np.asarray(original(r, base_low, alpha, risk, learned, intel))
    penalty = e.np.diff(neutral-standard, prepend=0.)
    return (standard-e.np.cumsum(penalty*e.np.arange(len(standard)))).tolist()


def orders(data, candidate):
    result = {}
    with patch.object(e, 'objective', repeated) if candidate else nullcontext():
        for ds in e.DATES:
            for b in e.BUDGETS:
                for field,stress,cut in [('clean',False,.81),('stress',True,.81),('off',True,None)]:
                    pool = e.pool_for(data[ds],stress)
                    people = {k:e.pools[ds][k]['person'] for k in pool}
                    order = e.allocate(ds,b,pool,cut,1.,.1,True)
                    independent_limits(order,people,b)
                    result[ds,b,field] = Counter(order)
    return result


def gate(changes):
    return (sum(changes[600000]['clean'])>0 and
            all(sum(changes[b][k])>=0 for b in e.BUDGETS for k in ('clean','stress','gain')))


def run():
    e.check()
    data = json.loads(e.OUT.read_bytes())
    if tuple(data)!=e.DATES:
        raise ValueError('Unexpected replay dates')
    before,after = orders(data,False),orders(data,True)
    labels = e.outcomes()
    ref = json.loads((e.WORK/'planner17_refined.json').read_bytes())['results']
    changes = {}
    for b in e.BUDGETS:
        fields = {}
        for arm in (before,after):
            series = {}
            for field in ('clean','stress','off'):
                series[field] = [e.realized(arm[d,b,field],labels[d],
                                 () if field=='clean' else data[d]['altered']) for d in e.DATES]
            series['gain'] = [x-y for x,y in zip(series['stress'],series['off'])]
            if arm is before:
                for k in ('clean','stress','off'):
                    prior = ref['minus_auditor' if k=='off' else 'full'][str(b)]
                    if series[k]!=prior['clean' if k=='clean' else 'stress_dates']:
                        raise ValueError('17E parity failed')
            fields['17E' if arm is before else '18C'] = series
            print(b,list(series.values()),{k:sum(v) for k,v in series.items()})
        delta = changes[b] = {}
        for k,v in fields['18C'].items():
            delta[k] = [a-z for a,z in zip(v,fields['17E'][k])]
            print(k,'leave one out',[sum(delta[k])-x for x in delta[k]])
        for ds,net in zip(e.DATES,delta['clean']):
            key = ds,b,'clean'
            slots = list(diff(before[key],after[key],labels[ds]))
            assert sum(sign*(views or 0) for _,_,sign,views in slots)==net
            print(ds,net,slots)
    print('Promotion gate',gate(changes))


if __name__=='__main__':
    run()
