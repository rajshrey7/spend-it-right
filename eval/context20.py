"""Rebuild independent per-post features for full and truncated development contexts."""
from itertools import groupby
from eval.local19 import development, stream, np, day, sample, end, lag, DEST
from eval.retrieval18 import tokens, binary

ROOT = DEST.parent/'research20'


def context(d,v,titles):
    if lag!=7 or np.any(d>end) or (np.diff(d)<0).any():
        raise ValueError('Development chronology')
    count = d.searchsorted(d-lag,side='right')
    queries = np.flatnonzero(count>=10)
    if not len(queries):
        return queries,None
    docs = [tokens(t) for t in titles]
    mat = binary(docs)
    lengths = np.array(list(map(len,titles)))
    logs = np.log1p(v)
    result = []
    for off in range(0,len(queries),128):
        q = queries[off:off+128]
        b = count[q]
        steps = np.arange(1,61)
        keys = (b[:,None]-steps).clip(min=0)
        left = keys.min()
        ix = np.arange(len(q))[:,None]
        sim = (mat[q]@mat[left:b.max()].T).toarray()[ix,keys-left]
        slots = []
        for k in (60,3,5,10,20):
            n = np.minimum(b,k)
            valid = steps<=n[:,None]
            recent = keys[:,:min(k,10)]
            u = np.log1p(np.median(v[recent],axis=1))
            delta = logs[keys]-u[:,None]
            w = np.where(valid,sim,0)**4*np.exp(-steps/20.)
            strength = w.sum(1)
            w /= strength[:,None]+1e-12
            mean = (delta*w).sum(1)
            near = np.where(valid,sim,-1).argmax(1)
            row = np.arange(len(q))
            slots.append(np.column_stack([u,n,d[q]-d[keys[:,0]],d[q]-d[keys[row,n-1]],
                delta[:,0],delta[:,:3].mean(1),delta[:,:3].std(1),logs[recent].std(1),
                np.sum(valid*(delta>0),axis=1)/n,sim[row,near],delta[row,near],
                d[q]-d[keys[row,near]],strength,mean,(w*abs(delta-mean[:,None])).sum(1),
                lengths[q],lengths[q]-np.median(lengths[recent],axis=1)]))
        result.append(np.stack(slots,axis=1).astype('f4'))
    return queries,np.concatenate(result)


def build():
    rows,_,_ = sample()
    ids,_ = development()
    blocks = []
    offset = 0
    for i,(ch,g) in enumerate(groupby(stream(ids,['ch','d','id','views','title']),lambda r:r[0])):
        posts = sorted((day(d),key,v,t) for _,d,key,v,t in g if d<='2019-07-07')
        if len(posts)<=10:
            continue
        d,_,v,t = zip(*posts)
        d,v = np.array(d),np.array(v,dtype=float)
        q,x = context(d,v,t)
        if x is None:
            continue
        part = rows[offset:offset+len(q)]
        if ids[ch]!=f'C{i+1:04d}' or not np.all(part[:,0]==i):
            raise ValueError('Creator mismatch')
        np.testing.assert_array_equal(part[:,1],d[q])
        np.testing.assert_allclose(part[:,3],np.log((v[q]+1)/(part[:,4]+1)),atol=1e-12)
        np.testing.assert_allclose(x[:,0,0],np.log1p(part[:,4]),atol=1e-5)
        blocks.append(x)
        offset+=len(q)
        if i%250==0:
            print(i,offset,flush=True)
    if offset!=len(rows):
        raise ValueError('Incomplete development features')
    ROOT.mkdir(exist_ok=True)
    np.save(ROOT/'contexts.npy',np.concatenate(blocks))


if __name__=='__main__':
    build()
