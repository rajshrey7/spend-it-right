"""Historical unit-test helpers only. No fitting, experiment entry point or model registration."""
import json
from eval import planner17 as e
from eval.channel_history import day, end, np
from eval.intel18_base import vectorizer
from eval.retrieval18 import tokens
from eval.ensemble17 import correction, widen, paired_ci

original = e.objective


def tag_count(raw):
    tags=json.loads(raw or 'null') or []
    if isinstance(tags,str):
        tags=tags.split(',')
    return sum(bool(t.strip()) for t in tags if isinstance(t,str))


def splits(rows,train,tune,fold):
    # One historical index per time block. No query's creator can be a donor.
    dates=rows[:,1]
    group=fold[rows[:,0].astype(int)]
    for lo,hi in zip([-1000,-600,-360,-120,60,day('2019-06-10')],
                     [-600,-360,-120,60,day('2019-06-10'),end+1]):
        for f in range(3):
            q=np.flatnonzero((train|tune)&(group==f)&(dates>=lo)&(dates<hi))
            if not len(q):
                continue
            donors=np.flatnonzero(train & (group!=f) & (dates<=dates[q].min()-7))
            if len(donors)>45000:
                donors=np.sort(np.random.default_rng(42).choice(donors,45000,replace=False))
            if np.intersect1d(rows[donors,0],rows[q,0]).size:
                raise ValueError('Creator overlap')
            yield donors,q


def neighbors(a,b,y):
    # Exact top five positive cosine matches within the bounded donor bank.
    vectorizer()  # Activate the project's local scikit-learn overlay for standalone use.
    from sklearn.preprocessing import normalize
    use=np.asarray(a.getnnz(axis=0))<=max(20,.012*a.shape[0])
    bank=normalize(a[:,use]).T.tocsr()
    if not bank.shape[0]:
        return np.zeros((b.shape[0],4))
    query=normalize(b[:,use])
    result=np.zeros((b.shape[0],4))
    for start in range(0,b.shape[0],512):
        sim=query[start:start+512] @ bank
        for i in np.flatnonzero(np.diff(sim.indptr)):
            sl=slice(*sim.indptr[i:i+2])
            vals=sim.data[sl]
            top=np.argpartition(-vals,min(4,len(vals)-1))[:5]
            scores=vals[top]
            target=y[sim.indices[sl][top]]
            result[start+i]=scores.max(),scores.mean(),np.median(target),np.average(target,weights=scores)
    return result


def past(posts,dates,planning=False):
    days=np.array([r[0] for r in posts])
    if np.any(np.diff(days)<0) or max(dates)>day('2019-07-28'):
        raise ValueError('Invalid history')
    b=days.searchsorted(dates-7,side='left' if planning else 'right')
    if min(b)<10:
        raise ValueError('Too few mature posts')
    z=np.log1p([r[2] for r in posts])
    fields=[]
    for col in (3,4):
        words=[tokens(r[col] or '') for r in posts]
        fields.append(np.array([0.]+[len(a&c)/max(1,len(a|c)) for a,c in zip(words,words[1:])]))
    cols=[]
    for n in (5,20,60):
        j=b[:,None]-np.arange(1,n+1)
        ok=j>=0
        j=j.clip(min=0)
        count=ok.sum(1)
        def avg(x):
            return (x*ok).sum(1)/count
        v=z[j]
        t=days[j]
        center=avg(v)
        dt=t-avg(t)[:,None]
        slope=avg(dt*v)/(1+avg(dt**2))
        cols.extend([center,np.sqrt(avg((v-center[:,None])**2)),slope,
                     (t[:,0]-t[:,-1])/(count-1),*[avg(f[j]) for f in fields]])
    return np.column_stack(cols+[cols[0]-cols[12],cols[3]-cols[15],cols[1]-cols[13]]).astype('f4')


def evaluate(y,q,fit,check,held,creators,ref):
    if np.any(fit & (check|held)):
        raise ValueError('Invalid rehearsal')
    lo,mid,hi=widen(q,correction(y[fit],q[fit])).T
    result={}
    for name,p in [('seen',~held),('proxy',held)]:
        z=p&check
        gain=abs(y[p]-ref[p,1])-abs(y[p]-mid[p])
        result[name]=dict(mae=abs(y[p]-mid[p]).mean(),ci=paired_ci(gain,creators[p]),
                          coverage=((lo<=y)&(y<=hi))[z].mean(),width=(hi-lo)[z].mean())
    return result


def repeated(r, base_low, alpha, risk, learned, intel):
    # Each extra slot shares downside with every previous slot on this creator.
    # Original returns cumulative utility. Weight only the marginal penalty.
    neutral = e.np.asarray(original(r, base_low, alpha, 0., learned, intel))
    standard = e.np.asarray(original(r, base_low, alpha, risk, learned, intel))
    penalty = e.np.diff(neutral-standard, prepend=0.)
    return (standard-e.np.cumsum(penalty*e.np.arange(len(standard)))).tolist()


def gate(changes):
    return (sum(changes[600000]['clean'])>0 and
            all(sum(changes[b][k])>=0 for b in e.BUDGETS for k in ('clean','stress','gain')))
