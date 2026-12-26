"""Date masks use inclusive publication dates and a separate availability gate."""
from src.intel import *
def split(d):
    if d>stop:raise ValueError('Later labels sealed')
    if d<start:return 'train'
    if d<=end:return 'choice'
    return 'calibration'

def mature(d,asof,plan=False):
    return d<=asof-lag-int(plan)

def correction_indices(days,asof):
    return (days>=cal)&(days<=stop)&mature(days,asof,True)

def correction(y,q,separate=False):
    if len(y)!=len(q) or not len(y):raise ValueError('Calibration shape')
    left,right=q[:,0]-y,y-q[:,2]
    def rank(a,level):
        k=int(np.ceil(level*(len(a)+1)))
        if k>len(a):raise ValueError('Too few calibration observations')
        return max(0.,np.partition(a,k-1)[k-1])
    if separate:return [rank(left,.9),rank(right,.9)]
    return [rank(np.maximum(left,right),.8)]*2

def widen(pred,deltas):
    p=pred.copy()
    p[:,0]-=deltas[0]
    p[:,2]+=deltas[1]
    return p
