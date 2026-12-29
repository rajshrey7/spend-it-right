"""Development-only Auditor ablations. No serving or release imports."""
from collections import Counter
from functools import lru_cache
import json
from random import Random

from eval.audit_metrics17 import baseline, evaluate, summarize
from eval.supervised_audit import Path, np, split, load_histories, fit, train_models, words
from scipy.optimize import minimize
from scipy.special import expit, logit

WORK = Path("work/research17")


def partition(histories):
    train, valid = split(histories)
    keep = set(Random(43).sample(sorted(train),len(train)//5))
    return ({k:v for k,v in train.items() if k not in keep},
            {k:v for k,v in train.items() if k in keep},valid)


def peaks(d, v):
    # Scale by the creator's own typical positive result before taking logs.
    positive = v[v>0]
    y = np.log(np.maximum(v/(np.median(positive) if len(positive) else 1.), .001))
    t = np.arange(d[0],d[-1]-12)
    a,b,c,e = (d.searchsorted(t+k) for k in (-28,0,14,42))
    ok = (c-b>=2)&(b-a+e-c>=4)
    if not ok.any():
        return np.zeros(12)
    a,b,c,e,t = (z[ok] for z in (a,b,c,e,t))
    acc = np.r_[0.,y.cumsum()]
    high = np.r_[0,(y>np.quantile(y,.9)).cumsum()]
    n = c-b
    frac = (high[c]-high[b])/n
    def avg(i,j):
        return (acc[j]-acc[i])/np.maximum(1,j-i)
    flank = np.maximum(np.where(b>a,avg(a,b),-np.inf),np.where(e>c,avg(c,e),-np.inf))
    lift = avg(b,c)-flank
    # Exact second order statistic and minimum. Avoid materializing a dense
    # days-by-posts matrix for channels with exceptionally busy weeks.
    pairs, inv = np.unique(b*(len(y)+1)+c,return_inverse=True)
    second, floor = [],[]
    for pair in pairs:
        i,j = divmod(pair,len(y)+1)
        z = np.partition(y[i:j],-2)
        second.append(z[-2])
        floor.append(z.min())
    second = np.asarray(second)[inv]-flank
    floor = np.asarray(floor)[inv]-flank
    sigma = max(.2,np.median(abs(np.diff(y))))
    sustained = np.minimum(lift,second)*np.sqrt(n)/sigma
    i = sustained.argmax()
    other = sustained[abs(t-t[i])>=28].max(initial=0.)
    return np.array([lift.max(),frac.max(),second.max(),floor.max(),sustained[i],
                     sustained[i]-other,frac[i],floor[i],n[i],second[i],
                     (frac*np.sqrt(n)).max(),(floor*np.sqrt(n)/sigma).max()])


def gaps(d):
    dif = np.diff(np.unique(d))
    if not len(dif):
        return np.zeros(6)
    i = dif.argmax()
    left,right = dif[max(0,i-12):i],dif[i+1:i+13]
    typical = np.median(np.r_[left,right]) if len(left)+len(right) else dif[i]
    pre = np.median(left) if len(left) else typical
    post = np.median(right) if len(right) else typical
    return [dif[i]/typical,dif[i]/(d[-1]-d[0]+1),dif[i]/pre,dif[i]/post,
            np.log(pre/post),dif[i]/max(pre,post)]


@lru_cache(maxsize=40000)
def trigrams(title):
    text = " ".join(words(title))
    return tuple(text[i:i+3] for i in range(len(text)-2))


def lexical(rows):
    # Smoothed IDF fitted independently within each creator's earlier titles.
    prior = [words(r[3]) for r in rows[:-5]]
    tail = [words(r[3]) for r in rows[-5:]]
    df = Counter(w for doc in prior for w in set(doc))
    profile = Counter(w for doc in prior for w in doc)
    def weighted(doc):
        return {w:n*(1+np.log((len(prior)+1)/(df[w]+1))) for w,n in doc.items()}
    def norm(x):
        return sum(v*v for v in x.values())**.5
    def similarity(a,b,bnorm):
        return sum(v*b.get(w,0) for w,v in a.items())/max(1e-12,norm(a)*bnorm)
    p = weighted(profile)
    length = norm(p)
    similarities = [similarity(weighted(Counter(doc)),p,length) for doc in tail]
    tokens = [w for doc in tail for w in doc]
    oov = sum(w not in df for w in tokens)/max(1,len(tokens))
    def chars(group):
        return Counter(g for r in group for g in trigrams(r[3]))
    base = chars(rows[-60:-10])
    size = norm(base)
    drop = similarity(chars(rows[-10:-5]),base,size)-similarity(chars(rows[-5:]),base,size)
    return [np.mean(similarities),np.median(similarities),min(similarities),oov,drop]


def extract(rows,lo,hi):
    x = baseline(rows,lo,hi)
    d = np.array([r[0].toordinal() for r in rows])
    return np.r_[x,peaks(d,np.array([r[2] for r in rows])),gaps(d),lexical(rows)]


def calibrator(p, labels):
    # Equal class mass to the benchmark, not the oversampled injection dataset.
    w = (np.array([.80,.06,.06,.08])/np.bincount(labels))[labels]
    x = logit(np.clip(p,1e-10,1-1e-10))
    def objective(ab):
        z = ab[0]*x+ab[1]
        return np.dot(w,np.logaddexp(0,z)-(labels>0)*z)
    result = minimize(objective,[1.,0.],bounds=[(.05,8),(-12,12)])
    if not result.success:
        raise ValueError("Calibration failed")
    return result.x


def run():
    histories,lo,hi = load_histories()
    train,cal,valid = partition(histories)
    if tuple(map(len,(train,cal,valid)))!=(720,180,450):
        raise ValueError("Development roster mismatch")
    x,y = fit(train,lo,hi,extract=extract,samples=True)
    models = train_models(x,y,[("control",-23),("peak",-11),("gap",-5),("all",None)])
    cx,cy = fit(cal,lo,hi,extract=extract,samples=True)
    def raw(m,z):
        return 1-m.predict(z[:,:m.num_feature()],num_threads=1)[:,0]
    ab = {k:calibrator(raw(m,cx),cy) for k,m in models.items()}
    print("Calibration",ab,flush=True)
    def predict(z):
        result = {}
        for k,m in models.items():
            p = raw(m,z)
            a,b = ab[k]
            result[k] = expit(a*logit(np.clip(p,1e-10,1-1e-10))+b)
            if k=="all":
                result["raw"] = p
        return result
    scores = evaluate(valid,lo,hi,extract,predict,multi=True)
    v1 = np.load(WORK/"v1.npy")
    scores["paired_vs_v1"] = scores["all"]-v1
    scores["paired_vs_control"] = scores["all"]-scores["control"]
    results = {k:summarize(v) for k,v in scores.items()}
    for k,s in results.items():
        print(k,np.round(s["mean"],5),"total CI",np.array(s["ci"])[:,3])
    (WORK/"v2.json").write_text(json.dumps(results,indent=2))


if __name__=="__main__":
    run()
