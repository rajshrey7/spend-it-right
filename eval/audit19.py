"""Stage 19A. Development-only spike reranking. Never load the mixed source."""
from datetime import date
from functools import lru_cache
import json
from eval.auditor_v3 import (groups, np, fit, train_models, load_histories,
    v2_features, calibrator, odds, expit, lgb, evaluate, summarize, weights, WORK)


def scan(days, views):
    """Integrate temporary level shifts over starts, with shrinkage for sparse flanks."""
    d = np.asarray(days)
    y = np.log(np.maximum(views, 1))
    starts = np.arange(d[0], d[-1]-12)
    i, j = d.searchsorted(starts), d.searchsorted(starts+14)
    good = (j-i >= 2) & (len(d)-(j-i) >= 4)
    if not good.any():
        return np.zeros(18)
    i,j = i[good],j[good]
    # One vote per feasible calendar start, including days without posts.
    sigma = max(.20, np.median(abs(np.diff(y)))/.954)
    out = []
    for flank in (5, 20):
        left,right = np.maximum(0,i-flank),np.minimum(len(d),j+flank)
        n,m = j-i, right-left-(j-i)
        acc = np.r_[0.,y.cumsum()]
        sq = np.r_[0.,(y*y).cumsum()]
        inside = (acc[j]-acc[i])/n
        pre = (acc[i]-acc[left])/np.maximum(1,i-left)
        post = (acc[right]-acc[j])/np.maximum(1,right-j)
        mu = (acc[i]-acc[left]+acc[right]-acc[j])/m
        var = (sq[i]-sq[left]+sq[right]-sq[j])-m*mu**2
        # Extra within-burst dispersion lowers confidence in a sustained shift.
        scatter = np.maximum(0,var+sq[j]-sq[i]-n*inside**2)
        s = np.sqrt((scatter+8*sigma**2)/(m+n+6))
        lift = inside-mu
        error = s*np.sqrt(1/n+1/m)
        # Heavy-tailed location evidence averaged over plausible positive shifts.
        shifts = np.log([2.,3.,4.,6.,8.])
        z = (lift[:,None]-shifts)/error[:,None]
        ll = 3*np.log1p((lift/error)**2/5)[:,None]-3*np.log1p(z*z/5)
        evidence = np.exp(ll).mean(axis=1)
        best = evidence.argmax()
        edge = inside-np.maximum(np.where(i>left,pre,mu),np.where(j<right,post,mu))
        # Use a lower quantile to resist a lone viral post.
        idx = i[:,None]+np.rint((n-1)[:,None]*np.linspace(0,1,17)).astype(int)
        low = np.partition(y[idx],3,axis=1)[:,3]
        out.extend([np.log(evidence.mean()),np.log(evidence[best]),(edge/error).max(),
                    ((low-mu)/error).max(),edge[best]/error[best],lift[best],
                    s[best],np.log(n[best]),(low[best]-mu[best])/s[best]])
    return np.array(out)


@lru_cache(maxsize=24000)
def cached(rows,lo,hi):
    if hi>date(2019,8,5) or any(r[0]>=hi for r in rows):
        raise ValueError('Outside development')
    return np.r_[v2_features(rows,lo,hi),scan([r[0].toordinal() for r in rows],
                                             [r[2] for r in rows])]


def extract(rows,lo,hi):
    return cached(tuple(rows),lo,hi)


def rerank(base,specialist):
    # Preserve confident v2 alerts. These are ranking scores, not probabilities.
    return np.where(base>=.5,base,.49*(.5*base+.5*specialist))


def replace_spike(parts, specialist):
    # Keep the other two class masses. Update only the conditional spike
    # probability among cases that are neither deletion nor swap.
    other = parts[:,2:].sum(axis=1)
    return other + .5*(parts[:,1]+(1-other)*specialist)


def run(histories,lo,hi,fresh):
    train,cal,_,_,valid = groups(histories,fresh)
    print('partition',len(train),len(cal),len(valid),flush=True)
    x,y = fit(train,lo,hi,extract=extract,samples=True)
    base = train_models(x[:,:-18],y,[('v2',None)])['v2']
    cx,cy = fit(cal,lo,hi,extract=extract,samples=True)
    def raw(z):
        return 1-base.predict(z[:,:-18],num_threads=1)[:,0]
    a,b = calibrator(raw(cx),cy)
    spike = lgb.train(dict(objective='binary',num_leaves=10,min_data_in_leaf=40,
        learning_rate=.045,lambda_l2=2.,seed=42,num_threads=2,deterministic=True,
        force_col_wise=True,verbosity=-1),lgb.Dataset(x,label=(y==1).astype(int),
        weight=weights(y)*len(y)),num_boost_round=120)
    def predict(z):
        p = expit(a*odds(raw(z))+b)
        specialist = spike.predict(z,num_threads=1)
        parts = base.predict(z[:,:-18],num_threads=1)
        return dict(v2=p,adaptive=rerank(p,specialist),component=replace_spike(parts,specialist))
    scores = evaluate(valid,lo,hi,extract,predict,multi=True)
    expected = [.60,2.93,3.93,7.46] if fresh else [.69,2.91,3.97,7.57]
    np.testing.assert_allclose(scores['v2'][:,:4].mean(0),expected)
    scores['delta'] = scores['adaptive']-scores['v2']
    scores['component_delta'] = scores['component']-scores['v2']
    result = {k:summarize(v[:,:6]) for k,v in scores.items()}
    for k,r in result.items():
        print(k,r['mean'],np.array(r['ci'])[:,3],flush=True)
    return result


if __name__=='__main__':
    h,lo,hi = load_histories()
    results = {name:run(h,lo,hi,f) for name,f in [('matched',False),('secondary',True)]}
    (WORK/'views19_components.json').write_text(json.dumps(results,indent=2))
