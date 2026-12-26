"""Private, post-authorization input boundary. No file access at import."""
from collections import Counter
from datetime import date
from pathlib import Path
import csv,gzip,hashlib,json
from eval.release.gate import need
from eval.release.paired import integer


def verified(path,expected,algorithm='sha256'):
    with path.open('rb') as f:
        need(hashlib.file_digest(f,algorithm).hexdigest()==expected,'Projection checksum failed')


def ingest(history,source,policy,known):
    from src.ingest.view_parser import decode,whole
    stats=Counter()
    for line in source:
        try:
            row=decode(line)
            ch=row.get('channel_id')
            if ch not in history:continue
            when=date.fromisoformat(row['upload_date'][:10])
            if not policy['start']<=when.isoformat()<=policy['end']:continue
            key=row['display_id']
            title=row['title']
            if not isinstance(key,str) or not key.strip():raise ValueError()
            if key in known:
                stats['duplicate']+=1
                continue
            known.add(key)
            count=whole(row.get('view_count'))
            if not isinstance(title,str) or not title.strip() or count is None:
                stats['unusable']+=1
                continue
            cat=row.get('categories')
            history[ch].append((when,key,count,title.strip(),json.dumps(row.get('tags'),default=str),
                                cat if isinstance(cat,str) else None))
            stats['kept']+=1
        except (ValueError,TypeError,KeyError,AttributeError,RecursionError):
            stats['malformed']+=1
    return dict(stats)


def load(approval,policy):
    from eval.release.gate import phase
    need(phase.get()==('prepare',approval),'Private projection requires authorized preflight')
    from src.ingest.storage import pq
    from src.ingest.rules import cfg
    manifest=json.loads(Path('splits/v2/manifest.json').read_bytes())
    for name,expected in manifest['sha256'].items():
        verified(Path(name.replace(chr(92),'/')),expected)
    with Path('splits/v2/unseen_creators.csv').open() as f:
        held={r['ch'] for r in csv.DictReader(f)}
    people={r['ch']:(r['followers'],r['price']) for r in
            pq.read_table('data/processed/creators.parquet').to_pylist()}
    need(len(people)==1500 and len(held)==150 and held<people.keys(),'Roster mismatch')
    roster={k:'unseen' if k in held else 'seen' for k in sorted(people)}
    histories={k:[] for k in roster}
    known=set()
    for batch in pq.ParquetFile('data/processed/posts.parquet').iter_batches(columns=['ch','d','id','views','title','tags','cat']):
        for ch,d,key,v,title,tags,cat in zip(*(col.to_pylist() for col in batch.columns)):
            need(key not in known and cfg['start']<=d<policy['start'] and integer(v),'Invalid prior history')
            known.add(key)
            histories[ch].append((date.fromisoformat(d),key,v,title,tags,cat))
    need(all(len(g)>=40 for g in histories.values()),'Missing prior history')
    path=Path(approval['archive'])
    need(path.stat().st_size==13636127630,'Archive size mismatch')
    verified(path,approval['archive_sha256'])
    verified(path,'0514b2ee52ffaa2c9c27c539038feb60','md5')
    with gzip.open(path,'rb') as f:
        stats=ingest(histories,f,policy,known)
    need(stats.get('kept',0)>0,'Empty projection')
    for rows in histories.values():rows.sort(key=lambda r:r[:2])
    return people,roster,histories,stats

