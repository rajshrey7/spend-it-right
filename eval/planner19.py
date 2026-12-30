"""Stage 19D. Lock orders before reading any tuning outcomes."""
from eval.planner17 import (check, pool_for, objective, allocate, DATES, BUDGETS,
                            pools, solve, LIMITS, verify, json, np, WORK, OUT,
                            outcomes, realized, controls, parity)

ARMS = ('17E','pooled','slot','joint','robust')
DEST = WORK.parent/'research19'


def scores(r,forecast,variant):
    base = np.array(objective(r,0,1.,.10,True,True))
    if variant=='17E':
        return base
    p = np.array(r['learned'])
    u = r['u']+1
    lower = p*max(0,u*np.exp(r['low'])-1)
    def value(kind):
        v = np.array(forecast[kind])*u
        # Joint label is zero when absent and (views+1)/(usual+1)
        # otherwise. Subtract P(published) to undo the +1 offset once.
        mean = np.maximum(0,v-p if kind=='joint' else (v-1)*p)
        return np.cumsum(.9*mean+.1*np.minimum(mean,lower))
    if variant=='robust':
        # Penalize disagreement in cumulative slot values without changing DP.
        grid = np.vstack([base,value('slot'),value('joint')])
        return .5*(np.median(grid,axis=0)+grid.min(axis=0))
    return value(variant)


def order(ds,b,data,preds,arm,stress,audit):
    inputs = pool_for(data,stress)
    group = {}
    for k,r in inputs.items():
        person = pools[ds][k]['person']
        if person[1]*100>35*b or (audit and r['audit']>=.81):
            continue
        key = '*'+k if stress and k in data['altered'] else k
        group[k] = dict(person=person,scores=scores(r,preds[key],arm).tolist())
    priority = set(sorted(group,key=lambda k:(-group[k]['scores'][0]/group[k]['person'][1],k))[:10])
    priority.update(sorted(group,key=lambda k:(-inputs[k]['trend'],k))[:10])
    for k in priority:
        if inputs[k]['avoid']>=.07:
            group[k]['scores'] = group[k]['scores'][:1]
    answer = solve(group,b,LIMITS,())
    verify(answer,{k:g['person'] for k,g in group.items()},b)
    if arm=='17E' and answer!=allocate(ds,b,inputs,.81 if audit else None,1.,.10,True):
        raise ValueError('Order parity')
    return answer


def run():
    check()
    data = json.loads(OUT.read_bytes())
    forecasts = json.loads((DEST/'slots.json').read_bytes())
    if tuple(data)!=DATES or tuple(forecasts)!=DATES:
        raise ValueError('Tuning dates only')
    ref = {(d,b):controls(d,b) for d in DATES for b in BUDGETS}
    orders = {(a,d,b,s,guard):order(d,b,data[d],forecasts[d],a,s,guard)
              for a in ARMS for d in DATES for b in BUDGETS
              for s,guard in [(False,True),(True,True),(True,False)]}
    labels = outcomes()
    parity(ref,labels)
    report = {}
    for b in BUDGETS:
        result = {}
        baseline = np.array([realized(ref[d,b]['agent_free'],labels[d]) for d in DATES])
        for arm in ARMS:
            def values(stress,enabled):
                return np.array([realized(orders[arm,d,b,stress,enabled],labels[d],
                                 data[d]['altered'] if stress else ()) for d in DATES])
            clean = values(False,True)
            stress = values(True,True)
            gain = stress-values(True,False)
            delta = clean-baseline
            result[arm] = dict(clean=clean.tolist(),stress=stress.tolist(),protected=gain.tolist(),
                               omit_vs_agent_free=(delta.sum()-delta).tolist())
            print(b,arm,clean.sum(),stress.sum(),gain.sum(),'min omission',min(delta.sum()-delta),flush=True)
        report[b] = result
    (DEST/'planner19.json').write_text(json.dumps(report,indent=2))
    print(len(orders),'experimental plans and',3*len(ref),'controls')


if __name__=='__main__':
    run()
