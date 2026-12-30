"""Fixed paired test of extra creator-local features. No deployment changes."""
import json
from eval.local19 import DEST, OUT, np, sample
from eval.intel18_base import verify
from eval.ensemble17 import paired_ci, lgb, widen, correction, quantiles
from eval.intel18 import gain_ci


def midpoint(x,y,tr,ev):
    pars = dict(objective='regression_l1', num_leaves=40, min_data_in_leaf=160,
                learning_rate=.045, seed=42, deterministic=True, force_col_wise=True,
                feature_fraction=.78, num_threads=3, verbosity=-1)
    model = lgb.train(pars,lgb.Dataset(x[tr],label=y[tr]),num_boost_round=210)
    return model.predict(x[ev],num_threads=3)


def blend(q,pred):
    out = q.copy()
    out[:,1] = np.clip((q[:,1]+pred)*.5,q[:,0],q[:,2])
    return out


def check_split(ids,tr,ev,cal,held):
    forbidden = np.unique(ids[ev][held])
    if np.isin(ids[tr],forbidden).any() or np.isin(ids[ev][cal],forbidden).any():
        raise ValueError('Creator leakage')


def score(q,candidate,y,ids,cal,check,mask):
    if (cal&check).any() or not np.array_equal(q[:,::2],candidate[:,::2]):
        raise ValueError('Invalid calibration or changed bounds')
    lo,mid,hi = widen(q,correction(y[cal],q[cal])).T
    old = abs(y[mask]-mid[mask])
    new = abs(y[mask]-candidate[mask,1])
    usual = abs(y[mask])
    july = mask&check
    return dict(posts=int(mask.sum()), creators=len(np.unique(ids[mask])),
                usual=usual.mean(),base=old.mean(),mae=new.mean(),lift=1-new.mean()/usual.mean(),
                lift_ci=gain_ci(new,usual,ids[mask]),delta_ci=paired_ci(old-new,ids[mask]),
                july_posts=int(july.sum()),coverage=((lo<=y)&(y<=hi))[july].mean(),
                width=(hi-lo)[july].mean(),july_mae=abs(y[july]-candidate[july,1]).mean())


def folds(held):
    eligible = sorted(set(range(1350))-held)
    for part in np.split(np.random.default_rng(1902).permutation(eligible),3):
        yield part[:270],part[270:315],part[315:]


def run():
    r,(train,tune,cal,check,proxy),held = sample()
    ids,y = r[:,0],r[:,3]
    check_split(ids,train,tune,cal,proxy)
    for name,digest in [('base','3008392e75ca10267cad3603bcb63784f6899df8194656726ae492e58b40d93e'),
                        ('retrieval','a175d3661d005915c21fe18a9e622242d9223789b150a18c8241f7fe5172893f'),
                        ('blend','35122b1aecb3ecdf1c06bc9be54a0e7acc2b38389e7ab8b1284b2e28e5af75b5')]:
        verify(OUT/(name+'.npy'),digest)
    local = np.load(DEST/'local.npy')
    ret = np.load(OUT/'retrieval.npy')
    x = np.column_stack([np.load(OUT/'base.npy'),ret,local])
    q = np.load(OUT/'blend.npy')
    candidate = blend(q,midpoint(x,y,train,tune))
    report = {}
    for key,mask in [('seen',~proxy),('proxy',proxy)]:
        report[key] = score(q,candidate,y[tune],ids[tune],cal,check,mask)
        print(key,report[key],flush=True)
    del x
    # Independent panels omit shared SVD and vocabulary. Fit, calibration
    # and evaluation creators are mutually exclusive even across panels.
    base = np.column_stack([r[:,5:28],ret]).astype('f4')
    for i,(fit,scale,valid) in enumerate(folds(held)):
        tr = train & np.isin(ids,fit)
        ev = tune & np.isin(ids,np.r_[scale,valid])
        mask = np.isin(ids[ev],valid)
        c = cal[ev[tune]] & ~mask
        check_split(ids,tr,ev,c,mask)
        q = quantiles(base,y,tr,ev,28)
        ref = blend(q,midpoint(base,y,tr,ev))
        new = blend(q,midpoint(np.column_stack([base,local]),y,tr,ev))
        key = 'fold'+str(i+1)
        report[key] = score(ref,new,y[ev],ids[ev],c,check[ev[tune]],mask)
        print(key,report[key],flush=True)
    (DEST/'scores.json').write_text(json.dumps(report,indent=2))


if __name__ == '__main__':
    run()
