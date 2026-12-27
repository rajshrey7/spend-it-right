"""Score the superseded v1 cohort separately, with no ingestion or model fitting."""
import csv,json,random,sys
from datetime import date
from pathlib import Path
from src.guard.split import digest
from src.guard.archive import require_archive
from src.guard.prepare import guard
from src.guard.usual import score
from src.ingest.rules import cfg
from src.ingest.storage import pq,psutil

def main():
    require_archive()
    psutil.Process().nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
    manifest=json.loads(Path('splits/manifest.json').read_text())
    for name,expected in manifest['sha256'].items():
        if digest(Path(name))!=expected:
            raise RuntimeError('Changed v1 input: '+name)
    people=pq.read_table('data/processed/creators.parquet',columns=['ch'],use_threads=False)['ch'].to_pylist()
    roster=next(Path('splits').glob('un*creators.csv'))
    with roster.open() as f:
        unseen=[row['ch'] for row in csv.DictReader(f)]
    if len(people)!=532 or sorted(random.Random(42).sample(sorted(set(people)),53))!=unseen:
        raise ValueError('Wrong holdout')
    held=set(unseen)
    dev=set(people)-held
    if len(dev)!=479 or len(held)!=53:raise ValueError('Bad split')
    groups={}
    for batch in pq.ParquetFile('data/processed/posts.parquet').iter_batches(columns=['ch','d','id','views'],batch_size=2048,use_threads=False):
        for ch,d,key,value in zip(*(col.to_pylist() for col in batch.columns)):
            if ch in held or d>=cfg['tuning'][-1]:continue
            if ch not in dev or d<cfg['start'] or type(value)!=int or value<0:raise ValueError('Invalid input')
            groups.setdefault(ch,[]).append((date.fromisoformat(d),key,value))
    guard(groups,held)
    opts=json.loads(Path('config/visibility.json').read_text())
    result=score(groups,held,**opts)
    result.update(cohort='stage2-split (superseded)',development=len(dev),held_out=len(held),held_out_overlap=len(held.intersection(groups)),prefix_coverage_pct=100*16063/136470,interval_source='Pre-June 10 eligible targets only',tuning_window=[cfg['tuning'][0],'2019-07-07'],limitations='File-order bias, original skip counts unavailable, cumulative snapshots with varying crawl dates, development-window selection. Mentor interpretation pending.',inputs=manifest['sha256'],peak_bytes=psutil.Process().memory_info().peak_wset)
    out=Path('outputs/provisional-v1')
    out.mkdir(exist_ok=True)
    (out/'scores.json').write_text(json.dumps(result,indent=2))
    print(json.dumps(result,indent=2))

if __name__=='__main__':main()
