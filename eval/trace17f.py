"""Controlled two-by-two ablation at 600,000 INR. Development dates only."""
from collections import Counter
from itertools import groupby
import json

from eval import planner17 as e
from eval import planner17_controls as c
from eval.audit17f import independent_limits
from src.planner.snapshot import development, stream

BUDGET = 600000


def old_policy(ds,inputs,weekly):
    # Preserve the original offline review and priority rules. The selected
    # alpha=1 and risk=.1 make slot weights the only delivery difference.
    source = dict(e.pools[ds])
    for k,r in inputs.items():
        source[k] = dict(source[k],scores=e.objective(r,0,1.,.1,weekly,True))
    brief = dict(goal='views',budget_inr=BUDGET,topics=c.briefs['headset']['topic'],
                 avoid=c.briefs['headset']['avoid'],excluded_creators=[])
    res = c.plan(ds,brief,c.MatchedReview(offline=True),source=source,diagnostics=False)
    return Counter({r[0]:r[1] for r in res['items']}),[r['creator_id'] for r in res['ledger'] if r['action']=='cap_1']


def diff(a,b,labels):
    for k in sorted(set(a)|set(b)):
        for i in range(min(a[k],b[k]),max(a[k],b[k])):
            views = labels[k]
            yield [k,i+1,1 if b[k]>a[k] else -1,views[i] if i<len(views) else None]


def confirm_labels(labels):
    ids,_ = development()
    counts = Counter()
    for key,g in groupby(stream(ids,['ch','d','id','views']),lambda r:r[0]):
        rows = sorted((d,k,v) for _,d,k,v in g if d>=e.DATES[0])
        for ds in e.DATES:
            k = ids[key]
            if k not in labels[ds]:
                continue
            actual = [v for d,_,v in rows if ds<=d and c.day(d)<c.day(ds)+28][:3]
            if actual!=labels[ds][k]:
                raise ValueError('Slot labels disagree')
            counts[ds]+=1
    if any(counts[d]!=len(labels[d]) for d in e.DATES):
        raise ValueError('Incomplete labels')
    return sum(counts.values())


def run():
    c.check()
    data = json.loads(e.OUT.read_bytes())
    ref = json.loads((e.WORK/'planner17_refined.json').read_bytes())['results']
    locked = {}
    for ds in e.DATES:
        inputs = e.pool_for(data[ds],False)
        old,caps = old_policy(ds,inputs,False)
        weekly,_ = old_policy(ds,inputs,True)
        new,full = [e.allocate(ds,BUDGET,inputs,.81,1.,.1,w) for w in (False,True)]
        off = e.allocate(ds,BUDGET,inputs,None,1.,.1,True)
        for order in (old,weekly,new,full,off):
            independent_limits(order,{k:e.pools[ds][k]['person'] for k in inputs},BUDGET)
        locked[ds] = old,weekly,new,full,off,caps
    labels = c.outcomes()
    print('Matched creator-dates',confirm_labels(labels),flush=True)
    for i,(ds,(old,weekly,new,full,off,caps)) in enumerate(locked.items()):
        totals = [e.realized(order,labels[ds]) for order in (old,weekly,new,full,off)]
        for j,name in [(0,'original'),(2,'without_17a'),(3,'full'),(4,'minus_auditor')]:
            assert totals[j]==ref[name][str(BUDGET)]['clean'][i]
        pairs = list(diff(old,full,labels[ds]))
        assert sum(s*(v or 0) for k,i,s,v in pairs)==totals[3]-totals[0]
        print(ds,totals,'original caps',caps,'off equals full',off==full)
        print('net',pairs)
        print('old to new auditor',list(diff(old,new,labels[ds])))
        print('weekly given new auditor',list(diff(new,full,labels[ds])))


if __name__=='__main__':
    run()
