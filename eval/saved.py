"""Minimal post-level development predictions to rebuild paired CIs without the private features."""
from src.intel.fit import matrix
from src.intel.windows import *
from src.intel import boost

def save_tuning():
    a=matrix()
    ch,d,n,y=a[:,:4].T
    idx=np.flatnonzero((d>=start)&(d<=stop)&np.isin(n,[10,3]))
    use=(d[idx]<=end)&(n[idx]==10)
    rows=idx[use]
    full=idx[n[idx]==10]
    bundle=dict(creator=ch[rows].astype('int16'),date=d[rows].astype('int16'),target=y[rows])
    for mode in ['plan','caption']:
        bundle[mode]=np.load(boost.folder/f'{mode}.npy')[d[full]<=end]
    interval=json.loads(Path('splits/v2/PROVISIONAL.json').read_text())['interval']
    bundle['interval']=interval
    np.savez_compressed('work/rebuilt.npz',**bundle)
if __name__=='__main__':save_tuning()
