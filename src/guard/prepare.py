import csv,json
from datetime import date,timedelta
from pathlib import Path
from collections import defaultdict
from src.guard.split import draw,digest
from src.guard.archive import archive_path
from src.ingest.storage import pq
from src.ingest.acceptance import TOPIC,AVOID
from src.ingest.rules import cfg

def partition():
    # Gate before even hashing a manifest entry. A hash read also opens data.
    manifest=json.loads(archive_path('splits/v2/manifest.json').read_text())
    expected={Path(p) for p in ('splits/v2/unseen_creators.csv','config/base.yaml',
              'config/visibility.json','data/processed/creators.parquet','data/processed/posts.parquet')}
    if set(map(Path,manifest['sha256']))!=expected:
        raise ValueError('Unexpected split inputs')
    for path,checksum in manifest['sha256'].items():
        if digest(archive_path(path))!=checksum:
            raise ValueError('Frozen input changed: '+path)
    ids,held,bands=draw()
    with archive_path('splits/v2/unseen_creators.csv').open() as f:
        frozen=[r['ch'] for r in csv.DictReader(f)]
    if sorted(held)!=frozen:
        raise ValueError('Frozen split mismatch')
    return set(ids)-held,held

def guard(channels,held):
    if not held.isdisjoint(channels):
        raise ValueError('Held-out creator in development data')

def datasets():
    dev,held=partition()
    last=json.loads(Path('config/stage5.json').read_text())['calibrate'][1]
    groups={k:defaultdict(list) for k in ('training','tuning','calibration')}
    for batch in pq.ParquetFile(archive_path('data/processed/posts.parquet')).iter_batches(columns=['ch','d','id','title','tags'],batch_size=2000):
        for ch,d,key,title,tags in zip(*(col.to_pylist() for col in batch.columns)):
            if not cfg['start']<=d<cfg['cutoff']:
                raise ValueError('Date outside development')
            if ch in held:
                continue
            if ch not in dev:
                raise ValueError('Unknown creator')
            # Last week is reserved for retrospective plan outcomes, not calibration.
            if d>last:continue
            part='training' if d<cfg['tuning'][0] else 'tuning' if d<cfg['tuning'][-1] else 'calibration'
            groups[part][ch].append((d,key,title,tags))
    for group in groups.values():
        guard(group,held)
    return groups

def eligibility(groups):
    dev,held=partition()
    histories=defaultdict(list)
    for group in groups.values():
        guard(group,held)
        for ch,rows in group.items():
            histories[ch].extend(rows)
    if set(histories)!=dev:
        raise ValueError('Development cohort mismatch')
    for rows in histories.values():
        rows.sort(key=lambda r:(-date.fromisoformat(r[0]).toordinal(),r[1]))
    counts={}
    for day in cfg['tuning']:
        start=(date.fromisoformat(day)-timedelta(days=cfg['days'])).isoformat()
        count=0
        for rows in histories.values():
            prior=[r for r in rows if r[0]<day][:cfg['history']]
            if sum(r[0]>=start for r in prior)<cfg['activity']:
                continue
            texts=[title+' '+(tags or '') for d,key,title,tags in prior]
            count+=sum(bool(TOPIC.search(t)) for t in texts)>=cfg['fit']*len(texts) and sum(bool(AVOID.search(t)) for t in texts)<=cfg['avoid']*len(texts)
        counts[day]=count
    return counts

if __name__=='__main__':
    groups=datasets()
    counts=eligibility(groups)
    result=dict(eligible=counts,rows={k:sum(map(len,v.values())) for k,v in groups.items()},minimum=cfg['warning'],passed=all(n>=cfg['warning'] for n in counts.values()),coverage_pct=json.loads(Path('splits/v2/manifest.json').read_text())['coverage_pct'],limitations='File-order prefix bias, legacy skipped and malformed counts unavailable. Preliminary full-development selection.')
    Path('outputs/eligibility.json').write_text(json.dumps(result,indent=2))
    print(result)
    raise SystemExit(0 if result['passed'] else 1)
