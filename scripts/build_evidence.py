"""Optional UI evidence refresh from the verified development projection only."""
from src.ingest.storage import pq
from src.planner.integrity import verify_projection
from src.planner.portfolio import snapshots
from app.resilience import labels
from pathlib import Path
import json,gzip,itertools,statistics
from datetime import date

def build():
    verify_projection()
    ids=sorted(pq.read_table('work/development/creators.parquet',columns=['ch'])['ch'].to_pylist())
    alias={k:f'C{i:04}' for i,k in enumerate(ids,1)}
    assert len(alias)==1350
    days={s:date.fromisoformat(s).toordinal() for s in labels()}
    assert max(days.values())+28<=date(2019,8,5).toordinal()
    out={s:{} for s in days}
    rows=(row for b in pq.ParquetFile('work/development/posts.parquet').iter_batches(columns=['ch','d','id','views']) for row in zip(*(a.to_pylist() for a in b.columns)))
    for ch,group in itertools.groupby(rows,lambda r:r[0]):
        k=alias[ch]
        hist=sorted((date.fromisoformat(d).toordinal(),key,v) for _,d,key,v in group)



        for s,t in days.items():
            if k not in labels()[s]: continue
            prior=[[d-t,v] for d,_,v in hist if d<t-7][-12:]
            after=[(d-t+1,v) for d,_,v in hist if t<=d<t+28][:3]
            assert [v for d,v in after]==labels()[s][k][:len(after)], (s,k,after,labels()[s][k])
            assert not any(labels()[s][k][len(after):])
            out[s][k]=[prior,[d for d,v in after]]
    assert all(out[s].keys()==labels()[s].keys() for s in days)
    Path('app/evidence.json.gz').write_bytes(gzip.compress(json.dumps(out,separators=(',',':')).encode(),mtime=0))
if __name__=='__main__':build()
