"""Minimal post-level development predictions to rebuild paired CIs without the private features."""
from stage5.fit import matrix
from stage5.windows import *
from hashlib import sha256

def save_tuning():
    a=matrix()
    ch,d,n,y=a[:,:4].T
    idx=np.flatnonzero((d>=start)&(d<=stop)&np.isin(n,[10,3]))
    use=(d[idx]<=end)&(n[idx]==10)
    rows=idx[use]
    grid=json.loads((out/'grid.json').read_text())['results']
    bundle=dict(creator=ch[rows].astype('int16'),date=d[rows].astype('int16'),target=y[rows])
    for mode in ['plan','caption']:
        k=grid[mode]['chosen']
        bundle[mode]=np.sort(np.load(tmp/f'{mode}-{k}.npy')[use],axis=1)
    interval=json.loads(Path('splits/v2/PROVISIONAL.json').read_text())['interval']
    bundle['interval']=interval
    np.savez_compressed('reports/stage8/tuning.npz',**bundle)
if __name__=='__main__':save_tuning()
