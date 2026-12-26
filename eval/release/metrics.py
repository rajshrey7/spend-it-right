"""Paired creator cluster bootstrap. Every method uses the same resampled creators."""
from src.intel import np


def weights(n):
    return np.random.default_rng(42).multinomial(n,np.full(n,1/n),size=1000)


def interval(a):
    return np.quantile(a,[.025,.975],axis=0).tolist()


def means(rows,names,reference):
    ids,values=zip(*rows)
    unique,ix=np.unique(ids,return_inverse=True)
    a=np.array(values)
    totals=np.column_stack([np.bincount(ix,weights=c) for c in a.T])
    w=weights(len(unique))
    draws=(w@totals)/(w@np.bincount(ix))[:,None]
    point=a.mean(axis=0)
    return dict(n=len(rows),creators=len(unique),**dict(zip(names,point.tolist())),
                ci95={name:interval(draws[:,j]) for j,name in enumerate(names)},
                improvement={name:dict(delta=float(point[j]-point[reference]),
                                       ci95=interval(draws[:,j]-draws[:,reference]))
                             for j,name in enumerate(names) if j!=reference})


def paired_totals(keys,methods,reference='full',factor=1):
    # Contributions are zero for eligible creators who received no purchase/flag.
    w=weights(len(keys))
    a=np.array([[v.get(k,0) for k in keys] for v in methods.values()],dtype=float)/factor
    scores=w@a.T
    totals=a.sum(1)
    i=list(methods).index(reference)
    return {name:dict(score=float(totals[j]),ci95=interval(scores[:,j]),
                     advantage=float(totals[i]-totals[j]),advantage_ci95=interval(scores[:,i]-scores[:,j]))
            for j,name in enumerate(methods)}

