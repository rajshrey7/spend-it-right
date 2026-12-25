from stage5 import cfg,day,np,Path,json,start,lag,pq
from stage2.prepare import partition
from collections import Counter
import pyarrow.dataset as ds

work=Path('work/stage6')
out=Path('reports/stage6')
for folder in (out,work): folder.mkdir(exist_ok=True,parents=True)
origins=[day(d) for d in cfg['tuning']]
first=day(cfg['start'])
weeks=list(range(start-7*((start-first)//7),origins[-1]+22,7))
ref=json.loads(Path('reports/stage3/scores.json').read_text())
def posts(columns):
    dev,held=partition()
    assert len(dev)==1350 and len(held)==150 and not dev&held
    table=ds.dataset('data/processed/posts.parquet')
    where=ds.field('ch').isin(sorted(dev)) & (ds.field('d')<cfg['cutoff']) & (ds.field('d')>=cfg['start'])
    for batch in table.to_batches(columns=columns,filter=where,batch_size=4096,use_threads=False):
        yield from zip(*(c.to_pylist() for c in batch.columns))

def tags(raw):
    words=json.loads(raw or 'null') or []
    if isinstance(words,str):words=words.split(',')
    return {w.strip().lower() for w in words if isinstance(w,str) and w.strip()}

def write(path,obj):
    path.write_text(json.dumps(obj,indent=2,ensure_ascii=False,default=lambda v:v.item()),encoding='utf8')

def report(name,results):
    write(out/name,dict(status='PROVISIONAL',prefix_pct=ref['coverage_pct'],results=results))

