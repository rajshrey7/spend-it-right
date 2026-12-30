"""Frozen agent evaluation. Forecast inputs stop at the preceding midnight."""
from collections import Counter,defaultdict
from datetime import timedelta
from random import Random
from eval.baselines.baselines import _draw
from eval.release.gate import need
from eval.release.metrics import weights,interval,paired_totals
from eval.jump import summary
from src.intel import np
from src.trend.data import tags
from src.trend.scout import history_activity
from src.audit.auditor import signals


def reference(histories,roster,lo,early):
    # Match the locked development reference. Held-out histories never enter it.
    ref=np.sort([signals(old,lo,early) for ch,rows in histories.items() if roster[ch]=='seen'
                 and len(old:=[r for r in rows if r[0]<early])>=10],axis=0)
    need(len(ref)>0,'No clean reference')
    return ref


def distrust(rows,lo,hi,ref):
    return max(np.searchsorted(ref[:,j],v)/len(ref) for j,v in enumerate(signals(rows,lo,hi)))


def auditor(histories,lo,hi,ref,seeds):
    from eval.release.gate import phase
    if phase.get() is None or phase.get()[0]!='claimed':
        need(all(0<=s<100 for s in seeds),'Only development seeds outside the journal')
    labels={k:Counter(x[5] for x in rows).most_common(1)[0][0] for k,rows in histories.items()}
    draws=[];credits=defaultdict(lambda:defaultdict(Counter))
    presented=set()
    for seed in seeds:
        jump=[]
        def evaluate(edited,truth):
            presented.update(edited)
            values={ch:(ref.probability(ch,rows,lo,hi) if hasattr(ref,'probability')
                        else distrust(rows,lo,hi,ref)) for ch,rows in edited.items()}
            flags=sorted(values,key=lambda k:(-values[k],k))[:10]
            for method,choices in [('auditor',flags),('jump',jump)]:
                for ch in choices:
                    if ch in truth:
                        for key in ('total',truth[ch]):credits[key][method][ch]+=1
            found=Counter(truth[ch] for ch in flags if ch in truth)
            return dict(total=sum(found.values()),**{k:found[k] for k in ('spike','deletion','swap')})
        result=_draw(histories,labels,Random(seed),evaluate,observe_flags=jump.extend)
        draws.append(dict(seed=seed,**result))
    need(len(draws)==20 and len(set(d['seed'] for d in draws))==20,'Expected twenty distinct draws')
    return dict(draws=draws,by_seed=summary(draws),
                by_creator={k:paired_totals(sorted(presented),{m:credits[k][m] for m in ('auditor','jump')},
                                            'auditor',len(draws)) for k in ('total','spike','deletion','swap')})


def activity(histories,topics,origin):
    ix={word:j for j,word in enumerate(topics)}
    posts=np.zeros((56,len(ix)),int);active=np.zeros_like(posts)
    recent=np.zeros((len(histories),len(ix)),int)
    for i,rows in enumerate(histories.values()):
        seen=set()
        for row in rows:
            offset=(row[0]-origin).days
            if not -56<=offset<0:continue
            for word in tags(row[4])&ix.keys():
                j=ix[word]
                posts[56+offset,j]+=1
                if offset>=-28:recent[i,j]+=1
                if (offset,j) not in seen:
                    active[56+offset,j]+=1
                    seen.add((offset,j))
    x,last,prev=history_activity(posts,active,56)
    keep=np.flatnonzero(last+prev>=10).tolist()
    need(len(keep)>=50,'Insufficient eligible topics')
    return x,last,prev,keep,recent


def forecasts(histories,topics,origins,scout):
    rng=Random(42)
    frozen={}
    for origin in origins:
        x,last,prev,keep,recent=activity(histories,topics,origin)
        score=scout.predict(x,num_threads=2)
        def top(v):return sorted(keep,key=lambda j:(-v[j],topics[j]))[:10]
        picks=dict(lightgbm=top(score),last_month=top((last+5)/(prev+5)),random=rng.sample(keep,10))
        frozen[origin]=(picks,keep,recent,dict(zip(topics,score)))
    return frozen


def trend_results(histories,topics,frozen):
    # Conditional bootstrap of realized growth. Forecasts and eligible lists remain fixed.
    w=weights(len(histories))
    ix={word:j for j,word in enumerate(topics)}
    report={};series=defaultdict(list)
    for origin,(picks,keep,last,_) in frozen.items():
        future=np.zeros_like(last)
        for i,rows in enumerate(histories.values()):
            for row in rows:
                if 0<=(row[0]-origin).days<28:
                    for word in tags(row[4])&ix.keys():future[i,ix[word]]+=1
        def hits(growth):
            truth=set(sorted(keep,key=lambda j:(-growth[j],topics[j]))[:round(.2*len(keep))])
            return [len(truth.intersection(p)) for p in picks.values()]
        scores=hits((future.sum(0)+5)/(last.sum(0)+5))
        boot=np.array([hits(growth) for growth in (w@future+5)/(w@last+5)])
        for i,k in enumerate(picks):series[k].append(np.r_[scores[i],boot[:,i]])
        report[str(origin)]=dict(eligible=len(keep),hits=dict(zip(picks,scores)),
                                 picks={k:[topics[j] for j in v] for k,v in picks.items()})
    avg={k:np.mean(a,axis=0) for k,a in series.items()}
    return dict(dates=report,means={k:dict(score=float(v[0]),ci95=interval(v[1:]),
                advantage=float(avg['lightgbm'][0]-v[0]),advantage_ci95=interval((avg['lightgbm']-v)[1:]))
                for k,v in avg.items()})
