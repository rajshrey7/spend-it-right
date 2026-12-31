from datetime import date,timedelta
from decimal import Decimal
import json,math,unittest
from src.guard.usual import score,targets
from src.ingest.source_structure import inspect,whole

class Review(unittest.TestCase):
    def test_boundary_and_reentry(self):
        def row(x):
            return (json.dumps(dict(categories='Gaming',channel_id=x,upload_date='2019-05-05',display_id=x,view_count=4,title='t'))+'\n').encode()
        records=[]
        r,_=inspect([row(ch) for ch in 'AABBCDAB'],3,lambda *x:records.append(x))
        self.assertEqual(r['repeated'],2)
        self.assertEqual(r['excluded'],['A','B'])
        self.assertEqual(len(records),3)
        self.assertFalse(inspect([row(ch) for ch in 'AABB'],2,lambda *x:None)[0]['excluded'])
    def test_integral(self):
        self.assertEqual(whole(Decimal('1057.0')),1057)
        for x in (None,True,-1,Decimal('1.1'),Decimal('NaN'),2**63):
            self.assertIsNone(whole(x))
    def test_visibility(self):
        day=date(2019,6,10)
        rows=[(day-timedelta(days=i),str(i),i) for i in range(1,17)]
        rows.extend([(day,'a',24),(day,'b',24)])
        self.assertEqual(len(list(targets(rows,8,'snapshot'))),0)
        self.assertEqual(list(targets(rows,7,'observed')),[])
        result=list(targets(rows,7,'snapshot'))
        self.assertEqual(len(result),2)
        for _,value in result:self.assertAlmostEqual(value,math.log(25/12.5))
    def test_score(self):
        rows=[(date(2019,6,10)-timedelta(days=i),str(i),9) for i in range(1,24)]
        rows.append((date(2019,6,10),'a',19))
        v=score({'a':rows},{'b'},7,'snapshot')
        self.assertAlmostEqual(v['mae'],math.log(2))
        self.assertEqual(v['interval'],[0,0])
        self.assertEqual(v['coverage'],0)
        with self.assertRaises(ValueError):score({'a':rows},{'a'},7,'snapshot')
        with self.assertRaises(ValueError):score({'a':rows+[(date(2019,7,8),'b',1)]},set(),7,'snapshot')
    def test_provisional_pipeline(self):
        import tempfile,os,shutil
        from pathlib import Path
        from src.ingest.storage import pa,pq
        from src.guard.split import write_split_manifest
        from src.guard.archive import synthetic_split
        from src.guard.usual import run
        # Isolated Parquet and manifest, independent of production and the running writer.
        with tempfile.TemporaryDirectory() as tmp:
            here=Path.cwd()
            try:
                root=Path(tmp)
                for folder in ('splits/v2','data/processed','config','outputs'):
                    (root/folder).mkdir(parents=True)
                for f in ['base.yaml','visibility.json']:
                    shutil.copy(here/'config'/f,root/'config'/f)
                os.chdir(root)
                Path('outputs/acceptance.json').write_text(json.dumps(dict(metrics=dict(coverage_pct=1.0))))
                ids=[str(i) for i in range(300)]
                pq.write_table(pa.table(dict(ch=ids,band=[10000]*300)),'data/processed/creators.parquet')
                rows=[(ch,str(date(2019,6,10)-timedelta(days=i)),str(i),10) for ch in ids for i in range(24)]
                pq.write_table(pa.table(dict(zip(['ch','d','id','views'],map(list,zip(*rows))))),'data/processed/posts.parquet')
                with synthetic_split(root):
                    write_split_manifest()
                    run()
                scorecard=json.loads(Path('splits/v2/PROVISIONAL.json').read_text())
                self.assertEqual(scorecard['posts'],270)
                self.assertEqual(scorecard['creators'],270)
                self.assertEqual(scorecard['mae'],0)
            finally:
                os.chdir(here)
