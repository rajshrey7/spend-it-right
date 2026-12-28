import unittest,gzip,json,tempfile,sqlite3
from collections import Counter
from pathlib import Path
from src.ingest.prepare_youniverse import load_rows
from src.ingest.storage import export,pq
from unittest.mock import patch

class StorageTests(unittest.TestCase):
    def test_fixture(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            db=sqlite3.connect(root/'fixture.db')
            self.assertEqual(db.execute('pragma journal_mode=wal').fetchone()[0],'wal')
            db.executescript('create table videos(id text primary key,ch,d,title,tags,views,cat); create table creators(ch,followers,band,price); insert into creators values("abc",10000,10000,12000);')
            v=dict(upload_date='2019-08-04',channel_id='abc',display_id='1',title='Gaming',view_count=0,categories='Science & Technology')
            with gzip.open(root/'input.gz','wt') as f:
                for line in ['{','null',json.dumps(v),json.dumps(v),json.dumps(dict(v,upload_date='2019-08-05'))]:
                    print(line,file=f)
            categories=Counter()
            stats=load_rows(db,root/'input.gz',{'abc':10000},Counter(),categories,1)
            self.assertEqual([stats[k] for k in ('read','kept','skipped','malformed','duplicates','excluded_date')],[5,1,4,2,1,1])
            self.assertEqual(categories,{'Science & Technology':1})
            self.assertFalse(db.in_transaction)
            db.execute('create table posts as select * from videos')
            with patch('src.ingest.storage.Path',return_value=root):
                self.assertGreater(export(db),0)
            for name in ['posts','creators']:
                self.assertEqual(pq.read_table(root/(name+'.parquet')).num_rows,1)
            db.close()
            from src.ingest.acceptance import check_exports
            self.assertFalse(check_exports(root,root/'report.json'))
            self.assertEqual(json.loads((root/'report.json').read_text())['metrics']['posts_dates'][0],1)
