"""Post-stop structural audit. Read only the channel key beyond the committed prefix."""
import gzip,json,re,sqlite3
from pathlib import Path
from collections import Counter
from decimal import Decimal
from rules import cfg
from storage import psutil

# This source serializes channel_id as its second field. Fail closed on a changed layout.
HEADER=re.compile(rb'^\s*\{\s*"categories"\s*:\s*(?:"[^"\\]*"|null)\s*,\s*"channel_id"\s*:\s*"([A-Za-z0-9_-]+)"')
DAY=re.compile(rb'"upload_date"\s*:\s*"(\d{4}-\d{2}-\d{2})')
def whole(x):
    if type(x)==int and 0<=x<2**63:return x
    if isinstance(x,Decimal) and x.is_finite() and 0<=x<2**63 and x==x.to_integral_value():return int(x)
    return None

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
                v=json.loads(line,parse_float=Decimal)
            except (ValueError,UnicodeError,RecursionError):
                stats['malformed_prefix']+=1
                continue
            if not isinstance(v.get('display_id'),str) or not v['display_id'].strip():
                stats['invalid_id']+=1
                continue
            if v['upload_date'][:10]>=cfg['cutoff']:continue
            if v['channel_id']!=ch:raise ValueError('Channel mismatch')
            views=whole(v.get('view_count'))
            if views is not None and isinstance(v.get('title'),str) and v['title'].strip():
                store(v['display_id'],ch,v['upload_date'][:10],views,str(v.get('crawl_date',''))[:10])
                stats['usable']+=1
            else:stats['unusable']+=1
        if i%1000000==0:print('Structure lines',i,flush=True)
    if boundary is None:raise RuntimeError('Missing stop row')
    repeated={k:v for k,v in spans.items() if v[2]>1}
    excluded={k for k,(a,b,n) in spans.items() if a<=limit and b>limit}
    return dict(lines=i,channels=len(spans),contiguous=len(spans)-len(repeated),repeated=len(repeated),runs=sum(v[2] for v in spans.values()),boundary=boundary,boundary_span=spans[boundary],excluded=sorted(excluded),stop_line=limit,stats=dict(stats)),spans

if __name__=='__main__':
    raw=sqlite3.connect('file:artifacts/stage1.sqlite?mode=ro',uri=True)
    scan=json.loads(raw.execute('select stats from checkpoint where k=1').fetchone()[0])
    if scan['candidates']<4000:raise RuntimeError('Writer still below target')
    raw.close()
    db=sqlite3.connect('artifacts/structure.sqlite')
    db.executescript('pragma cache_size=-65536;drop table if exists outcomes;create table outcomes(id text primary key,ch,d,views integer,crawl text) without rowid;')
    def store(*row):
        db.execute('insert or ignore into outcomes values(?,?,?,?,?)',row)
    with gzip.open(r'C:\spend-it-right\data\yt_metadata_en.jsonl.gz','rb') as f:
        evidence,spans=inspect(f,scan['read'],store)
    db.commit()
    db.close()
    evidence['audit_peak_bytes']=psutil.Process().memory_info().peak_wset
    evidence['scope']='Only channel identifiers inspected after prefix. No test outcomes extracted.'
    Path('artifacts/reports/runs.json').write_text(json.dumps(spans))
    Path('outputs/structure.json').write_text(json.dumps(evidence,indent=2))
    print(evidence,flush=True)
    if evidence['audit_peak_bytes']>=8*1024**3:
        raise MemoryError('Audit exceeded the working set limit')
