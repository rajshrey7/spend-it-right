import sqlite3,csv
from pathlib import Path
from collections import defaultdict
from src.ingest.rules import cfg



def publish(cases):
    db=sqlite3.connect('file:artifacts/structure.sqlite?mode=ro&immutable=1',uri=True)
    ids=sorted({x['creator'] for x in cases})
    found=defaultdict(list)
    marks=','.join('?' for _ in ids)
    for ch,d,v,t in db.execute(f'select ch,d,views,title_ok from outcomes where ch in ({marks}) and d<?',(*ids,cfg['cutoff'])):
        found[ch].append((d,v,t))
    db.close()
    for row in cases:
        ch=row['creator']
        prior=[(d,v,t) for d,v,t in found[ch] if d<row['plan']]
        row['first_raw']=min(d for d,v,t in prior)
        row['last_raw']=max(d for d,v,t in prior)
        row['raw_prior']=len(prior)
        row['outside_start']=sum(d<cfg['start'] for d,v,t in prior)
        window=[(d,v,t) for d,v,t in prior if d>=cfg['start']]
        row['study_prior']=len(window)
        row['bad_views']=sum(v is None for d,v,t in window)
        row['bad_title_only']=sum(v is not None and not t for d,v,t in window)
        row['counts_ok']=sum(v is not None for d,v,t in window)
        if row['counts_ok']-row['bad_title_only']!=row['pre'] or row['pre']!=row['visible']+row['lag_excluded']:
            raise ValueError(('reconcile',row))
        row['used']=min(10,row['visible'])
        row['older_unused']=max(0,row['visible']-10)
        row['reason']='Latest 30 were too recent' if not row['previous_visible'] else 'Fit history cap hid earlier visible outcomes'
    out=Path('outputs/stage3')
    with (out/'history.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(cases[0]))
        w.writeheader()
        w.writerows(cases)
    data=['# Visible history by creator and tuning date','','Frozen v2 development subset. File-order prefix covers 16.7150% of reference channels. Legacy exclusion counters are unavailable. Seven-day snapshot assumption pending review. All dates in 2019 unless shown in full.','', 'Raw prior is the deduplicated pre-date source count including pre-study posts. Outside is the number before October 1, 2016. Bad view and title-only exclusions are disjoint and within the study. Usable views counts all valid in-window outcomes before title exclusions. Pre is the retained post count after both checks. Lag excludes the six earlier dates immediately before the plan. Same-day and later posts never enter Pre. The planner uses the latest ten visible results. Zero views count as usable.','','First and last below are the first and last retained posts before the plan. Last dev and months describe full cohort qualification through August 4. The CSV adds raw first and last dates and future exclusion counts.']
    for day in cfg['tuning']:
        data.extend(['','## '+day,'','| Creator | First | Last | Raw prior | Outside | Bad views | Bad title only | Pre | Usable views | Lag | Visible | Old visible | Last dev | Months |','|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|'])
        for r in cases:
            if r['plan']==day:data.append('| '+' | '.join(str(r[k]) for k in ['creator','first','last_before','raw_prior','outside_start','bad_views','bad_title_only','pre','counts_ok','lag_excluded','visible','previous_visible','last_dev','months'])+' |')
    (out/'history.md').write_text('\n'.join(data),encoding='utf8')
    print('Range',min(x['visible'] for x in cases),max(x['visible'] for x in cases),'zero',sum(x['previous_visible']==0 for x in cases),'zero channels',len(set(x['creator'] for x in cases if x['previous_visible']==0)))
    for day in cfg['tuning']:
        rows=[x for x in cases if x['plan']==day]
        print(day,len(rows),sum(x['previous_visible']==0 for x in rows),min(x['visible'] for x in rows),sum(x['bad_views'] for x in rows))
    print('minimum months',min(r['months'] for r in cases))
