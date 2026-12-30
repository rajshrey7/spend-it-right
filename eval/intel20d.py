"""Stage 20D research only. No model export or changes to the active stack."""
import json
from eval.dense20 import panels, sample, OUT, np, lag, vectorizer
from eval.control20d import inputs, ROOT, verify
from eval.intel20 import weights, lgb
from eval.ensemble17 import correction, widen, paired_ci, start


def matched_length(days, seconds, y):
    features = np.full((len(days),4),np.nan,dtype='f4')
    if np.any(np.diff(days)<0) or lag!=7:
        raise ValueError('Chronology')
    # Static video length is assumed known for the proposed caption.
    valid = np.isfinite(seconds) & (seconds>0)
    length = np.log(np.where(valid, seconds, 1.))
    cut = days.searchsorted(days-lag,side='right')
    for off in range(0,len(days),128):
        q = np.arange(off,min(off+128,len(days)))
        indices = cut[q,None]-np.arange(1,101)
        keys = indices.clip(min=0)
        ok = (indices>=0) & valid[keys] & valid[q,None]
        distance = np.where(ok,abs(length[q,None]-length[keys]),np.inf)
        best = np.argpartition(distance,4,axis=1)[:,:5]
        closest = np.take_along_axis(distance,best,axis=1)
        post = np.take_along_axis(keys,best,axis=1)
        signals = np.where(closest<=np.log(1.25),y[post],np.nan)
        has = np.isfinite(signals).any(1)
        if has.any():
            features[q[has]] = np.column_stack([length[q[has]],np.nanmean(signals[has],1),
                np.nanstd(signals[has],1),closest[has].min(1)])
    return features


def priors(rows):
    path = ROOT.parent/'research17'/'weekly.npy'
    verify(path,'a06c656ba1814aa029fc69116db18cda266e96cac9d86d5f4a56057d64ce0541')
    # The cached ratio uses the latest actual weekly observation at least
    # 14 days old. Invert the identity without using current follower counts.
    relative = np.load(path)[:,5]
    subscribers = np.log1p(rows[:,4])-relative
    duration = np.load(ROOT/'seconds.npy')
    bounds = rows[:,0].searchsorted(np.arange(1351))
    matched = np.vstack([matched_length(rows[a:b,1],duration[a:b],rows[a:b,3])
                         for a,b in zip(bounds,bounds[1:])])
    print('Prior coverage',np.isfinite(relative).sum(),np.isfinite(matched[:,1]).sum(),flush=True)
    return np.column_stack([subscribers,relative,matched]).astype('f4')


