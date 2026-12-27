from src.ingest.view_parser import decode,whole
import csv,gzip,json,sqlite3,sys,time,msvcrt
from collections import Counter
from datetime import date
from pathlib import Path
from src.ingest.storage import psutil
from src.ingest.rules import cfg
from src.guard.archive import require_archive

def scan(db,path,channels,batch=50000,interval=500000,target=4000):
    if Path(path).name.lower()=='yt_metadata_en.jsonl.gz':
        require_archive()
    db.executescript("""pragma cache_size=-65536; pragma temp_store=file; pragma synchronous=FULL;
    create table if not exists checkpoint(k integer primary key,source text,pos integer,stats text);
    create table if not exists totals(ch text primary key,n integer,hits integer) without rowid;""")
    identity=json.dumps([str(path.resolve()),path.stat().st_size,path.stat().st_mtime_ns,cfg['cutoff'],cfg['categories']])
    state=db.execute('select source,pos,stats from checkpoint where k=1').fetchone()
    if state:
        if identity!=state[0]:raise ValueError('Source changed')
        pos=state[1]
        counts=Counter(json.loads(state[2]))
    else:
        pos=0
        counts=Counter(read=0,malformed=0,excluded_date=0,duplicates=0,unknown_channel=0,inserted=0)
        print('Building baseline from committed IDs',flush=True)
        db.execute('delete from totals')
        db.execute('insert into totals select ch,count(*),sum(case when cat in (?,?) then 1 else 0 end) from videos group by ch',cfg['categories'])
        counts['prior']=db.execute('select sum(n) from totals').fetchone()[0] or 0
        db.commit()
    if counts['candidates']>=target:
        return counts
    proc=psutil.Process()
    with gzip.open(path,'rb') as f:
        print('Seeking uncompressed byte',pos,flush=True)
        f.seek(pos)
        if f.tell()!=pos:raise RuntimeError('Checkpoint outside source')
        while True:
            increments=Counter()
            matches=Counter()
            eof=False
            for i in range(batch):
                line=f.readline()
                if not line:
                    eof=True
                    break
                counts['read']+=1
                try:
                    v=decode(line)
                    d=date.fromisoformat(v['upload_date'][:10]).isoformat()
                    if d>=cfg['cutoff']:
                        counts['excluded_date']+=1
                        continue
                    key,ch=v['display_id'],v['channel_id']
                    if not all(isinstance(x,str) and x.strip() for x in (key,ch)):raise ValueError()
                    if ch not in channels:
                        counts['unknown_channel']+=1
                        continue
                    title,views,cat=v.get('title'),v.get('view_count'),v.get('categories')
                    title=title.strip() if isinstance(title,str) else ''
                    views=whole(views)
                    if not isinstance(cat,str):cat=None
                    row=(key,ch,d,title,json.dumps(v.get('tags'),default=str),views,cat)
                    inserted=db.execute('insert into videos values(?,?,?,?,?,?,?) on conflict(id) do nothing',row).rowcount
                except (ValueError,TypeError,KeyError,UnicodeError,RecursionError):
                    counts['malformed']+=1
                    continue
                if not inserted:
                    counts['duplicates']+=1
                    continue
                increments[ch]+=1
                matches[ch]+=int(cat in cfg['categories'])
                counts['inserted']+=1
                counts['invalid_for_posts']+=int(not title or views is None)
            db.executemany('insert into totals values(?,?,?) on conflict(ch) do update set n=n+excluded.n,hits=hits+excluded.hits',[(ch,n,matches[ch]) for ch,n in increments.items()])
            check=eof or counts['read']%interval==0
            if check:
                counts['candidates']=db.execute('select count(*) from totals where 2*hits>=n').fetchone()[0]
            counts['retained']=counts['prior']+counts['inserted']
            counts['skipped']=counts['read']-counts['inserted']
            counts['peak_bytes']=max(counts['peak_bytes'],proc.memory_info().peak_wset)
            counts['gzip_offset']=f.tell()
            db.execute('insert or replace into checkpoint values(1,?,?,?)',(identity,f.tell(),json.dumps(counts)))
            db.commit()
            print('POOL CHECK' if check else 'COMMIT',dict(counts),flush=True)
            if check and counts['candidates']>=target:return counts
            if eof:raise RuntimeError('Source exhausted below 4000')
            if counts['peak_bytes']>=8*1024**3:raise MemoryError('Memory threshold')
            
def run():
    require_archive()
    lock=open('artifacts/ingest.lock','a+b')
    msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
    root=Path(r'C:\spend-it-right\data')
    with gzip.open(root/'df_channels_en.tsv.gz','rt',encoding='utf8') as f:
        channels={r['channel'] for r in csv.DictReader(f,delimiter='\t')}
    db=sqlite3.connect('file:artifacts/stage1.sqlite?mode=rw',uri=True,timeout=60)
    if db.execute('pragma journal_mode=WAL').fetchone()[0]!='wal':raise RuntimeError('WAL unavailable')
    print('Single writer WAL enabled',flush=True)
    counts=scan(db,root/'yt_metadata_en.jsonl.gz',channels)
    if db.execute('select count(*) from videos').fetchone()[0]!=counts['retained']:raise RuntimeError('Count mismatch')
    if db.execute('pragma integrity_check').fetchall()!=[('ok',)]:raise RuntimeError('Integrity failed')
    db.close()
    print('AUTO STOP integrity ok',flush=True)
    import subprocess
    subprocess.run([sys.executable,'-u','-m','src.ingest.after_prefix'],check=True)
