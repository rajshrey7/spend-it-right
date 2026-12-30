"""Development-only Stage 20A. Select before computing proxy or seen metrics."""
import json
from eval.context20 import ROOT, sample, np, lag
from eval.intel19 import (OUT, DEST, check_split, score, blend, verify, lgb,
                          midpoint, quantiles, folds)
from eval.ensemble17 import start, end

ARMS = ('uniform','short','half90','half180','half365','specialists')


def indices(ids,days,tr):
    # Late training outcomes from one creator group teach the gate. Every
    # specialist used to predict those rows excludes that entire group.
    owners = np.random.default_rng(42).permutation(np.unique(ids[tr]))
    boundary = start-98
    gate = np.isin(ids,owners[::4])
    train = tr & ~gate & (days+lag<boundary)
    valid = tr & gate & (days>=boundary)
    if not valid.any() or not train.any() or set(ids[train]) & set(ids[valid]):
        raise ValueError('Invalid reliability sample')
    return train,valid


def weights(days,half):
    return np.exp2((days-days.max())/half)


def shorter(x,ctx,ix):
    # Only current caption style and recomputed local history survive masking.
    selected = np.random.default_rng(42).integers(1,5,len(ix))
    out = np.full((len(ix),x.shape[1]),np.nan,dtype='f4')
    out[:,:9] = x[ix,:9]
    out[:,9:26] = ctx[ix,selected]
    return out


def model(x,y,w=None,rounds=125):
    opts = dict(objective='regression_l1',num_leaves=31,min_data_in_leaf=100,
                learning_rate=.06,seed=42,deterministic=True,force_col_wise=True,
                feature_fraction=.85,num_threads=3,verbosity=-1)
    return lgb.train(opts,lgb.Dataset(x,label=y,weight=w),rounds)


def route(x):
    # Decide from visible history, never from creator identity or outcomes.
    return np.where(x[:,10]<20,2,np.where(x[:,18]>=.5,0,1))


def experts(x,y,tr,ev):
    out = np.empty((ev.sum(),2))
    out[:,0] = model(x[tr],y[tr]).predict(x[ev],num_threads=3)
    kind = route(x)
    for k in range(3):
        a = tr & (kind==k)
        b = kind[ev]==k
        if not b.any():
            continue
        if a.sum()<500:
            out[b,1] = out[b,0]
        else:
            out[b,1] = model(x[a],y[a],rounds=90).predict(x[ev][b],num_threads=3)
    return out


def gate_input(x,p):
    return np.column_stack([x[:,[10,11,16,18,20,21,23]],abs(p[:,0]-p[:,1])])


def adaptive(x,y,ids,days,tr,ev):
    fit,test = indices(ids,days,tr)
    oof = experts(x,y,fit,test)
    # Predict which model has smaller absolute error on held-out creators.
    wins = (abs(oof[:,1]-y[test])<abs(oof[:,0]-y[test])).astype(float)
    opts = dict(objective='binary',num_leaves=5,min_data_in_leaf=100,
                learning_rate=.04,seed=42,deterministic=True,force_col_wise=True,
                num_threads=2,verbosity=-1)
    gate = lgb.train(opts,lgb.Dataset(gate_input(x[test],oof),label=wins),50)
    p = experts(x,y,tr,ev)
    w = gate.predict(gate_input(x[ev],p),num_threads=1)
    return (1-w)*p[:,0]+w*p[:,1]


def estimate(name,x,ctx,rows,tr,ev):
    ids,days,y = rows[:,0],rows[:,1],rows[:,3]
    if days[tr].max()+lag>=start or days[ev].min()<start or days.max()>end:
        raise ValueError('Invalid time split')
    if name=='specialists':
        return adaptive(x,y,ids,days,tr,ev)
    if name=='short':
        ix = np.flatnonzero(tr)
        draw = np.random.default_rng(42).choice(ix,len(ix)//3,replace=False)
        m = model(np.vstack([x[tr],shorter(x,ctx,draw)]),np.r_[y[tr],y[draw]],
                  np.r_[np.ones(len(ix)),np.full(len(draw),.5)])
    else:
        w = weights(days[tr],int(name[4:])) if name.startswith('half') else None
        m = model(x[tr],y[tr],w)
    return m.predict(x[ev],num_threads=3)


def choose(results):
    # Equal weight per panel. Ties favor the simpler uniform model.
    return min(ARMS,key=lambda k:np.mean([s[k]['mae'] for s in results]))


def run():
    r,(train,tune,cal,check,proxy),held = sample()
    ids,y = r[:,0],r[:,3]
    check_split(ids,train,tune,cal,proxy)
    verify(OUT/'retrieval.npy','a175d3661d005915c21fe18a9e622242d9223789b150a18c8241f7fe5172893f')
    verify(DEST/'local.npy','0298a9a698b0fac24f00a1aed58288e68345a5aa5f5718cdb5aef56ed70d259d')
    ctx = np.load(ROOT/'contexts.npy',mmap_mode='r')
    ret = np.load(OUT/'retrieval.npy',mmap_mode='r')
    control = np.column_stack([r[:,5:28],ret]).astype('f4')
    x = np.column_stack([ret[:,:9],ctx[:,0],control,np.load(DEST/'local.npy')])
    panels = []
    for i,(a,c,b) in enumerate(folds(held)):
        tr = train & np.isin(ids,a)
        ev = tune & np.isin(ids,np.r_[c,b])
        mask = np.isin(ids[ev],b)
        fit = cal[ev[tune]] & ~mask
        check_split(ids,tr,ev,fit,mask)
        q = quantiles(control,y,tr,ev,28)
        ref = blend(q,midpoint(control,y,tr,ev))
        panel = {}
        for name in ARMS:
            new = blend(ref,estimate(name,x,ctx,r,tr,ev))
            result = score(ref,new,y[ev],ids[ev],fit,check[ev[tune]],mask)
            panel[name] = result
            print(i+1,name,result['base'],result['mae'],result['lift'],flush=True)
        panels.append(panel)
    winner = choose(panels)
    print('Selected before proxy',winner,flush=True)
    report = dict(panels=panels,selected=winner)
    (ROOT/'choice.json').write_text(json.dumps(report,indent=2))
    verify(OUT/'blend.npy','35122b1aecb3ecdf1c06bc9be54a0e7acc2b38389e7ab8b1284b2e28e5af75b5')
    ref = np.load(OUT/'blend.npy')
    new = blend(ref,estimate(winner,x,ctx,r,train,tune))
    for name,p in [('seen',~proxy),('proxy',proxy)]:
        report[name] = score(ref,new,y[tune],ids[tune],cal,check,p)
        print(name,report[name],flush=True)
    (ROOT/'results.json').write_text(json.dumps(report,indent=2))


if __name__=='__main__':
    run()
