"""One-time development projection for the authorized build host. Never package the full source."""
from src.planner.snapshot import development,stream
from src.ingest.storage import pa,pq
from pathlib import Path

def export():
    ids,people=development()
    dest=Path('work/development_copy')
    dest.mkdir(exist_ok=False)
    pq.write_table(pa.Table.from_pylist(people),dest/'creators.parquet')
    columns=['ch','d','id','views','title','tags','cat']
    names=['ch','d','id','views','title','tags','cat']
    schema=pa.schema([(name,pa.int64() if name=='views' else pa.string()) for name in names])
    chunk=[]
    with pq.ParquetWriter(dest/'posts.parquet',schema) as writer:
        for r in stream(ids,columns):
            chunk.append(r)
            if len(chunk)==4096:
                writer.write_table(pa.Table.from_arrays(list(zip(*chunk)),schema=schema))
                chunk.clear()
        if chunk:writer.write_table(pa.Table.from_arrays(list(zip(*chunk)),schema=schema))
    print(len(people),'development creators exported')
if __name__=='__main__':export()
