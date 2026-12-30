"""Fixed Stage 18A comparison. Proxy outcomes never enter model choice."""
import json
from eval.intel18_base import sample, OUT, np, quantiles
from eval.ensemble17 import lgb, correction, widen, paired_ci


def fit_models(x, y, train, tune):
    q = quantiles(x,y,train,tune,56)
    np.save(OUT/'q.npy',q)
    print('Quantiles complete',flush=True)
    opts = dict(objective='regression_l1', num_leaves=40, min_data_in_leaf=160,
                learning_rate=.045, seed=42, deterministic=True, force_col_wise=True,
                feature_fraction=.78, num_threads=3, verbosity=-1)
    model = lgb.train(opts,lgb.Dataset(x[train],label=y[train]),num_boost_round=210)
    l1 = model.predict(x[tune],num_threads=3)
    # Fixed blend, preserving predicted tails and preventing quantile crossing.
    blend = q.copy()
    blend[:,1] = np.clip((q[:,1]+l1)/2,q[:,0],q[:,2])
    np.save(OUT/'blend.npy',blend)


def gain_ci(err,baseline,creator):
    _,index = np.unique(creator,return_inverse=True)
    draws = np.random.default_rng(42).integers(index.max()+1,size=(1000,index.max()+1))
    def totals(values):
        return np.bincount(index,weights=values)[draws].sum(1)
    return np.quantile(1-totals(err)/totals(baseline),[.025,.975]).tolist()


def score():
    rows,(_,tune,fit,check,held),_ = sample()
    y,creator = rows[tune,3],rows[tune,0]
    if (fit & (held|check)).any():
        raise ValueError('Calibration overlap')
    ref = np.load(OUT/'reference.npy')
    results = {}
    for name in ('reference','q','blend'):
        q = np.load(OUT/(name+'.npy'))
        if q.shape!=(len(y),3) or not np.isfinite(q).all() or (np.diff(q,axis=1)<0).any():
            raise ValueError('Invalid quantiles')
        lo,mid,hi = widen(q, correction(y[fit],q[fit])).T
        for label,p in [('seen',~held),('proxy',held)]:
            part = p & check
            err = abs(mid[p]-y[p])
            base = abs(y[p])
            gain = abs(y[p]-ref[p,1])-err
            stats = dict(posts=int(p.sum()),creators=len(np.unique(creator[p])),usual=base.mean(),
                         mae=err.mean(), improvement=1-err.mean()/base.mean(),
                         relative_ci=gain_ci(err,base,creator[p]),gain=gain.mean(),
                         gain_ci=paired_ci(gain,creator[p]), july_posts=int(part.sum()),
                         july_mae=abs(mid[part]-y[part]).mean(),
                         coverage=((lo<=y)&(y<=hi))[part].mean(),width=(hi-lo)[part].mean())
            results[name+'_'+label] = stats
    print(json.dumps(results,indent=2))
    (OUT/'scores.json').write_text(json.dumps(results,indent=2))


if __name__=='__main__':
    rows,(train,tune,*_),_ = sample()
    x = np.column_stack([np.load(OUT/(f+'.npy'),mmap_mode='r') for f in ('base','retrieval')])
    fit_models(x,rows[:,3],train,tune)
    score()

def similarity_diagnostic():
    """Descriptive only. A missing match is not a reason to drop a post."""
    rows,(_,tune,_,_,held),_ = sample()
    y = rows[tune,3]
    similarity = np.load(OUT/'retrieval.npy',mmap_mode='r')[tune,10]
    err = abs(np.load(OUT/'blend.npy')[:,1]-y)
    for label,part in [('seen',~held),('proxy',held)]:
        for lower,upper in [(0,.25),(.25,.5),(.5,1.01)]:
            keep = part & (similarity>=lower) & (similarity<upper)
            if keep.any():
                print(label,lower,keep.sum(),abs(y[keep]).mean(),err[keep].mean(),
                      1-err[keep].sum()/abs(y[keep]).sum())