def training_set(x, ctx, rows, indices):
    # A third of originals get one random shortened counterpart, at half weight.
    rng = np.random.default_rng(42)
    sample_ix = rng.choice(len(indices),len(indices)//3,replace=False)
    picked = indices[sample_ix]
    choice = rng.integers(1,5,len(picked))
    short = np.full((len(picked),x.shape[1]),np.nan,dtype='f4')
    short[:,:9] = x[picked,:9]
    short[:,9:26] = ctx[picked,choice]
    short[choice<=2,10] = np.nan
    # Keep only transfer features and historical log subscribers. Drop
    # duration retrieval, full-history retrieval, scale ratio and deep counts.
    short[:,-11:-5] = x[picked,-11:-5]
    w = weights(rows[indices,1],90)
    return (np.vstack([x[indices],short]), rows[np.r_[indices,picked],3],
            np.r_[w,.5*w[sample_ix]])


def ensemble(x, ctx, rows, indices, query, seeds):
    features, labels, w = training_set(x,ctx,rows,indices)
    opts = dict(num_leaves=31,min_data_in_leaf=100,feature_fraction=.82,max_bin=63,
                learning_rate=.065,deterministic=True,force_col_wise=True,
                verbosity=-1,num_threads=3)
    data = lgb.Dataset(features,label=labels,weight=w)
    forecasts = []
    for seed in seeds:
        preds = []
        for objective,alpha in [('quantile',.1),('quantile',.5),('quantile',.9),('huber',.65)]:
            model = lgb.train(dict(opts,objective=objective,alpha=alpha,seed=seed,
                                   feature_fraction_seed=seed),data,num_boost_round=95)
            preds.append(model.predict(x[query],num_threads=3))
        forecasts.append(np.column_stack(preds))
    result = np.mean(forecasts,axis=0)
    result[:,:3] = np.sort(result[:,:3],axis=1)
    return result


def fit_stack(x,ctx,rows,tr,ev):
    vectorizer()
    from sklearn.linear_model import Ridge
    # A walk-forward split within training supplies unbiased meta inputs.
    days = rows[:,1]
    boundary = start-42
    earlier = np.flatnonzero(tr & (days+lag<boundary) & (days>=boundary-180))
    tail = np.flatnonzero(tr & (days>=boundary))
    def design(pred,ix):
        return np.column_stack([pred[:,1],pred[:,3],pred[:,0]+pred[:,2]-2*pred[:,1],
                                np.nan_to_num(x[ix,-7])])
    meta = ensemble(x,ctx,rows,earlier,tail,[42])
    stack = Ridge(alpha=25).fit(design(meta,tail),rows[tail,3])
    ix = np.flatnonzero(ev)
    pred = ensemble(x,ctx,rows,np.flatnonzero(tr),ix,[42,137])
    mid = stack.predict(design(pred,ix))
    q = pred[:,:3].copy()
    q[:,1] = np.clip(mid,q[:,0],q[:,2])
    return q


def normalized(q,y,cal,check):
    if (cal & check).any() or cal.sum()<5 or not np.isfinite(q).all() or np.any(np.diff(q,axis=1)<0):
        raise ValueError('Invalid calibration')
    width = q[:,2]-q[:,0]+1e-6
    scores = np.maximum(q[cal,0]-y[cal],y[cal]-q[cal,2])/width[cal]
    rank = int(np.ceil(.8*(len(scores)+1)))-1
    delta = np.partition(scores,rank)[rank]
    if delta<=-.5:
        raise ValueError('Inverted bounds')
    return widen(q,(delta*width,delta*width))


def measure(q,baseline,y,ids,mask,july,volatile):
    error = abs(y-q[:,1])
    diff = abs(y-baseline[:,1])-error
    inside = (q[:,0]<=y)&(y<=q[:,2])
    test = mask & july
    return dict(posts=int(mask.sum()),mae=error[mask].mean(),
                lift=1-error[mask].mean()/abs(y[mask]).mean(),
                saved=diff[mask].mean(),ci=paired_ci(diff[mask],ids[mask]),
                july_n=int(test.sum()),july_mae=error[test].mean(),
                july_ci=paired_ci(diff[test],ids[test]),
                coverage=inside[test].mean(),width=(q[test,2]-q[test,0]).mean(),
                groups=[[int(g.sum()),float(inside[g].mean()) if g.any() else None]
                        for g in [test & ~volatile,test & volatile]])


def run():
    rows,masks,held = sample()
    x,ctx,_ = inputs(rows)
    scale = priors(rows)
    results = {}
    for name,tr,ev,cal,check,proxy in panels(rows,masks,held):
        semantic = np.load(OUT/(name+'.npy'))
        xx = np.column_stack([x,semantic,scale])
        # Columns from the right: 6 priors, then Ridge, then 4 donor scores.
        if not np.isfinite(semantic[ev,-1]).all():
            raise ValueError('Incomplete transfer predictions')
        y,ids = rows[ev,3],rows[ev,0]
        ref = np.load(OUT/('control_'+name+'.npy'))
        old = widen(ref,correction(y[cal],ref[cal]))
        if rows[ev,1][cal].max()+lag >= rows[ev,1][check].min():
            raise ValueError('July overlap')
        print('Fitting',name,flush=True)
        new = fit_stack(xx,ctx,rows,tr,ev)
        np.save(OUT/('pred_'+name+'.npy'),new)
        variants = dict(active=old,normalized_only=normalized(ref,y,cal,check),
                        stack=normalized(new,y,cal,check),
                        blend=normalized(.5*(new+ref),y,cal,check))
        volatile = ctx[ev,0,7]>np.median(ctx[tr,0,7])
        groups = {'seen':~proxy,'proxy':proxy} if name=='primary' else {name:proxy}
        for key,mask in groups.items():
            results[key] = {label:measure(q,old,y,ids,mask,check,volatile)
                            for label,q in variants.items()}
            print(key,[(k,round(v['mae'],5),round(v['coverage'],4),round(v['width'],4))
                        for k,v in results[key].items()],flush=True)
        (OUT/'metrics.json').write_text(json.dumps(results,indent=2,allow_nan=False))


if __name__=='__main__':
    run()
