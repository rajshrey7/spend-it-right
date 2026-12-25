from stage6.data import *
from stage3.baselines import audit,dates
from collections import defaultdict
from datetime import date,timedelta
from functools import lru_cache
import re,math

@lru_cache(maxsize=75000)
def words(title):return tuple(re.findall(r'\w+',title.lower()))
def vector(rows):return Counter(w for r in rows for w in words(r[3]))
def cosine(a,b):
    return sum(v*b.get(w,0) for w,v in a.items())/max(1,math.sqrt(sum(v*v for v in a.values())*sum(v*v for v in b.values())))

def signals(rows,lo,hi):
    if len(rows)<10:return [0.,0.,0.]
    d=np.array([r[0].toordinal() for r in rows]); y=np.log1p([r[2] for r in rows])
    # Compare 14-day means against nearby 84-day flanks; require two observations.
    cum=np.r_[0,np.cumsum(y)]
    left=np.searchsorted(d,d); right=np.searchsorted(d,d+14)
    a=np.searchsorted(d,d-84); b=np.searchsorted(d,d+98)
    n=right-left; m=(b-a)-n
    spike=(cum[right]-cum[left])/np.maximum(n,1)-(cum[b]-cum[a]-cum[right]+cum[left])/np.maximum(m,1)
    spike=np.max(np.where((n>=2)&(m>=5),spike,0))
    gaps=np.diff(d)
    edges=[d[0]-lo.toordinal(),hi.toordinal()-1-d[-1]]
    gap=max(max(gaps),*edges)/max(1,np.quantile(gaps,.9))
    # Compare the last five titles with an earlier profile, relative to normal block variation.
    past=rows[:-5]; profile=vector(past[-100:])
    normal=[cosine(vector(past[j:j+5]),vector(past[max(0,j-100):j])) for j in range(max(5,len(past)-45),len(past)-4,5)]
    shift=(np.median(normal) if normal else .5)-cosine(vector(rows[-5:]),profile)
    return [float(spike),float(gap),float(shift)]

def run():
    histories=defaultdict(list); begin=date.fromisoformat(cfg['start']); end=dates[-1]
    for ch,d,k,v,title,cat in posts(['ch','d','id','views','title','cat']):
        dt=date.fromisoformat(d)
        if dt<end:histories[ch].append((dt,k,v,title,None,cat))
    for rows in histories.values():rows.sort(key=lambda r:r[:2])
    early=end-timedelta(days=365)
    reference=np.sort([signals(old,begin,early) for rows in histories.values() if len(old:=[r for r in rows if r[0]<early])>=10],axis=0)
    def score(rows):
        return max(np.searchsorted(reference[:,j],v,side='left')/len(reference) for j,v in enumerate(signals(rows,begin,end)))
    clean={k:score(rows) for k,rows in histories.items()}
    def evaluate(edited,truth):
        # The same score function runs on every presented history. Reuse an exact clean copy's score.
        scores={k:clean[k] if rows==histories[k] else score(rows) for k,rows in edited.items()}
        flags=sorted(scores,key=lambda k:(-scores[k],k))[:10]
        found=Counter(truth[k] for k in flags if k in truth)
        return dict(total=sum(found.values()),**{k:found[k] for k in ('spike','deletion','swap')})
    draws=audit(histories,draws_count=100,evaluate=evaluate)
    for got,prior in zip(draws,ref['draws']):
        assert {k:got[k] for k in prior}==prior
    summary={k:{name:np.mean([getter(r)[name] for r in draws]) for name in ('total','spike','deletion','swap')} for k,getter in [('jump',lambda r:r),('auditor',lambda r:r['detectors'])]}
    diff=np.array([r['detectors']['total']-r['total'] for r in draws])
    report('auditor.json',dict(summary=summary,draws=draws,paired_gain_ci=np.quantile(np.random.default_rng(42).choice(diff,(1000,100)).mean(1),[.025,.975]).tolist(),clean_reference=len(reference)))
    print(summary)
if __name__=='__main__':run()
