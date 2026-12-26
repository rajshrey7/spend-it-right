"""Rebuild both sides on identical development draws. Preserve historical evidence."""
from eval.baselines.baselines import audit
from eval.reproduce import check
from src.audit.auditor import load_histories,signals
from src.intel import np
from pathlib import Path
from datetime import timedelta
from collections import Counter
import json


def scorer(histories,begin,end):
    early=end-timedelta(days=365)
    ref=np.sort([signals(old,begin,early) for rows in histories.values()
                 if len(old:=[r for r in rows if r[0]<early])>=10],axis=0)
    if not len(ref):raise ValueError('Empty reference')
    def score(rows):
        return max(np.searchsorted(ref[:,i],v) for i,v in enumerate(signals(rows,begin,end)))
    clean={ch:score(rows) for ch,rows in histories.items()}
    def evaluate(edited,truth):
        scores={ch:clean[ch] if rows==histories[ch] else score(rows) for ch,rows in edited.items()}
        flags=sorted(scores,key=lambda ch:(-scores[ch],ch))[:10]
        found=Counter(truth[ch] for ch in flags if ch in truth)
        return dict(total=sum(found.values()),**{k:found[k] for k in ('spike','deletion','swap')})
    return evaluate


def summary(draws):
    rng=np.random.default_rng(42)
    sample=rng.integers(len(draws),size=(1000,len(draws)))
    def stats(x):
        a=np.asarray(x)
        return dict(mean=float(a.mean()),seed_ci95=np.quantile(a[sample].mean(1),[.025,.975]).tolist())
    return {k:dict(jump=stats([d[k] for d in draws]),auditor=stats([d['detectors'][k] for d in draws]),
                   gain=stats([d['detectors'][k]-d[k] for d in draws]))
            for k in ('total','spike','deletion','swap')}


def run():
    check('private')
    histories,begin,end=load_histories()
    draws=audit(histories,draws_count=100,evaluate=scorer(histories,begin,end))
    old=json.loads(Path('reports/stage6/auditor.json').read_bytes())
    prior=old['results']['draws']
    assert [x['seed'] for x in prior]==list(range(100))
    assert [x['detectors'] for x in prior]==[x['detectors'] for x in draws]
    report=dict(status='PROVISIONAL',prefix_pct=old['prefix_pct'],historical_jump=summary(prior)['total']['jump'],
                rolling=summary(draws),draws=draws)
    Path('reports/stage8/rolling_jump.json').write_text(json.dumps(report,indent=2))
    print(report['rolling'],flush=True)

if __name__=='__main__':run()
