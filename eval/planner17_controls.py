"""Tuning-only matched planner controls. All orders are locked before scoring."""
from eval.ablate import eligible, MatchedReview, briefs
from eval.baselines.baselines import popular
from src.planner.plan import LIMITS, solve, plan, pools, verify
from src.planner.portfolio import snapshots
from src.planner.snapshot import development
from src.intel import cfg, day, np, json, tmp, Path

BUDGETS = (600000,1000000)
DATES = ('2019-06-10','2019-06-17','2019-06-24','2019-07-01','2019-07-08')


def check():
    if tuple(cfg['tuning'])!=DATES or tuple(pools)!=DATES or day(DATES[-1])+28>day('2019-08-05'):
        raise ValueError('Outside tuning')


def controls(ds,b):
    check()
    pool = pools[ds]
    people = {k:r['person'] for k,r in pool.items() if eligible(r) and r['person'][1]*100<=35*b}
    h = snapshots()[ds]
    base = {}
    for k,person in people.items():
        row = h['details'][k]
        u = row['usual']
        low = max(0,(u+1)*np.exp(h['baseline'][0])-1)
        base[k] = dict(person=person,scores=np.cumsum(row['prob'])*(.9*u+.1*low))
    brief = dict(goal='views',budget_inr=b,topics=briefs['headset']['topic'],
                 avoid=briefs['headset']['avoid'],excluded_creators=[])
    result = plan(ds,brief,MatchedReview(offline=True),source=pool,diagnostics=False)
    orders = dict(original={r[0]:r[1] for r in result['items']},
                  agent_free=solve(base,b,LIMITS,()),followers=popular(people,b))
    for order in orders.values():
        verify(order,people,b)
    return orders


def outcomes():
    check()
    ids,_ = development()
    labels = json.loads((tmp/'labels.json').read_bytes())
    if set(labels)!=set(DATES):
        raise ValueError('Expected five tuning outcome windows only')
    return {ds:{ids[k]:v for k,v in g.items()} for ds,g in labels.items()}


def realized(order,labels,altered=()):
    return sum(sum(labels[k][:n]) for k,n in order.items() if k not in altered)


def parity(orders,labels):
    reference = json.loads(Path('reports/stage10/visibility.json').read_bytes())
    for row in reference['rows']:
        if row['delay']!=7:continue
        b = row['budget']
        scores = [[realized(x,labels[ds]) for x in orders[ds,b].values()] for ds in DATES]
        if scores!=row['views'] or list(DATES)!=row['dates']:
            raise ValueError((b,scores,row['views']))
        print('Parity',b,np.sum(scores,axis=0),flush=True)


if __name__=='__main__':
    locked = {(ds,b):controls(ds,b) for ds in DATES for b in BUDGETS}
    parity(locked,outcomes())
