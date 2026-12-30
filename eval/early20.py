"""Earlier 28-day development campaigns. Fit once before the first order."""
from datetime import timedelta
from itertools import groupby
from random import Random
from concurrent.futures import ThreadPoolExecutor
from eval import planner17_inputs as source
from eval.planner17_inputs import (ZERO, LO, cfg, lag, day, np, WORK, json, development,
    stream, visible, fold_map, corrupt, extract, eligible, clean, state, inputs, block)
from eval.slots19 import features

STOP = day('2019-06-03')
DATES = tuple(range(STOP-168, STOP, 28))
ROOT = WORK.parent/'research20'
FIRST = DATES[0]


def load():
    if lag!=7 or cfg['tuning'][0]!='2019-06-10' or STOP+lag!=day(cfg['tuning'][0]):
        raise ValueError('Unexpected development cutoff')
    ids,creators = development()
    people = {ids[r['ch']]:(r['followers'],r['price']) for r in creators}
    histories = {}
    columns = ['ch','d','id','views','title','tags','cat']
    for key,g in groupby(stream(ids,columns),lambda r:r[0]):
        histories[ids[key]] = sorted((day(d),uid,v,t,a,c) for _,d,uid,v,t,a,c in g if d<'2019-06-03')
    return histories,people


def auditor(history,folds,test):
    cutoff = ZERO+timedelta(days=FIRST-lag)
    group = {k:visible(h,FIRST) for k,h in history.items() if folds[k]!=test}
    group = {k:v for k,v in group.items() if len(v)>=10 and (v[-1][0]-v[0][0]).days>=14}
    keys = sorted(group)
    Random(43).shuffle(keys)
    cal = {k:group.pop(k) for k in keys[:len(keys)//5]}
    print('Earlier Auditor fold',test,len(group),len(cal),flush=True)
    x,y = source.fit(group,LO,cutoff,extract=extract,samples=True)
    model = source.train_models(x,y,[('v2',None)])['v2']
    cx,cy = source.fit(cal,LO,cutoff,extract=extract,samples=True)
    return source.calibrated(model,cx,cy)


def prior(history,d):
    if d not in DATES:
        raise ValueError('Outside historical replay')
    return [r if r[0]+lag<d else (r[0],r[1],None,*r[3:]) for r in history if r[0]<d]


def describe(posts,d):
    recent = sorted(posts,key=lambda r:(-r[0],r[1]))[:30]
    texts = [r[3]+' '+(r[4] or '') for r in recent]
    if not texts or not eligible(dict(texts=texts)):
        return
    ordered = sorted(posts,key=lambda r:(r[0],tuple(-ord(c) for c in r[1])))
    s = state([(t,key,v,clean(title)) for t,key,v,title,_,_ in ordered],d)
    if s is None:
        return
    days = np.array([r[0] for r in ordered])
    week,p = inputs(days,d)
    x,u = features(days,np.array([r[2] for r in ordered],float),d)
    assert u==s['u']
    return dict(x=s['x'],week=week,prob=p.tolist(),slot=x,u=u,
                tags=[sorted(source.tags(r[4])) for r in recent[:10]],
                avoid=sum(bool(block.search(t)) for t in texts)/len(texts))


def prepare():
    histories,_ = load()
    folds = fold_map(histories)
    ROOT.mkdir(exist_ok=True)
    with ThreadPoolExecutor(max_workers=2) as pool:
        auditors = list(pool.map(lambda f:auditor(histories,folds,f),range(2)))
    for i,d in enumerate(DATES):
        recent = {k:prior(h,d) for k,h in histories.items()}
        records = {k:s for k,h in recent.items() if (s:=describe(h,d))}
        if len(records)<100:
            raise ValueError('Eligibility shortage')
        past = {k:[r for r in recent[k] if r[0]+lag<d] for k in records}
        edits = corrupt(past,list(records),folds,42+i)
        for k,(_,h) in edits.items():
            s = describe(h+[r for r in recent[k] if r[0]+lag>=d],d)
            if s:
                records['*'+k] = s
                past['*'+k] = h
        for f,fn in enumerate(auditors):
            keys = [k for k in records if folds[k.lstrip('*')]==f]
            values = np.array([extract(visible(past[k],d),LO,ZERO+timedelta(days=d-lag)) for k in keys])
            for k,risk in zip(keys,fn(values)):
                records[k]['audit'] = float(risk)
        result = dict(inputs=records,altered={k:v[0] for k,v in edits.items()})
        (ROOT/f'early{d}.json').write_text(json.dumps(result,default=lambda x:x.item()))
        print(d,len(recent),len(records),len(edits),flush=True)


if __name__=='__main__':
    prepare()
