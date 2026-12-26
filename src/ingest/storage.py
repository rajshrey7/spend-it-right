import sys
from pathlib import Path
if not sys.flags.isolated:sys.path.insert(0,str(Path('work')/'deps'))
import pyarrow as pa
import pyarrow.parquet as pq
import psutil

def export(db):
    destination=Path('data/processed')
    destination.mkdir(parents=True,exist_ok=True)
    for table,fields in [('posts',[('id',pa.string()),('ch',pa.string()),('d',pa.string()),('title',pa.string()),('tags',pa.string()),('views',pa.int64()),('cat',pa.string())]),('creators',[('ch',pa.string()),('followers',pa.int64()),('band',pa.int64()),('price',pa.int64())])]:
        schema=pa.schema(fields)
        cursor=db.execute(f'select * from {table} order by ch')
        tmp=destination/(table+'.partial')
        with pq.ParquetWriter(tmp,schema) as writer:
            while rows:=cursor.fetchmany(2000):
                writer.write_table(pa.Table.from_arrays(list(zip(*rows)),schema=schema))
        tmp.replace(destination/(table+'.parquet'))
    memory=psutil.Process().memory_info()
    return getattr(memory,"peak_wset",memory.rss)
