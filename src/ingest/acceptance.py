import json,re
from pathlib import Path
from src.ingest.rules import cfg

def keywords(name=None):
    data=json.loads(Path('config/briefs.json').read_text())
    brief=data['briefs'][name or data['default']]
    def compile_list(terms):
        if not terms or not all(t.strip() for t in terms):raise ValueError('Empty keyword')
        return re.compile(r'\b('+'|'.join(map(re.escape,terms))+r')\b',re.I)
    return compile_list(brief['topic']),compile_list(brief['avoid'])

TOPIC,AVOID=keywords()

def audit(db):
    for name,pattern in [('on_topic',TOPIC),('avoid_content',AVOID)]:
        db.create_function(name,2,lambda title,tags,p=pattern:int(bool(p.search(title+' '+(tags or '')))))
    queries=[s for s in Path(__file__).with_name('acceptance.sql').read_text().split(';') if s.strip()]
    args=dict(cfg,window=f"-{cfg['days']} days")
    creators,short,brief,bands=[db.execute(q,args).fetchone()[0] for q in queries[:4]]
    counts={day:db.execute(queries[4],dict(args,plan=day)).fetchone()[0] for day in cfg['tuning']}
    checks={'creators':creators>=300,'posts':creators>0 and short==0,'history':creators>0 and brief==0,'bands':bands>=3}
    checks.update({day:n>=cfg['warning'] for day,n in counts.items()})
    return checks,dict(creators=creators,below_minimum=short,below_year=brief,band_count=bands,preliminary_eligible=counts)

def check_exports(folder,report):
    if Path(folder).parts[-2:]==("data","processed"):
        from src.guard.archive import require_archive
        require_archive()
    import sqlite3
    from src.ingest.storage import pq
    with sqlite3.connect(':memory:') as db:
        db.executescript('create table creators(ch text primary key,followers integer,band integer,price integer); create table posts(id text primary key,ch text,d text,title text,tags text,views integer,cat text);')
        for name in ('creators','posts'):
            parquet=pq.ParquetFile(folder/(name+'.parquet'))
            for batch in parquet.iter_batches(batch_size=2000):
                marks=','.join('?' for _ in batch.schema.names)
                db.executemany(f'insert into {name} values({marks})',zip(*(column.to_pylist() for column in batch.columns)))
        checks,metrics=audit(db)
        checks['cutoff']=db.execute('select count(*) from posts where d>=? or d is null',(cfg['cutoff'],)).fetchone()[0]==0
        metrics['posts_dates']=db.execute('select count(*),min(d),max(d) from posts').fetchone()
        metrics['bands']=db.execute('select band,count(*) from creators group by band').fetchall()
        metrics['missing']={table:{name:db.execute(f"select count(*) from {table} where {name} is null or trim({name}) in ('','null')").fetchone()[0] for _,name,*_ in db.execute(f'pragma table_info({table})')} for table in ('creators','posts')}
        report.write_text(json.dumps(dict(checks=checks,metrics=metrics),indent=2))
        for key,value in checks.items():
            print(key,'PASS' if value else 'FAIL')
        print(metrics)
        return all(checks.values())

if __name__=='__main__':
    raise SystemExit(0 if check_exports(Path('data/processed'),Path('artifacts/reports/parquet_acceptance.json')) else 1)
