from src.ingest.view_parser import decode,whole
import csv,gzip,json,random,sqlite3,sys,re
from datetime import date,timedelta
from collections import Counter
from pathlib import Path
from src.ingest.rules import cfg as c,allowed
from src.guard.archive import require_archive

def stream(path,stats=None):
    if Path(path).name.lower()=='yt_metadata_en.jsonl.gz':
        require_archive()
    if stats is None:
        stats=Counter()
    with gzip.open(path,'rb') as f:
        for line in f:
            stats['read']+=1
            try:
                v=decode(line)
            except (ValueError,UnicodeError,RecursionError):
                stats['malformed']+=1
                continue
            if not isinstance(v,dict) or not isinstance(v.get('upload_date'),str):
                stats['malformed']+=1
                continue
            try:
                day=date.fromisoformat(v['upload_date'][:10]).isoformat()
            except ValueError:
                stats['malformed']+=1
                continue
            if not allowed(day):
                stats['excluded_date']+=1
                continue
            v['upload_date']=day
            yield v

def load_rows(db,path,followers,missing,categories,batch=100000):
    stats=Counter(read=0,kept=0,malformed=0,duplicates=0,unknown_channel=0,excluded_date=0)
    # Legacy runs have no gzip checkpoint. Replay the stream, preserving committed IDs.
    prior=db.execute('select count(*) from videos').fetchone()[0]
    stats['prior_rows']=prior
    for i,v in enumerate(stream(path,stats),1):
        if i%batch==0:
            db.commit()
            print('Pre-cutoff rows',i,flush=True)
        ch=v.get('channel_id')
        key=v.get('display_id')
        title=v.get('title')
        cat=v.get('categories')
        views=v.get('view_count')
        for field in ('channel_id','display_id','title','tags','view_count','categories'):
            value=v.get(field)
            if value is None or (isinstance(value,str) and not value.strip()):
                missing[field]+=1
        if not all(isinstance(x,str) and x.strip() for x in (ch,key)):
            stats['malformed']+=1
            continue
        if ch not in followers:
            stats['unknown_channel']+=1
            continue
        # Preserve the category denominator even when a video lacks a usable outcome.
        if not isinstance(title,str) or not title.strip():
            title=''
        views=whole(views)
        if not isinstance(cat,str) or not cat.strip():
            cat=None
        try:
            row=(key,ch,v['upload_date'],title.strip(),json.dumps(v.get('tags'),default=str),views,cat)
            result=db.execute('insert into videos values(?,?,?,?,?,?,?) on conflict(id) do nothing',row)
        except (UnicodeEncodeError,RecursionError):
            stats['malformed']+=1
            continue
        if result.rowcount==0:
            stats['duplicates']+=1
            continue
        stats['kept']+=1
        categories[cat or '(missing)']+=1
        if not title or views is None:
            stats['invalid_for_posts']+=1
    db.commit()
    if prior:
        categories.clear()
        categories.update(dict(db.execute("select coalesce(cat,'(missing)'),count(*) from videos group by cat")))
    stats['stored_total']=prior+stats['kept']
    stats['skipped']=stats['read']-stats['kept']
    print('Video scan',dict(stats),dict(categories),flush=True)
    return stats

