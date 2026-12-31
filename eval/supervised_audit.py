import os
"""Stage 17D. Development-only synthetic audit with creator-disjoint donors."""
from collections import Counter
from datetime import timedelta
from random import Random
from pathlib import Path
import json

from src.audit.auditor import load_histories, signals, cosine, vector, words, np, dates
from src.intel.fit import lgb
from eval.baselines.baselines import audit

KINDS = ("clean", "spike", "deletion", "swap")


def split(histories):
    keys = sorted(histories)
    Random(42).shuffle(keys)
    n = 2*len(keys)//3
    return tuple({k: histories[k] for k in group} for group in (keys[:n], keys[n:]))


def burst(d, y):
    # A real shift raises several posts together and ends at a detectable edge.
    # Include windows that begin on a day with no uploads.
    t = np.unique(np.r_[d, d-13])
    t = t[(t >= d[0]) & (t <= d[-1]-13)]
    a,b,c,e = [d.searchsorted(t+k) for k in (-56,0,14,70)]
    ok = (c-b >= 2) & (b-a+e-c >= 4)
    if not ok.any():
        return [0.]*9
    a,b,c,e,t = (v[ok] for v in (a,b,c,e,t))
    n = c-b
    acc = np.r_[0.,y.cumsum()]
    def avg(i,j):
        return (acc[j]-acc[i])/np.maximum(1,j-i)
    inside = avg(b,c)
    base = np.maximum(np.where(b>a,avg(a,b),-np.inf), np.where(e>c,avg(c,e),-np.inf))
    sigma = max(.18, np.median(np.abs(np.diff(y))))
    # A lower quartile resists isolated large values. Sample at most 15 positions.
    index = b[:,None]+np.rint((n-1)[:,None]*np.linspace(0,1,15)).astype(int)
    low = np.partition(y[index],3,axis=1)[:,3]
    lift = inside-base
    score = (.5*lift+.5*(low-base))*np.sqrt(n)/sigma
    i = score.argmax()
    rival = score[abs(t-t[i])>=28].max(initial=0.)
    before = avg(np.maximum(0,b-3),b)
    after = avg(c,np.minimum(len(y),c+3))
    edge = np.minimum(np.where(b>0,y[b]-before,np.inf),
                      np.where(c<len(y),y[c-1]-after,np.inf))
    return [sigma,score[i],score[i]-rival,lift[i],low[i]-base[i],n[i],
            edge[i],np.max(np.minimum(edge,lift)/sigma),np.max((low-base)*np.sqrt(n)/sigma)]


def series_signal(rows,d,y):
    # Leave the entire candidate fortnight out of its predicted level.
    # This is retrospective anomaly detection, using only the presented history.
    from scipy.sparse import csr_matrix
    vocab = {}
    col, ptr = [],[0]
    for row in rows:
        col.extend(vocab.setdefault(w,len(vocab)) for w in sorted(set(words(row[3]))) if len(w)>2)
        ptr.append(len(col))
    matrix = csr_matrix((np.ones(len(col)),col,ptr), shape=(len(d),len(vocab)))
    inv = 1/np.sqrt(np.maximum(1,np.diff(ptr)))
    starts = np.unique(np.r_[d,d-13])
    starts = starts[(starts>=d[0]) & (starts<=d[-1]-13)]
    b,c = d.searchsorted(starts),d.searchsorted(starts+14)
    ok = (c-b>=2)&(c-b<len(d)-2)
    b,c = b[ok],c[ok]
    if not len(b):
        return np.zeros(6)
    # Compare each upload with the nearest 32 on either side. Limit memory
    # by computing sparse token overlaps only for these neighbours.
    offsets = np.r_[-32:0,1:33]
    j = np.arange(len(d))[:,None]+offsets
    valid = (j>=0)&(j<len(d))
    j = np.clip(j,0,len(d)-1)
    pairs = matrix[np.repeat(np.arange(len(d)),64)].multiply(matrix[j.ravel()])
    sim = np.asarray(pairs.sum(1)).reshape(j.shape)*inv[:,None]*inv[j]
    weight = valid*(.02+sim**3)/(1+np.abs(d[:,None]-d[j])/42)
    # Exclude all neighbouring posts within 14 days to prevent spillover.
    weight *= np.abs(d[:,None]-d[j])>=14
    den = weight.sum(1)
    residual = y-(weight*y[j]).sum(1)/np.maximum(den,1e-8)
    residual[den==0]=0
    scale = max(.18,np.median(abs(residual))*1.48)
    z = np.clip(residual/scale,-4,4)
    n = c-b
    acc = np.r_[0.,z.cumsum()]
    score = (acc[c]-acc[b])/np.sqrt(n)
    i = np.argmax(score)
    competing = score[(c<=b[i])|(b>=c[i])].max(initial=0.)
    return [score[i],score[i]-competing,scale,n[i],np.min(z[b[i]:c[i]]),
            (residual[b[i]:c[i]]).mean()]


