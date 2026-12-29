"""Development-only 14-day Laplace scan and calibrated specialist comparison."""
from random import Random
import json
import sys

from eval.auditor_v2 import (WORK, partition, extract as v2_features, calibrator,
                             expit, logit, minimize)
from eval.supervised_audit import np, fit, train_models, load_histories, lgb
from eval.audit_metrics17 import evaluate, summarize

SHIFT = np.log(5.)
WIDTH = 12


def quantile(sorted_values, counts, q=.5):
    # Rows are padded on the right. Match linear interpolation at even counts.
    idx = np.maximum(counts-1,0)*q
    i = idx.astype(int)
    r = np.arange(len(i))
    return (1-idx+i)*sorted_values[r,i]+(idx-i)*sorted_values[r,np.ceil(idx).astype(int)]


def laplace(d, y, flank):
    """All fully contained windows [t,t+14), including empty start days."""
    t = np.arange(d[0],d[-1]-12)
    a,b = d.searchsorted(t),d.searchsorted(t+14)
    keep = (b-a>=2)&(b-a<len(y))
    if not keep.any():
        return np.zeros(WIDTH)
    t,a,b = t[keep],a[keep],b[keep]
    # Identical post ranges share all statistics. Keep every calendar start
    # when checking the strongest disjoint competitor.
    first = np.r_[True,(a[1:]!=a[:-1])|(b[1:]!=b[:-1])]
    inv = first.cumsum()-1
    a,b = a[first],b[first]
    n = b-a
    left = a[:,None]+np.arange(-flank,0)
    right = b[:,None]+np.arange(flank)
    pre = np.where(left>=0,y[left.clip(0)],np.inf)
    post = np.where(right<len(y),y[right.clip(max=len(y)-1)],np.inf)
    side = np.sort(np.column_stack([pre,post]),axis=1)
    counts = np.isfinite(side).sum(1)
    center = quantile(side,counts)
    mad = quantile(np.sort(abs(side-center[:,None]),axis=1),counts)
    iqr = quantile(side,counts,.75)-quantile(side,counts,.25)
    # Both estimate the Laplace scale. Floor protects near-constant flanks.
    scale = np.maximum(.2,(mad+iqr/2)/(2*np.log(2)))
    def level(vals):
        m = np.isfinite(vals).sum(1)
        vals[m==0] = -1
        return quantile(np.sort(vals,axis=1),m)
    edge = np.maximum(level(pre),level(post))
    # Ragged exact sums, without subsampling high-volume creators.
    offsets = np.r_[0,n.cumsum()[:-1]]
    j = np.repeat(a-offsets,n)+np.arange(n.sum())
    delta = y[j]-np.repeat(center,n)
    raw = np.add.reduceat(abs(delta)-abs(delta-SHIFT),offsets)
    llr = raw/scale
    low = np.minimum.reduceat(delta,offsets)/scale
    elevated = np.add.reduceat(delta>.8*SHIFT,offsets)/np.sqrt(n)
    ordered = delta[np.lexsort((delta,np.repeat(np.arange(len(n)),n)))]
    med = (ordered[offsets+(n-1)//2]+ordered[offsets+n//2])/2
    symmetric = (med+center-edge)/scale
    values = llr[inv]
    best = values.argmax()
    i = inv[best]
    rivals = values[np.abs(t-t[best])>=14]
    rival = rivals.max() if len(rivals) else 0.
    return np.array([llr[i],raw.max(),(raw/n).max(),(llr/n).max(),low.max(),
                     (med/scale).max(),elevated.max(),symmetric.max(),llr[i]-rival,
                     llr[i]/(1+max(0.,rival)),np.log1p(n[i]),float(len(rivals)>0)])


def extract(rows,lo,hi):
    base = v2_features(rows,lo,hi)
    d = np.array([r[0].toordinal() for r in rows])
    y = np.log1p([r[2] for r in rows])
    return np.r_[base,laplace(d,y,6),laplace(d,y,10)]


def groups(histories,fresh):
    train,cal,valid = partition(histories)
    if fresh:
        check = set(Random(1703).sample(sorted(train),len(train)//4))
        valid = {k:train.pop(k) for k in sorted(check)}
    if train.keys()&cal.keys() or train.keys()&valid.keys() or valid.keys()&cal.keys():
        raise ValueError("Creator leakage")
    # Independently draw calibration and stacking examples, including donors.
    meta = set(Random(1704).sample(sorted(cal),len(cal)//2))
    return train,cal,{k:v for k,v in cal.items() if k not in meta}, {k:cal[k] for k in sorted(meta)},valid


def weights(y):
    return (np.array([.80,.06,.06,.08])/np.bincount(y))[y]


def odds(p):
    return logit(np.clip(p,1e-10,1-1e-10))


def logistic(z,y,target):
    w = weights(y)
    def loss(ab):
        v = z@ab[:-1]+ab[-1]
        return w@(np.logaddexp(0,v)-target*v)+.0001*(ab[:-1]@ab[:-1])
    result = minimize(loss,np.r_[np.ones(z.shape[1]),0.],
                      bounds=[(0.,8.)]*z.shape[1]+[(-20.,20.)])
    if not result.success:
        raise ValueError("Calibration failed")
    return lambda x: expit(x@result.x[:-1]+result.x[-1])


def noisy_or(p):
    return 1-np.prod(1-p,axis=1)


def columns(x,feature):
    base = x.shape[1]-2*WIDTH
    return {"base":x[:,:base],"six":x[:,:base+WIDTH],
            "ten":np.c_[x[:,:base],x[:,base+WIDTH:]],"both":x}[feature]


def build(x,y,cal,stack):
    cx,cy = cal
    sx,sy = stack
    def specialist(code,feature):
        train = lgb.Dataset(columns(x,feature),label=(y==code).astype(int),weight=weights(y)*len(y))
        opts = dict(objective="binary",num_leaves=12,min_data_in_leaf=35,
                    learning_rate=.045,lambda_l2=2.,seed=42,num_threads=2,
                    deterministic=True,force_col_wise=True,verbosity=-1)
        model = lgb.train(opts,train,num_boost_round=120)
        def score(z):
            return odds(model.predict(columns(z,feature),num_threads=1))[:,None]
        scale = logistic(score(cx),cy,cy==code)
        return lambda z: scale(score(z))
    delete,swap = specialist(2,"base"),specialist(3,"base")
    spikes = {name:specialist(1,name) for name in ("six","ten","both")}
    stack_scores = np.column_stack([spikes["both"](sx),delete(sx),swap(sx)])
    meta = logistic(odds(stack_scores),sy,sy>0)
    def predict(z):
        other = [delete(z),swap(z)]
        result = {}
        for name,fn in spikes.items():
            p = np.column_stack([fn(z),*other])
            result[name] = noisy_or(p)
            if name=="both":
                result["meta"] = meta(odds(p))
        return result
    return predict


def run(fresh):
    histories,lo,hi = load_histories()
    train,cal,scale,stack,valid = groups(histories,fresh)
    name = "fresh" if fresh else "matched"
    if [len(g) for g in (train,scale,stack,valid)]!=[540 if fresh else 720,90,90,180 if fresh else 450]:
        raise ValueError("Unexpected development roster")
    print(name,"training",len(train),flush=True)
    x,y = fit(train,lo,hi,extract=extract,samples=True)
    print(name,"calibrating",flush=True)
    base = train_models(columns(x,"base"),y,[("v2",None)])["v2"]
    cx,cy = fit(cal,lo,hi,extract=v2_features,samples=True)
    def original(z):
        return 1-base.predict(z[:,:base.num_feature()],num_threads=1)[:,0]
    a,b = calibrator(original(cx),cy)
    fn = build(x,y,fit(scale,lo,hi,extract=extract,samples=True),
               fit(stack,lo,hi,extract=extract,samples=True))
    def predict(z):
        return dict(v2=expit(a*odds(original(z))+b),**fn(z))
    print(name,"evaluating",flush=True)
    scores = evaluate(valid,lo,hi,extract,predict,multi=True)
    if not fresh:
        np.testing.assert_allclose(scores["v2"][:,:4].mean(0),[.69,2.91,3.97,7.57])
    for k in ("both","meta","six","ten"):
        scores[k+"_delta"] = scores[k]-scores["v2"]
    report = {k:summarize(v) for k,v in scores.items()}
    for key,r in report.items():
        print(key,np.round(r["mean"],6),np.array(r["ci"])[:,3])
    WORK.mkdir(exist_ok=True,parents=True)
    (WORK/("v3_"+name+".json")).write_text(json.dumps(report,indent=2))


if __name__=="__main__":
    if sys.argv[1:] not in ([],["--fresh"]):
        raise SystemExit("Only --fresh or no arguments allowed")
    run(bool(sys.argv[1:]))
