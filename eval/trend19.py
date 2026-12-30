"""Direct top-ten ranking. Fit and choose only on mature pre-tuning weeks."""
import random
from eval.topics19 import roster, DEST, weeks, start, np, cfg, work, json, first, day, Path
from src.trend.scout import history_activity, origins, predict, lgb


def extra(cube,t):
    if not 8<=t<=len(cube):
        raise ValueError('History boundary')
    h = cube[max(0,t-26):t]
    weeks_sum = h.sum(2)
    now,prev = h[-4:].sum(0),h[-8:-4].sum(0)
    mass = now.sum(1)
    unique = (now>0).sum(1)
    returning = ((now>0)&(prev>0)).sum(1)
    new = ((now>0)&(h[:-4].sum(0)==0)).sum(1)
    share = now/np.maximum(1,mass[:,None])
    result = [unique,returning,new,new/(unique+1),returning/((prev>0).sum(1)+1),
              share.max(1),(share**2).sum(1),mass/(unique+1),
              ((now>0)&(prev==0)).sum(1),((prev>0)&(now==0)).sum(1)]
    for series in (weeks_sum,(h>0).sum(2)):
        for k in (1,2,4):
            recent = series[-k:].sum(0)
            prior = series[-2*k:-k].sum(0)
            before = series[-3*k:-2*k].sum(0) if len(h)>=3*k else prior
            rate = np.log((recent+2)/(prior+2))
            result.extend([rate,rate-np.log((prior+2)/(before+2))])
        # Compare four weeks with longer-term levels, excluding those four.
        old = series[:-4]
        result.extend([np.log((4*old.mean(0)+5)/(series[-4:].sum(0)+5)),
                       old.std(0)/(old.mean(0)+1), (series[-4:]==0).sum(0)])
    return np.column_stack(result)


def persistence(cube,t):
    """Estimate repeat volume from uploader frequency, without feeding IDs."""
    if not 8<=t<=len(cube):
        raise ValueError('History boundary')
    h = cube[max(0,t-16):t]
    last = h[-4:].sum(0)
    mass = last.sum(1)
    cols = []
    for width in (8,16):
        series = h[-width:]
        present = (series>0).sum(0)
        regular = present >= len(series)/2
        rate = series.mean(0)
        # Winsorize one-off creator bursts against their other weeks.
        typical = (series.sum(0)-series.max(0))/(len(series)-1)
        for expected in (rate,typical,rate*regular):
            cols.append(np.log((4*expected.sum(1)+5)/(mass+5)))
        cols.extend([(regular*last).sum(1)/(mass+1),regular.sum(1),
                     ((present==1)*last).sum(1)/(mass+1)])
    return np.column_stack(cols)


def available(samples,origin):
    return [s for s in samples if s[0]+28<=min(origin,start)]


def train(samples):
    x = np.vstack([s[1] for s in samples])
    sizes = [len(s[2]) for s in samples]
    y = np.concatenate([s[2] for s in samples])
    options = dict(num_leaves=9,min_data_in_leaf=35,learning_rate=.04,lambda_l2=3.,
                   seed=42,num_threads=2,verbosity=-1,deterministic=True,force_col_wise=True)
    models = {}
    for name,target in [('direct',(y==3).astype(int)),('graded',y)]:
        ds = lgb.Dataset(x,label=target,group=sizes)
        models[name] = lgb.train(dict(options,objective='lambdarank',lambdarank_truncation_level=13),ds,90)
    growth = np.concatenate([s[3] for s in samples])
    models['growth'] = lgb.train(dict(options,objective='regression'),lgb.Dataset(x,label=growth),100)
    return models


def hits(models,sample):
    _,x,y,_ = sample
    scores = {k:v.predict(x,num_threads=1) for k,v in models.items()}
    scores['ensemble'] = sum(np.argsort(np.argsort(-v,kind='stable'),kind='stable')*(-1.) for v in scores.values())
    return {k:int((y[np.argsort(-v,kind='stable')[:10]]==3).sum()) for k,v in scores.items()}


def run(extended=False):
    meta = roster()
    ix = {tag:i for i,tag in enumerate(meta['universe'])}
    cube = np.load(DEST/'weekly19.npy',mmap_mode='r')
    activity = np.load(work/'activity.npz')
    p,a = activity['posts'],activity['active']
    assert len(p)==day('2019-08-05')-first
    np.testing.assert_array_equal(cube.sum(2),p[weeks[0]-first:].reshape(len(cube),7,-1).sum(1))
    samples = []
    old = []
    reference = json.loads(Path('reports/stage6/scout.json').read_text())['results']['dates']
    rng = random.Random(42)
    results = {}
    for t,d in enumerate(weeks):
        i = d-first
        if t<8 or d>origins[-1]:
            continue
        x,last,prior = history_activity(p,a,i)
        ids = sorted(ix[tag] for tag in meta['weeks'][str(d)] if last[ix[tag]]+prior[ix[tag]]>=10)
        if not ids:
            continue
        def design(raw,history):
            blocks = [raw,extra(history,t)]
            if extended:
                blocks.append(persistence(history,t))
            return np.column_stack(blocks)[ids]
        features = design(x,cube)
        if d in origins:
            if len(ids)<50 or i+28>len(p):
                raise ValueError('Ineligible date')
            # Truncating every future week must preserve the entire design.
            truncated = history_activity(p[:i],a[:i],i)[0]
            np.testing.assert_array_equal(features,design(truncated,cube[:t]))
            if d==start:
                mature = available(samples,d)
                # Rolling backtests. No label from a forecast window overlaps its fit.
                cv = []
                for block in np.array_split(np.arange(len(mature)-36,len(mature)),3):
                    model = train(available(mature,mature[block[0]][0]))
                    cv.extend(hits(model,mature[j]) for j in block)
                scores = {k:sum(r[k] for r in cv)/len(cv) for k in cv[0]}
                winner = max(scores,key=scores.get)
                models = train(mature)
                print('Pre-tuning',scores,winner,flush=True)
        target = np.log((p[i:i+28].sum(0)+5)/(last+5))
        order = np.argsort(-target[ids],kind='stable')
        ranks = np.argsort(order)
        y = (ranks<round(.2*len(ids))).astype(int)+(ranks<round(.4*len(ids)))+(ranks<round(.6*len(ids)))
        sample = (d,features,y,target[ids])
        if d+28<=start:
            samples.append(sample)
            cols = [ix[tag] for tag in meta['weeks'][str(d)] if last[ix[tag]]+prior[ix[tag]]>=10]
            old.append((x[cols],target[cols]))
        if d in origins:
            date = cfg['tuning'][origins.index(d)]
            row = hits(models,sample)
            preds = predict(old,x)
            preds['last_month'] = (last+5)/(prior+5)
            truth = {ids[j] for j in order[:round(.2*len(ids))]}
            row['random'] = len(truth & set(rng.sample(ids,10)))
            for k,v in preds.items():
                row[k] = len(truth & set(sorted(ids,key=lambda j:-v[j])[:10]))
            for k in ('random','last_month','ridge','lightgbm'):
                if row[k]!=reference[date][k]:
                    raise ValueError((date,k,row,reference[date]))
            results[date] = row
            print(date,row,flush=True)
    assert len(results)==5
    summary = dict(cv=scores,selected=winner,dates=results,
                   mean={k:sum(r[k] for r in results.values())/5 for k in row})
    print(summary['mean'])
    (DEST/('trends_repeat.json' if extended else 'trends.json')).write_text(json.dumps(summary,indent=2))


if __name__=='__main__':
    run()
    run(True)
