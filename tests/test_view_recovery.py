import json,sqlite3,unittest,gzip,tempfile
from pathlib import Path
from decimal import Decimal
from src.ingest.source_structure import inspect
from src.ingest.recovery import initialize,reconcile,require_recovery
from src.ingest.view_parser import normalize,decode
from src.ingest.expand_pool import scan

class RecoveryAudit(unittest.TestCase):
    def test_numbers(self):
        for value in (1057.0,1057,Decimal('1057.0'),0,0.0):
            self.assertEqual(normalize(value),(int(value),'valid'))
        for value in (-1,-0.2,1057.5,None,False,'1057',float('nan'),float('inf'),float('-inf')):
            self.assertIsNone(normalize(value)[0])
        self.assertIsNone(normalize(decode('1057.0000000000000001'))[0])

    def test_one_scan(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'tiny.gz'
            items=['1057.0','1057.5','-1','NaN','Infinity',None,'null','0','-Infinity','1057.0000000000000001']
            with gzip.open(path,'wt') as f:
                for ch in ('a','b'):
                    for j,val in enumerate(items):
                        obj=dict(categories='Gaming',channel_id=ch,display_id=ch+str(j),upload_date='2019-05-01',title='gaming')
                        print(json.dumps(obj)[:-1]+(',"view_count":'+val if val else '')+'}',file=f)
            db=sqlite3.connect(':memory:')
            db.execute("attach ':memory:' as raw")
            db.execute('create table raw.videos(id text primary key,ch,d,title,tags,views,cat)')
            for ch in ('a','b'):
                for j in range(len(items)):
                    db.execute("insert into raw.videos values(?,?,'2019-05-01','gaming','',?,'Gaming')",(ch+str(j),ch,0 if j==7 else None))
            initialize(db)
            with gzip.open(path,'rb') as f:
                result,_=inspect(f,20,lambda *row:db.execute('insert into outcomes values(?,?,?,?,?,?,?,?)',row))
            stats=dict(prior=10,inserted=10,retained=20,unknown_channel=0)
            audit=reconcile(db,stats)
            self.assertTrue(audit['passed'],audit)
            self.assertEqual(audit['legacy'],audit['extension'])
            self.assertEqual(audit['extension']['recovered_views'],1)
            self.assertEqual(audit['extension']['still_unusable_views'],8)
            self.assertEqual(audit['extension']['already_valid'],1)
            from copy import deepcopy
            gate=deepcopy(audit)
            gate['legacy']['rows']=8200000
            gate['legacy']['already_valid']+=8200000-10
            gate['expected']['legacy']=8200000
            gate['distinct_source_ids']=8200010
            require_recovery({'recovery':gate})
            gate['extension']['unexplained']=1
            with self.assertRaises(RuntimeError):require_recovery({'recovery':gate})
            db.execute("delete from outcomes where id='b0'")
            failed=reconcile(db,stats)
            self.assertFalse(failed['passed'])
            self.assertEqual(failed['extension']['unexplained'],1)
            with self.assertRaises(RuntimeError):require_recovery(dict(recovery=failed))
            db.close()
            writer=sqlite3.connect(':memory:')
            writer.execute('create table videos(id text primary key,ch,d,title,tags,views,cat)')
            scan(writer,path,{'a','b'},batch=10,interval=10,target=2)
            self.assertEqual(writer.execute('select views from videos order by id').fetchall(),[(1057,),*[(None,)]*6,(0,),(None,),(None,)]*2)
            writer.close()
