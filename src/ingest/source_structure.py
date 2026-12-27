"""Post-stop structural audit. Read only the channel key beyond the committed prefix."""
import gzip,json,re,sqlite3
from pathlib import Path
from collections import Counter
from src.ingest.view_parser import decode,whole,normalize
from src.ingest.rules import cfg
from src.ingest.storage import psutil

# This source serializes channel_id as its second field. Fail closed on a changed layout.
HEADER=re.compile(rb'^\s*\{\s*"categories"\s*:\s*(?:"[^"\\]*"|null)\s*,\s*"channel_id"\s*:\s*"([A-Za-z0-9_-]+)"')
DAY=re.compile(rb'"upload_date"\s*:\s*"(\d{4}-\d{2}-\d{2})')
def inspect(stream,limit,store):
    spans={}
    last=None
    boundary=None
    stats=Counter()
    for i,line in enumerate(stream,1):
        m=HEADER.match(line)
        if not m:raise ValueError(f'Channel structure unverified at line {i}')
        ch=m[1].decode('ascii')
        if ch!=last:
            if ch not in spans:spans[ch]=[i,i,0]
            spans[ch][2]+=1
            last=ch
        spans[ch][1]=i
        if i==limit:boundary=ch
        # Only the identifier is inspected outside the retained source prefix.
        if i<=limit:
            day=DAY.search(line)
            if day is None or day[1].decode()>=cfg['cutoff']:continue
            try:
                v=decode(line)
            except (ValueError,UnicodeError,RecursionError):
                stats['malformed_prefix']+=1
                continue
            if not isinstance(v.get('display_id'),str) or not v['display_id'].strip():
                stats['invalid_id']+=1
                continue
            if v['upload_date'][:10]>=cfg['cutoff']:continue
            if v['channel_id']!=ch:raise ValueError('Channel mismatch')
            views,reason=normalize(v.get('view_count'))
            title_ok=isinstance(v.get('title'),str) and bool(v['title'].strip())
            store(v['display_id'],ch,v['upload_date'][:10],views,str(v.get('crawl_date',''))[:10],i,reason,int(title_ok))
            stats['usable' if views is not None and title_ok else 'unusable']+=1
        if i%1000000==0:print('Structure lines',i,flush=True)
    if boundary is None:raise RuntimeError('Missing stop row')
    repeated={k:v for k,v in spans.items() if v[2]>1}
    excluded={k for k,(a,b,n) in spans.items() if a<=limit and b>limit}
    return dict(lines=i,channels=len(spans),contiguous=len(spans)-len(repeated),repeated=len(repeated),runs=sum(v[2] for v in spans.values()),boundary=boundary,boundary_span=spans[boundary],excluded=sorted(excluded),stop_line=limit,stats=dict(stats)),spans

if __name__=='__main__':
    from src.guard.archive import require_archive
    require_archive()
    raw=sqlite3.connect('file:artifacts/stage1.sqlite?mode=ro',uri=True)
    scan=json.loads(raw.execute('select stats from checkpoint where k=1').fetchone()[0])
    if scan['candidates']<4000:raise RuntimeError('Writer still below target')
    if scan['prior']!=8200000:raise RuntimeError('Legacy cohort size changed')
    source=json.loads(raw.execute('select source from checkpoint where k=1').fetchone()[0])
    raw.close()
    db=sqlite3.connect('artifacts/structure.sqlite',uri=True)
    from src.ingest.recovery import initialize,reconcile
    path=Path(source[0])
    if [path.stat().st_size,path.stat().st_mtime_ns]!=source[1:3]:raise RuntimeError('Source identity mismatch')
    initialize(db)
    def store(*row):
        db.execute('insert into outcomes values(?,?,?,?,?,?,?,?) on conflict(id) do nothing',row)
    with gzip.open(path,'rb') as f:
        evidence,spans=inspect(f,scan['read'],store)
    db.commit()
    db.execute("attach database 'file:artifacts/stage1.sqlite?mode=ro' as raw")
    evidence['recovery']=reconcile(db,scan)
    distinct=db.execute('select count(distinct ch) from raw.videos').fetchone()[0]
    import csv
    with gzip.open(path.with_name('df_channels_en.tsv.gz'),'rt',encoding='utf8') as f:
        reference=len({row['channel'] for row in csv.DictReader(f,delimiter='\t')})
    evidence['coverage_pct']=100*distinct/reference
    evidence['recovery']['coverage_pct']=evidence['coverage_pct']
    evidence['recovery']['limitations']='File-order prefix bias. Original skipped and malformed counts unavailable.'
    Path('outputs/recovery.json').write_text(json.dumps(evidence['recovery'],indent=2))
    db.close()
    evidence['audit_peak_bytes']=psutil.Process().memory_info().peak_wset
    evidence['scope']='Only channel identifiers inspected after prefix. No test outcomes extracted.'
    Path('artifacts/reports/runs.json').write_text(json.dumps(spans))
    Path('outputs/structure.json').write_text(json.dumps(evidence,indent=2))
    print('View recovery by cohort',json.dumps(evidence['recovery']),flush=True)
    print('Boundary audit', {k:v for k,v in evidence.items() if k!='excluded'},'crossing channels',len(evidence['excluded']),flush=True)
    if not evidence['recovery']['passed']:raise RuntimeError('Reconciliation failed. Tag blocked.')
    if evidence['audit_peak_bytes']>=8*1024**3:
        raise MemoryError('Audit exceeded the working set limit')

