import unittest,json,csv
from pathlib import Path
from collections import Counter
from datetime import date
from eval.baselines.baselines import dates,plans,fit_history,read,params,cfg
from src.guard.prepare import datasets,partition,guard
from src.ingest.acceptance import keywords
from src.ingest.storage import pq

def validate(plan,people,budget):
    if len(plan)<4 or sum(people[ch][0]>=1000000 for ch in plan)>2:
        raise ValueError('Creator limits')
    if any(type(n)!=int or not 1<=n<=3 or 100*n*people[ch][1]>35*budget for ch,n in plan.items()):
        raise ValueError('Post or spend limit')
    spend=sum(n*people[ch][1] for ch,n in plan.items())
    if spend>budget:raise ValueError('Budget exceeded')
    return [len(plan),sum(people[ch][0]>=1000000 for ch in plan),max(plan.values()),max(100*n*people[ch][1]/budget for ch,n in plan.items()),spend]

class PlanAudit(unittest.TestCase):
    def test_fails_closed(self):
        people={i:(11000,12000) for i in range(50)}
        people.update({i:(1000000,300000) for i in range(50,53)})
        for plan in ({0:1,1:1,2:1},{0:4,1:1,2:1,3:1},{0:1,50:1,51:1,52:1},dict.fromkeys(range(40),3)):
            with self.assertRaises(ValueError):validate(plan,people,1000000)
        with self.assertRaises(ValueError):validate({0:1,1:1,2:1,50:1},people,600000)
    def test_replay(self):
        dev,held=partition()
        self.assertEqual((len(dev),len(held)),(1350,150))
        groups=datasets()
        for part in groups.values():guard(part,held)
        del groups
        frozen=json.loads(Path('reports/stage3/scores.json').read_text())
        people,records,unseen,_,_=read()
        self.assertEqual(held,unseen)
        self.assertEqual(set(records),dev)
        self.assertEqual(set(people),dev)
        ledger=[]
        def verify(day,b,name,plan,pool):
            self.assertTrue(set(plan)<=set(pool)<=dev)
            ledger.append([str(day),b,name,*validate(plan,pool,b)])
        for day in dates:
            result=plans(people,records,day,*frozen['intel']['interval'],verify=verify)
            self.assertEqual(json.loads(json.dumps(result)),frozen['plans'][str(day)])
        self.assertEqual(len(ledger),20)
        print('PLAN CHECKS',len(ledger),[min(x[3] for x in ledger),*[max(x[i] for x in ledger) for i in (4,5,6)]])
        counts={}
        for name in json.loads(Path('config/briefs.json').read_text())['briefs']:
            topic,avoid=keywords(name)
            history={ch:[] for ch in dev}
            for batch in pq.ParquetFile('data/processed/posts.parquet').iter_batches(columns=['ch','d','id','title','tags'],batch_size=4000):
                for ch,d,k,t,tags in zip(*(col.to_pylist() for col in batch.columns)):
                    if ch not in dev or d>=cfg['tuning'][-1]:continue
                    word=t+' '+(tags or '')
                    history[ch].append((date.fromisoformat(d),k,0,bool(topic.search(word)),bool(avoid.search(word))))
            counts[name]={str(day):sum(fit_history(rows,day) is not None for rows in history.values()) for day in dates}
            print(name,counts[name],flush=True)
        self.assertEqual(counts['headset'],{d:v['eligible'] for d,v in frozen['plans'].items()})
        out=Path('reports/stage3')
        with (out/'limits.csv').open('w',newline='') as f:
            w=csv.writer(f)
            w.writerow(['date','budget','strategy','creators','large','max_posts','max_share_pct','spent'])
            w.writerows(ledger)
        (out/'brief_counts.json').write_text(json.dumps(dict(coverage_pct=frozen['coverage_pct'],counts=counts,limitations=frozen['limitations']),indent=2))
