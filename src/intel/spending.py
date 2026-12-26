import math
"""PROVISIONAL spending diagnostics. First allocate from as-of state, then evaluate."""
from src.intel import *
from src.intel.fit import matrix,predict,lgb
from src.intel.features import plan_names
from src.intel.windows import mature
from src.planner.planner import verify,params,risk_plan
from src.guard.prepare import partition
import csv
from statistics import mean

def smear(observations,cap):
    if len(observations)==0:raise ValueError('No earlier out-of-fold errors')
    edges=np.quantile(observations[:,1],[1/3,2/3])
    bucket=np.searchsorted(edges,observations[:,1])
    unbounded=np.exp(observations[:,2])
    if not np.isfinite(unbounded).all():raise ValueError('Nonfinite multiplier')
    ceiling=float(np.quantile(unbounded,cap))
    result=[]
    for g in range(3):
        rows=unbounded[bucket==g]
        if not len(rows):raise ValueError('Empty volatility group')
        result.append(float(np.mean(np.minimum(rows,ceiling))))
    return dict(cap=cap,limit=ceiling,edges=edges.tolist(),S=result,rows=len(observations),last_label=int(max(observations[:,0])))

def values(pred,u,dispersion,scale,delta=0):
    low,med,high=np.sort(pred)
    group=int(np.searchsorted(scale['edges'],dispersion))
    expected=max(0.,(u+1)*math.exp(med)*scale['S'][group]-1)
    lower=max(0.,(u+1)*math.exp(low-delta)-1)
    if lower>expected:raise ValueError('Lower estimate above mean')
    return expected,lower

def predict_slots(history,raw,scale,risk):
    if not 0<risk<=1:raise ValueError('Nonpositive or excessive penalty')
    pool={}
    for ch,q in zip(sorted(history),raw):
        state=history[ch]
        expected,lower=values(q,state['u'],state['x'][4],scale)
        prob=[sum(n>=k for n in state['counts'])/len(state['counts']) for k in range(1,params['max_posts']+1)]
        weights=np.cumsum(prob)
        # Display scenario only. The expected value may exceed q90 for heavy tails.
        upper=max(0.,(state['u']+1)*math.exp(max(q))-1)
        objective=expected-risk*(expected-lower)
        pool[ch]=dict(scores=list(weights*objective),expected=weights*expected,lower=weights*lower,upper=weights*upper)
    return pool

def run():
    dev,held=partition()
    people={r['ch']:(r['followers'],r['price']) for r in pq.read_table('data/processed/creators.parquet').to_pylist() if r['ch'] in dev}
    history=json.loads((tmp/'dates.json').read_text())
    if any(not set(v)<=dev for v in history.values()):raise ValueError('Split mismatch')
    leaves=settings['leaves'][0] # precommitted first candidate for all historical simulations
    models=[lgb.Booster(model_file=str(tmp/f'plan_{leaves}_{q}.txt')) for q in settings['alphas']]
    oof=np.load(tmp/f'oof-{leaves}.npy')
    allocations=[]
    for date_key in cfg['tuning']:
        h=history[date_key]
        X=[h[ch]['x'] for ch in sorted(h)]
        pred=np.column_stack([predict(model,X) for model in models])
        for cap in settings['caps']:
            scale=smear(oof[mature(oof[:,0],day(date_key),True)],cap)
            if scale['last_label']+lag>=day(date_key):raise ValueError('Future multiplier')
            for risk in settings['lambda']:
                pool=predict_slots(h,pred,scale,risk)
                for budget in params['budgets']:
                    orders=risk_plan({ch:people[ch] for ch in pool},{ch:p['scores'] for ch,p in pool.items()},budget)
                    spend=verify(orders,people,budget)
                    result=dict(spent=spend,expected=sum(pool[ch]['expected'][n-1] for ch,n in orders.items()),items=[dict(low=pool[ch]['lower'][n-1]) for ch,n in orders.items()])
                    allocations.append((date_key,budget,cap,risk,result,orders))
        print('Planned before outcomes',date_key,len(h),flush=True)
    actual=json.loads((tmp/'labels.json').read_text())
    table=[]
    for d,b,cap,risk,result,orders in allocations:
        outcome=sum(sum(actual[d][ch][:k]) for ch,k in orders.items())
        missing=sum(max(0,k-len(actual[d][ch])) for ch,k in orders.items())
        table.append(dict(status=mode,prefix_pct=json.loads(Path('splits/v2/manifest.json').read_text())['coverage_pct'],date=d,budget=b,cap=cap,risk=risk,spent=result['spent'],views=outcome,expected=result['expected'],low_proxy=sum(i['low'] for i in result['items']),missing=missing,purchased=sum(orders.values()),max_share=max(people[ch][1]*k/b for ch,k in orders.items()),creators=len(orders)))
    frozen=json.loads(Path('reports/stage3/scores.json').read_text())
    summary=[]
    for cap in settings['caps']:
        for risk in settings['lambda']:
            normalized=0
            for budget in params['budgets']:
                subset=[r for r in table if (r['budget'],r['cap'],r['risk'])==(budget,cap,risk)]
                if len(subset)!=5:raise ValueError('Missing date')
                totals={k:sum(r[k] for r in subset) for k in ('views','spent','expected','low_proxy','missing','purchased')}
                normalized+=totals['views']/frozen['totals'][str(budget)]['followers']
                summary.append(dict(status='PROVISIONAL OPTIMISTIC',prefix_pct=table[0]['prefix_pct'],cap=cap,risk=risk,budget=budget,**totals,worst_window=min(r['views'] for r in subset),max_share=max(r['max_share'] for r in subset),downside_gap=totals['expected']-totals['low_proxy'],zero_slots_rate=totals['missing']/totals['purchased']))
            for row in summary[-2:]:row['combined_index']=normalized
    for name,rows in [('plans.csv',table),('sensitivity.csv',summary)]:
        with (out/name).open('w',newline='') as f:
            w=csv.DictWriter(f,fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)
    # Do not let the last two partially matured windows affect the Aug 5 decision.
    completed=[d for d in cfg['tuning'] if day(d)+cfg['days']-1<=stop]
    def selection_index(risk):
        return sum(sum(r['views'] for r in table if r['risk']==risk and r['cap']==.99 and r['budget']==budget and r['date'] in completed)/
                   sum(frozen['plans'][d][str(budget)]['followers']['views'] for d in completed) for budget in params['budgets'])
    indexes={r:selection_index(r) for r in settings['lambda']}
    selected=max(indexes,key=lambda r:(indexes[r],r))
    retrospective=max((r for r in summary if r['cap']==.99),key=lambda r:(r['combined_index'],r['risk']))['risk']
    print('PROVISIONAL OPTIMISTIC for later approval',selected,retrospective,flush=True)
    save('risk.json',dict(selected=selected,optimistic_five_dates=retrospective,available_dates=completed,indices=indexes,cap=.99,note='Tuning-selected, optimistic. Late outcomes for sensitivity only. No retrospective hyperparameter assignment. Historical plans use the first frozen candidate and raw lower quantile.'))
if __name__=='__main__':run()

