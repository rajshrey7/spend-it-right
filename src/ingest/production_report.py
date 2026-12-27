"""Generate Stage 1 evidence only after the export and independent audit exit."""
from pathlib import Path
import csv,json,re,sys
from src.ingest.storage import psutil,pq
from src.ingest.rules import cfg
from src.ingest.acceptance import TOPIC,AVOID
from datetime import date,timedelta

out=Path('outputs')
logs=Path('artifacts/reports')

def read(name):
    from src.guard.archive import require_archive
    require_archive()
    with (out/name).open(encoding='utf-8-sig',newline='') as f:
        return list(csv.DictReader(f))

def report():
    result=json.loads((out/'acceptance.json').read_text())
    stats=result['metrics']
    people=read('creators.csv')
    lines=['# Stage 1 production audit','','Category denominator and post-quality rules approved by Shreyansh on 2026-12-25.','','Malformed and skipped source counts are unavailable for the original run. This prevents reconciling all raw exclusions and measuring their impact on the sampling pool. Retained rows can be checked independently.','','Preliminary keyword fit uses the latest 30 earlier posts, at least 3 in 28 days, at least 40% relevant and at most 10% avoided. The cohort is selected across development, so earlier counts can reflect later cohort qualification.','','| Requirement | Result | Evidence |','|---|---|---|']
    def add(label,ok,detail):
        lines.append(f"| {label} | {'PASS' if ok else 'FAIL'} | {detail} |")
    n=len(people)
    add('At least 300 creators',n==stats['creators'] and n>=300,n)
    for col,limit in [('posts',40),('complete_months',12),('share',0.5)]:
        values=sorted(float(p[col] or 0) for p in people)
        add(f'{col} ≥ {limit}',bool(values) and min(values)>=limit,f"Minimum {values[0]:.6g}, maximum {values[-1]:.6g}, below limit {sum(x<limit for x in values)}")
    add('At least three price bands',len(stats['bands'])>=3,', '.join(f'From {band:,} followers — {count:,}' for band,count in stats['bands']))
    add('Pre-cutoff posts',result['checks']['cutoff'],stats['posts_dates'])
    add('Required fields',all(stats['missing'][t][k]==0 for t,keys in [('posts',['id','ch','d','title','views']),('creators',['ch','followers','band','price'])] for k in keys),stats['missing'])
    for day in cfg['tuning']:
        count=next(v[day] for v in stats.values() if isinstance(v,dict) and day in v)
        add(day,count>=100,f'{count} eligible')
    logs_text=(logs/'run_manual.log').read_text(errors='replace')+(logs/'finish.log').read_text(errors='replace')
    peaks=[int(x) for x in re.findall(r'Peak [^\r\n]*?bytes\s+(\d+)',logs_text)]
    peaks.append(result['audit_peak_bytes'])
    add('Peak working set below 8 GiB',len(peaks)>=2 and max(peaks)<8*1024**3,f'Ingestion and audit process peaks in bytes {peaks}')
    for flag in (True,False):
        name='accepted' if flag else 'rejected'
        rows=read(name+'.csv')
        valid=True
        for row in rows:
            active,relevant,avoided,history=map(int,list(row.values())[2:6])
            valid &= active>=cfg['activity'] and history>0 and ((relevant>=cfg['fit']*history and avoided<=cfg['avoid']*history)==flag)
        add(name,len(rows)==20 and valid,f'{len(rows)} examples')
    lines.extend(['','See creators.csv for individual date spans and category fractions. The example files contain activity, relevant and avoided post counts and the latest title.','', 'Stage 1 remains open for team review.'])
    (out/'Stage1.md').write_text('\n'.join(lines),encoding='utf8')
    print('\n'.join(lines),flush=True)

if __name__=='__main__':
    if len(sys.argv)>1:
        proc=psutil.Process(int(sys.argv[1]))
        if 'src.ingest.finish_stage1' not in proc.cmdline():
            raise RuntimeError('Unexpected audit process')
        print('Waiting for audit',proc.pid,flush=True)
        if proc.wait():
            raise RuntimeError('Audit failed. Inspect finish-error.log')
    report()

