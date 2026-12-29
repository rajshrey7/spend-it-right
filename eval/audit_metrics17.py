"""Evaluate on the original 100 development draws, with no fitted validation steps."""
from collections import Counter
import json
from eval.supervised_audit import (np,Path,KINDS,load_histories,split,features,
                                    fit,train_models,audit,counts)


def performance(labels, scores):
    # Pairwise AUC credits a tie with half a win. Positive = altered.
    a,b = scores[labels>0], scores[labels==0]
    delta = a[:,None]-b
    return float((delta>0).mean()+.5*(delta==0).mean())


def evaluate(valid,lo,hi,extract,predict,multi=False,diagnose=False):
    cache = {k:extract(v,lo,hi) for k,v in valid.items()}
    stats = {}
    missed = Counter()
    planted = {}
    breakdown = Counter()
    def observe(seed,k,begin,original,edited):
        # Evaluation-only metadata. Never pass planted boundaries to predict.
        offsets = np.array([(r[0]-begin).days for r in edited])
        v = np.array([r[2] for r in edited])
        inside = v[(offsets>=0)&(offsets<14)]
        second = np.partition(inside,-2)[-2]
        outside = v[(offsets<0)|(offsets>=14)]
        planted[k] = (len(inside),second>np.quantile(outside,.9) if len(outside) else False)
    def evaluate_draw(edited,truth):
        keys = sorted(edited)
        x = np.array([cache[k] if edited[k]==valid[k] else extract(edited[k],lo,hi) for k in keys])
        predictions = predict(x) if multi else {"v1":predict(x)}
        labels = np.array([KINDS.index(truth.get(k,"clean")) for k in keys])
        for name,scores in predictions.items():
            hits = counts(keys,dict(zip(keys,scores)),truth)
            if diagnose:
                flagged = set(np.argsort(-scores,kind="stable")[:10])
                for i,k in enumerate(keys):
                    if labels[i]==1:
                        n,high = planted[k]
                        breakdown["2" if n==2 else "3-5" if n<=5 else "6+",high,i in flagged]+=1
            for i in np.argsort(-scores,kind="stable")[10:]:
                if labels[i]:
                    missed[name,KINDS[labels[i]]]+=1
            stats.setdefault(name,[]).append(hits+[performance(labels,scores),(10-hits[-1])/40,
                                                   np.mean((scores-(labels>0))**2)])
    audit(valid,draws_count=100,evaluate=evaluate_draw,observe_spike=observe if diagnose else None)
    if diagnose:
        print("Spike size, second above outside P90, caught",breakdown,flush=True)
    print("Misses",missed,flush=True)
    return {k:np.array(v) for k,v in stats.items()} if multi else np.array(stats["v1"])


def summarize(values):
    index = np.random.default_rng(42).integers(100,size=(10000,100))
    return dict(mean=values.mean(axis=0).tolist(),
                ci=np.quantile(values[index].mean(axis=1),[.025,.975],axis=0).tolist())


def baseline(rows,lo,hi):
    return features(rows,lo,hi,with_series=False)


def run():
    histories,lo,hi = load_histories()
    train,valid = split(histories)
    x,y = fit(train,lo,hi,extract=baseline,samples=True)
    model = train_models(x,y,[("base",None)])["base"]
    results = evaluate(valid,lo,hi,baseline,lambda x:1-model.predict(x,num_threads=1)[:,0],diagnose=True)
    print(summarize(results))
    np.testing.assert_allclose(results[:,:4].mean(0),[.63,2.9,3.97,7.5])
    path = Path("work/research17")
    path.mkdir(exist_ok=True,parents=True)
    np.save(path/"v1.npy",results)


if __name__=="__main__":
    run()
