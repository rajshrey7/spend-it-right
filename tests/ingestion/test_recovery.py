import unittest,tempfile,gzip,json,sqlite3
from pathlib import Path
from collections import Counter
from src.ingest.prepare_youniverse import load_rows
from src.ingest.finish_stage1 import months

class Recovery(unittest.TestCase):
    def test_replay(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'rows.gz'
            with gzip.open(path,'wt') as f:
                for key in ['a','b']:
                    print(json.dumps(dict(display_id=key,channel_id='x',upload_date='2019-01-01',categories='Gaming',title='x',view_count=1)),file=f)
            db=sqlite3.connect(':memory:')
            db.execute('create table videos(id text primary key,ch,d,title,tags,views,cat)')
            db.execute("insert into videos values('a','x','2019-01-01','original','null',1,'Gaming')")
            cats=Counter()
            stats=load_rows(db,path,{'x':1},Counter(),cats)
            self.assertEqual(stats['stored_total'],2)
            self.assertEqual(cats['Gaming'],2)
            self.assertEqual(db.execute("select title from videos where id='a'").fetchone()[0],'original')
            self.assertEqual(months('2018-06-11','2019-06-10'),11)
            self.assertEqual(months('2018-06-11','2019-06-11'),12)