def ingest(root):
    require_archive()
    if Path('artifacts').joinpath('INTENTIONAL_STOP').exists(): raise SystemExit('Intentional prefix stop: ingestion and replay disabled')
    db=sqlite3.connect('artifacts/stage1.sqlite')
    if db.execute('pragma journal_mode=WAL').fetchone()[0]!='wal': raise RuntimeError('WAL unavailable')
    db.execute('pragma busy_timeout=60000')
    db.executescript('pragma cache_size=-65536; pragma temp_store=file; create table if not exists videos(id text primary key,ch text,d text,title text,tags text,views integer,cat text) without rowid;')
    missing=Counter()
    categories=Counter()
    with gzip.open(root/'df_channels_en.tsv.gz','rt',encoding='utf8') as f:
        followers={r['channel']:r['subscribers_cc'] for r in csv.DictReader(f,delimiter='\t')}
    stats=load_rows(db,root/'yt_metadata_en.jsonl.gz',followers,missing,categories)
    print(categories,missing)
    if not set(c['categories'])<=categories.keys():
        raise ValueError('Check category spelling')
    # All earlier videos count for category share, including those before the study window.
    pool=[r[0] for r in db.execute('select ch from videos group by ch having 2*sum(case when cat in (?,?) then 1 else 0 end)>=count(*) order by ch',c['categories'])]
    rng=random.Random(c['seed'])
    sample=rng.sample(pool,c['sample'])
    db.execute('create temp table candidates(ch text primary key)')
    db.executemany('insert into candidates values(?)',[(x,) for x in sample])
    db.executescript("""drop table if exists posts;
    create table posts as select videos.* from videos join candidates using(ch) where d>='"""+date.fromisoformat(c['start']).isoformat()+"""' and title<>'' and views is not null;
    create index by_creator on posts(ch,d,id);
    drop table if exists creators;
    create table creators(ch text primary key,followers integer,band integer,price integer);""")
    db.execute('drop table if exists shares')
    db.execute('create table shares as select ch,count(*) as denominator,sum(case when cat in (?,?) then 1 else 0 end) as numerator from videos join candidates using(ch) group by ch',c['categories'])
    qualified=[]
    for ch,n,a,b in db.execute('select ch,count(*),min(d),max(d) from posts group by ch order by ch'):
        if n>=c['minimum'] and date.fromisoformat(b)>=date.fromisoformat(a)+timedelta(days=365):
            qualified.append(ch)
    for ch in rng.sample(qualified,min(len(qualified),c['keep'])):
        count=int(followers[ch])
        band,price=max(pair for pair in c['bands'] if count>=pair[0])
        db.execute('insert into creators values(?,?,?,?)',(ch,count,band,price))
    db.execute('delete from posts where ch not in (select ch from creators)')
    # Retain staging for recovery and category-share evidence.
    db.commit()
    print('Pool, qualified',len(pool),len(qualified))
    print('Posts, dates, missing tags',db.execute("select count(*),min(d),max(d),sum(tags='null') from posts").fetchone())
    bands=list(db.execute('select band,count(*) from creators group by band'))
    print('Bands',bands)
    checks={'creators':sum(n for _,n in bands)>=300,'bands':len(bands)>=3}
    examples={True:[],False:[]}
    for day in c['tuning']:
        start=(date.fromisoformat(day)-timedelta(days=c['days'])).isoformat()
        total=0
        for ch, in db.execute('select ch from creators order by ch'):
            rows=list(db.execute('select d,title,tags from posts where ch=? and d<? order by d desc,id limit ?',(ch,day,c['history'])))
            active=sum(d>=start for d,_,_ in rows)
            if active<c['activity']:
                continue
            texts=[(t+' '+tags).lower() for _,t,tags in rows]
            relevant=sum(bool(re.search(r'\b(gaming|gameplay|headset|headphones|review|unboxing|pc build|esports|minecraft|fortnite)\b',s)) for s in texts)
            unsafe=sum(bool(re.search(r'\b(gore|adult|nsfw|violent|violence|blood|kill|murder)\b',s)) for s in texts)
            fit=relevant>=len(rows)*c['fit'] and unsafe<=len(rows)*c['avoid']
            total+=fit
            if len(examples[fit])<20:
                examples[fit].append([day,ch,active,relevant,unsafe,len(rows),rows[0][1]])
        print(day,total)
        checks[day]=total>=c['warning']
    for fit,rows in examples.items():
        with open(f'artifacts/reports/fit_{fit}.csv','w',encoding='utf8',newline='') as f:
            writer=csv.writer(f)
            writer.writerow(['date','channel','active','relevant','avoid','history','latest_title'])
            writer.writerows(rows)
        checks[str(fit)]=len(rows)==20
    from src.ingest.storage import export
    peak=export(db)
    print('Peak working set bytes',peak)
    checks['memory']=peak<8*1024**3
    checks['cutoff']=db.execute('select count(*) from posts where d>=?',(c['cutoff'],)).fetchone()[0]==0
    checks['posts']=db.execute('select count(*) from (select ch from posts group by ch having count(*)<?)',(c['minimum'],)).fetchone()[0]==0
    checks['history']=all(date.fromisoformat(b)>=date.fromisoformat(a)+timedelta(days=365) for a,b in db.execute('select min(d),max(d) from posts group by ch'))
    checks['required']=db.execute("select count(*) from posts where title='' or views is null or d is null").fetchone()[0]==0
    checks['followers']=db.execute('select count(*) from creators where followers is null or followers<0').fetchone()[0]==0
    from src.ingest.acceptance import audit
    verified,metrics=audit(db)
    for name,passed in verified.items():
        checks[name]=checks.get(name,True) and passed
    summary=dict(scan=dict(stats),categories=dict(categories),metrics=metrics,checks=checks,bands=bands,missing=dict(missing),peak_bytes=peak,counts=db.execute('select count(*),min(d),max(d) from posts').fetchone())
    Path('artifacts/reports/stage1_summary.json').write_text(json.dumps(summary,indent=2))

    print(json.dumps(summary,indent=2),flush=True)
    for k,v in checks.items():
        print(k,'PASS' if v else 'FAIL')
    return all(checks.values())

if __name__=='__main__':
    if sys.argv[1:]==['--expand-to-4000']:
        from src.ingest.expand_pool import run
        run()
    else:
        raise SystemExit('Use the approved --expand-to-4000 checkpointed workflow')
