"""Offline, development-only spending comparison. Never change serving settings."""
from itertools import product
import sys
from math import exp, log
from eval.planner17_controls import (BUDGETS,DATES,controls,check,parity,outcomes,realized,
                                     pools,snapshots,verify,solve,LIMITS,np,json)
from eval.planner17_inputs import OUT, WORK

ALPHAS = (.25,.40,.55,.75,1.,'adaptive')
RISKS = (.05,.10,.25)
CUTS = (.5,.65,.8,.9,.95,.99)
GRID = tuple(product(ALPHAS,RISKS))


def rates(data,cut):
    natural = [r for d in data.values() for k,r in d['inputs'].items() if not k.startswith('*')]
    attacks = [r for d in data.values() for k,r in d['inputs'].items() if k.startswith('*')]
    return [sum(r['audit']>=cut for r in group) for group in (natural,attacks)]+[len(natural),len(attacks)]


def choose_cut(table):
    # Maximize detections within the clean intervention budget. Prefer less disruption on ties.
    valid = [t for t,(fp,tp,n,m) in table.items() if 100*fp<=n]
    if not valid:
        raise ValueError("No cutoff met the clean flag ceiling")
    return max(valid,key=lambda t:(table[t][1],-table[t][0],t))


def objective(r,base_low,alpha,risk,learned,intel):
    u = r['u']
    if intel:
        # Shrink the entire log expected multiplier, including OOF smearing.
        # Keep uncertainty around the shifted location instead of shrinking away risk.
        log_mean = r['q']+log(r['S'])
        mu = max(0,(u+1)*exp(alpha*log_mean)-1)
        low = max(0,(u+1)*exp(r['low']-(1-alpha)*log_mean)-1)
    else:
        mu,low = u,max(0,(u+1)*exp(base_low)-1)
    if low>mu+1e-6:
        raise ValueError('Invalid risk bounds')
    p = r['learned' if learned else 'prob']
    if not 1>=p[0]>=p[1]>=p[2]>=0:
        raise ValueError('Invalid delivery probabilities')
    return (np.cumsum(p)*(mu-risk*(mu-low))).tolist()


def adaptive(inputs):
    # Empirical Bayes approximation with a zero-centred prior. Use q50-q10
    # as a dispersion proxy and ten visible posts as the effective sample.
    # This is a heuristic for location uncertainty, not a posterior guarantee.
    noise = {k:((r['q']-r['low'])/1.28155)**2/10 for k,r in inputs.items()}
    tau2 = max(1e-8,float(np.mean([(r['q']+log(r['S']))**2-noise[k]
                                   for k,r in inputs.items()])))
    return {k:tau2/(tau2+v) for k,v in noise.items()}


def allocate(ds,b,inputs,cut,alpha,risk,learned,*,intel=True,trend=True):
    people = {k:pools[ds][k]['person'] for k in inputs if pools[ds][k]['person'][1]*100<=35*b}
    low = snapshots()[ds]['baseline'][0]
    weights = adaptive(inputs) if alpha=='adaptive' else None
    group = {}
    for k,person in people.items():
        r = inputs[k]
        if cut is not None and r['audit']>=cut:
            continue
        weight = weights[k] if weights else alpha
        group[k] = dict(person=person,scores=objective(r,low,weight,risk,learned,intel))
    # Same offline safety review as MatchedReview, with v2 exclusion replacing
    # the old percentile cap. Trend only nominates candidates for review.
    priority = set(sorted(group,key=lambda k:(-group[k]['scores'][0]/people[k][1],k))[:10])
    if trend:
        priority.update(sorted(group,key=lambda k:(-inputs[k]['trend'],k))[:10])
    for k in priority:
        if inputs[k]['avoid']>=.07:
            group[k]['scores'] = group[k]['scores'][:1]
    order = solve(group,b,LIMITS,())
    verify(order,people,b)
    return order


def pool_for(d,stress):
    keys = d['inputs']
    if not stress:
        return {k:v for k,v in keys.items() if not k.startswith('*')}
    return {k.lstrip('*'):v for k,v in keys.items() if k not in d['altered']}


def score(orders,labels,data):
    totals = {}
    for (ds,b,stress),order in orders.items():
        bad = data[ds]['altered'] if stress else {}
        cost = sum(pools[ds][k]['person'][1]*n for k,n in order.items() if k in bad)
        totals[ds,b,stress] = (realized(order,labels[ds],bad),cost)
    return totals


