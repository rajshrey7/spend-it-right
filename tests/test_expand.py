import unittest,sqlite3,gzip,json,tempfile
from pathlib import Path
from src.ingest.expand_pool import scan

class Expansion(unittest.TestCase):
    def test_replay_and_checkpoint(self):
        with tempfile.TemporaryDirectory() as tmp:
            src=Path(tmp)/'fixture.gz'
            with gzip.open(src,'wt') as f:
                print('bad',file=f)
                for i in range(7):
                    print(json.dumps(dict(channel_id=str(i),display_id=str(i),upload_date='2019-07-01',categories='Gaming')),file=f)
            db=sqlite3.connect(':memory:')
            db.execute('create table videos(id text primary key,ch,d,title,tags,views,cat)')
            db.execute("insert into videos values('0','0','2019-07-01','preserved','',0,'Gaming')")
            ids=set(map(str,range(7)))
            a=scan(db,src,ids,1,2,3)
            self.assertEqual((a['duplicates'],a['malformed'],a['read'],a['retained']),(1,1,4,3))
            self.assertEqual(scan(db,src,ids,1,2,3),a)
            b=scan(db,src,ids,1,2,5)
            self.assertEqual((b['read'],b['retained']),(6,5))
            self.assertEqual(db.execute('select title from videos where id=?',('0',)).fetchone()[0],'preserved')
