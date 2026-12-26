from src.intel import cfg,day,np,Path,json,start,lag,pq
from src.guard.prepare import partition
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
    from src.planner.snapshot import development,stream
    ids,_=development()
    yield from stream(ids,columns)

def tags(raw):
    words=json.loads(raw or 'null') or []
    if isinstance(words,str):words=words.split(',')
    return {w.strip().lower() for w in words if isinstance(w,str) and w.strip()}

def write(path,obj):
    path.write_text(json.dumps(obj,indent=2,ensure_ascii=False,default=lambda v:v.item()),encoding='utf8')

def report(name,results):
    write(out/name,dict(status='PROVISIONAL',prefix_pct=ref['coverage_pct'],results=results))

