"""Offline scoring. Outcomes are accessed only after each allocation is complete."""
import json,csv,shutil,time
from pathlib import Path
from src.planner.planner import allocate,load,eligible,dates,briefs,params,verify
from src.guard.prepare import partition

def main():
    dev,held=partition()
    people,states,labels=load()
    prior=json.loads(Path('reports/stage3/scores.json').read_text())
    output=Path('outputs/stage4')
    output.mkdir(exist_ok=True,parents=True)
    rows=[]
    for day in dates:
        pool=eligible(states[day],briefs['headset'])
        assert set(pool)<=dev and set(pool).isdisjoint(held)
        frozen=prior['plans'][str(day)]
        if len(pool)!=frozen['eligible']:raise ValueError('Eligibility mismatch')
        for budget in params['budgets']:
            for strategy in ['usual','followers']:
                start=time.perf_counter()
                result=allocate(pool,people,budget,method=strategy)
                seconds=time.perf_counter()-start
                orders={i['ch']:i['posts'] for i in result['items']}
                if not set(orders)<=set(pool):raise RuntimeError('Wrong pool')
                verify(orders,people,budget)
                views=sum(sum(labels[day][ch][:n]) for ch,n in orders.items())
                reference=frozen[str(budget)][strategy]
                if (views,result['spent'],len(orders),sum(orders.values()))!=(reference['views'],reference['spend'],reference['creators'],reference['posts']):
                    raise RuntimeError((day,budget,strategy,views,reference))
                rows.append(dict(status='PROVISIONAL',date=str(day),budget=budget,strategy=strategy,eligible=len(pool),creators=len(orders),posts=sum(orders.values()),spent=result['spent'],expected=round(result['expected'],2),views=views,seconds=round(seconds,4),coverage_pct=prior['coverage_pct'],limits='PASS',replay='PASS'))
                print(rows[-1],flush=True)
        ch=result['items'][0]['ch']
        amended=allocate(pool,people,budget,[ch])
        if ch in {x['ch'] for x in amended['items']}:raise RuntimeError('Exclusion failed')
    if len(rows)!=20:raise RuntimeError('Incomplete replay')
    for folder in [Path('reports/stage4'),output]:
        folder.mkdir(parents=True,exist_ok=True)
        with (folder/'replay.csv').open('w',newline='') as f:
            writer=csv.DictWriter(f,fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
if __name__=='__main__':main()
