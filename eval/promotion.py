"""Compare the frozen adac5e0 campaign orders to the refreshed development replay."""
from pathlib import Path
import json
from src.intel import tmp, np
from src.planner.snapshot import development


def compare():
    aliases,_=development()
    labels={ds:{aliases[ch]:v for ch,v in rows.items()}
            for ds,rows in json.loads((tmp/'labels.json').read_bytes()).items()}
    # Never feed this evaluation diagnostic to the model or the optimizer.
    prior=Path('work/archived-adac5e0')
    samples=np.random.default_rng(42).integers(0,5,(10000,5))
    result=dict(status='PROVISIONAL',prefix_pct=16.715)
    values=[]
    for name,source,scenarios in [('stage5',prior,prior/'scenarios.json'),
                                  ('promoted',Path('reports/stage8'),Path('work/scenarios.json'))]:
        history=json.loads(scenarios.read_bytes())
        rows=json.loads((source/'ablation.json').read_bytes())['rows']
        full=sorted([r for r in rows if r['mode']=='full' and not r['stress']],
                    key=lambda r:(r['date'],r['budget']))
        assert len(full)==len(set((r['date'],r['budget']) for r in full))==10
        actual=[]
        for row in full:
            ds=row['date']
            outcomes=[(y,history[ds]['details'][k]['location']-1)
                      for k,n in row['order'].items() for y in labels[ds][k][:n]]
            assert sum(y for y,_ in outcomes)==row['views']
            actual.extend(outcomes)
        scores=np.array([r['views'] for r in full]).reshape(5,2)
        values.append(scores)
        result[name]=dict(views=scores.tolist(),total=scores.sum(0).tolist(),
                          covered=sum(r['covered'] for r in full),published=len(actual),
                          below=sum(v<m for v,m in actual))
    delta=values[1]-values[0]
    sums=delta[samples].sum(axis=1)
    result['gain_95']=np.quantile(np.column_stack([sums,sums.sum(1)]),[.025,.975],axis=0).T.tolist()
    print(result)
    Path('reports/stage9/campaign.json').write_text(json.dumps(result,indent=2),newline='\n')


if __name__=='__main__':
    compare()
