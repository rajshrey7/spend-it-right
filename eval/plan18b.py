"""History-only rolling signals and independent interval rehearsal."""
from eval.semantic18b import ROOT, documents, day, development, np, sample, end
from eval.intel18_base import folder, locked_rows, quantiles
from eval.retrieval18 import tokens
from eval.ensemble17 import correction, widen, paired_ci
import json


def past(posts,dates,planning=False):
    days=np.array([r[0] for r in posts])
    if np.any(np.diff(days)<0) or max(dates)>day('2019-07-28'):
        raise ValueError('Invalid history')
    b=days.searchsorted(dates-7,side='left' if planning else 'right')
    if min(b)<10:
        raise ValueError('Too few mature posts')
    z=np.log1p([r[2] for r in posts])
    fields=[]
    for col in (3,4):
        words=[tokens(r[col] or '') for r in posts]
        fields.append(np.array([0.]+[len(a&c)/max(1,len(a|c)) for a,c in zip(words,words[1:])]))
    cols=[]
    for n in (5,20,60):
        j=b[:,None]-np.arange(1,n+1)
        ok=j>=0
        j=j.clip(min=0)
        count=ok.sum(1)
        def avg(x):
            return (x*ok).sum(1)/count
        v=z[j]
        t=days[j]
        center=avg(v)
        dt=t-avg(t)[:,None]
        slope=avg(dt*v)/(1+avg(dt**2))
        cols.extend([center,np.sqrt(avg((v-center[:,None])**2)),slope,
                     (t[:,0]-t[:,-1])/(count-1),*[avg(f[j]) for f in fields]])
    return np.column_stack(cols+[cols[0]-cols[12],cols[3]-cols[15],cols[1]-cols[13]]).astype('f4')


def build():
    rows=locked_rows()
    pieces=[]
    for i,posts in documents(development()[0],day('2019-07-28')):
        a,b=rows[:,0].searchsorted([i,i+1])
        if b>a:
            ds=np.array([p[0] for p in posts])
            np.testing.assert_array_equal(ds[ds>=ds[9]+7],rows[a:b,1])
            pieces.append(past(posts,ds[ds>=ds[9]+7]))
    np.save(ROOT/'past.npy',np.vstack(pieces))


def design():
    rows=locked_rows()
    return rows,np.column_stack([rows[:,5:21],np.load(folder/'history.npy'),np.load(ROOT/'past.npy')])


def evaluate(y,q,fit,check,held,creators,ref):
    if np.any(fit & (check|held)):
        raise ValueError('Invalid rehearsal')
    lo,mid,hi=widen(q,correction(y[fit],q[fit])).T
    result={}
    for name,p in [('seen',~held),('proxy',held)]:
        z=p&check
        gain=abs(y[p]-ref[p,1])-abs(y[p]-mid[p])
        result[name]=dict(mae=abs(y[p]-mid[p]).mean(),ci=paired_ci(gain,creators[p]),
                          coverage=((lo<=y)&(y<=hi))[z].mean(),width=(hi-lo)[z].mean())
    return result


def run():
    rows,(tr,tu,fit,check,held),excluded=sample()
    full,x=design()
    early=full[:,1]<=end
    cal=(~early)&(~np.isin(full[:,0],list(excluded)))
    train=np.zeros(len(full),bool)
    train[early]=tr
    tune=np.zeros(len(full),bool)
    tune[early]=tu
    out={}
    for name,features in [('9A',x[:,:27]),('18B',x)]:
        pred=quantiles(features,full[:,3],train,tune|cal,28)
        q=pred[tune[tune|cal]]
        if name=='9A':
            ref=q
        out[name]=evaluate(rows[tu,3],q,fit,check,held,rows[tu,0],ref)
        out[name]['july_correction']=correction(full[cal,3],pred[cal[tune|cal]])
        out[name]['cal_n']=int(cal.sum())
        print(name,out[name],flush=True)
    (ROOT/'plan.json').write_text(json.dumps(out,indent=2))


if __name__=='__main__':
    build()
    run()
