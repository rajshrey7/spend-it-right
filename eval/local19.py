"""Development-only, creator-local character and format retrieval for 19B."""
import os
import re
from itertools import groupby
from eval.retrieval18 import binary, stream, day, lag, end
from eval.intel18_base import sample, OUT, development, np

DEST = OUT.parent/'research19'


def check_history(days, visibility_lag):
    """Development is the default. Only claimed scoring may extend the window."""
    if visibility_lag != 7 or np.any(np.diff(days) < 0):
        raise ValueError('Chronology')
    if not np.any(days > end):
        return
    from eval.release.gate import phase
    current = phase.get()
    if os.getenv('FINAL') != '1' or not current or current[0] != 'claimed':
        raise ValueError('Chronology')
    # Earlier rows can supply history. The calibration gap cannot be a target.
    if days[-1] < day('2019-08-05') or days[-1] > day('2019-09-29'):
        raise ValueError('Chronology')


def local(days, views, titles):
    check_history(days, lag)
    bound = days.searchsorted(days-7, side='right')
    q = np.flatnonzero(bound>=10)
    if not len(q):
        return q,None
    normalized = [re.sub(r'\d+', '#', ' '.join(t.casefold().split())) for t in titles]
    grams = binary([{t[j:j+3] for j in range(len(t)-2)} for t in normalized])
    lens = np.array(list(map(len,normalized)))
    prefix = np.array([t[:10] for t in normalized])
    suffix = np.array([t[-10:] for t in normalized])
    logs = np.log1p(views)
    result = []
    for start in range(0,len(q),96):
        idx = q[start:start+96]
        b = bound[idx]
        steps = np.arange(1,min(401,b.max()+1))
        keys = b[:,None]-steps
        valid = keys>=0
        keys = keys.clip(min=0)
        low = keys.min()
        ix = np.arange(len(idx))[:,None]
        sim = (grams[idx]@grams[low:b.max()].T).toarray()[ix,keys-low]
        age = days[idx,None]-days[keys]
        delta = logs[keys]-np.log1p(np.median(views[keys[:,:10]],axis=1))[:,None]
        affix = (prefix[idx,None]==prefix[keys]) | (suffix[idx,None]==suffix[keys])
        style = np.exp(-abs(lens[idx,None]-lens[keys])/8.)*(1+(age%7==0))
        cols = []
        for kernel in (sim**6,affix.astype(float),style):
            w = valid*kernel*np.exp(-age/120.)
            mass = w.sum(1)
            w /= mass[:,None]+1e-10
            center = (w*delta).sum(1)
            cols.extend([mass,center,(w*abs(delta-center[:,None])).sum(1),
                         (w*w).sum(1), (w*(delta>0)).sum(1)])
        best = np.where(valid,sim,-1).argmax(1)
        row = ix[:,0]
        cols.extend([sim[row,best],delta[row,best],age[row,best]])
        result.append(np.column_stack(cols))
    return q,np.vstack(result).astype('f4')


def build():
    rows,_,_ = sample()
    ids,_ = development()
    pieces = []
    off = 0
    for i,(ch,g) in enumerate(groupby(stream(ids,['ch','d','id','views','title']),lambda r:r[0])):
        posts = sorted((day(d),key,v,t) for _,d,key,v,t in g if d<='2019-07-07')
        if len(posts)<=10:
            continue
        d,_,v,t = zip(*posts)
        d,v = np.array(d),np.array(v,dtype=float)
        q,x = local(d,v,t)
        if x is None:
            continue
        part = rows[off:off+len(q)]
        if ids[ch]!=f'C{i+1:04d}' or not np.all(part[:,0]==i):
            raise ValueError('Creator mismatch')
        np.testing.assert_array_equal(part[:,1],d[q])
        np.testing.assert_allclose(part[:,3],np.log((v[q]+1)/(part[:,4]+1)),atol=1e-12)
        pieces.append(x)
        off += len(q)
        if i%250==0:
            print(i,off,flush=True)
    if off!=len(rows):
        raise ValueError('Incomplete features')
    DEST.mkdir(exist_ok=True)
    np.save(DEST/'local.npy',np.vstack(pieces))


if __name__=='__main__':
    build()
