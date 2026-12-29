"""Independent four-limit assertions and replay comparison on development inputs."""
from pathlib import Path
import json
import sys
from unittest.mock import patch

from eval import planner17 as e
from eval import planner17_controls as controls
from eval.reproduce import check


def independent_limits(order,people,budget):
    if budget not in e.BUDGETS or len(order)<4 or not set(order)<=set(people):
        raise ValueError('Roster or minimum')
    if sum(people[k][0]>=1_000_000 for k in order)>2:
        raise ValueError('Large creators')
    if any(type(n)!=int or n not in (1,2,3) for n in order.values()):
        raise ValueError('Slot limit')
    costs = [n*people[k][1] for k,n in order.items()]
    if max(costs)*20>7*budget or sum(costs)>budget:
        raise ValueError('Concentration or budget')
    return sum(costs)


def replay(refined):
    check('private')
    count = 0
    def verify(order,people,budget):
        nonlocal count
        amount = independent_limits(order,people,budget)
        if amount!=original(order,people,budget):
            raise ValueError('Spend mismatch')
        count+=1
        return amount
    original = controls.verify
    name = 'planner17_refined.json' if refined else 'planner17_v2_results.json'
    dest = e.WORK/('audit17f_'+name[:-5])
    dest.mkdir(parents=True,exist_ok=True)
    with patch.object(e,'WORK',dest),patch.object(controls,'verify',verify),patch.object(e,'verify',verify):
        e.run(refine=refined)
    obj = json.loads((dest/name).read_bytes())
    if obj!=json.loads((e.WORK/name).read_bytes()) or count!=1510 or count!=obj['plans_verified']:
        raise ValueError('Development replay mismatch')
    print('PASS',name,count,'independent checks')


if __name__=='__main__':
    replay('--refine' in sys.argv)
