"""Compare policies on earlier non-overlapping development campaigns."""
from collections import Counter
from datetime import timedelta
from eval.early20 import ROOT, DATES, STOP, ZERO, np, json, load, development
from eval.planner19 import scores, solve, LIMITS, verify, BUDGETS
from eval.planner17 import pool_for

ARMS = ('agent_free','17E','joint')


def allocate(data,people,budget,arm,stress=False,audit=True):
    inputs = pool_for(data,stress)
    group = {}
    for key,row in inputs.items():
        if people[key][1]*100>35*budget:
            continue
        if arm=='agent_free':
            low = max(0,(1+row['u'])*np.exp(data['baseline'])-1)
            values = np.cumsum(row['prob'])*(.9*row['u']+.1*low)
        else:
            if audit and row['audit']>=.81:
                continue
            values = scores(row,row,arm)
        group[key] = dict(person=people[key],scores=values.tolist())
    if arm!='agent_free':
        priority = set(sorted(group,key=lambda k:(-group[k]['scores'][0]/people[k][1],k))[:10])
        priority.update(sorted(group,key=lambda k:(-inputs[k]['trend'],k))[:10])
        for k in priority:
            if inputs[k]['avoid']>=.07:
                group[k]['scores'] = group[k]['scores'][:1]
    order = solve(group,budget,LIMITS,())
    verify(order,people,budget)
    return dict(order)


def orders():
    ids,creators = development()
    people = {ids[r['ch']]:(r['followers'],r['price']) for r in creators}
    tickets = []
    for d in DATES:
        data = json.loads((ROOT/f'orders_input{d}.json').read_bytes())
        n = len(pool_for(data,False))
        assert n>=100 and len(data['altered'])==round(.2*n)
        for b in BUDGETS:
            for arm in ARMS:
                for mode in ['clean','stress']+([] if arm=='agent_free' else ['unguarded']):
                    plan = allocate(data,people,b,arm,mode!='clean',mode!='unguarded')
                    tickets.append(dict(day=d,budget=b,arm=arm,mode=mode,plan=plan,
                        eligible=n,altered=list(data['altered']) if mode!='clean' else []))
    return tickets


def assess(ticket,history):
    d = ticket['day']
    if d not in DATES or d+28>STOP:
        raise ValueError('Invalid development window')
    revenue = {}
    missed = [0,0,0]
    bought = [0,0,0]
    last_loss = 0
    for key,n in ticket['plan'].items():
        posts = sorted((r[0],r[1],r[2]) for r in history[key] if d<=r[0]<d+28)[:n]
        for i in range(n):
            bought[i]+=1
            missed[i]+=int(i>=len(posts))
        revenue[key] = 0 if key in ticket['altered'] else sum(p[2] for p in posts)
        # A last-slot cancellation costs nothing when it already failed to post.
        if len(posts)==n and key not in ticket['altered']:
            last_loss+=posts[-1][2]
    return dict(views=sum(revenue.values()),revenue=revenue,bought=bought,missed=missed,
                no_top=sum(revenue.values())-max(revenue.values()),last_loss=last_loss)


def run():
    tickets = orders()
    assert len(tickets)==96
    (ROOT/'early_orders.json').write_text(json.dumps(tickets))
    print('Locked',len(tickets),'plans',flush=True)
    history,_ = load()
    for t in tickets:
        t.update(assess(t,history))
    (ROOT/'early_results.json').write_text(json.dumps(tickets,indent=2))
    for b in BUDGETS:
        for arm in ARMS:
            subset = [r for r in tickets if r['budget']==b and r['arm']==arm]
            clean = [r for r in subset if r['mode']=='clean']
            totals = Counter()
            for r in subset:
                totals[r['mode']]+=r['views']
            print(b,arm,totals,[r['views'] for r in clean],flush=True)


if __name__=='__main__':
    run()
