"""PROVISIONAL usual-result scoring. Metadata and labels are confined to development."""
from datetime import date
from statistics import median,quantiles,mean
import math,json
from pathlib import Path
from src.guard.prepare import partition,guard
from src.ingest.rules import cfg
from src.ingest.storage import pq

def targets(rows,lag,policy):
    if type(lag)!=int or lag<1:raise ValueError('Positive whole-day delay required')
    if policy not in ('snapshot','observed'):raise ValueError('Unknown visibility policy')
    history=[]
    for day,key,value in sorted(rows,key=lambda x:(x[0],x[1])):
        recent=[]
        for earlier,views in reversed(history):
            if (day-earlier).days>=lag and policy=='snapshot':
                recent.append(views)
                if len(recent)==10:break
            if policy=='observed':break  # No historical observations in the retained snapshots.
        if len(recent)==10:
            yield day,math.log((value+1)/(median(recent)+1))
        history.append((day,value))

def score(groups,held,lag,policy):
    guard(groups,held)
    start,end=map(date.fromisoformat,(cfg['tuning'][0],cfg['tuning'][-1]))
    prior=[]
    tuning=[]
    for ch,rows in groups.items():
        if any(d>=end for d,_,_ in rows):
            raise ValueError('Calibration or test outcome supplied')
        for day,y in targets(rows,lag,policy):
            if day<start:prior.append(y)
            else:tuning.append((ch,y))
    if len(prior)<2 or not tuning:raise ValueError('Insufficient visible history for scoring')
    q=quantiles(prior,n=10,method='inclusive')
    low,high=q[0],q[-1]
    return dict(status='PROVISIONAL',policy=policy,lag_days=lag,training_reference_posts=len(prior),creators=len(set(ch for ch,y in tuning)),posts=len(tuning),prediction=0,mae=mean(abs(y) for ch,y in tuning),interval=[low,high],coverage=mean(int(low<=y<=high) for ch,y in tuning),mean_width=high-low)

def run():
    dev,held=partition()
    groups={}
    from datetime import timedelta
    opts=json.loads(Path('config/visibility.json').read_text())
    for batch in pq.ParquetFile('data/processed/posts.parquet').iter_batches(columns=['ch','d','id','views'],batch_size=2000):
        for ch,d,key,value in zip(*(col.to_pylist() for col in batch.columns)):
            if ch in held or d>=cfg['tuning'][-1]:continue
            if ch not in dev or d<cfg['start'] or type(value)!=int or value<0:raise ValueError('Invalid row')
            groups.setdefault(ch,[]).append((date.fromisoformat(d),key,value))
    result=score(groups,held,**opts)
    result.update(coverage_pct=json.loads(Path('splits/v2/manifest.json').read_text())['coverage_pct'],limitations='File-order prefix bias, unknown original skip counts, crawl-age bias. Mentor answer pending. Tuning only, June 10 to July 7 inclusive. No unseen or calibration targets.')
    Path('splits/v2/PROVISIONAL.json').write_text(json.dumps(result,indent=2))
    print('PROVISIONAL',result)
if __name__=='__main__':run()
