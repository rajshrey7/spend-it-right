from pathlib import Path

"""Wait for one named Windows ingestion. Only open the database after exit."""
import csv,json,sqlite3,sys,subprocess,time,shutil
from datetime import date
from pathlib import Path
from src.ingest.storage import psutil,export
from src.ingest.rules import cfg
from src.ingest.acceptance import check_exports
from src.ingest.prepare_youniverse import stream
from collections import Counter

reports=Path('artifacts/reports')
dest=Path('outputs')
source=Path(r'C:\spend-it-right\data\yt_metadata_en.jsonl.gz')

def write(name,header,rows):
    with (dest/name).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f)
        w.writerow(header)
        w.writerows(rows)

def months(a,b):
    a,b=map(date.fromisoformat,(a,b))
    return 12*(b.year-a.year)+b.month-a.month-int(b.day<a.day and not (a.month==2 and a.day==29 and b.month==2 and b.day==28))

def category_counts(channels):
    # The legacy run drops videos. Count categories independently from the raw stream.
    seen=set()
    counts={ch:[0,0] for ch in channels}
    stats=Counter()
    for v in stream(source,stats):
        ch=v.get('channel_id')
        key=v.get('display_id')
        if not isinstance(ch,str) or ch not in counts or not isinstance(key,str) or not key.strip() or key in seen:
            continue
        seen.add(key)
        counts[ch][0]+=int(v.get('categories') in cfg['categories'])
        counts[ch][1]+=1
    print('Independent scan',dict(stats),flush=True)
    return counts

def finish(pid):
    from src.guard.archive import require_archive
    require_archive()
    proc=psutil.Process(pid)
    if 'src.ingest.prepare_youniverse' not in proc.cmdline():
        raise RuntimeError('Unexpected process')
    print('Waiting for',pid,flush=True)
    result=proc.wait()
    print('Exit',result,flush=True)
    if result:
        log=(reports/'run_manual.log').read_text(errors='replace')
        if 'Traceback' not in log or not any(s in log.split('Traceback')[-1] for s in ('JSONDecodeError','UnicodeDecodeError','AttributeError','KeyError','ValueError','TypeError','OverflowError')):
            raise RuntimeError('Inspect exit and logs before retry')
        if any('src.ingest.prepare_youniverse' in (p.info['cmdline'] or []) for p in psutil.process_iter(['cmdline'])):
            raise RuntimeError('Another writer active')
        print('Resuming with committed video IDs',flush=True)
        result=subprocess.run([sys.executable,'-u','-m','src.ingest.prepare_youniverse']).returncode
        if result not in (0,1) or not (reports/'stage1_summary.json').exists():
            raise RuntimeError('Resume failed')
    with sqlite3.connect('file:artifacts/stage1.sqlite?mode=ro',uri=True) as db:
        db.execute('pragma temp_store=file')
        db.execute('pragma cache_size=-32768')
        print('Export peak bytes',export(db),flush=True)
        rows=db.execute('select ch,count(*),min(d),max(d),band,price from posts join creators using(ch) group by ch order by ch').fetchall()
        stored=dict((ch,(n,d)) for ch,n,d in db.execute('select ch,numerator,denominator from shares')) if result else {}
    report=dest/'acceptance.json'
    check_exports(Path('data/processed'),report)
    evidence=json.loads(report.read_text())
    print('Acceptance peak bytes',psutil.Process().memory_info().peak_wset,flush=True)
    for flag in (True,False):
        shutil.copyfile(reports/f'fit_{flag}.csv',dest/('accepted.csv' if flag else 'rejected.csv'))
    counts=stored or category_counts([r[0] for r in rows])
    details=[]
    for ch,n,a,b,band,price in rows:
        hits,total=counts[ch]
        details.append([ch,n,a,b,months(a,b),band,price,hits,total,hits/total if total else None])
    write('creators.csv',['channel','posts','first','last','complete_months','band','price','matching','denominator','share'],details)
    evidence['checks']['category_share']=bool(details) and all(r[-1] is not None and r[-1]>=0.5 for r in details)
    evidence['checks']['calendar_months']=bool(details) and all(r[4]>=12 for r in details)
    evidence['audit_peak_bytes']=psutil.Process().memory_info().peak_wset
    report.write_text(json.dumps(evidence,indent=2))
    print(json.dumps(evidence,indent=2),flush=True)

if __name__=='__main__':
    if Path('artifacts').joinpath('INTENTIONAL_STOP').exists(): raise SystemExit('Intentional prefix stop: ingestion and replay disabled')
    finish(int(sys.argv[1]))


