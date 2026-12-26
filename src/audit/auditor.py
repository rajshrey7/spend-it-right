from src.trend.data import *
from eval.baselines.baselines import audit,dates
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

def boxcar(days,values,details=False):
    starts=np.arange(days[0]-13,days[-1]+1)
    a,b,c,e=(np.searchsorted(days,starts+offset) for offset in (-42,0,14,56))
    n=c-b
    keep=(n>=2)&(e-a-n>=4)
    if not np.any(keep):return {} if details else 0.
    a,b,c,e,n=(v[keep] for v in (a,b,c,e,n))
    # Sample uniform ranks for busy channels, preserving both endpoints.
    def sample(left,right):
        offsets=(right-left-1)[:,None]*np.linspace(0,1,31)
        return values[np.minimum(left[:,None]+np.rint(offsets).astype(int),len(values)-1)]
    before,inside,after=sample(a,b),sample(b,c),sample(c,e)
    left=np.median(before,axis=1);right=np.median(after,axis=1)
    baseline=np.maximum(np.where(b>a,left,-np.inf),np.where(e>c,right,-np.inf))
    # At a boundary extrapolate the available flank's two half-block medians.
    for mask,block,direction in ((b==a,after,-1),(e==c,before,1)):
        slope=np.median(block[mask,16:],axis=1)-np.median(block[mask,:15],axis=1)
        baseline[mask]+=np.maximum(0,direction*slope*4/3)
    def mad(block,center):return np.median(abs(block-center[:,None]),axis=1)
    noise=((b-a)*mad(before,left)+(e-c)*mad(after,right))/(e-a-n)
    scale=np.maximum(.30,1.4826*noise)
    lift=(np.median(inside,axis=1)-baseline)/scale
    fraction=np.mean(inside>baseline[:,None]+.5*scale[:,None],axis=1)
    # Bound outlier influence and reward a majority of elevated posts.
    scores=np.minimum(4.,lift)*np.sqrt(n)*np.maximum(0.,2*fraction-1)
    if details:return dict(zip(starts[keep].tolist(),scores.tolist()))
    return float(scores.max(initial=0.))

def local_lift(days,values):
    # Count each publication exactly once. A single value enters and exits
    # the scan at two boundaries, so daily cumulative sums suffice.
    starts=np.arange(days[0]-13,days[-1]+1)
    a,b,c,e=(np.searchsorted(days,starts+offset) for offset in (-42,0,14,56))
    keep=(c-b>=2)&(e-a-c+b>=4)
    if not keep.any():return 0.
    a,b,c,e,t=(v[keep] for v in (a,b,c,e,starts))
    # Winsorize extreme individual outcomes relative to the creator.
    center=np.median(values)
    sigma=max(.30,1.4826*np.median(abs(values-center)))
    y=np.clip(values,center-4*sigma,center+4*sigma)
    acc=np.r_[0.,np.cumsum(y)]
    squares=np.r_[0.,np.cumsum(y*y)]
    def mean(i,j):return (acc[j]-acc[i])/np.maximum(1,j-i)
    left,right,inside=mean(a,b),mean(c,e),mean(b,c)
    baseline=np.maximum(np.where(a<b,left,-np.inf),np.where(c<e,right,-np.inf))
    for mask,i,j,direction in [(a==b,c,e,-1),(c==e,a,b,1)]:
        mid=(i[mask]+j[mask])//2
        slope=mean(mid,j[mask])-mean(i[mask],mid)
        baseline[mask]+=np.maximum(0.,direction*slope*2)
    def residual(i,j,m):
        return squares[j]-squares[i]-(j-i)*m*m
    n=c-b
    outside=e-a-n
    noise=(residual(a,b,left)+residual(c,e,right)+8*sigma**2)/(outside+8)
    # A broad distribution inside a burst weakens evidence for a common shift.
    within=residual(b,c,inside)/n
    uncertainty=np.sqrt((noise+within)*(1/n+1/outside))
    # Subtract within-window dispersion to suppress single-post peaks.
    strength=np.maximum(0.,inside-baseline-np.sqrt(np.maximum(0.,within)))/uncertainty
    peak=int(np.argmax(strength))
    other=strength[abs(t-t[peak])>=28].max(initial=0.)
    return float(strength[peak]/(1+other))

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
        return [np.searchsorted(reference[:,j],v,side="left")/len(reference) for j,v in enumerate(signals(rows,begin,end))]
    cases=json.loads((out/'auditor_misses.json').read_text())['results']['spike']
    aliases={f'C{i:04d}':ch for i,ch in enumerate(sorted(histories),1)}
    replay=[]
    solo_hits=[]
    seed=0
    clean={k:score(rows) for k,rows in histories.items()}
    def evaluate(edited,truth):
        # The same score function runs on every presented history. Reuse an exact clean copy's score.
        scores={k:clean[k] if rows==histories[k] else score(rows) for k,rows in edited.items()}
        flags=sorted(scores,key=lambda k:(-max(scores[k]),k))[:10]
        nonlocal seed

        solo=sorted(scores,key=lambda k:(-scores[k][0],k))[:10]
        solo_hits.append(sum(truth.get(k)=='spike' for k in solo))
        for case in cases:
            if case['seed']!=seed:continue
            ch=aliases[case['creator']]
            assert truth[ch]=='spike'
            replay.append(dict(seed=seed,creator=case['creator'],caught=ch in flags))
        seed+=1
        found=Counter(truth[k] for k in flags if k in truth)
        return dict(total=sum(found.values()),**{k:found[k] for k in ('spike','deletion','swap')})

    draws=audit(histories,draws_count=100,evaluate=evaluate)
    rolling=json.loads(Path('reports/stage8/rolling_jump.json').read_bytes())['draws']
    assert draws==rolling and len(draws)==100
    historical=json.loads((out/'auditor.json').read_text())['results']['draws']
    for got,prior in zip(historical,ref['draws']):
        assert {k:got[k] for k in prior}==prior
    summary={k:{name:np.mean([getter(r)[name] for r in draws]) for name in ('total','spike','deletion','swap')} for k,getter in [('jump',lambda r:r),('auditor',lambda r:r['detectors'])]}
    diff=np.array([r['detectors']['total']-r['total'] for r in draws])
    weights=np.random.default_rng(42).integers(0,len(draws),(10000,len(draws)))
    def interval(values):
        return np.quantile(np.array(values)[weights].mean(1),[.025,.975]).tolist()
    ci={method:{name:interval([getter(r)[name] for r in draws]) for name in ('total','spike','deletion','swap')} for method,getter in [('jump',lambda r:r),('auditor',lambda r:r['detectors'])]}
    prior=json.loads((out/'auditor_original.json').read_text())['results']['draws']
    assert all(all(a[k]==b[k] for k in ('seed','total','spike','deletion','swap')) for a,b in zip(historical,prior)) and len(prior)==len(draws)==100
    assert len(replay)==10
    report('auditor_rolling.json',dict(original_spike_cases=replay,summary=summary,draws=draws,ci95=ci,paired_gain_ci=interval(diff),gain_over_original_ci=interval([a['detectors']['total']-b['detectors']['total'] for a,b in zip(draws,prior)]),clean_reference=len(reference)))
    print(summary)
    report('spike_only.json',dict(counts=solo_hits,mean=np.mean(solo_hits),ci=interval(solo_hits)))
if __name__=='__main__':run()

