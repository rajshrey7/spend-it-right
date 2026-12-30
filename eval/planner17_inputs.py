"""As-of development inputs for 17E. No outcome join or planner optimization."""
from collections import Counter
from datetime import date, timedelta
import json
from random import Random
from itertools import groupby

from eval.ablate import plant, eligible
from eval.auditor_v2 import extract, calibrator, logit, expit, WORK
from eval.supervised_audit import fit, train_models
from eval.weekly_delivery import inputs, rows, DATES, FINAL
from src.intel import day, cfg, lag, np, boost, settings, Path
from src.intel.features import clean
from src.planner.snapshot import development, stream, state, lgb, predict
from src.planner.plan import pools
from src.planner.planner import briefs,pattern
from src.planner.portfolio import snapshots
from src.trend.scout import history_activity
from src.trend.data import first, tags, work

ZERO = date(2019,1,1)
LO = date.fromisoformat(cfg['start'])
OUT = WORK/'planner17_v2_inputs.json'
block = pattern(briefs['headset']['avoid'])


def fold_map(keys):
    keys = sorted(keys)
    Random(42).shuffle(keys)
    return {k:i%2 for i,k in enumerate(keys)}


def visible(rows,d):
    return [(ZERO+timedelta(days=r[0]),*r[1:]) for r in rows if r[0]+lag<d]


def calibrated(model,cx,cy,export=None):
    def raw(x):
        return 1-model.predict(x,num_threads=1)[:,0]
    a,b = calibrator(raw(cx),cy)
    if export is not None:
        model.save_model(str(export.with_suffix('.txt')))
        export.with_suffix('.json').write_text(json.dumps([float(a),float(b)]))
    return lambda x: expit(a*logit(np.clip(raw(x),1e-10,1-1e-10))+b)