def total(values,b,stress=False,index=0,dates=DATES):
    return sum(values[ds,b,stress][index] for ds in dates)


def compare(full,off,ref):
    return [total(full,b) for b in BUDGETS]+[total(full,b,True)-total(off,b,True) for b in BUDGETS]+[
        min((total(full,b,dates=sub)/total(ref,b,dates=sub)-1)
            for b in BUDGETS for sub in (tuple(d for d in DATES if d!=omit) for omit in DATES))]


def delivery_gate(a,b):
    return all(b[i]>=a[i] for i in (0,1)) and min(b[2:4])>=0


def run(refine=False):
    check()
    data = json.loads(OUT.read_bytes())
    if tuple(data)!=DATES:
        raise ValueError('Incorrect replay dates')
    locked = {(ds,b):controls(ds,b) for ds in DATES for b in BUDGETS}
    cuts = sorted(set(CUTS).union(i/100 for i in range(81,90))) if refine else CUTS
    rates_by_cut = {t:rates(data,t) for t in cuts}
    cut = choose_cut(rates_by_cut)
    print('Cutoff',cut,rates_by_cut,flush=True)
    groups = {(ds,s):pool_for(data[ds],s) for ds in DATES for s in (False,True)}
    for ds in DATES:
        for k,entry in groups[ds,False].items():
            np.testing.assert_allclose(objective(entry,0,1.,.1,False,True),
                                       pools[ds][k]['scores'],rtol=1e-9)
    jobs = list(product(DATES,BUDGETS,(False,True)))
    # All candidates are predeclared. Outcome labels cannot enter allocation.
    def arm(a,r,weekly,auditor=True,**kwargs):
        return {(ds,b,s):allocate(ds,b,groups[ds,s],cut if auditor else None,a,r,weekly,**kwargs)
                for ds,b,s in jobs}
    orders = {}
    for a,r in GRID:
        for weekly in (False,True):
            for audit in (False,True):
                orders[a,r,weekly,audit] = arm(a,r,weekly,audit)
        print('Locked',a,r,flush=True)
    labels = outcomes()
    parity(locked,labels)
    refs = {name:{(ds,b,False):(realized(plans[name],labels[ds]),0)
                  for (ds,b),plans in locked.items()} for name in next(iter(locked.values()))}
    scores = {k:score(v,labels,data) for k,v in orders.items()}
    grid = {(a,r,w):compare(scores[a,r,w,True],scores[a,r,w,False],refs['agent_free'])
            for a,r in GRID for w in (False,True)}
    # Select without 17A first, using a single policy for both budgets.
    def rank(key):
        a,r = key
        x = grid[a,r,False]
        return (min(x[2:4])>=0,x[4],min(x[i]/total(refs['agent_free'],b)
                for i,b in enumerate(BUDGETS)), -abs(r-.1),-ALPHAS.index(a))
    a,r = max(GRID,key=rank)
    weekly = delivery_gate(grid[a,r,False],grid[a,r,True])
    print('Selected',a,r,weekly,flush=True)
    variants = dict(full=scores[a,r,weekly,True],minus_auditor=scores[a,r,weekly,False],
                    without_17a=scores[a,r,False,True],with_17a=scores[a,r,True,True])
    for name,opts in [('minus_intel',dict(intel=False)),('minus_trend',dict(trend=False))]:
        variants[name] = score(arm(a,r,weekly,**opts),labels,data)
    def compact(v):
        return {b:dict(clean=[v[d,b,False][0] for d in DATES],total=total(v,b),
            stress=total(v,b,True) if (DATES[0],b,True) in v else None,
            stress_dates=[v[d,b,True][0] for d in DATES] if (DATES[0],b,True) in v else [],
            wasted=total(v,b,True,1) if (DATES[0],b,True) in v else None) for b in BUDGETS}
    results = {name:compact(v) for name,v in {**refs,**variants}.items()}
    count = len(locked)*3+len(jobs)*(len(orders)+2)
    summary = dict(status='PROVISIONAL development only',dates=DATES,plans_verified=count,
                   thresholds=rates_by_cut,cut=cut,alpha=a,risk=r,weekly=weekly,results=results,
                   grid=[[a,r,w,*v] for (a,r,w),v in grid.items()])
    filename = 'planner17_refined.json' if refine else 'planner17_v2_results.json'
    (WORK/filename).write_text(json.dumps(summary,indent=2))
    for name,row in results.items():
        print(name,[(x['total'],x['stress']) for x in row.values()])


if __name__=='__main__':
    run(refine='--refine' in sys.argv)
