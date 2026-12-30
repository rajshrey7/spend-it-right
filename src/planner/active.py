"""Install the selected development forecasts at server startup, before any cache warms."""
import json
from pathlib import Path
from itertools import accumulate
from src.planner.integrity import verify

NAME='20D Transfer + scale Caption / 9A Plan / 17A delivery / 17D-v2 audit / 17E allocation'
CUT=.81


def overlay(pool,details,rows):
    if pool.keys()!=rows.keys():
        raise ValueError('Delivery roster mismatch')
    for key,r in pool.items():
        audit,*p=rows[key]
        if len(p)!=3 or not 1>=p[0]>=p[1]>=p[2]>=0 or not 0<=audit<=1:
            raise ValueError('Invalid development predictions')
        h=details[key]
        if 'audit_probability' in r or h['prob'][0]<=0:
            raise ValueError('Invalid base forecast')
        # Recover conditional values before applying new nested delivery probabilities.
        # This also updates the optimizer, risk dial, simulation and flip calculations.
        for field in ('expected','low','upper','scores'):
            value=r[field][0]/h['prob'][0]
            r[field]=[value*w for w in accumulate(p)]
        h['prob']=p
        r['audit_probability']=audit


def activate():
    from src.planner.plan import pools,snapshots
    path=Path('config/active18.json')
    verify(path,Path('config/active18.sha256').read_text().strip())
    data=json.loads(path.read_bytes())
    if list(data)!=list(pools) or list(data)!=list(snapshots()):
        raise ValueError('Active dates do not match the reviewed snapshot')
    for ds in data:
        overlay(pools[ds],snapshots()[ds]['details'],data[ds])


class PolicyReview:
    """17E deterministic review when offline. Keep evidence provenance explicit."""
    def ask(self,task,facts,instruction,validate,fallback,retries=0):
        if task!='resolver':
            raise ValueError('Unexpected review task')
        cap=float(facts['f4'].rstrip('%'))>=7
        reason=('Limit {{f1}} given avoidance {{f4}}.' if cap else
                'Keep {{f1}} given avoidance {{f4}}.')
        result=validate(dict(creator_id=facts['f1'],action='cap_1' if cap else 'keep',
                             cited_fact_ids=['f1','f4'],reason=reason))
        return dict(result,evidence_source='17E offline policy')
