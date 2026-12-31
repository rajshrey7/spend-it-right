import csv,hashlib,json,random
from collections import Counter
from pathlib import Path
from src.ingest.storage import pq
from src.ingest.rules import cfg
from src.guard.archive import archive_path

def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()

def draw():
    rows=pq.read_table(archive_path('data/processed/creators.parquet'),columns=['ch','band']).to_pylist()
    bands={r['ch']:r['band'] for r in rows}
    if len(bands)!=len(rows) or len(rows)<300 or len(rows)>cfg["keep"]:
        raise ValueError('Cohort changed')
    ids=sorted(bands)
    size=round(len(ids)*0.1)
    held=set(random.Random(cfg['seed']).sample(ids,size))
    mix=Counter(bands[x] for x in held)
    if any(mix[b]<2 for b in set(bands.values())):
        # Allocate at least two per represented band, then fill proportional deficits.
        totals=Counter(bands.values())
        if min(totals.values())<2:
            raise ValueError('A represented band has only one creator. Review needed.')
        quota={b:2 for b in totals}
        while sum(quota.values())<size:
            band=max((b for b in totals if quota[b]<totals[b]),key=lambda b:(size*totals[b]-quota[b]*len(ids),-b))
            quota[band]+=1
        rng=random.Random(cfg['seed'])
        held={x for b in sorted(quota) for x in rng.sample([i for i in ids if bands[i]==b],quota[b])}
    return ids,held,bands

def write_split_manifest():
    ids,held,bands=draw()
    archive_path('splits/v2/unseen_creators.csv')
    path=Path('splits/v2/unseen_creators.csv')
    with path.open('x',newline='') as f:
        writer=csv.writer(f,lineterminator='\n')
        writer.writerow(['ch','band'])
        writer.writerows((ch,bands[ch]) for ch in sorted(held))
    inputs=[path,Path('config/base.yaml'),Path('config/visibility.json'),*sorted(Path('data/processed').glob('*.parquet'))]
    info=dict(seed=cfg['seed'],method='Python 3.11 Random.sample on sorted unique IDs, without replacement',development=len(ids)-len(held),held=len(held),bands=Counter(bands[x] for x in held),sha256={str(p):digest(p) for p in inputs})
    Path('splits/v2/manifest.json').write_text(json.dumps(info,indent=2))
    metrics=json.loads(Path('outputs/acceptance.json').read_text())['metrics']
    first=random.Random(cfg['seed']).sample(ids,len(held))
    info['coverage_pct']=metrics['coverage_pct']
    info['limitations']='Prefix bias and unavailable original skipped/malformed counts. Development cohort selected across the development window.'
    info['initial_bands']=Counter(bands[x] for x in first)
    if held!=set(first):
        info['method']='Seed 42, stratified by ascending band with minimum two per populated band, proportional deficit allocation'
    Path('splits/v2/manifest.json').write_text(json.dumps(info,indent=2))
    print(info)
if __name__=='__main__':
    write_split_manifest()
