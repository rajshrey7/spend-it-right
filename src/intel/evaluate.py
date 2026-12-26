"""PROVISIONAL forward comparisons. Creator bootstrap keeps paired rows together."""
from src.intel import *
from src.intel.fit import matrix
from src.intel.windows import correction,widen,mature
from collections import defaultdict
import csv

def ci_scores(ch,y,methods):
    _,key=np.unique(ch,return_inverse=True)
    n=int(key.max()+1)
    per=[np.bincount(key)]
    labels=[]
    for name,q in methods.items():
        for k,v in [('mae',abs(y-q[:,1])),('coverage',(q[:,0]<=y)&(q[:,2]>=y)),('width',q[:,2]-q[:,0]),('below',y<q[:,0]),('above',y>q[:,2])]:
            per.append(np.bincount(key,weights=v.astype(float)))
            labels.append((name,k))
    by_creator=np.array(per).T
    total=by_creator.sum(axis=0)
    rng=np.random.default_rng(settings['seed'])
    boot=rng.multinomial(n,np.ones(n)/n,size=settings['bootstrap'])@by_creator
    def measure(i,j=None):
        point=total[i]
        sample=boot[:,i]
        if j is not None:
            point-=total[j]
            sample=sample-boot[:,j]
        return [point/total[0],*np.quantile(sample/boot[:,0],[.025,.975])]
    result=dict(rows=len(y),creators=n)
    for i,(name,k) in enumerate(labels,1):
        result.setdefault(name,{})[k]=measure(i)
        if name!='zero' and k in ('mae','width','coverage'):
            result[name]['baseline_minus_'+k]=measure(1+labels.index(('zero',k)),i)
    return result

def baseline(interval,n):
    return np.tile([interval[0],0,interval[1]],(n,1))

def group_tails(dates,vol,y,q,edges):
    reports=[]
    for level,indices in [('week',(dates-start)//7),('volatility',np.searchsorted(edges,vol))]:
        for g in np.unique(indices):
            m=indices==g
            below=float(np.mean(y[m]<q[m,0]))
            above=float(np.mean(y[m]>q[m,2]))
            reports.append(dict(by=level,group=int(g),rows=int(sum(m)),below=below,above=above,coverage=1-below-above,width=float(np.mean(q[m,2]-q[m,0])),lopsided=abs(above-below)>settings['tail_gap']))
    return reports

def run():
    data=matrix()
    ids,d,n,y=data[:,:4].T
    val=np.flatnonzero((d>=start)&(d<=stop)&((n==3)|(n==10)))
    ref=(n==10)&(d<start)
    early_interval=np.quantile(y[ref&mature(d,start,True)],[.1,.9])
    interval=np.quantile(y[ref],[.1,.9])
    frozen=json.loads(Path('splits/v2/PROVISIONAL.json').read_text())
    assert np.allclose(interval,frozen['interval'])
    grid=json.loads((out/'grid.json').read_text())['results']
    a,b,c,s,e=map(day,settings['rehearsal'])
    summaries={}
    for name in ['caption','plan']:
        load=lambda k:np.load(tmp/f'{name}-{k}.npy')
        base=load(grid[name]['chosen'])
        early=np.sort(load(grid[name]['early']),axis=1)
        proxy=np.sort(np.load(tmp/f'proxy-{name}.npy'),axis=1)
        for size in (10,3):
            mask=n[val]==size
            t=d[val]
            cuts=np.quantile(data[ref&mature(d,start,True)&(n==10),9],[1/3,2/3])
            var=data[val,9]
            train=mask&(t<=end)
            diag=mask&(t>=s)&(t<=e)
            short_cal=mask&(t>=b)&(t<=c)
            final=mask&(t>=cal)&(t<=stop)
            assert not any(short_cal&diag) and c+lag<=s and not any(final&train)
            q=np.sort(base,axis=1)
            target=y[val]
            def compare(m,methods,ref_interval=interval):
                return ci_scores(ids[val[m]],target[m],dict(zero=baseline(ref_interval,int(m.sum())),**{k:v[m] for k,v in methods.items()}))
            methods=dict(raw=early)
            tails={}
            deltas={}
            for key,asym in [('symmetric',False),('separate',True)]:
                change=correction(target[short_cal],early[short_cal],asym)
                methods[key]=widen(early,change)
                deltas[key]=dict(rehearsal=change,production=correction(target[final],q[final],asym))
                tails[key]=group_tails(t[diag],var[diag],target[diag],methods[key][diag],cuts)
            proxy_mask=mask[t<=end]
            actual=val[train]
            regular=compare(train,dict(model=q))
            if size==10:
                assert np.isclose(regular['zero']['mae'][0],frozen['mae'])
                assert regular['rows']==frozen['posts']
            raw_tails=group_tails(t[train],var[train],target[train],q[train],cuts)
            decision='separate' if any(r['lopsided'] for r in raw_tails) else 'symmetric'
            cold=ci_scores(ids[actual],y[actual],dict(zero=baseline(interval,len(actual)),proxy=proxy[proxy_mask]))
            # Both the regular and creator-disjoint fits score exactly the same posts.
            if cold['rows']!=regular['rows'] or cold['zero']!=regular['zero']:
                raise ValueError('Cold-start benchmark rows differ from the tuning benchmark')
            result=dict(tuning=regular,honest=compare(diag,methods,early_interval),cold=cold,vol_cuts=cuts.tolist(),tuning_groups=raw_tails,rehearsal_groups=tails,interval_corrections=deltas,choice=decision,calibration_rows=int(sum(final)),rehearsal_reference=int(sum(short_cal)),crossings=int(sum((np.diff(base[train],axis=1)<0).any(axis=1))))
            summaries[name+str(size)]=result
            print(name,size,regular['model']['mae'],flush=True)
    if os.getenv('REPLAY_FROZEN')=='1':
        prior=json.loads((out/'evaluation.json').read_text())['results']
        for model,result in summaries.items():
            for metric in ('mae','coverage','width'):
                np.testing.assert_allclose(result['tuning']['model'][metric],prior[model]['tuning']['model'][metric],rtol=1e-9)
        Path('reports/stage8/recomputed_intel.json').write_text(json.dumps(summaries,default=lambda n:n.item()))
    else:save('evaluation.json',summaries)
if __name__=='__main__':run()
