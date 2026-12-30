"""Fit historical 17E and joint components using only mature development labels."""
from eval.early20 import FIRST, DATES, ROOT, day, cfg, lag, json, np, load, source
from eval.channel_history import locked_rows, verify, folder
from eval.slots19 import features, fit as fit_joint
from src.intel.promote import fit
from src.intel.spending import smear
from src.trend.scout import history_activity, predict, work, first, weeks


def historical_intel():
    verify(folder/'history.npy','7296750715eecd2f9064e6c2d2ce79210b506258cc114a9e8286c2a9f609cd10')
    rows = locked_rows()
    mask = rows[:,1]+lag<FIRST
    x = np.column_stack([rows[mask,5:21],np.load(folder/'history.npy',mmap_mode='r')[mask]])
    dates,y = rows[mask,1],rows[mask,3]
    errors = []
    # Move both forward residual folds back by the same number of calendar days.
    shift = FIRST-day(cfg['tuning'][0])
    edges = [day(d)+shift for d in source.settings['oof']]
    for a,b in zip(edges,edges[1:]):
        tr = dates+lag<a
        ev = (dates>=a)&(dates<b)
        pred = source.predict(fit(x[tr],y[tr],'plan',.5),x[ev])
        errors.append(np.column_stack([dates[ev],x[ev,4],y[ev]-pred]))
    scale = smear(np.vstack(errors),.99)
    assert scale['last_label']+lag<FIRST
    models = [fit(x,y,'plan',alpha) for alpha in (.1,.5,.9)]
    print('Plan train',len(y),dates.max(),flush=True)
    return models,scale,float(np.quantile(y,.1))


def delivery_and_joint(histories):
    origins = range(FIRST-35,day(cfg['start'])+111,-28)
    training = []
    days = []
    for h in histories.values():
        ordered = sorted((r for r in h if r[0]+lag<FIRST),
                         key=lambda r:(r[0],tuple(-ord(c) for c in r[1])))
        d = np.array([r[0] for r in ordered])
        days.append(d)
        views = np.array([r[2] for r in ordered],float)
        for origin in origins:
            pair = features(d,views,origin)
            if pair is None:
                continue
            x,u = pair
            observed = sorted(ordered[d.searchsorted(origin):d.searchsorted(origin+28)])[:3]
            for k in range(3):
                ratio = (observed[k][2]+1)/(u+1) if k<len(observed) else np.nan
                training.append([origin,*x,k+1,ratio])
    joint = fit_joint(np.array(training),FIRST)
    _,_,x,_,y = map(np.asarray,zip(*source.rows(days,origins)))
    opts = dict(objective='binary',num_leaves=9,min_data_in_leaf=200,learning_rate=.05,
                num_threads=2,seed=42,deterministic=True,force_col_wise=True,verbosity=-1)
    pub = [source.lgb.train(opts,source.lgb.Dataset(x,label=t.astype(int)),60) for t in y.T]
    return pub,joint


def trends():
    meta = json.loads((work/'vintage.json').read_text())
    index = {t:i for i,t in enumerate(meta['universe'])}
    topics = meta['weeks'][str(FIRST)]
    activity = np.load(work/'activity.npz')
    p,a = activity['posts'],activity['active']
    train = []
    for d in weeks:
        i = d-first
        if i<56 or d+28>FIRST:
            continue
        x,last,prev = history_activity(p[:i],a[:i],i)
        keep = [index[t] for t in meta['weeks'][str(d)] if (last+prev)[index[t]]>=10]
        if keep:
            target = np.log((p[i:i+28].sum(0)+5)/(last+5))
            train.append((x[keep],target[keep]))
    forecasts = {}
    for d in DATES:
        i = d-first
        x,_,_ = history_activity(p[:i],a[:i],i)
        values = predict(train,x)['lightgbm']
        forecasts[d] = {tag:float(values[index[tag]]) for tag in topics}
    return forecasts


def run():
    ROOT.mkdir(exist_ok=True)
    prepared = {d:json.loads((ROOT/f'early{d}.json').read_text()) for d in DATES}
    trends_by_day = trends()
    models,scale,low = historical_intel()
    history,_ = load()
    delivery,joint = delivery_and_joint(history)
    print('Fitted all pre-period forecasts',flush=True)
    for d in DATES:
        data = prepared[d]
        records = list(data['inputs'].values())
        x = np.array([r['x'] for r in records])
        week = np.array([r['week'] for r in records])
        q = np.sort(np.column_stack([source.predict(m,x) for m in models]),axis=1)
        pub = np.minimum.accumulate(np.column_stack([m.predict(week,num_threads=1) for m in delivery]),axis=1)
        slots = np.array([r['slot']+[k] for r in records for k in range(1,4)])
        estimates = joint(slots)['joint'].reshape(-1,3)
        trend = trends_by_day[d]
        for i,r in enumerate(records):
            mix = [trend[t] for tags in r.pop('tags') for t in tags if t in trend]
            factor = scale['S'][np.searchsorted(scale['edges'],r['x'][4])]
            r.update(q=q[i,1],low=q[i,0],S=factor,learned=pub[i].tolist(),
                     joint=estimates[i].tolist(),trend=float(np.mean(mix)) if mix else 0.)
            for field in ('x','week','slot'):
                del r[field]
        data['baseline'] = low
        (ROOT/f'orders_input{d}.json').write_text(json.dumps(data,allow_nan=False))


if __name__=='__main__':
    run()
