from src.trend.data import *
from src.intel.fit import matrix
from src.intel import tmp,stop
from src.intel.features import clean
from itertools import groupby
from bisect import bisect_left,bisect_right
from statistics import median
import re,math

def run():
    forecasts={int(k):v for k,v in json.loads((work/'forecasts.json').read_text()).items()}
    patterns={d:re.compile(r'(?<!\w)('+ '|'.join(re.escape(t) for t in sorted(v,key=lambda t:(-len(t),t)))+r')(?!\w)',re.I) for d,v in forecasts.items() if v}
    data=matrix()
    features=np.zeros((len(data),2),dtype='f4')
    plans=json.loads((tmp/'dates.json').read_text()); joined={ds:{} for ds in plans}
    pos=0
    for ix,(ch,records) in enumerate(groupby(posts(['ch','d','id','title','tags','views']),lambda r:r[0])):
        rows=sorted([(day(d),k,clean(title),tags(raw),v) for _,d,k,title,raw,v in records])
        days=[r[0] for r in rows]
        def mix(history,lookup):
            values=[lookup[t] for row in history for t in sorted(row[3]) if t in lookup]
            return np.mean(values) if values else 0.
        for d,k,title,_,v in rows:
            j=bisect_right(days,d-lag)
            if d>stop or j<10:continue
            origin=d-(d-start)%7
            lookup=forecasts.get(origin,{})
            prior=bisect_left(days,d)
            usual=median(r[4] for r in rows[j-10:j])
            assert data[pos,0]==ix and data[pos,1]==d and abs(data[pos,3]-math.log((v+1)/(usual+1)))<1e-10
            matches=set(patterns[origin].findall(title)) if origin in patterns else set()
            caption=np.mean([lookup[t] for t in sorted(matches)]) if matches else 0.
            for _ in range(2):
                n=int(data[pos,2])
                history=rows[max(0,prior-10):prior] if n==10 else rows[j-n:j]
                features[pos]=[mix(history,lookup),caption]
                pos+=1
        # Stage 4 resolves equal publication dates in ascending ID order, newest first.
        newest=sorted(rows,key=lambda r:(-r[0],r[1]))
        for ds,pool in plans.items():
            if ch in pool:
                d=day(ds); earlier=[r for r in newest if r[0]<d][:10]
                joined[ds][ch]=mix(earlier,forecasts[d])
    assert pos==len(data) and all(set(joined[d])==set(plans[d]) for d in plans)
    np.save(work/'feature.npy',features);write(work/'plan_feature.json',joined)
    print('Joined',pos,flush=True)
if __name__=='__main__':run()
