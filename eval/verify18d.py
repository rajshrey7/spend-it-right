"""Check all ten selected development plans in a fresh offline workspace."""
from collections import Counter
import json
from app import app
from eval import planner17 as e
from eval.audit17f import independent_limits


def run():
    e.check()
    data=json.loads(e.OUT.read_bytes())
    expected={}
    for ds in e.DATES:
        for b in e.BUDGETS:
            expected[ds,b]=e.allocate(ds,b,e.pool_for(data[ds],False),.81,1.,.1,True)
    app.activate()
    app.runtime.warm()
    outputs={}
    for (ds,b),order in expected.items():
        preview=app.handle(dict(op='brief',text=f'Acme gaming headset {b}',date=ds),offline=True)
        p=app.handle(dict(op='solve',ticket=preview['ticket']),offline=True)
        got=Counter({k:n for k,n,*_ in p['items']})
        if got!=order:
            raise ValueError((ds,b,got-order,order-got,preview['preview']))
        independent_limits(got,{k:r['person'] for k,r in app.pools[ds].items()},b)
        curve=app.handle(dict(op='sensitivity',version=p['version']))
        point=next(x for x in curve['points'] if x['budget']==b)
        assert {x['creator']:x['posts'] for x in point['allocation']}==dict(got)
        for mode in app.PENALTIES:
            assert app.handle(dict(op='risk',mode=mode,version=p['version']))['point']['spent']<=b
        outputs[ds,b]=got
    labels=e.outcomes()
    totals=[sum(e.realized(outputs[d,b],labels[d]) for d in e.DATES) for b in e.BUDGETS]
    if totals!=[9781323,32371521]:
        raise ValueError(totals)
    print('10/10 orders, curves and risk dials matched. Development totals',totals)


if __name__=='__main__':
    run()
