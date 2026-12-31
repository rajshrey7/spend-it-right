"""Run unchanged checks against the real development projection plus inert sealed positions."""
from src.planner.snapshot import development,stream
from src.ingest.storage import pa,pq
from src.guard.split import write_split_manifest
from src.guard.archive import synthetic_split
from pathlib import Path
import os,json,unittest,shutil,tempfile,sys,random

def fixture(base):
    ids,info=development()
    channels=list(ids)
    skipped=set(random.Random(42).sample(range(1500),150))
    # Preserve sort order, creator ranks, and all 1,350 real dev records.
    # A position in the held set gets a sentinel and never a post or real identifier.
    entries=[];it=iter(info);k=0
    for pos in range(1500):
        if pos in skipped:
            key=(channels[k-1] if k else '')+'!'+str(pos).zfill(4)
            counts=json.loads(Path('splits/v2/manifest.json').read_text())['bands']
            band=[int(x) for x,n in counts.items() for _ in range(n)][len(entries)-k]
            entries.append(dict(ch=key,band=band,followers=band,price=0))
        else:
            r=next(it)
            from src.ingest.rules import cfg
            band=max(b for b,price in cfg['bands'] if b<=r['followers'])
            entries.append(dict(r,band=band));k+=1
    assert sorted(e['ch'] for e in entries)==[e['ch'] for e in entries]
    for name in ('data/processed','splits/v2','outputs','reports/stage3'): (base/name).mkdir(parents=True)
    shutil.copytree('config',base/'config')
    for item in ['outputs/acceptance.json','reports/stage3/scores.json']:
        if not Path(item).exists() and item.startswith('outputs/'):
            (base/item).write_text(json.dumps(dict(metrics=dict(creators=1500,coverage_pct=json.loads(Path('splits/v2/manifest.json').read_text())['coverage_pct']))))
        else:shutil.copy(item,base/item)
    pq.write_table(pa.Table.from_pylist(entries),base/'data/processed/creators.parquet')
    columns=['ch','d','id','title','tags','views','cat']
    import pyarrow.dataset as ds
    table=ds.dataset('work/development/posts.parquet')
    mask=ds.field('ch').isin(sorted(ids)) & (ds.field('d')<cfg['cutoff']) & (ds.field('d')>=cfg['start'])
    with pq.ParquetWriter(base/'data/processed/posts.parquet',table.schema) as writer:
        for batch in table.to_batches(filter=mask,use_threads=False):writer.write_batch(batch)
    os.chdir(base)
    with synthetic_split(base):
        write_split_manifest()
    shutil.copy(root/'splits/v2/PROVISIONAL.json','splits/v2')
    print('Isolated split fixture: development projection and 150 opaque sentinels',flush=True)

root=Path.cwd()
def run():
    if not __debug__:raise SystemExit('Assertions required')
    from eval.reproduce import check
    check('public');check('private')
    sys.path.insert(0,str(root))
    loader=unittest.TestLoader()
    suite=loader.discover('tests')
    def cases(s):
        for x in s:
            if isinstance(x,unittest.TestSuite):yield from cases(x)
            else:yield x
    all_cases=list(cases(suite))
    # unittest discovery prefixes each test ID with its directory under tests/.
    isolated = ('guards.test_split.', 'planner.test_plan_audit.PlanAudit.test_replay')
    integration=[x for x in all_cases if x.id().startswith(isolated)]
    normal=[x for x in all_cases if x not in integration]
    runner=unittest.TextTestRunner(verbosity=2)
    one=runner.run(unittest.TestSuite(normal))
    if not one.wasSuccessful():raise SystemExit(1)
    assert len(integration)==3
    with tempfile.TemporaryDirectory(dir=Path('work').resolve()) as t:
        try:
            fixture(Path(t))
            with synthetic_split(t):
                two=runner.run(unittest.TestSuite(integration))
            if not two.wasSuccessful():raise SystemExit(1)
        finally:os.chdir(root)
    print('PASS',one.testsRun+two.testsRun)
if __name__=='__main__':run()