def features(rows, lo, hi, *, with_series=True):
    if not rows or rows[0][0]<lo or rows[-1][0]>=hi or (os.getenv("FINAL")!="1" and hi>dates[-1]):
        raise ValueError("Outside development history")
    d = np.array([r[0].toordinal() for r in rows])
    if np.any(np.diff(d)<0):
        raise ValueError("History order")
    y = np.log1p([r[2] for r in rows])
    gaps = np.diff(np.unique(d))
    gap,second = sorted([0,0,*gaps])[-2:][::-1]
    span = d[-1]-d[0]+1
    cadence = max(1.,np.median(gaps) if len(gaps) else 1.)
    # Compare the tail to both recent and longer-term creator vocabulary.
    old, tail = rows[:-5], rows[-5:]
    profile, latest = vector(old), vector(tail)
    similarity = [cosine(vector(old[-k:]),latest) for k in (5,20,100)]
    novelty = sum(v for k,v in latest.items() if k not in profile)/max(1,sum(latest.values()))
    category = Counter(r[5] for r in old)
    fit = sum(category[r[5]] for r in tail)/max(1,len(old)*len(tail))
    level = np.median(y[-35:-5]) if old else np.median(y)
    return np.asarray([*signals(rows,lo,hi),len(d),span,cadence,gap/span,gap/cadence,
                       gap/(second+1),second/span,d[0]-lo.toordinal(),hi.toordinal()-d[-1],
                       *similarity,cosine(profile,latest),novelty,fit,
                       abs(np.median(y[-5:])-level),np.std(y[-5:]),*burst(d,y),
                       *(series_signal(rows,d,y) if with_series else [])],float)


def augment(rows, kind, donor, rng):
    first,last = rows[0][0],rows[-1][0]
    if kind == "swap":
        return rows[:-5]+[(r[0],*s[1:]) for r,s in zip(rows[-5:], donor[-5:])]
    if kind not in ("spike","deletion"):
        raise ValueError(kind)
    span = (last-first).days+1
    width = 14 if kind=="spike" else span//3
    if not 0<width<=span:
        return None
    days = np.array([(r[0]-first).days for r in rows])
    starts = np.arange(span-width+1)
    counts = days.searchsorted(starts+width)-days.searchsorted(starts)
    valid = starts[counts>=2] if kind=="spike" else starts[(counts>0)&(counts<=len(rows)-2)]
    if not len(valid):
        return None
    start = rng.choice(valid)
    mask = (days>=start)&(days<start+width)
    if kind=="deletion":
        return [r for r,m in zip(rows,mask) if not m]
    return [(r[0],r[1],r[2]*5,*r[3:]) if m else r for r,m in zip(rows,mask)]


def fit(train, lo, hi, *, extract=features, samples=False):
    rng = Random(42)
    labels = {k:Counter(r[5] for r in rows).most_common(1)[0][0] for k,rows in train.items()}
    x,y = [],[]
    for k,rows in train.items():
        x.append(extract(rows,lo,hi))
        y.append(0)
        donors = [p for p in train if labels[p]!=labels[k] and len(train[p])>=5]
        for code,repeats in enumerate((0,4,2,2)):
            for _ in range(repeats):
                edited = augment(rows,KINDS[code],train[rng.choice(donors)],rng)
                if edited:
                    x.append(extract(edited,lo,hi))
                    y.append(code)
    # Match the 40:3:3:4 prior despite oversampling different burst locations.
    x = np.asarray(x)
    if samples:
        return x,np.asarray(y)
    return train_models(x,y,(("supervised",-6),("series",None)))


def train_models(x,y,widths):
    weights = np.array([40,3,3,4])/np.bincount(y)
    print("Training examples",np.bincount(y),flush=True)
    opts = dict(objective="multiclass",num_class=4,num_leaves=12,
                          min_data_in_leaf=35,learning_rate=.045,lambda_l2=2.,
                          seed=42,num_threads=2,deterministic=True,force_col_wise=True,
                verbosity=-1)
    return {name:lgb.train(opts,lgb.Dataset(x[:,:width],label=y,weight=weights[y]*len(y)/50),
                           num_boost_round=120)
            for name,width in widths}


def counts(keys,scores,truth):
    flags = sorted(keys,key=lambda k:(-scores[k],k))[:10]
    found = Counter(truth.get(k) for k in flags)
    hits = [found[k] for k in KINDS[1:]]
    return hits+[sum(hits)]


def run():
    histories,lo,hi = load_histories()
    train,valid = split(histories)
    if len(train)!=900 or len(valid)!=450 or train.keys() & valid.keys():
        raise ValueError("Cohort mismatch")
    model = fit(train,lo,hi)
    early = hi-timedelta(days=365)
    ref = np.sort([signals(h,lo,early) for rows in histories.values()
                   if len(h:=[r for r in rows if r[0]<early])>=10],axis=0)
    cache = {k:features(rows,lo,hi) for k,rows in valid.items()}
    def evaluate(edited,truth):
        # No type, injection position, ID or original-vs-edited delta reaches the model.
        keys = sorted(edited)
        x = np.array([cache[k] if edited[k]==valid[k] else features(edited[k],lo,hi) for k in keys])
        results = {}
        for name,clf in model.items():
            p = 1-clf.predict(x[:,:clf.num_feature()],num_threads=1)[:,0]
            results[name] = counts(keys,dict(zip(keys,p)),truth)
        prior = np.max([ref[:,i].searchsorted(x[:,i]) for i in range(3)],axis=0)
        return dict(**results,
                    reference=counts(keys,dict(zip(keys,prior)),truth))
    draws = audit(valid,draws_count=100,evaluate=evaluate)
    scores = {k:np.array([d["detectors"][k] for d in draws]) for k in ("reference","supervised","series")}
    scores["jump"] = np.array([[d[k] for k in (*KINDS[1:],"total")] for d in draws])
    index = np.random.default_rng(42).integers(100,size=(10000,100))
    for k in ("reference","jump"):
        scores["gain_vs_"+k] = scores["supervised"]-scores[k]
    scores["series_vs_supervised"] = scores["series"]-scores["supervised"]
    summary = {}
    for k,v in scores.items():
        summary[k] = dict(mean=v.mean(0).tolist(),ci=np.quantile(v[index].mean(1),[.025,.975],axis=0).tolist())
        print(k,summary[k],flush=True)
    Path("work/research17").mkdir(exist_ok=True)
    Path("work/research17/audit.json").write_text(json.dumps(summary,indent=2))


if __name__=="__main__":
    run()
