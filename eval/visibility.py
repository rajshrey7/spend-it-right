"""Frozen inference stress on the development projection. No refit or new split."""
from src.planner.prepare import build
from src.planner.snapshot import development,stream,features,lgb,predict
from src.planner.plan import solve,plan,LIMITS
from src.planner.portfolio import snapshots,simulate
from src.intel import cfg,day,start,end,tmp,np,json,Path,settings,boost
from src.intel.features import clean
from eval.ablate import MatchedReview,eligible,briefs
from eval.baselines.baselines import popular
from itertools import groupby
from statistics import median
import math


def intel():
    ids,_=development()
    text=boost.load_text()
    models={mode:[lgb.Booster(model_file=str(boost.folder/f'{mode}_{q}.txt')) for q in settings['alphas']] for mode in ('caption','plan')}
    groups={lag:[] for lag in (7,14,21)}
    for ch,g in groupby(stream(ids,['ch','d','id','views','title','tags']),lambda r:r[0]):
        rows=sorted((day(d),k,v,t,t+' '+(tags or '')) for _,d,k,v,t,tags in g)
        days=np.array([r[0] for r in rows])
        for d,k,v,title,doc in rows[days.searchsorted(start):days.searchsorted(end,'right')]:
            prior=rows[:days.searchsorted(d)]
            for lag,batch in groups.items():
                j=days.searchsorted(d-lag,'right')
                if j<10:continue
                visible=[(dt,key,views,clean(s)) for dt,key,views,s,_ in rows[j-10:j]]
                prior_text=[(dt,key,z,clean(s)) for dt,key,z,s,_ in prior[-56:]]
                x=features(visible,prior_text,d,title)
                x[9:12]=[len(prior)-days.searchsorted(d-w) for w in (7,28,56)]
                y=math.log((v+1)/(median(r[2] for r in visible)+1))
                batch.append((y,x,boost.history(rows[max(0,j-20):j],d),doc,' '.join(r[3] for r in rows[j-10:j])))
    result={}
    for lag,batch in groups.items():
        y,x,extra,doc,past=zip(*batch)
        result[lag]=dict(rows=len(y),usual=float(np.abs(y).mean()))
        for mode,models_q in models.items():
            X=np.column_stack([np.array(x)[:,:16],extra] if mode=='plan' else [x,extra,boost.encode(*text,doc,past)])
            q=np.sort(np.column_stack([predict(m,X) for m in models_q]),axis=1)
            result[lag][mode]=dict(mae=float(np.abs(q[:,1]-y).mean()),coverage=float(((q[:,0]<=y)&(y<=q[:,2])).mean()),width=float((q[:,2]-q[:,0]).mean()))
    return result


def run():
    out=Path('reports/stage10')
    out.mkdir(exist_ok=True)
    dates=cfg['tuning']
    orders=[]
    risks=[]
    for lag in (7,14,21):
        table,states,ids=build(lag,True)
        for ds,pool in table.items():
            if lag==7:
                from src.planner.plan import pools
                for key,row in pool.items():
                    np.testing.assert_allclose(row['scores'],pools[ds][key]['scores'])
                    row['distrust']=pools[ds][key]['distrust']
            for budget in (600000,1000000):
                people={k:r['person'] for k,r in pool.items() if eligible(r) and r['person'][1]*100<=35*budget}
                usual={}
                for ch,item in states[ds].items():
                    key=ids[ch]
                    if key not in people:continue
                    u=item['u']
                    low=max(0,(u+1)*np.exp(snapshots()[ds]['baseline'][0])-1)
                    w=np.cumsum([np.mean(np.array(item['counts'])>=n) for n in (1,2,3)])
                    usual[key]=dict(person=people[key],scores=w*(.9*u+.1*low))
                brief=dict(goal='views',budget_inr=budget,topics=briefs['headset']['topic'],avoid=briefs['headset']['avoid'],excluded_creators=[])
                p=plan(ds,brief,MatchedReview(offline=True),source=pool,diagnostics=False)
                assert len(usual)==p['eligible']
                allocation={r[0]:r[1] for r in p['items']}
                orders.append((ds,budget,lag,[allocation,solve(usual,budget,LIMITS,()),popular(people,budget)]))
                if lag==7:
                    risk=simulate(allocation,snapshots()[ds],target=p['expected'])
                    risks.append(dict(date=ds,budget=budget,**risk))
                    print(ds,budget,risk['downside'],risk['es'],flush=True)
        print('Completed',lag,flush=True)
    labels={ds:{ids[k]:v for k,v in group.items()} for ds,group in json.loads((tmp/'labels.json').read_bytes()).items()}
    scores={(d,b,l):[sum(sum(labels[d][k][:n]) for k,n in order.items()) for order in plans] for d,b,l,plans in orders}
    rows=[]
    for lag in (7,14,21):
        for b in (600000,1000000):
            x=np.array([scores[d,b,lag] for d in dates])
            rows.append(dict(delay=lag,budget=b,dates=dates,views=x.tolist(),total=x.sum(0).tolist(),omit=(x.sum(0)-x).tolist()))
    (out/'visibility.json').write_text(json.dumps(dict(risk=risks,columns=['full','planner','followers'],rows=rows),indent=2))
    print('Intel',flush=True)
    metrics=intel()
    reference=json.loads(Path('reports/stage9/intel.json').read_bytes())
    for mode in ('caption','plan'):
        expected=reference[mode]['tuning']['new']['mae'][0]
        np.testing.assert_allclose(metrics[7][mode]['mae'],expected,atol=1e-7)
    (out/'intel.json').write_text(json.dumps(metrics,indent=2))


if __name__=='__main__':
    run()
    from eval.scenario_report import generate
    generate()
