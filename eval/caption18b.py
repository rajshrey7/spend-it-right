"""Paired proxy comparison and separate transfer stress checks without shared SVD."""
from eval.plan18b import ROOT, evaluate, np, sample, json, quantiles
from eval.intel18_base import OUT,verify
from eval.ensemble17 import lgb


def predict(x,y,tr,tu):
    q=quantiles(x,y,tr,tu,56)
    opts=dict(objective='regression_l1',num_leaves=40,min_data_in_leaf=160,
              learning_rate=.045,seed=42,deterministic=True,force_col_wise=True,
              feature_fraction=.78,num_threads=3,verbosity=-1)
    model=lgb.train(opts,lgb.Dataset(x[tr],label=y[tr]),210)
    q[:,1]=np.clip((q[:,1]+model.predict(x[tu],num_threads=3))/2,q[:,0],q[:,2])
    return q


def fresh(rows,masks,local,transfer,fold):
    train,tune,fit,check,proxy=masks
    creator=rows[:,0].astype(int)
    draws=np.random.default_rng(1818).permutation(1350)
    results=[]
    for f in range(3):
        # Both meta train and query are in f, so every donor is outside both.
        group=fold[creator]==f
        hold=draws[creator]%4==0
        tr=train & group & ~hold
        sub=group[tune] & ~proxy
        calibration=sub & ~hold[tune] & fit
        valid=sub & hold[tune]
        if np.intersect1d(creator[tr],creator[tune][valid]).size:
            raise ValueError('Fresh overlap')
        y=rows[tune,3]
        output=dict(fold=f,posts=int(valid.sum()),creators=len(np.unique(creator[tune][valid])))
        for name,x in [('local',local),('transfer',np.column_stack([local,transfer]))]:
            q=quantiles(x,rows[:,3],tr,tune,28)
            result=evaluate(y,q,calibration,check,valid,creator[tune],q)['proxy']
            output[name]=[result[k] for k in ('mae','coverage','width')]
        results.append(output)
        print(output,flush=True)
    return results


def run():
    rows,masks,_=sample()
    train,tune,fit,check,held=masks
    for name,h in [('base','3008392e75ca10267cad3603bcb63784f6899df8194656726ae492e58b40d93e'),
                   ('retrieval','a175d3661d005915c21fe18a9e622242d9223789b150a18c8241f7fe5172893f')]:
        verify(OUT/(name+'.npy'),h)
    base=np.load(OUT/'base.npy',mmap_mode='r')
    local=np.load(OUT/'retrieval.npy',mmap_mode='r')
    transfer=np.load(ROOT/'transfer.npy')
    q=predict(np.column_stack([base,local,transfer]),rows[:,3],train,tune)
    ref=np.load(OUT/'blend.npy')
    y=rows[tune,3]
    stats=evaluate(y,q,fit,check,held,rows[tune,0],ref)
    weak=held & (local[tune,10]<.25)
    stats['low_similarity']=[float(abs(p[weak]-y[weak]).mean()) for p in (np.zeros_like(y),ref[:,1],q[:,1])]
    print(stats,flush=True)
    np.save(ROOT/'caption.npy',q)
    stats['fresh']=fresh(rows,masks,np.column_stack([base[:,:34],local]),transfer,np.load(ROOT/'fold.npy'))
    (ROOT/'caption.json').write_text(json.dumps(stats,indent=2))


if __name__=='__main__':
    run()
