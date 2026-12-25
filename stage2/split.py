import csv,hashlib,json,random
from collections import Counter
from pathlib import Path
from storage import pq
from rules import cfg

def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()

def draw():
    folder=Path('data/processed')
    rows=pq.read_table(folder/'creators.parquet',columns=['ch','band']).to_pylist()
    bands={r['ch']:r['band'] for r in rows}
    if len(bands)!=len(rows) or len(rows)!=532:
        raise ValueError('Cohort changed')
    ids=sorted(bands)
    held=set(random.Random(cfg['seed']).sample(ids,53))
    mix=Counter(bands[x] for x in held)
    if any(mix[b]<2 for b in set(bands.values())):
        raise ValueError('Freeze blocked: stratification required')
    return ids,held,bands

def freeze():
    ids,held,bands=draw()
    path=Path('splits/unseen_creators.csv')
    with path.open('x',newline='') as f:
        writer=csv.writer(f,lineterminator='\n')
        writer.writerow(['ch','band'])
        writer.writerows((ch,bands[ch]) for ch in sorted(held))
    inputs=[path,Path('config/base.yaml'),*sorted(Path('data/processed').glob('*.parquet'))]
    info=dict(seed=cfg['seed'],method='Python 3.11 Random.sample on sorted unique IDs, without replacement',development=len(ids)-len(held),held=len(held),bands=Counter(bands[x] for x in held),sha256={str(p):digest(p) for p in inputs})
    Path('splits/manifest.json').write_text(json.dumps(info,indent=2))
    print(info)
if __name__=='__main__':
    freeze()
