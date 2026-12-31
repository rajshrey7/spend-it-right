"""Plan from censored histories first. Join later publication slots only in score()."""
from collections import Counter,defaultdict
from datetime import timedelta,date
from eval.ablate import MatchedReview,plant,eligible
from eval.baselines.baselines import popular
from eval.release.agents import distrust
from eval.release.gate import need
from eval.release.metrics import paired_totals
from src.intel import np,day
from src.intel.features import clean
from src.intel.spending import predict_slots
from src.planner.plan import plan,solve,LIMITS,verify
from src.planner.planner import briefs
from src.planner.snapshot import state
from src.trend.data import tags

BUDGETS=(600000,1000000)
EPOCH=date(2019,1,1)


def visible_inputs(histories,origin):
    before={}
    for ch,rows in histories.items():
        # Keep recent public metadata, mask immature outcomes.
        before[ch]=[(day(str(d)),key,v if (origin-d).days>7 else None,t,raw,cat)
                    for d,key,v,t,raw,cat in rows if d<origin]
    return before


def candidates(rows,origin,rich=False):
    d=day(str(origin))
    prior=sorted(rows,key=lambda r:(-r[0],r[1]))
    texts=[r[3]+' '+(r[4] or '') for r in prior[:30]]
    if not texts or sum(r[0]>=d-28 for r in prior[:30])<3 or not eligible(dict(texts=texts)):
        return None
    history=[(t,key,v,clean(title)) for t,key,v,title,_,_ in reversed(prior)]
    x=state(history,d,rich=rich)
    need(x is not None,'Eligible creator lacks ten visible results')
    return x,texts,prior


def pool_for(rows,origin,people,models,trend,ref,lo):
    states={};info={}
    for ch,history in rows.items():
        result=candidates(history,origin,rich=models.get("rich",False))
        if result is None:continue
        states[ch],texts,prior=result
        visible=[(EPOCH+timedelta(days=t),key,v,title,raw,cat) for t,key,v,title,raw,cat
                 in history if v is not None]
        mix=[trend[tag] for r in prior[:10] for tag in sorted(tags(r[4])) if tag in trend]
        info[ch]=dict(person=people[ch],texts=texts,trend=float(np.mean(mix)) if mix else 0.,
                      distrust=0. if 'agents18' in models else distrust(visible,lo,origin-timedelta(days=7),ref))
    need(len(states)>=4,'Insufficient campaign creators')
    raw=models['infer']('plan',[states[ch]['x'] for ch in sorted(states)])
    # A zero historical publication rate erases the conditional value needed by
    # overlay. Use a unit first slot only for these rows, then apply delivery once.
    forecast_states=states
    if 'agents18' in models:
        forecast_states={ch:row if any(row['counts']) else dict(row,counts=[1])
                         for ch,row in states.items()}
    fitted=predict_slots(forecast_states,raw,models['scale'],.10)
    usual={};pool={}
    for ch,p in fitted.items():
        pool[ch]=dict(info[ch],scores=p['scores'],expected=p['expected'],low=p['lower'],upper=p['upper'])
        u=states[ch]['u']
        w=np.cumsum([np.mean(np.array(forecast_states[ch]['counts'])>=k) for k in (1,2,3)])
        l,h=np.maximum(0,(u+1)*np.exp(models['interval'])-1)
        usual[ch]=dict(info[ch],scores=w*(.9*u+.1*l),expected=w*u,low=w*l,upper=w*h)
        if 'agents18' in models:
            from src.planner.active import overlay
            history=rows[ch]
            visible=[(EPOCH+timedelta(days=t),key,v,title,raw_tags,cat)
                     for t,key,v,title,raw_tags,cat in history if v is not None]
            audit=models['agents18'].probability(ch,visible,lo,origin-timedelta(days=7))
            delivery=models['agents18'].publish(history,origin)
            for group in (pool,usual):
                overlay({ch:group[ch]}, {ch:dict(prob=[w[0]])}, {ch:[audit,*delivery]})
    return pool,usual


def allocate(histories,people,models,forecasts,ref,lo):
    plans=[]
    for i,(origin,(_,_,_,forecast)) in enumerate(forecasts.items()):
        prior=visible_inputs(histories,origin)
        pool,usual=pool_for(prior,origin,people,models,forecast,ref,lo)
        visible={ch:[r for r in prior[ch] if r[2] is not None] for ch in pool}
        changes=plant(visible,list(pool),42+i)
        edited=dict(prior)
        for ch,(_,altered) in changes.items():
            edited[ch]=altered+[r for r in prior[ch] if r[2] is None]
        stress,_=pool_for(edited,origin,people,models,forecast,ref,lo)
        for budget in BUDGETS:
            def record(name,orders,base,ledger=None,altered=False):
                spend=verify(orders,people,budget)
                bad={k:v[0] for k,v in changes.items()} if altered else {}
                plans.append(dict(date=str(origin),budget=budget,mode=name,order=dict(orders),spent=spend,
                                  eligible=sorted(base),altered=bad,ledger=ledger or [],
                                  altered_spend=sum(people[ch][1]*k for ch,k in orders.items() if ch in bad)))
            record('followers',popular({ch:people[ch] for ch in pool},budget),pool)
            record('planner',solve(usual,budget,LIMITS,()),pool)
            spec=briefs['headset']
            brief=dict(goal='views',budget_inr=budget,topics=spec['topic'],avoid=spec['avoid'],excluded_creators=[])
            for mode,base in [('full',pool),('minus_intel',usual),('minus_trend',pool),('minus_auditor',pool),
                              ('stress_full',stress),('stress_minus_auditor',stress)]:
                # Identical deterministic policy as the approved matched tuning ablation.
                p=plan(str(origin),brief,MatchedReview(offline=True),source=base,diagnostics=False,
                       trend_enabled=mode!='minus_trend',audit_enabled=not mode.endswith('minus_auditor'))
                record(mode,Counter({r[0]:r[1] for r in p['items']}),base,p['ledger'],mode.startswith('stress'))
    need(len(plans)==80,'Incomplete campaign matrix')
    return plans


def score(plans,histories):
    totals=defaultdict(lambda:defaultdict(Counter))
    groups=defaultdict(set)
    for row in plans:
        d=date.fromisoformat(row['date'])
        by=Counter();missing=0
        for ch,n in row['order'].items():
            published=[r[2] for r in histories[ch] if d<=r[0]<d+timedelta(days=28)][:n]
            missing+=n-len(published)
            by[ch]=0 if ch in row['altered'] else sum(published)
        row.update(views=sum(by.values()),missing=missing)
        key=str(row['budget'])
        groups[key].update(row['eligible'])
        totals[key][row['mode']].update(by)
    results={}
    for key,arms in totals.items():
        results[key]={}
        for stressed in (False,True):
            subset={k:v for k,v in arms.items() if k.startswith('stress')==stressed}
            results[key]['stress' if stressed else 'clean']=paired_totals(sorted(groups[key]),subset,
                    'stress_full' if stressed else 'full')
    return dict(plans=plans,totals=results)
