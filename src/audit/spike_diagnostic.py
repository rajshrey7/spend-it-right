from src.audit.auditor import *
from src.trend.data import *
import src.audit.auditor as auditor_module
def run_diagnostic():
    previous=auditor_module.local_lift
    auditor_module.local_lift=boxcar
    h,lo,hi=load_histories()
    early=hi-timedelta(days=365)
    reference=np.sort([signals(old,lo,early) for rows in h.values() if len(old:=[r for r in rows if r[0]<early])>=10],axis=0)
    def rank(rows):
        return [np.searchsorted(reference[:,j],v)/len(reference) for j,v in enumerate(signals(rows,lo,hi))]
    clean={ch:rank(rows) for ch,rows in h.items()}
    alias={ch:f'C{i:04d}' for i,ch in enumerate(sorted(h),1)}
    planted={}; samples=[]; pairs=[]; summary=[]; percentiles=[]
    def inspect(seed,ch,start,rows,edited):
        indices=[i for i,r in enumerate(rows) if start<=r[0]<start+timedelta(days=14)]
        assert len(indices)>=2 and all(b[2]==a[2]*(5 if i in indices else 1) for i,(a,b) in enumerate(zip(rows,edited)))
        planted[ch]=start
        if len(samples)<10:
            samples.append(dict(seed=seed,creator=alias[ch],start=str(start),offset=(start-rows[0][0]).days,span=(rows[-1][0]-rows[0][0]).days+1,posts=len(indices),views=[[rows[i][2],edited[i][2]] for i in indices]))
    def window(rows,start):
        days=np.array([r[0].toordinal() for r in rows]);v=np.log1p([r[2] for r in rows])
        scores=boxcar(days,v,True)
        t=max(scores,key=scores.get) if start is None else start.toordinal()
        a,b=np.searchsorted(days,[t,t+14])
        return dict(start=str(date.fromordinal(t)),score=scores.get(t,0),before=v[max(0,a-2):a].round(2).tolist(),inside=v[a:b].round(2).tolist(),after=v[b:b+2].round(2).tolist())
    def evaluate(rows,truth):
        seed=len(summary)
        scores={k:rank(r) if k in truth else clean[k] for k,r in rows.items()}
        def order(fn):return sorted(scores,key=lambda k:(-fn(scores[k]),k))
        combined=order(max); alone=order(lambda x:x[0])
        clean_pool=[k for k in alone if k not in truth]
        cutoff=max(scores[combined[9]])
        spikes=[k for k in truth if truth[k]=='spike']
        summary.append(dict(seed=seed,solo=len(set(spikes)&set(alone[:10])),combined=len(set(spikes)&set(combined[:10])),ties=sum(max(v)==cutoff for v in scores.values())>1,missed_tied=sum(k not in combined[:10] and max(scores[k])==cutoff for k in spikes),saturated=sum(max(v)==1 for v in scores.values())))
        for k in spikes:
            p=scores[k][0]
            percentiles.append(100*np.mean([(scores[ch][0]<p)+.5*(scores[ch][0]==p) for ch in clean_pool]))
            if len(pairs)<5 and k not in combined[:10]:
                for ch in clean_pool:
                    if scores[ch][0]<=p:break
                    other=window(rows[ch],None)
                    if len(other['inside'])<=10:
                        pairs.append(dict(seed=seed,miss=alias[k],plant=window(rows[k],planted[k]),winner=alias[ch],natural=other))
                        break
    audit(h,draws_count=100,evaluate=evaluate,observe_spike=inspect)
    auditor_module.local_lift=previous
    assert len(percentiles)==300
    report('spike_diagnostic.json',dict(samples=samples,pairs=pairs,draws=summary,median_percentile=np.median(percentiles),verified=len(percentiles)))
if __name__=='__main__':run_diagnostic()

