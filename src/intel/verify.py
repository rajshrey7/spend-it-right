from src.intel import *
from src.intel.fit import matrix
from src.intel.windows import mature
import lightgbm,hashlib
from datetime import timedelta,date
from src.ingest.storage import psutil,pa
import scipy

def run():
    from src.guard.prepare import partition
    dev,held=partition()
    x=matrix()
    a,d,n,y=x[:,:4].T
    def stamp(v):return str(date(2019,1,1)+timedelta(days=int(v)))
    meta=dict(revision='ascending-date-id',training_rows=int(mature(d,start,True).sum()),fit_creators=len(set(a[mature(d,start,True)])),development=len(dev),held=len(held),versions=dict(lightgbm=lightgbm.__version__,numpy=np.__version__,scipy=scipy.__version__,pyarrow=pa.__version__),grid=settings)
    assert len(dev)==1350 and len(held)==150 and dev.isdisjoint(held)
    assert len(set(a))<=len(dev)
    assert stamp(max(d))=='2019-07-28'
    meta['last_training_publication']=stamp(max(d[mature(d,start,True)]))
    meta['calibration_dates']=sorted(set(map(stamp,d[(n==10)&(d>=cal)])))
    assert len(meta['calibration_dates'])==21
    meta['retrospective_cutoff']=cfg['cutoff']
    meta['no_model_input_ids']=True
    meta['forward_blocks']=[]
    for first,last in zip(settings['oof'],settings['oof'][1:]):
        train=mature(d,day(first),True)
        labels=(d>=day(first))&(d<day(last))&(n==10)&mature(d,start,True)
        assert max(d[train])+lag<min(d[labels])
        meta['forward_blocks'].append(dict(last_train=stamp(max(d[train])),first_outcome=stamp(min(d[labels])),last_outcome=stamp(max(d[labels])),n=int(labels.sum())))
    meta['plan_inputs']={}
    for ds,items in json.loads((tmp/'dates.json').read_text()).items():
        assert not set(items)&held and set(items)<=dev
        assert all(set(p)=={'x','u','counts'} and len(p['x'])==16 and p['x'][12]==10 for p in items.values())
        meta['plan_inputs'][ds]=len(items)
    meta['hashes']={}
    for path in [*tmp.glob('*.txt'),*tmp.glob('*.npy'),*tmp.glob('*.json'),Path('splits/v2/manifest.json'),Path('config/stage5.json')]:
        with path.open('rb') as f:meta['hashes'][path.name]=hashlib.file_digest(f,'sha256').hexdigest()
    save('verification.json',meta)
    print(meta['forward_blocks'],meta['plan_inputs'],meta['versions'],flush=True)
if __name__=='__main__':run()
