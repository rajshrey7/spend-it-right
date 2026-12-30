"""Research-only matched delivery and conditional slot value forecasts."""
from itertools import groupby
from eval.planner17_inputs import (development, stream, day, cfg, DATES, lag, np,
                                  fold_map, corrupt, pools, lgb, OUT, json, WORK)
from eval.planner17_controls import check


def features(days, views, d):
    # Use earlier uploads immediately for cadence. Results require seven
    # full days of visibility strictly before the plan.
    stop = days.searchsorted(d-lag)
    prior = days[:days.searchsorted(d)]
    if stop<10 or len(prior)-prior.searchsorted(d-28)<3:
        return None
    v = views[max(0,stop-60):stop]
    usual = np.median(v[-10:])
    z = np.log1p(v)-np.log1p(usual)
    x = [np.log1p(usual),d-prior[-1],d-days[stop-1],len(v)]
    for n in (3,10,30,60):
        a = z[-n:]
        x.extend([a.mean(),a.std(),np.median(a),np.mean(a>0),np.mean(a>1)])
    x.extend(np.diff(prior.searchsorted(np.arange(d-112,d+1,14))))
    return x,usual


def examples(h):
    samples = []
    for hist in h.values():
        ordered = sorted(hist,key=lambda r:(r[0],tuple(-ord(c) for c in r[1])))
        days = np.array([r[0] for r in ordered])
        views = np.array([r[2] for r in ordered],float)
        for d in range(DATES[0]-35,day(cfg['start'])+111,-28):
            state = features(days,views,d)
            if state is None:
                continue
            x,u = state
            future = sorted(hist[j] for j in range(days.searchsorted(d),days.searchsorted(d+28)))[:3]
            for k in range(3):
                r = (future[k][2]+1)/(u+1) if k<len(future) else np.nan
                samples.append([d,*x,k+1,r])
    return np.array(samples)


def fit(rows,d):
    data = rows[rows[:,0]+28+lag<=d]
    x,y = data[:,1:-1],data[:,-1]
    ok = np.isfinite(y)
    cap = np.quantile(y[ok],.99)
    ratio = np.minimum(np.nan_to_num(y),cap)
    opts = dict(objective='tweedie',tweedie_variance_power=1.4,num_leaves=12,
                min_data_in_leaf=160,learning_rate=.045,lambda_l2=4,seed=42,
                num_threads=2,deterministic=True,force_col_wise=True,verbosity=-1)
    def model(a,b):
        return lgb.train(opts,lgb.Dataset(a,label=b),100)
    pooled = model(x[ok,:-1],ratio[ok])
    slot = model(x[ok],ratio[ok])
    joint = model(x,ratio)
    def predict(a):
        return dict(pooled=pooled.predict(a[:,:-1],num_threads=1),
                    slot=slot.predict(a,num_threads=1),joint=joint.predict(a,num_threads=1))
    return predict


def rehearsal(rows):
    # Separate conditional performance from the zero-including slot outcome.
    for d in sorted(set(rows[:,0]))[-4:]:
        valid = rows[rows[:,0]==d]
        y = valid[:,-1]
        ok = np.isfinite(y)
        preds = fit(rows,d)(valid[:,1:-1])
        def loss(p):
            return np.abs(np.log(p[ok])-np.log(y[ok])).mean()
        print('Earlier origin',int(d),len(y),'conditional log MAE usual, pooled, slot',
              loss(np.ones(len(y))),loss(preds['pooled']),loss(preds['slot']),flush=True)


def prepare(data):
    check()
    ids,_ = development()
    h = {}
    for key,g in groupby(stream(ids,['ch','d','id','views','title','tags','cat']),lambda r:r[0]):
        h[ids[key]] = sorted((day(d),uid,v,t,a,c) for _,d,uid,v,t,a,c in g if day(d)<DATES[-1])

    output = {}
    for ix,(ds,item) in enumerate(data.items()):
        d = day(ds)
        assert d==DATES[ix]
        past = {k:[r for r in hist if r[0]+lag<d] for k,hist in h.items() if k in pools[ds]}
        keys = [k for k in item['inputs'] if not k.startswith('*')]
        edits = corrupt(past,keys,fold_map(h),42+ix)
        assert {k:v[0] for k,v in edits.items()}==item['altered']
        block = []
        for name,r in item['inputs'].items():
            k = name.lstrip('*')
            visible = edits[k][1] if name.startswith('*') else past[k]
            history = visible+[p for p in h[k] if d-lag<=p[0]<d]
            order = sorted(history,key=lambda p:(p[0],tuple(-ord(c) for c in p[1])))
            x,u = features(np.array([p[0] for p in order]),np.array([p[2] for p in order]),d)
            if u!=r['u']:
                raise ValueError(('Usual mismatch',ds,name,u,r['u']))
            block.extend([x+[j] for j in range(1,4)])
        output[ds] = np.asarray(block)
    rows = examples(h)
    rehearsal(rows)
    model = fit(rows,DATES[0])
    for ds,item in data.items():
        p = model(output[ds])
        output[ds] = {k:{name:v[3*j:3*j+3].tolist() for name,v in p.items()}
                      for j,k in enumerate(item['inputs'])}
        print(ds,len(output[ds]),flush=True)
    dest = WORK.parent/'research19'
    dest.mkdir(exist_ok=True)
    (dest/'slots.json').write_text(json.dumps(output,allow_nan=False))


if __name__=='__main__':
    prepare(json.loads(OUT.read_text()))
