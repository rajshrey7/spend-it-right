from src.intel import *
from src.intel.fit import matrix
from src.intel.windows import mature
import csv
from datetime import timedelta,date

def inspect():
    data=matrix()
    ids,d,n,y=data[:,:4].T
    ref=(d<start)&(n==10)
    train=mature(d,start,True)
    ok=(d>=start)&(d<=end)
    val=np.flatnonzero((d>=start)&(d<=stop)&np.isin(n,[3,10]))
    m=(d>=cal)&(d<=stop)&(n==10)
    results={}
    results['masks']=dict(first_day=str(np.datetime64('2019-01-01')+np.timedelta64(int(min(d)),'D')),last_mature=int(max(d[train])),train_rows=int(train.sum()),train_creators=len(set(ids[train])),reference=int(sum(ref)),tuning=int(sum(ok&(n==10))),calibration=int(m.sum()),cal_creators=len(set(ids[m])),last_calibration=int(max(d[m])))
    assert not set(ids[(n==10)&ok])-set(ids) and max(d)==stop and np.all(n[::2]==10)
    assert np.array_equal(data[::2,:2],data[1::2,:2]) and np.array_equal(data[::2,3],data[1::2,3])
    assert not any(np.isfinite(data[n==3,8]))
    assert max(d[train])+lag<start
    assert not any(np.isinf(data[:,5:]).any(axis=1))
    actual=json.loads((tmp/'dates.json').read_text())
    reference=json.loads(Path('outputs/eligibility.json').read_text())
    for ds,h in actual.items():
        assert len(h)==reference['eligible'][ds]
    groups=[]
    for name in ('caption','plan'):
        ref_model=np.load(tmp/f'proxy-{name}.npy')
        use=val[d[val]<=end]
        def paired_mae(y,x1,x2,ch):
            _,ix=np.unique(ch,return_inverse=True)
            groups=np.bincount(ix)
            delta=np.bincount(ix,weights=abs(y-x2)-abs(y-x1))
            weights=np.random.default_rng(settings['seed']).multinomial(len(groups),np.ones(len(groups))/len(groups),size=settings['bootstrap'])
            return [float(delta.sum()/groups.sum()),*map(float,np.quantile((weights@delta)/(weights@groups),[.025,.975]))]
        mask=n[use]==10
        pred=np.sort(ref_model,axis=1)[:,1]
        results[name]=dict(proxy_short_minus_full=paired_mae(y[use[mask]],pred[mask],pred[~mask],ids[use[mask]]))
    save('evidence.json',results)
    print(results)
if __name__=='__main__':inspect()
