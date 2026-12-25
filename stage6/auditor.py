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

def original_signals(rows,lo,hi):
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
    return [float(spike),float(gap),title_shift(rows)]

def title_shift(rows):
    # Frozen Stage 6 title detector, shared by both evaluations.
    past=rows[:-5]; profile=vector(past[-100:])
    normal=[cosine(vector(past[j:j+5]),vector(past[max(0,j-100):j])) for j in range(max(5,len(past)-45),len(past)-4,5)]
    shift=(np.median(normal) if normal else .5)-cosine(vector(rows[-5:]),profile)
    return float(shift)

def local_lift(days,values):
    # Slide by calendar day. Sample up to 31 equally spaced post ranks per segment
    # so highly active channels cannot create an unbounded window matrix.
    starts=np.arange(days[0]-13,days[-1]+1)
    a,b,c,e=(np.searchsorted(days,starts+offset) for offset in (-42,0,14,56))
    n=c-b
    keep=(n>=2)&(b-a>=2)&(e-c>=2)
    if not np.any(keep):return 0.
    a,b,c,e,n=(v[keep] for v in (a,b,c,e,n))
    def sample(left,right):
        offsets=(right-left-1)[:,None]*np.linspace(0,1,31)
        return values[left[:,None]+np.rint(offsets).astype(int)]
    before,inside,after=sample(a,b),sample(b,c),sample(c,e)
    left=np.median(before,axis=1);right=np.median(after,axis=1)
    low=np.quantile(inside,.25,axis=1)
    spread=np.median(np.abs(np.column_stack((before-left[:,None],after-right[:,None]))),axis=1)
    lift=np.maximum(0,low-np.maximum(left,right))
    # Favor the stipulated step size over arbitrary extremes. A separate strong
    # excursion is evidence that bursts are ordinary for this creator.
    step=math.log(5)
    middle=np.median(inside,axis=1)-(left+right)/2
    agreement=np.exp(-abs(middle-step)/(.55+spread))
    contrast=np.minimum(step,lift)*agreement/(.35+spread)*np.sqrt(np.minimum(n,6)/6)
    best=int(np.argmax(contrast))
    independent=abs(starts[keep]-starts[keep][best])>=28
    typical_peak=contrast[independent].max(initial=0.)
    return float(contrast[best]/(.45+typical_peak))

def hole_score(days,lo,hi):
    dates=np.unique(days)
    gaps=np.diff(dates)
    if not len(gaps):return 0.
    cadence=max(1.,np.median(gaps))
    span=dates[-1]-dates[0]+1
    def evidence(gap,length):
        fraction=gap/max(length,1)
        # A third-span deletion can also absorb pre-existing inactivity.
        shape=min(1.,3*fraction)**3
        return shape*np.log1p(gap/cadence)
    leading=dates[0]-lo.toordinal()
    trailing=hi.toordinal()-1-dates[-1]
    # Edge gaps have only one observed flank, and can represent entry or retirement.
    return max(evidence(gaps.max(),span),.65*evidence(leading,span+leading),
               .65*evidence(trailing,span+trailing))

def signals(rows,lo,hi):
    if len(rows)<10:return [0.,0.,0.]
    days=np.fromiter((r[0].toordinal() for r in rows),int)
    values=np.log1p([r[2] for r in rows])
    return [local_lift(days,values),hole_score(days,lo,hi),title_shift(rows)]

def load_histories():
    histories=defaultdict(list); begin=date.fromisoformat(cfg['start']); end=dates[-1]
    for ch,d,k,v,title,cat in posts(['ch','d','id','views','title','cat']):
        dt=date.fromisoformat(d)
        if dt<end:histories[ch].append((dt,k,v,title,None,cat))
    for rows in histories.values():rows.sort(key=lambda r:r[:2])
    return histories,begin,end

def run():
    histories,begin,end=load_histories()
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
    weights=np.random.default_rng(42).integers(0,len(draws),(10000,len(draws)))
    def interval(values):
        return np.quantile(np.array(values)[weights].mean(1),[.025,.975]).tolist()
    ci={method:{name:interval([getter(r)[name] for r in draws]) for name in ('total','spike','deletion','swap')} for method,getter in [('jump',lambda r:r),('auditor',lambda r:r['detectors'])]}
    prior=json.loads((out/'auditor_original.json').read_text())['results']['draws']
    assert all(all(a[k]==b[k] for k in ('seed','total','spike','deletion','swap')) for a,b in zip(draws,prior)) and len(prior)==len(draws)==100
    report('auditor.json',dict(summary=summary,draws=draws,ci95=ci,paired_gain_ci=interval(diff),gain_over_original_ci=interval([a['detectors']['total']-b['detectors']['total'] for a,b in zip(draws,prior)]),clean_reference=len(reference)))
    print(summary)
if __name__=='__main__':run()
