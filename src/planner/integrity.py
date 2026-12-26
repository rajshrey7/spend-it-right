"""Only reviewed development projections and dated, immutable UI artifacts."""
from functools import lru_cache
from pathlib import Path
import hashlib,json


def verify(path,expected):
    with Path(path).open('rb') as f:
        if hashlib.file_digest(f,'sha256').hexdigest()!=expected:
            raise ValueError('Unverified input '+str(path))


@lru_cache(maxsize=1)
def verify_projection():
    locked=json.loads(Path('config/development.lock.json').read_bytes())['private']
    for name in ('creators','posts'):
        path='work/development/'+name+'.parquet'
        verify(path,locked[path])


def fingerprint(obj):
    return hashlib.sha256(json.dumps(obj,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()


def load_snapshot(name):
    manifest=json.loads(Path('config/snapshots.json').read_bytes())
    lock=json.loads(Path('config/development.lock.json').read_bytes())
    if fingerprint(lock)!=manifest['lock']:raise ValueError('Development lock mismatch')
    verify('config/base.yaml',lock['public']['config/base.yaml'])
    packaged=Path('snapshot',name+'.gz')
    if packaged.exists():
        import gzip
        with gzip.open(packaged,'rt',encoding='utf8') as stream:
            table=json.load(stream)
    else:
        table=json.loads(Path('work',name).read_bytes())
    if fingerprint(table)!=manifest['files'][name]:
        raise ValueError('Snapshot hash mismatch')
    if list(table)!=json.loads(Path('config/base.yaml').read_bytes())['tuning']:
        raise ValueError('Unexpected snapshot date')
    return table
