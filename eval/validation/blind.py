from src.trend.data import *
from src.ingest.acceptance import TOPIC,AVOID
import hashlib,csv,random

def run():
    rng=random.Random(42); samples={}; totals=Counter()
    for ch,d,title,raw in posts(['ch','d','title','tags']):
        if day(d)>=start:continue
        alias=hashlib.sha256(('stage6-'+ch).encode()).hexdigest()
        side=int(alias[0],16)%2
        text=title+' '+(raw or '')
        group='avoid' if AVOID.search(text) else 'topic' if TOPIC.search(text) else 'other'
        limit={'avoid':25,'topic':40,'other':35}[group]
        k=(side,group); totals[k]+=1
        buf=samples.setdefault(k,[])
        row=(alias[:16],title,raw or '')
        if len(buf)<limit:buf.append(row)
        else:
            j=rng.randrange(totals[k])
            if j<limit:buf[j]=row
    rows=[row for group in samples.values() for row in group]
    assert len(rows)==len(set(rows))==200
    rng.shuffle(rows)
    with (out/'brief_titles.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f);w.writerow(['creator_pseudonym','title','tags']);w.writerows(rows)
    report('sampling.json',dict(seed=42,labels='pending human review',partitions='first hexadecimal digit of pseudonym modulo 2; 0 calibration, 1 blind audit',population={str(k):v for k,v in totals.items()},per_partition=dict(avoid=25,topic=40,other=35)))
if __name__=='__main__':run()