def audit_fit(history,folds,test,export=None):
    cutoff = ZERO+timedelta(days=DATES[0]-lag)
    group = {k:visible(h,DATES[0]) for k,h in history.items() if folds[k]!=test}
    group = {k:v for k,v in group.items() if len(v)>=10 and (v[-1][0]-v[0][0]).days>=14}
    keys = sorted(group)
    Random(43).shuffle(keys)
    cal = {k:group.pop(k) for k in keys[:len(keys)//5]}
    print('Auditor fold',test,len(group),len(cal),flush=True)
    x,y = fit(group,LO,cutoff,extract=extract,samples=True)
    model = train_models(x,y,[('v2',None)])['v2']
    cx,cy = fit(cal,LO,cutoff,extract=extract,samples=True)
    return calibrated(model,cx,cy,export)


def delivery(history):
    # Same three weekly classifiers as Stage 17A. Last training outcome June 2.
    days = [np.array([r[0] for r in h]) for h in history.values()]
    train = range(DATES[0]-35,day(cfg['start'])+111,-28)
    _,_,x,_,y = map(np.asarray,zip(*rows(days,train)))
    opts = dict(objective='binary',num_leaves=9,min_data_in_leaf=200,learning_rate=.05,
                num_threads=2,seed=42,deterministic=True,force_col_wise=True,verbosity=-1)
    return [lgb.train(opts,lgb.Dataset(x,label=target.astype(int)),60) for target in y.T]


def corrupt(history,keys,folds,seed):
    # Preserve the existing recipient list, injection types, spike and gap dates.
    # Resample only cross-fold donors, without advancing the original RNG.
    bad = plant(history,keys,seed)
    labels = {k:Counter(r[5] for r in v).most_common(1)[0][0] for k,v in history.items()}
    rng = Random(seed)
    owners = {r[1]:k for k,v in history.items() for r in v[-5:]}
    for k,(issue,h) in bad.items():
        if issue!='swap' or folds[owners[h[-1][1]]]==folds[k]:
            continue
        donor = rng.choice(sorted(j for j,v in history.items() if folds[j]==folds[k]
                                  and labels[j]!=labels[k] and len(v)>=5))
        bad[k] = issue,h[:-5]+[(r[0],*s[1:]) for r,s in zip(h[-5:],history[donor][-5:])]
    return bad


def run():
    if DATES[-1]+28>FINAL or lag!=7 or tuple(map(day,pools))!=DATES:
        raise ValueError('Unexpected tuning boundary')
    ids,_ = development()
    history = {}
    for key,g in groupby(stream(ids,['ch','d','id','views','title','tags','cat']),lambda r:r[0]):
        history[ids[key]] = sorted((day(d),uid,v,t,a,c) for _,d,uid,v,t,a,c in g if day(d)<DATES[-1])
    folds = fold_map(history)
    pub = delivery(history)
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(max_workers=2) as executor:
        auditors = list(executor.map(lambda i:audit_fit(history,folds,i),range(2)))
    models = [lgb.Booster(model_file=str(boost.folder/f'plan_{q}.txt')) for q in settings['alphas']]
    scout = lgb.Booster(model_file='reports/stage6/models/topic-lightgbm.txt')
    topics = json.loads(Path('splits/topics.json').read_text())['topics']
    universe = json.loads((work/'vintage.json').read_text())['universe']
    cols = [universe.index(t) for t in topics]
    activity = np.load(work/'activity.npz')
    output = {}
    for ix,(ds,pool) in enumerate(pools.items()):
        d = day(ds)
        past = {k:[r for r in history[k] if r[0]+lag<d] for k in pool}
        active = [k for k in pool if eligible(pool[k])]
        edits = corrupt(past,active,folds,42+ix)
        x,_,_ = history_activity(activity['posts'],activity['active'],d-first)
        forecast = dict(zip(topics,scout.predict(x[cols],num_threads=1)))
        scale = snapshots()[ds]['scale']
        if scale['last_label']+lag>=d:
            raise ValueError('Immature smearing correction')
        states,info,week,audit_x = {},{},{},{}
        for k in active:
            for altered in range(1+int(k in edits)):
                h = edits[k][1] if altered else past[k]
                posts = h+[r for r in history[k] if d-lag<=r[0]<d]
                prior = sorted(posts,key=lambda r:(-r[0],r[1]))[:30]
                texts = [r[3]+' '+(r[4] or '') for r in prior]
                name = ('*' if altered else '')+k
                ordered = sorted(posts,key=lambda r:(r[0],tuple(-ord(c) for c in r[1])))
                s = state([(t,key,v,clean(title)) for t,key,v,title,_,_ in ordered],d)
                if not s or not eligible(dict(texts=texts)):
                    if not altered:raise ValueError('Clean eligibility mismatch')
                    continue
                mix = [forecast[t] for r in prior[:10] for t in sorted(tags(r[4])) if t in forecast]
                feature,p = inputs(np.array([r[0] for r in ordered]),d)
                states[name] = s
                week[name] = feature
                audit_x[name] = extract(visible(h,d),LO,ZERO+timedelta(days=d-lag))
                info[name] = dict(u=s['u'],prob=p.tolist(),trend=float(np.mean(mix)) if mix else 0.,
                                  avoid=sum(bool(block.search(t)) for t in texts)/len(texts))
        keys = list(states)
        q = np.sort(np.column_stack([predict(m,[states[k]['x'] for k in keys]) for m in models]),axis=1)
        pred = np.minimum.accumulate(np.column_stack([m.predict([week[k] for k in keys],num_threads=1) for m in pub]),axis=1)
        for i,fn in enumerate(auditors):
            members = [k for k in keys if folds[k.lstrip('*')]==i]
            for k,risk in zip(members,fn(np.array([audit_x[k] for k in members]))):
                info[k]['audit'] = float(risk)
        for k,(lo,mid,_),p in zip(keys,q,pred):
            s = states[k]
            factor = scale['S'][np.searchsorted(scale['edges'],s['x'][4])]
            info[k].update(q=mid,low=lo,S=factor,learned=p.tolist())
            if not k.startswith('*'):
                np.testing.assert_allclose(info[k]['prob'],snapshots()[ds]['details'][k]['prob'])
                np.testing.assert_allclose(info[k]['trend'],pool[k]['trend'])
        output[ds] = dict(inputs=info,altered={k:v[0] for k,v in edits.items()})
        print(ds,len(active),len(edits),flush=True)
    WORK.mkdir(parents=True,exist_ok=True)
    OUT.write_text(json.dumps(output,allow_nan=False))


if __name__=='__main__':
    run()
