"""Build anonymous stress vectors from the verified development projection."""
import gzip
import json
from itertools import groupby
from pathlib import Path
from eval import planner17_inputs as p

def build():
    roster,_=p.development()
    history={}
    for ch,rows in groupby(p.stream(roster,['ch','d','id','views','title','tags','cat']),lambda r:r[0]):
        history[roster[ch]]=sorted((p.day(d),uid,v,t,a,c) for _,d,uid,v,t,a,c in rows if p.day(d)<p.DATES[-1])
    folds=p.fold_map(history)
    out={}
    for ds in p.pools:
        d=p.day(ds)
        cutoff=p.ZERO+p.timedelta(days=d-p.lag)
        past={k:p.visible(history[k],d) for k in p.pools[ds]}
        out[ds]={}
        for k,h in past.items():
            end=h[-1][0]
            spike=[(t,i,v*5 if (end-t).days<14 else v,*rest) for t,i,v,*rest in h]
            span=(end-h[0][0]).days
            deletion=[r for r in h if not span<=3*(r[0]-h[0][0]).days<2*span]
            donor=next(j for j in sorted(past) if j!=k and past[j][-1][5]!=h[-1][5])
            swap=h[:-5]+[(*a[:3],b[3],*a[4:]) for a,b in zip(h[-5:],past[donor][-5:])]
            out[ds][k]=[folds[k],donor,*[p.extract(x,p.LO,cutoff).tolist() for x in (h,spike,deletion,swap)]]
        print(ds,flush=True)
    Path('app/stress.json.gz').write_bytes(gzip.compress(json.dumps(out,allow_nan=False).encode(),mtime=0))

if __name__=='__main__':
    build()
