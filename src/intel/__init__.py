from pathlib import Path
import json,sys,os
if not sys.flags.isolated:sys.path.insert(0,str(Path('work/stage5/deps').resolve()))
os.environ['OPENBLAS_NUM_THREADS']='1'
os.environ['MKL_NUM_THREADS']='1'
from src.ingest.rules import cfg
from src.ingest.storage import pq
settings=json.loads(Path('config/stage5.json').read_text())
out=Path('reports/stage5')
tmp=Path('work/stage5/verified')
tmp.mkdir(parents=True,exist_ok=True)
mode='PROVISIONAL'
import numpy as np
def day(d):return (np.datetime64(d,'D')-np.datetime64('2019-01-01')).astype(int).item()
start,end=map(day,settings['choose'])
cal,stop=map(day,settings['calibrate'])
lag=settings['lag']
def save(name,info):
    frozen=json.loads(Path('splits/v2/manifest.json').read_text())
    root=dict(status=mode,coverage_pct=frozen['coverage_pct'],limitations='Snapshot lag is a documented assumption; no mentor review available. Prefix order bias, unknown legacy skip counts, cumulative outcomes and cohort selection. Development only.',results=info)
    (out/name).write_text(json.dumps(root,indent=2,default=lambda x:x.item()))
