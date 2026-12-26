"""Reconcile the full post history against the planner's capped history."""
import json
from collections import defaultdict,Counter
from pathlib import Path
from datetime import date,timedelta
from eval.baselines.baselines import fit_history,dates,params,visibility,window,TOPIC,AVOID
from src.guard.prepare import partition,guard
from src.ingest.storage import pq
from src.ingest.rules import cfg

def span(a,b):
    return 12*(b.year-a.year)+b.month-a.month-int(b.day<a.day)

def audit():
    dev,held=partition()
    groups=defaultdict(list)
    for batch in pq.ParquetFile('data/processed/posts.parquet').iter_batches(columns=['ch','d','id','views','title','tags'],batch_size=2048):
        for ch,d,key,v,title,tags in zip(*(col.to_pylist() for col in batch.columns)):
            if ch in held:continue
            if ch not in dev or d>=cfg['cutoff'] or d<cfg['start']:raise ValueError('cohort/date')
            if type(v)!=int or v<0 or not title.strip():raise ValueError('bad outcome')
            topic=title+' '+(tags or '')
            groups[ch].append((date.fromisoformat(d),key,v,bool(TOPIC.search(topic)),bool(AVOID.search(topic))))
    guard(groups,held)
    if set(groups)!=dev:raise ValueError('cohort incomplete')
    for rows in groups.values():rows.sort(key=lambda r:(r[0],r[1]))
    frozen=json.loads(Path('reports/stage3/before_history_fix.json').read_text())
    cases=[]

    for day in dates:
        eligible=0
        hist=Counter()
        for ch,rows in sorted(groups.items()):
            result=fit_history(rows,day)
            if result is None:continue
            eligible+=1
            prior=[r for r in rows if r[0]<day]
            visible=[r for r in prior if r[0]<=day-timedelta(days=visibility['lag'])]
            latest=sorted(prior,key=lambda r:(-r[0].toordinal(),r[1]))[:cfg['history']]
            old=sum((day-r[0]).days>=visibility['lag'] for r in latest)
            if old<params['usual']:hist[str(old)]+=1
            expected=sorted(visible,key=lambda r:(-r[0].toordinal(),r[1]))[:params['usual']]
            if result!=[r[2] for r in expected]:raise ValueError('Outcome history differs')
            if old<params['usual'] or len(visible)<params['usual']:
                cases.append(dict(previous_visible=old,omitted_by_cap=len(visible)-old,plan=str(day),creator=ch,first=str(prior[0][0]),last_before=str(prior[-1][0]),pre=len(prior),usable=len(prior),visible=len(visible),lag_excluded=len(prior)-len(visible),latest_allowed=str(day-timedelta(days=visibility['lag'])),same_day=sum(r[0]==day for r in rows),later=sum(r[0]>day for r in rows),last_dev=str(rows[-1][0]),all_posts=len(rows),months=span(rows[0][0],rows[-1][0])))
        saved=frozen['plans'][str(day)]
        if eligible!=saved['eligible'] or dict(hist)!=saved['short_history']:raise ValueError((day,eligible,hist,saved))
    print('Full cohort minimum months',min(span(rows[0][0],rows[-1][0]) for rows in groups.values()))
    print('Cases',len(cases),'unique',len(set(x['creator'] for x in cases)))
    from eval.baselines.history_report import publish
    publish(cases)
if __name__=='__main__':audit()
