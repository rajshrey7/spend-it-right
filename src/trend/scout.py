from src.trend.data import *
from src.intel.fit import lgb
import random

def history_activity(p,a,i):
    if i<56:raise ValueError('insufficient history')
    # Half-open slice excludes the forecast date. Active counts are creator-days.
    w=p[i-56:i].reshape(8,7,-1).sum(1)
    active=a[i-28:i].sum(0)
    last=w[-4:].sum(0)
    prev=w[:4].sum(0)
    x=np.column_stack([np.log1p(w.T),np.log1p(active),np.log((last+5)/(prev+5)),last/(active+1)])
    return x,last,prev

def predict(train,x,save_fit=False):
    X,Y=zip(*train)
    X=np.vstack(X); y=np.concatenate(Y)
    mu=X.mean(0); sd=X.std(0); sd[sd==0]=1
    z=(X-mu)/sd
    coef=np.linalg.solve(z.T@z+np.eye(z.shape[1]),z.T@(y-y.mean()))
    model=lgb.train(dict(objective='regression',verbosity=-1,seed=42,num_threads=2,num_leaves=31,learning_rate=.05,deterministic=True,force_col_wise=True),lgb.Dataset(X,label=y),num_boost_round=100)
    if save_fit:
        write(work/'ridge.json',dict(mean=mu.tolist(),scale=sd.tolist(),weights=coef.tolist(),intercept=float(y.mean()),alpha=1))
        model.save_model(str(work/'topic-lightgbm.txt'))
    return {'ridge':(x-mu)/sd@coef+y.mean(),'lightgbm':model.predict(x,num_threads=2)}

def run():
    meta=json.loads((work/'vintage.json').read_text())
    index={w:j for j,w in enumerate(meta['universe'])}
    activity=np.load(work/'activity.npz')
    p,a=activity['posts'],activity['active']
    training=[]; validation=[]; forecasts={}; results={}
    rng=random.Random(42)
    for d in weeks:
        i=d-first
        if i<56:continue
        vocab=meta['weeks'][str(d)]
        cols=[index[t] for t in vocab]
        x,last,prev=history_activity(p,a,i)
        keep=[j for j in cols if last[j]+prev[j]>=10]
        if not keep:continue
        available=[(X,Y) for t,X,Y in training if t+28<=min(d,start)]
        if len(available)>=4:
            preds=predict(available,x,save_fit=d==start)
            # Earlier finished backtests select the Scout for the feature; lock at June 10.
            past=[scores for t,scores in validation if t+28<=min(d,start)]
            winner=max(('ridge','lightgbm'),key=lambda k:sum(s[k] for s in past))
            forecasts[d]={t:float(preds[winner][index[t]]) for t in vocab if index[t] in keep}
        if i+28>len(p):continue
        target=np.log((p[i:i+28].sum(0)+5)/(last+5))
        training.append((d,x[keep],target[keep]))
        if len(available)<4:continue
        def top(arr,n):return sorted(keep,key=lambda j:(-arr[j],meta['universe'][j]))[:n]
        truth=set(top(target,round(.2*len(keep))))
        scores={k:len(set(top(v,10))&truth) for k,v in preds.items()}
        validation.append((d,scores))
        if d in origins:
            # Perturb all future activity, rerun feature extraction and both fits.
            pp=p.copy(); aa=a.copy(); pp[i:]=777; aa[i:]=999
            xx,_,_=history_activity(pp,aa,i)
            np.testing.assert_array_equal(xx,x)
            for k,v in predict(available,xx).items():np.testing.assert_array_equal(v,preds[k])
            s=cfg['tuning'][origins.index(d)]
            baseline=len(set(top((last+5)/(prev+5),10))&truth)
            assert baseline==ref['trends'][s]['hits']
            results[s]=dict(**scores,last_month=baseline,random=len(set(rng.sample(sorted(keep),10))&truth),intel_scout=winner,eligible=len(keep))
    assert len(results)==5
    write(work/'forecasts.json',forecasts)
    report('scout.json',dict(dates=results,perturbation='PASS on both models at all five dates',random_expectation=2))
    print(results)
if __name__=='__main__':run()
