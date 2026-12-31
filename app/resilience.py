"""Offline decisions on immutable campaign versions."""
import math
import random
from functools import lru_cache
from src.planner.plan import pools, snapshots, solve


def fast_order(group,amount,limits,forced):
    """Vectorized multiple-choice DP with per-creator backtracking."""
    from src.planner.constraints import params
    from math import gcd
    from functools import reduce
    import numpy as np
    if not group or not set(forced)<=group.keys():
        return None
    bands={}
    for key,r in group.items():
        fans,price=r['person']
        if price*100<=amount*limits['share']:
            bands.setdefault((price,fans>=params['large']),[]).append(key)
    candidates=set(forced)
    for (fee,big),members in bands.items():
        for j in range(limits['max_posts']):
            ranked=sorted((k for k in members if len(group[k]['scores'])>j),
                          key=lambda k:(-group[k]['scores'][j],k))
            candidates.update(ranked[:amount//fee])
    if not candidates:
        return None
    group={k:group[k] for k in sorted(candidates)}
    unit=reduce(gcd,(r['person'][1] for r in group.values()))
    budget=amount//unit
    cap=limits['min_creators']
    large=min(len(group),limits['max_large'])
    if budget*(cap+1)*(large+1)*len(group)>24000000:
        return solve(group,amount,limits,forced)
    dp=np.full((cap+1,large+1,budget+1),-np.inf)
    dp[0,0,0]=0
    trace=[]
    for key,row in sorted(group.items()):
        fans,fee=row['person']
        big=int(fans>=params['large'])
        nxt=np.full_like(dp,-np.inf) if key in forced else dp.copy()
        code=np.zeros(dp.shape,dtype='u1')
        for n,value in enumerate(row['scores'][:limits['max_posts']],1):
            cost=n*fee//unit
            if n*fee*100>amount*limits['share'] or cost>budget or big>large:
                break
            for depth in (slice(0,cap),slice(cap,cap+1)):
                src=dp[depth,:large+1-big,:budget+1-cost]+value
                dest=slice(1,None) if depth.start==0 else slice(cap,None)
                target=nxt[dest,big:,cost:]
                better=src>target
                code[dest,big:,cost:][better]=n+4*int(depth.start==cap)
                np.maximum(target,src,out=target)
        dp=nxt
        trace.append((key,code,big,fee//unit))
    if not np.isfinite(dp[cap]).any():
        return None
    high,left=np.unravel_index(dp[cap].argmax(),dp[cap].shape)
    order={}
    for key,code,big,price in reversed(trace):
        value=int(code[cap,high,left])
        if value:
            count=value%4
            order[key]=count
            cap-=int(value<4)
            high-=big
            left-=price*count
    return order


def comparison(p, slots, guard=False):
    ds = p['date']
    pool = pools[ds]
    history = snapshots()[ds]
    budget = p['brief']['budget_inr']
    booked = {row[0]:row[1] for row in p['items']}
    limits = p['limits'].copy()
    if guard:
        limits['share'] = min(22,limits['share'])

    memo={}
    def optimize(scores, amount=budget):
        signature=(amount,tuple((k,tuple(v)) for k,v in scores.items()))
        if signature in memo:
            return memo[signature]
        if not set(p['forced'])<=scores.keys():
            return None
        group = {k:dict(person=pool[k]['person'],scores=v) for k,v in scores.items()}
        try:
            memo[signature]=fast_order(group,amount,limits,p['forced'])
            return memo[signature]
        except ValueError as exc:
            if str(exc)!='Unrecognized or inconsistent request':
                raise
            return None

    def summary(order):
        if not order:
            return None
        spend = {k:pool[k]['person'][1]*n for k,n in order.items()}
        return dict(order=dict(order),spent=sum(spend.values()),top=max(spend.values()),
                    expected=sum(pool[k]['expected'][n-1] for k,n in order.items()))

    def risk_scores(risk):
        return {k:[e-risk*(e-l) for e,l in zip(pool[k]['expected'][:n],pool[k]['low'][:n])]
                for k,n in slots}

    scores = risk_scores(p['risk'])
    current = optimize(scores) if guard else booked
    if not current:
        return dict(feasible=False,reason='The 22% limit is infeasible with these requirements.')
    base = summary(current)
    expanded = summary(optimize(scores,budget+50000))
    marginal = None
    if expanded:
        gain = expanded['expected']-base['expected']
        spend = expanded['spent']-base['spent']
        marginal = dict(views=gain,extra_spend=spend,cpm=1000*spend/gain if gain>0 and spend>0 else None,
                        unlocked=sorted(expanded['order'].keys()-current.keys()),
                        verdict='No gain' if gain<=0 else 'More efficient' if spend*base['expected']<gain*base['spent'] else 'Less or equally efficient')
    # Rebuild the pre-agent roster using the same safety, relevance and brief rules.
    from app.runtime import shares
    fits=shares(ds,tuple(p['brief']['topics']))
    avoids=shares(ds,tuple(p['brief']['avoid']))
    basic = {}
    for k,r in pool.items():
        if k in p['brief']['excluded_creators'] or fits[k]<.4 or avoids[k]>.1:
            continue
        h = history['details'][k]
        usual = h['usual']
        low = max(0,(usual+1)*math.exp(history['baseline'][0])-1)
        basic[k] = [(usual-.1*(usual-low))*sum(h['prob'][:i]) for i in (1,2,3)]
    def popularity():
        from collections import Counter
        from src.planner.constraints import params
        order=Counter()
        left=budget
        large=0
        def take(k):
            nonlocal large,left
            fans,fee=pool[k]['person']
            big=int(fans>=params['large'] and not order[k])
            if (fee>left or (order[k]+1)*fee*100>budget*limits['share']
                    or big+large>limits['max_large'] or order[k]>=limits['max_posts']):
                return False
            left-=fee
            large+=big
            order[k]+=1
            return True
        for k in p['forced']:
            if k not in basic or not take(k):
                return None
        for slot in range(limits['max_posts']):
            for k in sorted(basic,key=lambda k:(-pool[k]['person'][0],k)):
                if order[k]==slot:
                    take(k)
        return order if len(order)>=limits['min_creators'] else None
    plans = {'Recommended':base,'Agent-Free':summary(optimize(basic)),
             'Most-Followed':summary(popularity()),
             'Conservative':summary(optimize(risk_scores(max(.25,p['risk']))))}
    wins = [k for k in ('Agent-Free','Most-Followed') if plans[k] and plans[k]['expected']>base['expected']]
    rng = random.Random(42)
    counts = dict.fromkeys(current,0)
    deviations={}
    for k in sorted(scores):
        h=history['details'][k]
        errors=history['groups'][h['bucket']]
        mean=sum(errors)/len(errors)
        se=math.sqrt(sum((v-mean)**2 for v in errors)/max(1,len(errors)-1)/len(errors))
        deviations[k]=[se*h['location']*sum(h['prob'][:j]) for j in range(1,len(scores[k])+1)]
    for draw in range(8):
        perturbed={}
        for k,changes in deviations.items():
            sign=rng.choice((-1,1))
            perturbed[k]=[v+sign*change for v,change in zip(scores[k],changes)]
        alt = optimize(perturbed)
        for k in current:
            counts[k] += int(alt.get(k,0)==current[k])
    badges = {}
    for key,n in current.items():
        if counts[key]<8:
            badges[key]='Forecast-sensitive'
        elif expanded and expanded['order'].get(key,0)!=n:
            badges[key]='Budget-sensitive'
        else:
            badges[key]='Stable'
    impacts = {}
    for agent in ('Intel','Auditor','Delivery'):
        counter = scores.copy()
        if agent=='Intel':
            counter = {k:basic[k][:n] for k,n in slots}
        if agent=='Auditor':
            for k,reason in p['reasons'].items():
                if reason.startswith('Above the calibrated') and k in basic:
                    row=pool[k]
                    counter[k]=[e-p['risk']*(e-l) for e,l in zip(row['expected'],row['low'])]
            for decision in p['ledger']:
                if 'audit' in decision['trigger']:
                    key=decision['creator_id']
                    row=pool[key]
                    counter[key]=[e-p['risk']*(e-l) for e,l in zip(row['expected'],row['low'])]
        if agent=='Delivery':
            counter = {k:[v/sum(history['details'][k]['prob'][:i])*i for i,v in enumerate(vals,1)]
                       for k,vals in scores.items()}
        alt = summary(optimize(counter))
        impacts[agent] = alt['expected']-base['expected'] if alt else None
    # Trend only nominates for review. Undo a trend-only ruling when
    # removing this nomination and retain any independently triggered caps.
    neutral = scores.copy()
    for decision in p['ledger']:
        if set(decision['trigger'])=={'trend'}:
            key=decision['creator_id']
            r=pool[key]
            neutral[key]=[v-p['risk']*(v-l) for v,l in zip(r['expected'],r['low'])]
    relaxed=scores.copy()
    for decision in p['ledger']:
        key=decision['creator_id']
        row=pool[key]
        relaxed[key]=[e-p['risk']*(e-l) for e,l in zip(row['expected'],row['low'])]
    impacts['Resolver'] = summary(optimize(relaxed))['expected']-base['expected']
    alternative = summary(optimize(neutral))
    impacts['Trend'] = alternative['expected']-base['expected'] if alternative else None
    return dict(feasible=True,guard_enabled=guard,top1_before=summary(booked)['top']/budget,
                top1_after=base['top']/budget,ablation=impacts,plans=plans,simpler_wins=wins,marginal=marginal,retained=counts,
                badges=badges,reduction_pp=100*(summary(booked)['top']-base['top'])/budget,
                curve=[dict(budget=b,plan=summary(optimize(scores,b))) for b in range(400000,1200001,100000)])


@lru_cache(maxsize=1)
def labels():
    import json
    from pathlib import Path
    return json.loads(Path('snapshot/replay.json').read_bytes())


def replay(p):
    data = labels()[p['date']]
    if any(k not in data for k,n,*_ in p['items']):
        raise ValueError('Missing development outcomes')
    return dict(days=28,views=sum(sum(data[k][:n]) for k,n,*_ in p['items']),
                assumption='Historical development replay. Unpublished slots receive zero views.')

@lru_cache(maxsize=1)
def evidence():
    import gzip, json
    from pathlib import Path
    return json.loads(gzip.decompress(Path('app/evidence.json.gz').read_bytes()))


def dossier(p):
    """Only pre-decision outcomes. Replay offsets stay server-side until approval."""
    import re
    ds = p['date']
    for key, info in p['intelligence'].items():
        prior = evidence()[ds][key][0]
        if any(day >= -7 for day, _ in prior):
            raise ValueError('Unmatured result')
        info['prior'] = prior
        titles = []
        for text in pools[ds][key]['texts']:
            title = re.split(r'\s+"', text, 1)[0]
            title = re.sub(r'@\S+|https?://\S+|[\w.+-]+@\S+', '', title).strip()
            score = sum(word.lower() in title.lower() for word in info['matches'])
            if score and title:
                titles.append((score, title[:130]))
        info['titles'] = list(dict.fromkeys(t for _, t in sorted(titles,reverse=True)))[:3]


def timeline(p):
    """Attribute snapshot views to actual publication days, not daily view accrual."""
    ds = p['date']
    result = {}
    for name in ('Recommended','Agent-Free','Most-Followed'):
        plan = p['resilience']['plans'][name]
        if not plan:
            continue
        events = []
        for k,n in plan['order'].items():
            for slot,day in enumerate(evidence()[ds][k][1][:n]):
                events.append(dict(day=day,creator=k,slot=slot+1,views=labels()[ds][k][slot]))
        result[name] = sorted(events,key=lambda event:event['day'])
    return result

@lru_cache(maxsize=2)
def audit_model(fold):
    from pathlib import Path
    import lightgbm as lgb
    import json
    base=Path('snapshot/research18/agents')/f'audit{fold}'
    return lgb.Booster(model_file=str(base.with_suffix('.txt'))),json.loads(base.with_suffix('.json').read_bytes())


def stress(plan,creator,kind):
    """Run the cross-fitted detector on precomputed development features."""
    import gzip,json
    import numpy as np
    from pathlib import Path
    from src.planner.active import CUT
    if type(kind) is not int or kind not in range(3) or creator not in plan['intelligence']:
        raise ValueError('Choose a booked creator and a supported test.')
    with gzip.open(Path('app/stress.json.gz'),'rt') as stream:
        fold,donor,original,*variants=json.load(stream)[plan['date']][creator]
    model,(a,b)=audit_model(fold)
    raw=np.clip(1-model.predict(np.array([original,variants[kind]]),num_threads=1)[:,0],1e-10,1-1e-10)
    scores=1/(1+np.exp(-(a*np.log(raw/(1-raw))+b)))
    if abs(scores[0]-plan['intelligence'][creator]['audit_probability'])>1e-7:
        raise ValueError('Reference score mismatch')
    return dict(scores=scores.tolist(),actions=['Exclude' if x>=CUT else 'Pass audit' for x in scores],
                threshold=CUT,donor=donor if kind==2 else None)
