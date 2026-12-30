from src.llm.language import *
from src.llm.adapter import Adapter
from src.planner.constraints import params,verify,pattern
import time,hashlib
from collections import Counter,defaultdict

NOTE='PROVISIONAL · YouNiverse snapshot assumption: 2019-09-29 anchor, seven-day lag. Mentor Q&A unavailable. Crawl 29 Oct–23 Nov 2019. Prefix coverage 16.715%. Monthly drift check: median log ratio −0.0562 in June vs −0.0350 in July 1–7 (partial month). Historical associations only. Brief fit is rule-based; human labels pending.'
from src.planner.integrity import load_snapshot
from src.planner.active import CUT, PolicyReview
from collections.abc import Mapping
from functools import cached_property

class DevelopmentPools(Mapping):
    @cached_property
    def data(self):return load_snapshot('stage7_pool.json')
    def __getitem__(self,key):return self.data[key]
    def __iter__(self):return iter(self.data)
    def __len__(self):return len(self.data)

pools=DevelopmentPools()
from src.planner.portfolio import simulate,flips,snapshots

def solve(pool,budget,limits,forced):
    # At most budget // price creators of one price and size can be bought.
    # Keep the best that many alternatives per slot count plus forced creators.
    bands=defaultdict(list)
    for ch,r in pool.items():
        fans,price=r['person']
        if price*100<=limits['share']*budget:bands[price,fans>=params['large']].append(ch)
    candidates=set(forced)
    for (price,big),members in bands.items():
        for k in range(limits['max_posts']):
            ranked=[ch for ch in members if len(pool[ch]['scores'])>k]
            candidates.update(sorted(ranked,key=lambda ch:(-pool[ch]['scores'][k],ch))[:budget//price])
    states={(0,0,0):(0,())}
    for ch in sorted(candidates):
        fans,price=pool[ch]['person']
        following={} if ch in forced else states.copy()
        for (spent,count,large),(score,path) in states.items():
            big=large+int(fans>=params['large'])
            for k,v in enumerate(pool[ch]['scores'][:limits['max_posts']],1):
                subtotal=k*price
                if spent+subtotal>budget or subtotal*100>budget*limits['share'] or big>limits['max_large']:break
                key=(spent+subtotal,min(count+1,limits['min_creators']),big)
                if key not in following or following[key][0]<score+v:following[key]=(score+v,path+((ch,k),))
        states=following
    valid=[val for (_,n,_),val in states.items() if n>=limits['min_creators']]
    require(valid)
    order=Counter(dict(max(valid)[1]))
    if limits==LIMITS:verify(order,{k:v['person'] for k,v in pool.items()},budget)
    return order

def concern(r):
    return r['distrust']>=.9 or .40<=r['fit']<=.45 or .07<=r['avoid']<=.10

def plan(ds,brief,adapter,limits=None,forced=(),enabled=True,source=None,diagnostics=True,trend_enabled=True,audit_enabled=True,risk=.10,runtime=None):
    solver=solve if runtime is None else runtime.solve_cached
    if runtime:
        require(source is None)
        fits=runtime.shares(ds,tuple(brief['topics']))
        avoids=runtime.shares(ds,tuple(brief['avoid']))
    context=pools[ds] if source is None else source
    require(risk in (.10,.25,.50))
    if risk!=.10:
        context={ch:dict(r,scores=[e-risk*(e-l) for e,l in zip(r['expected'],r['low'])]) for ch,r in context.items()}
    limits=limits or LIMITS
    budget=brief['budget_inr']
    require((source is not None or ds in pools) and type(budget)==int and 0<budget<=10**10)
    require(set(limits)==LIMITS.keys() and all(type(v)==int and 0<=v<=dict(max_posts=3,min_creators=30,max_large=30,share=100)[k] for k,v in limits.items()))
    require(limits['min_creators'] and limits['max_posts'] and limits['share'])
    require(brief['topics'] and brief['goal'].lower()=='views')
    match=pattern(brief['topics']); block=pattern(brief['avoid']) if brief['avoid'] else None
    pool={}; reasons={}
    for ch,r in context.items():
        texts=r['texts']
        fit=fits[ch] if runtime else sum(bool(match.search(t)) for t in texts)/len(texts)
        avoid=avoids[ch] if runtime else sum(bool(block and block.search(t)) for t in texts)/len(texts)
        if ch in brief['excluded_creators']:reasons[ch]='Excluded by brief'
        elif audit_enabled and r.get('audit_probability',0)>=CUT:reasons[ch]='Above the calibrated Auditor exclusion threshold'
        elif fit<.4:reasons[ch]='Below relevance floor'
        elif avoid>.1:reasons[ch]='Above avoidance ceiling'
        elif r['person'][1]*100>limits['share']*budget:reasons[ch]='Above spending share'
        else:pool[ch]=dict(r,uncapped=r['scores'],fit=fit,avoid=avoid,value=r['scores'][0]/r['person'][1])
    if len(pool)<limits['min_creators']:raise ValueError('Too few eligible creators for the minimum creator count')
    if not set(forced)<=pool.keys():raise ValueError('Required creator fails eligibility or price limits')
    def allocate():
        try:return solver(pool,budget,limits,forced)
        except ValueError:raise ValueError('Infeasible budget, required creators or campaign limits')
    before=allocate()
    ledger=[]
    for metric in (('value','trend') if trend_enabled else ('value',)):
        for ch in sorted(pool,key=lambda k:(-pool[k][metric],k))[:10]:
            pool[ch].setdefault('priority',[]).append(metric)
    if enabled:
        ranks={k:i for i,k in enumerate(sorted(pool,key=lambda k:(-pool[k]['trend'],k)),1)}
        evidence=Path('snapshot/agent_signals.json') if Path('snapshot/agent_signals.json').exists() else Path('work/agent_signals.json')
        signals={}
        if diagnostics and source is None and evidence.exists():
            signals=(runtime.signals() if runtime else json.loads(evidence.read_bytes())).get(ds,{})
        reviewed=dict(pool)
        for ch,r in list(pool.items()):
            if not audit_enabled:r['distrust']=0.
            if not r.get('priority') or not concern(r):continue
            facts={'f1':ch,'f2':format(r['distrust'],'.3%'),'f3':format(r['fit'],'.3%'),'f4':format(r['avoid'],'.3%'),'f5':r['value'],'f6':r['trend']}
            if diagnostics and source is None and trend_enabled and audit_enabled:
                facts.update(f7=ranks[ch],f8=r['expected'][0],f9=r['low'][0],f10=r['upper'][0],
                             f11=r['upper'][0]-r['low'][0],f12=signals.get(ch,'Signal unavailable'))
            if not trend_enabled:facts.pop('f6')
            if not audit_enabled:facts.pop('f2')
            i=len(adapter.events)
            selected='audit_probability' in r
            # Offline 17E caps on avoidance alone. Live adjudication is a separate scenario.
            reviewer=PolicyReview() if selected and isinstance(adapter,Adapter) and not adapter.live else adapter
            decision=ruling(reviewer,facts)
            action=decision['action']
            ledger.append(dict(**decision,facts=facts,trigger=r['priority'],calls=adapter.events[i:]))
            if action=='exclude':
                if ch in forced:raise ValueError('Resolver exclusion conflicts with inclusion')
                del pool[ch];reasons[ch]='Excluded by resolver'
            if action=='cap_1':r['scores']=r['scores'][:1]
    after=allocate() if ledger else before
    def cost(ch):return context[ch]['person'][1]
    changes={ch:cost(ch)*(after[ch]-before[ch]) for ch in set(before)|set(after) if after[ch]!=before[ch]}
    for rec in ledger:
        ch=rec['creator_id']
        rec.update(before=before[ch],after=after[ch],delta_inr=changes.get(ch,0))
    facts={}; items=[];why={}
    for ch,n in sorted(after.items()):
        r=pool[ch]
        values=[ch,n,'₹'+format(cost(ch)*n,','),round(r['expected'][n-1]),format(r['fit'],'.2%'),round(r['low'][n-1]),round(r['upper'][n-1])]
        ids=['f'+str(len(facts)+j+1) for j in range(len(values))]
        facts.update(zip(ids,values))
        items.append(values)
        why[ch]=dict(zip(ids,values))
    for ch in context:
        if ch not in after:reasons.setdefault(ch,'Lower portfolio objective under the current constraints')
    outside=limits['share']>35 or limits['max_large']>2 or limits['min_creators']<4 or limits['max_posts']>3
    result=dict(date=ds,brief=brief,limits=limits,forced=sorted(forced),rules='outside default rules' if outside else 'default rules',note=NOTE,eligible=len(pool),facts=facts,items=items,reasons=reasons,ledger=ledger,changes=changes,moved_inr=sum(max(0,v) for v in changes.values()),unspent_change=-sum(changes.values()),spent=sum(r[1]*cost(r[0]) for r in items),expected=sum(pool[ch]['expected'][n-1] for ch,n in after.items()))
    if diagnostics:
        history=snapshots()[ds]
        result['range']=simulate(after,history,target=result['expected'])
        result['risk']=risk
        result['exposure']=sum(cost(ch)*n*context[ch]['distrust'] for ch,n in after.items())/result['spent']
        result['concentration']=max(cost(ch)*n for ch,n in after.items())/result['spent']
        for rec in ledger:
            key=rec['creator_id']
            relaxed=dict(pool)
            relaxed[key]=dict(reviewed[key],scores=reviewed[key]['uncapped'])
            alt=solver(relaxed,budget,limits,forced) if rec['action']!='keep' else after
            rec['without']={k:v for k,v in alt.items() if v}
            rec['reallocated']=sum(max(0,cost(k)*(alt[k]-after[k])) for k in alt)
            rec['counter_delta']={k:cost(k)*(alt[k]-after[k]) for k in sorted(set(alt)|set(after)) if alt[k]!=after[k]}
        result['range']['label']='Exploratory simulation. Stage 9A covered 5/10 tuning plans, with 69/104 selected posts below the conditional median. Stage 5 reference: 3/10 covered and 92/115 below.'
        result['creator_estimates']={ch:dict(expected_views=v,lower_views=l,upper_views=u)
                                     for ch,n,c,v,f,l,u in items}
        result['estimate_method']='Publication-weighted q10 and q90 scenarios. The mean can exceed q90. No coverage guarantee.'
        compute_flips=runtime.flips_cached if runtime else flips
        result['flips']=compute_flips(pool,after,budget,limits,forced,history,params['large'],ledger,solve,risk)
    result['version']=hashlib.sha256(json.dumps(result,sort_keys=True).encode()).hexdigest()[:16]
    return result

def why(result,ch,adapter):
    for i,row in enumerate(result['items']):
        if row[0]==ch:
            keys=list(result['facts'])[i*7:i*7+7]
            template='Creator %s has %s posts costing %s with %s expected views, relevance %s, lower estimate %s and upper estimate %s.'%tuple('{{'+k+'}}' for k in keys)
            return explain(adapter,{k:result['facts'][k] for k in keys},template)
    for item in result.get('flips',[]):
        if item['creator']==ch:
            reason=item.get('reason','Break-even increase in lower views per post')
            if item.get('lower_change') is not None:reason+=': '+str(round(item['lower_change'],2))
            return ground('{{f1}}: {{f2}}.',dict(f1=ch,f2=reason))
    require(ch in result['reasons'])
    return ground('{{f1}}: {{f2}}.',dict(f1=ch,f2=result['reasons'][ch]))

